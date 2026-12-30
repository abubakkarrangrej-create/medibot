import React, { useEffect, useState } from 'react'
import {
  Calendar,
  CheckCircle2,
  Clock,
  MapPin,
  Search,
  Star,
  Stethoscope,
  Video,
  X,
} from 'lucide-react'
import { api } from '../api/client'

export default function AppointmentsView({ initialSpecialty = 'all' }) {
  const [doctors, setDoctors] = useState([])
  const [appointments, setAppointments] = useState([])
  const [specialties, setSpecialties] = useState([])
  const [cities, setCities] = useState([])

  const [specialty, setSpecialty] = useState(initialSpecialty || 'all')
  const [city, setCity] = useState('all')
  const [telehealthOnly, setTelehealthOnly] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [sortBy, setSortBy] = useState('rating')
  const [loading, setLoading] = useState(false)

  const [bookingDoctor, setBookingDoctor] = useState(null)
  const [bookDate, setBookDate] = useState(() => {
    const d = new Date()
    d.setDate(d.getDate() + 2)
    return d.toISOString().slice(0, 10)
  })
  const [bookSlot, setBookSlot] = useState('')
  const [visitType, setVisitType] = useState('telehealth')
  const [reason, setReason] = useState('')
  const [feedback, setFeedback] = useState({ type: '', text: '' })

  useEffect(() => {
    if (initialSpecialty) {
      setSpecialty(initialSpecialty)
    }
  }, [initialSpecialty])

  useEffect(() => {
    api.getSpecialties().then((res) => {
      setSpecialties(res.specialties || [])
      setCities(res.cities || [])
    })
    loadAppointments()
  }, [])

  useEffect(() => {
    loadDoctors()
  }, [specialty, city, telehealthOnly, searchQuery, sortBy])

  async function loadDoctors() {
    setLoading(true)
    try {
      const res = await api.getDoctors({
        specialty,
        city,
        telehealth: telehealthOnly ? 'true' : '',
        q: searchQuery,
        sort: sortBy,
      })
      setDoctors(res.doctors || [])
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    } finally {
      setLoading(false)
    }
  }

  async function loadAppointments() {
    try {
      const res = await api.getAppointments()
      setAppointments(res.appointments || [])
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  function openBookingModal(doc) {
    setBookingDoctor(doc)
    setBookSlot(doc.available_slots?.[0] || '09:00 AM')
    setVisitType(doc.telehealth_available ? 'telehealth' : 'in-person')
    setReason('')
    setFeedback({ type: '', text: '' })
  }

  async function submitBooking(e) {
    e.preventDefault()
    if (!bookingDoctor) return
    try {
      await api.bookAppointment({
        doctor_id: bookingDoctor.id,
        appointment_date: bookDate,
        time_slot: bookSlot,
        visit_type: visitType,
        reason,
      })
      setFeedback({
        type: 'success',
        text: `Appointment confirmed with ${bookingDoctor.name} on ${bookDate} at ${bookSlot}.`,
      })
      setBookingDoctor(null)
      await loadAppointments()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function updateStatus(id, status) {
    try {
      await api.updateAppointment(id, { status })
      await loadAppointments()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  return (
    <div className="appointments-layout">
      <div className="appointments-main">
        <div className="card filter-bar">
          <div className="search-input-wrap">
            <Search size={16} />
            <input
              type="text"
              placeholder="Search doctors, clinics, or specialties..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <select value={specialty} onChange={(e) => setSpecialty(e.target.value)}>
            <option value="all">All Specialties</option>
            {specialties.map((sp) => (
              <option key={sp} value={sp}>
                {sp}
              </option>
            ))}
          </select>

          <select value={city} onChange={(e) => setCity(e.target.value)}>
            <option value="all">All Cities</option>
            {cities.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="rating">Top Rated</option>
            <option value="experience">Most Experienced</option>
            <option value="fee_asc">Lowest Fee</option>
          </select>

          <label className="toggle-check">
            <input
              type="checkbox"
              checked={telehealthOnly}
              onChange={(e) => setTelehealthOnly(e.target.checked)}
            />
            <span>Telehealth only</span>
          </label>
        </div>

        {feedback.text && (
          <div className={`alert-banner ${feedback.type === 'error' ? 'error' : 'success'}`}>
            {feedback.text}
          </div>
        )}

        <div className="doctors-grid">
          {loading ? (
            <div className="card empty-state">Searching specialists...</div>
          ) : doctors.length === 0 ? (
            <div className="card empty-state">
              No doctors match your current filters. Try clearing city or specialty filters.
            </div>
          ) : (
            doctors.map((doc) => (
              <article key={doc.id} className="card doctor-card">
                <div className="doc-top">
                  <div>
                    <span className="doc-specialty-pill">{doc.specialty}</span>
                    <h4>{doc.name}</h4>
                    <p className="doc-clinic">{doc.clinic_name}</p>
                  </div>
                  <div className="doc-rating">
                    <Star size={14} fill="#f59e0b" stroke="#f59e0b" />
                    <span>{doc.rating.toFixed(2)}</span>
                  </div>
                </div>

                <p className="doc-bio">{doc.bio}</p>

                <div className="doc-meta-row">
                  <span>
                    <MapPin size={14} />
                    {doc.city}
                  </span>
                  <span>
                    <Stethoscope size={14} />
                    {doc.experience_years} yrs exp
                  </span>
                  <span>${doc.consultation_fee} visit</span>
                  {doc.telehealth_available && (
                    <span className="telehealth-badge">
                      <Video size={13} />
                      Telehealth
                    </span>
                  )}
                </div>

                <div className="doc-slots">
                  {(doc.available_slots || []).slice(0, 4).map((slot) => (
                    <span key={slot} className="slot-chip">
                      {slot}
                    </span>
                  ))}
                </div>

                <button className="btn btn-primary full-width" type="button" onClick={() => openBookingModal(doc)}>
                  <Calendar size={15} />
                  Book Appointment
                </button>
              </article>
            ))
          )}
        </div>
      </div>

      <aside className="card my-appointments-panel">
        <div className="panel-header-row">
          <h3>My Appointments</h3>
          <span className="count-pill">{appointments.length}</span>
        </div>

        <div className="appt-list">
          {appointments.length === 0 ? (
            <p className="muted-text">No appointments scheduled yet.</p>
          ) : (
            appointments.map((appt) => (
              <div key={appt.id} className={`appt-card status-${appt.status}`}>
                <div className="appt-top">
                  <strong>{appt.doctor_name}</strong>
                  <span className={`appt-status status-${appt.status}`}>{appt.status}</span>
                </div>
                <span className="appt-spec">{appt.doctor_specialty} · {appt.clinic_name}</span>
                <div className="appt-time-row">
                  <span>
                    <Calendar size={13} />
                    {appt.appointment_date}
                  </span>
                  <span>
                    <Clock size={13} />
                    {appt.time_slot}
                  </span>
                  <span className="visit-pill">{appt.visit_type}</span>
                </div>
                <p className="appt-reason">{appt.reason}</p>

                {appt.status === 'confirmed' && (
                  <div className="appt-actions">
                    <button
                      type="button"
                      className="btn btn-secondary btn-xs"
                      onClick={() => updateStatus(appt.id, 'completed')}
                    >
                      <CheckCircle2 size={13} />
                      Mark Done
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger-ghost btn-xs"
                      onClick={() => updateStatus(appt.id, 'cancelled')}
                    >
                      Cancel
                    </button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </aside>

      {bookingDoctor && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card card">
            <div className="modal-header">
              <div>
                <h3>Book Appointment</h3>
                <p>
                  {bookingDoctor.name} ({bookingDoctor.specialty})
                </p>
              </div>
              <button className="icon-btn" type="button" onClick={() => setBookingDoctor(null)}>
                <X size={18} />
              </button>
            </div>

            <form onSubmit={submitBooking} className="booking-form">
              <label>
                Preferred Date
                <input type="date" value={bookDate} onChange={(e) => setBookDate(e.target.value)} required />
              </label>

              <div>
                <span className="field-label">Select Time Slot</span>
                <div className="slot-picker">
                  {(bookingDoctor.available_slots || []).map((slot) => (
                    <button
                      key={slot}
                      type="button"
                      className={`slot-btn ${bookSlot === slot ? 'selected' : ''}`}
                      onClick={() => setBookSlot(slot)}
                    >
                      {slot}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <span className="field-label">Visit Format</span>
                <div className="visit-toggle">
                  <button
                    type="button"
                    disabled={!bookingDoctor.telehealth_available}
                    className={`slot-btn ${visitType === 'telehealth' ? 'selected' : ''}`}
                    onClick={() => setVisitType('telehealth')}
                  >
                    Telehealth Video
                  </button>
                  <button
                    type="button"
                    className={`slot-btn ${visitType === 'in-person' ? 'selected' : ''}`}
                    onClick={() => setVisitType('in-person')}
                  >
                    In-Person Clinic
                  </button>
                </div>
              </div>

              <label>
                Reason for Visit
                <textarea
                  rows="3"
                  required
                  placeholder="e.g., Discuss recent blood pressure readings or persistent headache..."
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </label>

              <div className="modal-actions">
                <button className="btn btn-secondary" type="button" onClick={() => setBookingDoctor(null)}>
                  Cancel
                </button>
                <button className="btn btn-primary" type="submit">
                  Confirm Booking (${bookingDoctor.consultation_fee})
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
