import React, { useEffect, useState } from 'react'
import { BrainCircuit, CalendarPlus, CheckCircle2, RefreshCw, ShieldCheck, UserCheck } from 'lucide-react'
import { api, setToken } from '../api/client'

export default function InsightsProfileView({ user, onUserUpdated, onNavigateToDoctors, onAskBot }) {
  const [insights, setInsights] = useState([])
  const [analytics, setAnalytics] = useState(null)
  const [refreshingAi, setRefreshingAi] = useState(false)
  const [profileForm, setProfileForm] = useState({
    full_name: '',
    phone: '',
    age: '',
    blood_group: '',
    allergies: '',
    chronic_conditions: '',
  })
  const [authMode, setAuthMode] = useState('login')
  const [authEmail, setAuthEmail] = useState('')
  const [authPassword, setAuthPassword] = useState('')
  const [authName, setAuthName] = useState('')
  const [message, setMessage] = useState({ type: '', text: '' })

  useEffect(() => {
    loadInsights(false)
  }, [user])

  useEffect(() => {
    if (user) {
      setProfileForm({
        full_name: user.full_name || '',
        phone: user.phone || '',
        age: user.age ?? '',
        blood_group: user.blood_group || '',
        allergies: user.allergies || '',
        chronic_conditions: user.chronic_conditions || '',
      })
    }
  }, [user])

  async function loadInsights(refresh = false) {
    if (refresh) setRefreshingAi(true)
    try {
      const res = await api.getInsights(refresh)
      setInsights(res.insights || [])
      setAnalytics(res.analytics || null)
    } catch (err) {
      setMessage({ type: 'error', text: err.message })
    } finally {
      setRefreshingAi(false)
    }
  }

  async function handleSaveProfile(e) {
    e.preventDefault()
    try {
      const res = await api.updateProfile(profileForm)
      onUserUpdated(res.user)
      setMessage({ type: 'success', text: 'Patient health profile updated.' })
    } catch (err) {
      setMessage({ type: 'error', text: err.message })
    }
  }

  async function handleAuthSubmit(e) {
    e.preventDefault()
    try {
      const res =
        authMode === 'login'
          ? await api.login({ email: authEmail, password: authPassword })
          : await api.register({ full_name: authName, email: authEmail, password: authPassword })
      setToken(res.token)
      onUserUpdated(res.user)
      setAuthPassword('')
      setMessage({ type: 'success', text: `Signed in as ${res.user.full_name} (${res.user.role}).` })
    } catch (err) {
      setMessage({ type: 'error', text: err.message })
    }
  }

  function handleResetDemo() {
    setToken('')
    api.getProfile().then((res) => {
      onUserUpdated(res.user)
      setMessage({ type: 'success', text: 'Switched back to Demo Patient (Alex Morgan).' })
    })
  }

  return (
    <div className="insights-layout">
      <section className="card insights-panel">
        <div className="panel-header-row">
          <div className="title-with-icon">
            <BrainCircuit size={20} className="teal-icon" />
            <div>
              <h3>AI Health Recommendations & Insights</h3>
              <p className="muted-text">
                Personalized preventive plans synthesized from your vitals, health records, and profile.
              </p>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={refreshingAi}
            onClick={() => loadInsights(true)}
          >
            <RefreshCw size={14} className={refreshingAi ? 'spin' : ''} />
            {refreshingAi ? 'Synthesizing...' : 'Generate with Groq AI'}
          </button>
        </div>

        {analytics && (
          <div className="analytics-strip">
            <div className="mini-kpi">
              <span>BP Trajectory</span>
              <strong>
                {analytics.bp_delta === null
                  ? '--'
                  : analytics.bp_delta === 0
                    ? 'Steady'
                    : `${analytics.bp_delta > 0 ? '+' : ''}${analytics.bp_delta} mmHg`}
              </strong>
            </div>
            <div className="mini-kpi">
              <span>Sleep Goal</span>
              <strong>{analytics.sleep_target_pct !== null ? `${analytics.sleep_target_pct}%` : '--'}</strong>
            </div>
            <div className="mini-kpi">
              <span>Activity Goal</span>
              <strong>{analytics.steps_goal_pct !== null ? `${analytics.steps_goal_pct}%` : '--'}</strong>
            </div>
            <div className="mini-kpi">
              <span>Records on File</span>
              <strong>{analytics.records_count ?? 0}</strong>
            </div>
          </div>
        )}

        <div className="insights-grid">
          {insights.map((ins, i) => (
            <div key={i} className={`insight-card status-${ins.status}`}>
              <div className="insight-head">
                <div>
                  {ins.category && <span className="doc-specialty-pill">{ins.category}</span>}
                  <strong>{ins.title}</strong>
                </div>
                <span className={`insight-badge status-${ins.status}`}>
                  {ins.status === 'positive' ? 'On Track' : ins.status === 'attention' ? 'Monitor' : 'Info'}
                </span>
              </div>
              <p>{ins.detail}</p>
              {Array.isArray(ins.actions) && ins.actions.length > 0 && (
                <ul className="rec-actions-list">
                  {ins.actions.map((act, idx) => (
                    <li key={idx}>{act}</li>
                  ))}
                </ul>
              )}
              <div className="insight-actions">
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => onAskBot(`Explain my ${ins.title.toLowerCase()} and next preventive steps`)}
                >
                  Ask MediBot
                </button>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => onNavigateToDoctors(ins.recommended_specialty)}
                >
                  <CalendarPlus size={14} />
                  {ins.recommended_specialty}
                </button>
              </div>
            </div>
          ))}
        </div>

        <div className="care-guidelines card-sub">
          <ShieldCheck size={18} className="teal-icon" />
          <div>
            <strong>How MediBot Uses Your Profile & Records</strong>
            <p>
              Your recorded allergies, chronic conditions, health records, and latest vitals are automatically attached
              to every AI consultation so warnings and specialist referrals remain clinically relevant.
            </p>
          </div>
        </div>
      </section>

      <div className="profile-side-col">
        {message.text && (
          <div className={`alert-banner ${message.type === 'error' ? 'error' : 'success'}`}>
            {message.text}
          </div>
        )}

        <form className="card profile-form" onSubmit={handleSaveProfile}>
          <div className="panel-header-row">
            <h4>Health Profile</h4>
            <CheckCircle2 size={16} className="teal-icon" />
          </div>
          <label>
            Full Name
            <input
              type="text"
              value={profileForm.full_name}
              onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
              required
            />
          </label>
          <label>
            Phone
            <input
              type="text"
              value={profileForm.phone}
              onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })}
            />
          </label>
          <div className="form-grid-2">
            <label>
              Age
              <input
                type="number"
                value={profileForm.age}
                onChange={(e) => setProfileForm({ ...profileForm, age: e.target.value })}
              />
            </label>
            <label>
              Blood Group
              <input
                type="text"
                placeholder="e.g. O+"
                value={profileForm.blood_group}
                onChange={(e) => setProfileForm({ ...profileForm, blood_group: e.target.value })}
              />
            </label>
          </div>
          <label>
            Known Allergies
            <input
              type="text"
              value={profileForm.allergies}
              onChange={(e) => setProfileForm({ ...profileForm, allergies: e.target.value })}
            />
          </label>
          <label>
            Chronic Conditions
            <input
              type="text"
              value={profileForm.chronic_conditions}
              onChange={(e) => setProfileForm({ ...profileForm, chronic_conditions: e.target.value })}
            />
          </label>
          <button className="btn btn-primary" type="submit">
            Save Health Profile
          </button>
        </form>

        <form className="card auth-box" onSubmit={handleAuthSubmit}>
          <div className="panel-header-row">
            <h4>Account Session</h4>
            <UserCheck size={16} className="teal-icon" />
          </div>
          <div className="auth-tabs">
            <button
              type="button"
              className={authMode === 'login' ? 'active' : ''}
              onClick={() => setAuthMode('login')}
            >
              Sign In
            </button>
            <button
              type="button"
              className={authMode === 'register' ? 'active' : ''}
              onClick={() => setAuthMode('register')}
            >
              Register
            </button>
          </div>
          {authMode === 'register' && (
            <input
              type="text"
              placeholder="Full Name"
              value={authName}
              onChange={(e) => setAuthName(e.target.value)}
              required
            />
          )}
          <input
            type="email"
            placeholder="Email (demo: alex.morgan@medibot.health)"
            value={authEmail}
            onChange={(e) => setAuthEmail(e.target.value)}
            required
          />
          <input
            type="password"
            placeholder="Password (demo: medibot123)"
            value={authPassword}
            onChange={(e) => setAuthPassword(e.target.value)}
            required
          />
          <div className="auth-actions">
            <button className="btn btn-primary btn-sm" type="submit">
              {authMode === 'login' ? 'Sign In' : 'Create Account'}
            </button>
            <button className="btn btn-secondary btn-sm" type="button" onClick={handleResetDemo}>
              Use Demo Patient
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
