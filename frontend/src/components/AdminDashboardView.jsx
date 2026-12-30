import React, { useEffect, useState } from 'react'
import { Activity, BellRing, CalendarCheck, Plus, ShieldCheck, Stethoscope, Users } from 'lucide-react'
import { api } from '../api/client'

export default function AdminDashboardView({ onDataChanged }) {
  const [subTab, setSubTab] = useState('users')
  const [kpis, setKpis] = useState(null)
  const [users, setUsers] = useState([])
  const [doctors, setDoctors] = useState([])
  const [appointments, setAppointments] = useState([])
  const [feedback, setFeedback] = useState({ type: '', text: '' })

  const [newDoc, setNewDoc] = useState({
    name: '',
    specialty: 'Cardiology',
    clinic_name: '',
    city: '',
    consultation_fee: '110',
    telehealth_available: true,
    bio: '',
  })
  const [broadcast, setBroadcast] = useState({
    title: '',
    message: '',
    target_role: 'all',
  })

  useEffect(() => {
    loadAll()
  }, [])

  async function loadAll() {
    try {
      const [ov, us, docs, appts] = await Promise.all([
        api.getAdminOverview(),
        api.getAdminUsers(),
        api.getAdminDoctors(),
        api.getAdminAppointments(),
      ])
      setKpis(ov.kpis)
      setUsers(us.users || [])
      setDoctors(docs.doctors || [])
      setAppointments(appts.appointments || [])
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleToggleUserStatus(u) {
    const nextStatus = u.status === 'active' ? 'suspended' : 'active'
    try {
      await api.adminUpdateUser(u.id, { status: nextStatus })
      setFeedback({ type: 'success', text: `User ${u.full_name} set to ${nextStatus}.` })
      await loadAll()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleChangeUserRole(u, role) {
    try {
      await api.adminUpdateUser(u.id, { role })
      setFeedback({ type: 'success', text: `Role for ${u.full_name} updated to ${role}.` })
      await loadAll()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleDoctorStatus(doc, verification_status) {
    try {
      await api.adminUpdateDoctor(doc.id, { verification_status })
      setFeedback({ type: 'success', text: `${doc.name} is now ${verification_status}.` })
      await loadAll()
      onDataChanged && onDataChanged()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleAddDoctor(e) {
    e.preventDefault()
    try {
      await api.adminAddDoctor(newDoc)
      setNewDoc({
        name: '',
        specialty: 'Cardiology',
        clinic_name: '',
        city: '',
        consultation_fee: '110',
        telehealth_available: true,
        bio: '',
      })
      setFeedback({ type: 'success', text: 'New verified specialist added to MediBot directory.' })
      await loadAll()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleBroadcast(e) {
    e.preventDefault()
    try {
      const res = await api.adminBroadcastNotification(broadcast)
      setBroadcast({ title: '', message: '', target_role: 'all' })
      setFeedback({ type: 'success', text: `System notification sent to ${res.sent_count} active user(s).` })
      onDataChanged && onDataChanged()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  if (!kpis) {
    return <div className="card empty-state">{feedback.text || 'Loading Admin Dashboard...'}</div>
  }

  return (
    <div className="dashboard-layout">
      <div className="card dashboard-hero">
        <div className="title-with-icon">
          <div className="bot-avatar">
            <ShieldCheck size={20} />
          </div>
          <div>
            <h3>MediBot Admin Control Center</h3>
            <p className="muted-text">Manage users, verify doctors, monitor appointments, and broadcast alerts.</p>
          </div>
        </div>
        <div className="kpi-mini-row">
          <div className="mini-kpi">
            <span>Users</span>
            <strong>{kpis.total_users}</strong>
          </div>
          <div className="mini-kpi">
            <span>Doctors</span>
            <strong>
              {kpis.approved_doctors}/{kpis.total_doctors}
            </strong>
          </div>
          <div className="mini-kpi">
            <span>Appointments</span>
            <strong>{kpis.total_appointments}</strong>
          </div>
          <div className="mini-kpi">
            <span>Health Records</span>
            <strong>{kpis.total_records}</strong>
          </div>
          <div className="mini-kpi">
            <span>AI Chats</span>
            <strong>{kpis.total_chats}</strong>
          </div>
        </div>
      </div>

      {feedback.text && (
        <div className={`alert-banner ${feedback.type === 'error' ? 'error' : 'success'}`}>
          {feedback.text}
        </div>
      )}

      <div className="admin-tabs">
        <button type="button" className={`range-btn ${subTab === 'users' ? 'active' : ''}`} onClick={() => setSubTab('users')}>
          <Users size={14} /> Users ({users.length})
        </button>
        <button type="button" className={`range-btn ${subTab === 'doctors' ? 'active' : ''}`} onClick={() => setSubTab('doctors')}>
          <Stethoscope size={14} /> Doctors ({doctors.length})
        </button>
        <button type="button" className={`range-btn ${subTab === 'appointments' ? 'active' : ''}`} onClick={() => setSubTab('appointments')}>
          <CalendarCheck size={14} /> All Appointments ({appointments.length})
        </button>
        <button type="button" className={`range-btn ${subTab === 'broadcast' ? 'active' : ''}`} onClick={() => setSubTab('broadcast')}>
          <BellRing size={14} /> Broadcast Alerts
        </button>
      </div>

      {subTab === 'users' && (
        <section className="card table-card">
          <h4>Platform Users</h4>
          <div className="table-scroll">
            <table className="metrics-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>{u.full_name}</td>
                    <td>{u.email}</td>
                    <td>
                      <select value={u.role} onChange={(e) => handleChangeUserRole(u, e.target.value)}>
                        <option value="patient">patient</option>
                        <option value="doctor">doctor</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                    <td>
                      <span className={`appt-status status-${u.status === 'active' ? 'confirmed' : 'cancelled'}`}>
                        {u.status}
                      </span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-xs"
                        onClick={() => handleToggleUserStatus(u)}
                      >
                        {u.status === 'active' ? 'Suspend' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {subTab === 'doctors' && (
        <div className="doctor-grid">
          <section className="card table-card">
            <h4>Doctor Directory & Verification</h4>
            <div className="table-scroll">
              <table className="metrics-table">
                <thead>
                  <tr>
                    <th>Doctor</th>
                    <th>Specialty</th>
                    <th>City</th>
                    <th>Fee</th>
                    <th>Status</th>
                    <th>Verify</th>
                  </tr>
                </thead>
                <tbody>
                  {doctors.map((d) => (
                    <tr key={d.id}>
                      <td>
                        <strong>{d.name}</strong>
                        <div className="muted-text">{d.clinic_name}</div>
                      </td>
                      <td>{d.specialty}</td>
                      <td>{d.city}</td>
                      <td>${d.consultation_fee}</td>
                      <td>
                        <span
                          className={`appt-status status-${
                            d.verification_status === 'approved'
                              ? 'confirmed'
                              : d.verification_status === 'pending'
                                ? 'completed'
                                : 'cancelled'
                          }`}
                        >
                          {d.verification_status}
                        </span>
                      </td>
                      <td>
                        <div className="appt-actions">
                          {d.verification_status !== 'approved' && (
                            <button
                              type="button"
                              className="btn btn-primary btn-xs"
                              onClick={() => handleDoctorStatus(d, 'approved')}
                            >
                              Approve
                            </button>
                          )}
                          {d.verification_status !== 'suspended' && (
                            <button
                              type="button"
                              className="btn btn-danger-ghost btn-xs"
                              onClick={() => handleDoctorStatus(d, 'suspended')}
                            >
                              Suspend
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <form className="card panel-block metrics-form" onSubmit={handleAddDoctor}>
            <div className="panel-header-row">
              <h4>Add Specialist Doctor</h4>
              <Plus size={16} className="teal-icon" />
            </div>
            <label>
              Doctor Name
              <input
                type="text"
                required
                placeholder="Dr. Aarav Mehta, MD"
                value={newDoc.name}
                onChange={(e) => setNewDoc({ ...newDoc, name: e.target.value })}
              />
            </label>
            <div className="form-grid-2">
              <label>
                Specialty
                <input
                  type="text"
                  required
                  value={newDoc.specialty}
                  onChange={(e) => setNewDoc({ ...newDoc, specialty: e.target.value })}
                />
              </label>
              <label>
                City
                <input
                  type="text"
                  required
                  placeholder="Seattle"
                  value={newDoc.city}
                  onChange={(e) => setNewDoc({ ...newDoc, city: e.target.value })}
                />
              </label>
            </div>
            <label>
              Clinic Name
              <input
                type="text"
                required
                placeholder="CarePlus Heart Clinic"
                value={newDoc.clinic_name}
                onChange={(e) => setNewDoc({ ...newDoc, clinic_name: e.target.value })}
              />
            </label>
            <div className="form-grid-2">
              <label>
                Fee ($)
                <input
                  type="number"
                  value={newDoc.consultation_fee}
                  onChange={(e) => setNewDoc({ ...newDoc, consultation_fee: e.target.value })}
                />
              </label>
              <label className="toggle-check inline-toggle">
                <input
                  type="checkbox"
                  checked={newDoc.telehealth_available}
                  onChange={(e) => setNewDoc({ ...newDoc, telehealth_available: e.target.checked })}
                />
                <span>Telehealth</span>
              </label>
            </div>
            <label>
              Bio
              <textarea
                rows="2"
                value={newDoc.bio}
                onChange={(e) => setNewDoc({ ...newDoc, bio: e.target.value })}
              />
            </label>
            <button type="submit" className="btn btn-primary">
              Add Verified Doctor
            </button>
          </form>
        </div>
      )}

      {subTab === 'appointments' && (
        <section className="card table-card">
          <h4>All Platform Appointments</h4>
          <div className="table-scroll">
            <table className="metrics-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Slot</th>
                  <th>Patient</th>
                  <th>Doctor</th>
                  <th>Type</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {appointments.map((a) => (
                  <tr key={a.id}>
                    <td>{a.appointment_date}</td>
                    <td>{a.time_slot}</td>
                    <td>{a.patient_name || `#${a.user_id}`}</td>
                    <td>
                      {a.doctor_name} ({a.doctor_specialty})
                    </td>
                    <td>{a.visit_type}</td>
                    <td>
                      <span className={`appt-status status-${a.status}`}>{a.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {subTab === 'broadcast' && (
        <form className="card panel-block metrics-form broadcast-card" onSubmit={handleBroadcast}>
          <div className="panel-header-row">
            <h4>Broadcast System Notification</h4>
            <Activity size={16} className="teal-icon" />
          </div>
          <label>
            Target Audience
            <select
              value={broadcast.target_role}
              onChange={(e) => setBroadcast({ ...broadcast, target_role: e.target.value })}
            >
              <option value="all">All Active Users</option>
              <option value="patient">Patients Only</option>
              <option value="doctor">Doctors Only</option>
              <option value="admin">Admins Only</option>
            </select>
          </label>
          <label>
            Notification Title
            <input
              type="text"
              required
              placeholder="e.g., Scheduled Maintenance or Seasonal Health Advisory"
              value={broadcast.title}
              onChange={(e) => setBroadcast({ ...broadcast, title: e.target.value })}
            />
          </label>
          <label>
            Message
            <textarea
              rows="3"
              required
              placeholder="Write alert details..."
              value={broadcast.message}
              onChange={(e) => setBroadcast({ ...broadcast, message: e.target.value })}
            />
          </label>
          <button type="submit" className="btn btn-primary">
            Send Notification Broadcast
          </button>
        </form>
      )}
    </div>
  )
}
