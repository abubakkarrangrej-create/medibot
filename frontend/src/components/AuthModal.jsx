import React, { useState } from 'react'
import { KeyRound, ShieldCheck, Stethoscope, User, X } from 'lucide-react'
import { api, setToken } from '../api/client'

const DEMO_ACCOUNTS = [
  {
    role: 'patient',
    label: 'Demo Patient',
    sub: 'Alex Morgan',
    email: 'alex.morgan@medibot.health',
    pass: 'medibot123',
    icon: User,
  },
  {
    role: 'doctor',
    label: 'Demo Doctor',
    sub: 'Dr. Elena Vance, MD',
    email: 'elena.vance@medibot.health',
    pass: 'doctor123',
    icon: Stethoscope,
  },
  {
    role: 'admin',
    label: 'Demo Admin',
    sub: 'System Admin',
    email: 'admin@medibot.health',
    pass: 'admin123',
    icon: ShieldCheck,
  },
]

export default function AuthModal({ isOpen, onClose, user, onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [role, setRole] = useState('patient')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [phone, setPhone] = useState('')
  const [specialty, setSpecialty] = useState('General Medicine')
  const [clinicName, setClinicName] = useState('')
  const [city, setCity] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen) return null

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const payload =
        mode === 'login'
          ? { email, password }
          : {
              full_name: fullName,
              email,
              password,
              phone,
              role,
              ...(role === 'doctor'
                ? {
                    specialty,
                    clinic_name: clinicName || 'MediBot Partner Clinic',
                    city: city || 'San Francisco',
                  }
                : {}),
            }
      const res = mode === 'login' ? await api.login(payload) : await api.register(payload)
      setToken(res.token)
      onAuthenticated(res.user)
      setPassword('')
      onClose()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleDemoLogin(account) {
    setLoading(true)
    setError('')
    try {
      const res = await api.login({ email: account.email, password: account.pass })
      setToken(res.token)
      onAuthenticated(res.user)
      onClose()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function handleLogout() {
    setToken('')
    api.getProfile().then((res) => {
      onAuthenticated(res.user)
      onClose()
    })
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card card auth-modal">
        <div className="modal-header">
          <div className="title-with-icon">
            <KeyRound size={20} className="teal-icon" />
            <div>
              <h3>Account & Role Access</h3>
              <p>Sign in, register as Patient/Doctor, or switch demo roles</p>
            </div>
          </div>
          <button className="icon-btn" type="button" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="demo-switcher">
          <span className="field-label">Quick Demo Role Login</span>
          <div className="demo-role-grid">
            {DEMO_ACCOUNTS.map((acc) => {
              const Icon = acc.icon
              const active = user?.email === acc.email
              return (
                <button
                  key={acc.role}
                  type="button"
                  disabled={loading}
                  className={`demo-role-btn ${active ? 'active' : ''}`}
                  onClick={() => handleDemoLogin(acc)}
                >
                  <Icon size={16} />
                  <div>
                    <strong>{acc.label}</strong>
                    <span>{acc.sub}</span>
                  </div>
                </button>
              )
            })}
          </div>
        </div>

        <div className="auth-tabs">
          <button
            type="button"
            className={mode === 'login' ? 'active' : ''}
            onClick={() => {
              setMode('login')
              setError('')
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'active' : ''}
            onClick={() => {
              setMode('register')
              setError('')
            }}
          >
            Create Account
          </button>
        </div>

        {error && <div className="alert-banner error">{error}</div>}

        <form onSubmit={handleSubmit} className="booking-form">
          {mode === 'register' && (
            <>
              <div className="form-grid-2">
                <label>
                  Account Role
                  <select value={role} onChange={(e) => setRole(e.target.value)}>
                    <option value="patient">Patient</option>
                    <option value="doctor">Doctor</option>
                  </select>
                </label>
                <label>
                  Phone (Optional)
                  <input
                    type="text"
                    placeholder="+1 555-0199"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                  />
                </label>
              </div>
              <label>
                Full Name
                <input
                  type="text"
                  required
                  placeholder={role === 'doctor' ? 'Dr. Jane Doe, MD' : 'Alex Morgan'}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </label>
              {role === 'doctor' && (
                <div className="form-grid-2">
                  <label>
                    Specialty
                    <input
                      type="text"
                      value={specialty}
                      onChange={(e) => setSpecialty(e.target.value)}
                      required
                    />
                  </label>
                  <label>
                    City
                    <input
                      type="text"
                      placeholder="San Francisco"
                      value={city}
                      onChange={(e) => setCity(e.target.value)}
                    />
                  </label>
                  <label className="full-span">
                    Clinic Name
                    <input
                      type="text"
                      placeholder="Harborview Medical"
                      value={clinicName}
                      onChange={(e) => setClinicName(e.target.value)}
                    />
                  </label>
                </div>
              )}
            </>
          )}

          <label>
            Email Address
            <input
              type="email"
              required
              placeholder="you@medibot.health"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>

          <label>
            Password
            <input
              type="password"
              required
              placeholder="Minimum 6 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>

          <div className="modal-actions">
            {user && (
              <button type="button" className="btn btn-secondary" onClick={handleLogout}>
                Reset to Demo Patient
              </button>
            )}
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Processing...' : mode === 'login' ? 'Sign In' : 'Create Account'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
