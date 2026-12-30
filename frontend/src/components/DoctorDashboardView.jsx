import React, { useEffect, useState } from 'react'
import { Calendar, CheckCircle2, ClipboardList, Clock, FilePlus2, Stethoscope, Users, Video, XCircle } from 'lucide-react'
import { api } from '../api/client'

export default function DoctorDashboardView({ onDataChanged }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [feedback, setFeedback] = useState({ type: '', text: '' })
  const [noteDrafts, setNoteDrafts] = useState({})
  const [profileForm, setProfileForm] = useState({
    consultation_fee: '',
    telehealth_available: true,
    bio: '',
    slots_text: '',
  })
  const [recordModalPatient, setRecordModalPatient] = useState(null)
  const [recordForm, setRecordForm] = useState({
    record_type: 'prescription',
    title: '',
    diagnosis: '',
    prescribed_medications: '',
    summary: '',
  })

  useEffect(() => {
    loadDashboard()
  }, [])

  async function loadDashboard() {
    setLoading(true)
    try {
      const res = await api.getDoctorDashboard()
      setData(res)
      setProfileForm({
        consultation_fee: res.doctor.consultation_fee ?? '',
        telehealth_available: !!res.doctor.telehealth_available,
        bio: res.doctor.bio || '',
        slots_text: (res.doctor.available_slots || []).join(', '),
      })
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    } finally {
      setLoading(false)
    }
  }

  async function handleAppointmentAction(apptId, status) {
    setFeedback({ type: '', text: '' })
    try {
      await api.doctorUpdateAppointment(apptId, {
        status,
        doctor_notes: noteDrafts[apptId] || '',
      })
      setFeedback({ type: 'success', text: `Appointment #${apptId} marked as ${status}. Patient notified.` })
      await loadDashboard()
      onDataChanged && onDataChanged()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleSaveSchedule(e) {
    e.preventDefault()
    try {
      const slots = profileForm.slots_text
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
      await api.doctorUpdateProfile({
        doctor_id: data.doctor.id,
        consultation_fee: Number(profileForm.consultation_fee),
        telehealth_available: profileForm.telehealth_available,
        bio: profileForm.bio,
        available_slots: slots,
      })
      setFeedback({ type: 'success', text: 'Doctor availability and consultation settings updated.' })
      await loadDashboard()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleAddPatientRecord(e) {
    e.preventDefault()
    if (!recordModalPatient) return
    try {
      await api.doctorAddRecord({
        patient_id: recordModalPatient.id,
        ...recordForm,
      })
      setFeedback({ type: 'success', text: `Clinical record added for ${recordModalPatient.full_name}.` })
      setRecordModalPatient(null)
      setRecordForm({
        record_type: 'prescription',
        title: '',
        diagnosis: '',
        prescribed_medications: '',
        summary: '',
      })
      await loadDashboard()
      onDataChanged && onDataChanged()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  if (loading && !data) {
    return <div className="card empty-state">Loading Doctor Dashboard...</div>
  }

  if (!data) {
    return (
      <div className="card empty-state">
        {feedback.text || 'Sign in as a Doctor account to view your clinical workspace.'}
      </div>
    )
  }

  const { doctor, stats, appointments, patients } = data

  return (
    <div className="dashboard-layout">
      <div className="card dashboard-hero">
        <div className="title-with-icon">
          <div className="bot-avatar">
            <Stethoscope size={20} />
          </div>
          <div>
            <h3>{doctor.name}</h3>
            <p className="muted-text">
              {doctor.specialty} · {doctor.clinic_name} ({doctor.city}) · Verification:{' '}
              <strong>{doctor.verification_status}</strong>
            </p>
          </div>
        </div>
        <div className="kpi-mini-row">
          <div className="mini-kpi">
            <span>Total Visits</span>
            <strong>{stats.total_appointments}</strong>
          </div>
          <div className="mini-kpi">
            <span>Confirmed</span>
            <strong>{stats.confirmed}</strong>
          </div>
          <div className="mini-kpi">
            <span>Completed</span>
            <strong>{stats.completed}</strong>
          </div>
          <div className="mini-kpi">
            <span>Telehealth</span>
            <strong>{stats.telehealth}</strong>
          </div>
          <div className="mini-kpi">
            <span>Patients</span>
            <strong>{stats.patients_count}</strong>
          </div>
        </div>
      </div>

      {feedback.text && (
        <div className={`alert-banner ${feedback.type === 'error' ? 'error' : 'success'}`}>
          {feedback.text}
        </div>
      )}

      <div className="doctor-grid">
        <section className="card panel-block">
          <div className="panel-header-row">
            <div className="title-with-icon">
              <Calendar size={18} className="teal-icon" />
              <h4>Patient Appointment Queue</h4>
            </div>
            <span className="count-pill">{appointments.length}</span>
          </div>

          <div className="appt-list">
            {appointments.length === 0 ? (
              <p className="muted-text">No appointments scheduled yet.</p>
            ) : (
              appointments.map((appt) => (
                <div key={appt.id} className={`appt-card status-${appt.status}`}>
                  <div className="appt-top">
                    <strong>{appt.patient_name || `Patient #${appt.user_id}`}</strong>
                    <span className={`appt-status status-${appt.status}`}>{appt.status}</span>
                  </div>
                  <div className="appt-time-row">
                    <span>
                      <Calendar size={13} />
                      {appt.appointment_date}
                    </span>
                    <span>
                      <Clock size={13} />
                      {appt.time_slot}
                    </span>
                    <span className="visit-pill">
                      {appt.visit_type === 'telehealth' && <Video size={12} />} {appt.visit_type}
                    </span>
                  </div>
                  <p className="appt-reason">{appt.reason}</p>
                  {appt.doctor_notes && (
                    <p className="muted-text">
                      <strong>Clinical Note:</strong> {appt.doctor_notes}
                    </p>
                  )}

                  {appt.status !== 'cancelled' && (
                    <div className="doctor-appt-controls">
                      <input
                        type="text"
                        placeholder="Add clinical note for patient..."
                        value={noteDrafts[appt.id] ?? appt.doctor_notes ?? ''}
                        onChange={(e) => setNoteDrafts({ ...noteDrafts, [appt.id]: e.target.value })}
                      />
                      <div className="appt-actions">
                        {appt.status !== 'confirmed' && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-xs"
                            onClick={() => handleAppointmentAction(appt.id, 'confirmed')}
                          >
                            Confirm
                          </button>
                        )}
                        {appt.status !== 'completed' && (
                          <button
                            type="button"
                            className="btn btn-primary btn-xs"
                            onClick={() => handleAppointmentAction(appt.id, 'completed')}
                          >
                            <CheckCircle2 size={13} />
                            Complete
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn btn-danger-ghost btn-xs"
                          onClick={() => handleAppointmentAction(appt.id, 'cancelled')}
                        >
                          <XCircle size={13} />
                          Cancel
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </section>

        <div className="doctor-side-col">
          <section className="card panel-block">
            <div className="panel-header-row">
              <div className="title-with-icon">
                <Users size={18} className="teal-icon" />
                <h4>My Patients & Vitals</h4>
              </div>
              <span className="count-pill">{patients.length}</span>
            </div>

            <div className="patient-cards-list">
              {patients.length === 0 ? (
                <p className="muted-text">Patients appear here once they book an appointment with you.</p>
              ) : (
                patients.map((p) => (
                  <div key={p.id} className="patient-summary-card">
                    <div className="appt-top">
                      <div>
                        <strong>{p.full_name}</strong>
                        <span className="muted-text">
                          {' '}
                          · {p.age ? `${p.age} yrs` : 'Age N/A'} · Blood {p.blood_group || 'N/A'}
                        </span>
                      </div>
                      <button
                        type="button"
                        className="btn btn-primary btn-xs"
                        onClick={() => setRecordModalPatient(p)}
                      >
                        <FilePlus2 size={13} />
                        Add Rx / Note
                      </button>
                    </div>
                    {p.allergies && (
                      <p className="patient-meta-line">
                        <strong>Allergies:</strong> {p.allergies}
                      </p>
                    )}
                    {p.chronic_conditions && (
                      <p className="patient-meta-line">
                        <strong>Conditions:</strong> {p.chronic_conditions}
                      </p>
                    )}
                    {p.latest_metric && (
                      <p className="patient-meta-line">
                        <strong>Latest Vitals ({p.latest_metric.recorded_at}):</strong> BP{' '}
                        {p.latest_metric.systolic_bp}/{p.latest_metric.diastolic_bp} · HR{' '}
                        {p.latest_metric.heart_rate} bpm · Glucose {p.latest_metric.blood_glucose} mg/dL · SpO2{' '}
                        {p.latest_metric.spo2}%
                      </p>
                    )}
                    <p className="muted-text">Health Records on file: {p.records_count}</p>
                  </div>
                ))
              )}
            </div>
          </section>

          <form className="card panel-block metrics-form" onSubmit={handleSaveSchedule}>
            <div className="panel-header-row">
              <div className="title-with-icon">
                <ClipboardList size={18} className="teal-icon" />
                <h4>Availability & Practice Settings</h4>
              </div>
            </div>
            <div className="form-grid-2">
              <label>
                Consultation Fee ($)
                <input
                  type="number"
                  min="0"
                  value={profileForm.consultation_fee}
                  onChange={(e) => setProfileForm({ ...profileForm, consultation_fee: e.target.value })}
                />
              </label>
              <label className="toggle-check inline-toggle">
                <input
                  type="checkbox"
                  checked={profileForm.telehealth_available}
                  onChange={(e) => setProfileForm({ ...profileForm, telehealth_available: e.target.checked })}
                />
                <span>Telehealth Enabled</span>
              </label>
            </div>
            <label>
              Available Time Slots (comma-separated)
              <input
                type="text"
                value={profileForm.slots_text}
                onChange={(e) => setProfileForm({ ...profileForm, slots_text: e.target.value })}
              />
            </label>
            <label>
              Clinical Bio
              <textarea
                rows="2"
                value={profileForm.bio}
                onChange={(e) => setProfileForm({ ...profileForm, bio: e.target.value })}
              />
            </label>
            <button type="submit" className="btn btn-primary">
              Update Doctor Availability
            </button>
          </form>
        </div>
      </div>

      {recordModalPatient && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card card">
            <div className="modal-header">
              <div>
                <h3>Add Clinical Record / Prescription</h3>
                <p>Patient: {recordModalPatient.full_name}</p>
              </div>
              <button className="icon-btn" type="button" onClick={() => setRecordModalPatient(null)}>
                <XCircle size={18} />
              </button>
            </div>
            <form onSubmit={handleAddPatientRecord} className="booking-form">
              <label>
                Record Type
                <select
                  value={recordForm.record_type}
                  onChange={(e) => setRecordForm({ ...recordForm, record_type: e.target.value })}
                >
                  <option value="prescription">Prescription</option>
                  <option value="diagnosis">Diagnosis</option>
                  <option value="lab_report">Lab Report</option>
                  <option value="note">Clinical Note</option>
                </select>
              </label>
              <label>
                Title
                <input
                  type="text"
                  required
                  placeholder="e.g., Cardiology Follow-Up Prescription"
                  value={recordForm.title}
                  onChange={(e) => setRecordForm({ ...recordForm, title: e.target.value })}
                />
              </label>
              <label>
                Diagnosis / Assessment
                <input
                  type="text"
                  value={recordForm.diagnosis}
                  onChange={(e) => setRecordForm({ ...recordForm, diagnosis: e.target.value })}
                />
              </label>
              <label>
                Prescribed Medications / Plan
                <textarea
                  rows="2"
                  value={recordForm.prescribed_medications}
                  onChange={(e) => setRecordForm({ ...recordForm, prescribed_medications: e.target.value })}
                />
              </label>
              <label>
                Summary Notes
                <textarea
                  rows="2"
                  value={recordForm.summary}
                  onChange={(e) => setRecordForm({ ...recordForm, summary: e.target.value })}
                />
              </label>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setRecordModalPatient(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save & Notify Patient
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
