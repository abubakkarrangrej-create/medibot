import React, { useEffect, useState } from 'react'
import {
  Activity,
  Bell,
  Bot,
  CalendarSearch,
  CheckCheck,
  Database,
  FileHeart,
  HeartPulse,
  KeyRound,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  Trash2,
  UserCircle2,
  X,
} from 'lucide-react'
import { api } from './api/client'
import ChatView from './components/ChatView'
import HealthDataView from './components/HealthDataView'
import AppointmentsView from './components/AppointmentsView'
import InsightsProfileView from './components/InsightsProfileView'
import HealthRecordsView from './components/HealthRecordsView'
import DoctorDashboardView from './components/DoctorDashboardView'
import AdminDashboardView from './components/AdminDashboardView'
import AuthModal from './components/AuthModal'

const BASE_NAV_ITEMS = [
  { id: 'chat', label: 'AI Health Chatbot', icon: Bot },
  { id: 'appointments', label: 'Doctors & Appointments', icon: CalendarSearch },
  { id: 'records', label: 'Health Records', icon: FileHeart },
  { id: 'health', label: 'Health Analytics', icon: Activity },
  { id: 'insights', label: 'AI Recommendations & Profile', icon: Sparkles },
]

export default function App() {
  const [activeTab, setActiveTab] = useState('chat')
  const [healthStatus, setHealthStatus] = useState({ status: 'checking', db_engine: '...' })
  const [user, setUser] = useState(null)
  const [doctorSpecialtyFilter, setDoctorSpecialtyFilter] = useState('all')
  const [pendingChatPrompt, setPendingChatPrompt] = useState('')
  const [authModalOpen, setAuthModalOpen] = useState(false)

  const [notifications, setNotifications] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [notifOpen, setNotifOpen] = useState(false)

  useEffect(() => {
    api
      .health()
      .then((res) => setHealthStatus(res))
      .catch(() => setHealthStatus({ status: 'offline', db_engine: 'unreachable' }))

    api
      .getProfile()
      .then((res) => setUser(res.user))
      .catch(() => {})
  }, [])

  useEffect(() => {
    if (user) {
      loadNotifications()
    }
  }, [user, activeTab])

  async function loadNotifications() {
    try {
      const res = await api.getNotifications()
      setNotifications(res.notifications || [])
      setUnreadCount(res.unread_count || 0)
    } catch {
      // ignore background poll errors
    }
  }

  async function handleOpenNotification(notif) {
    if (!notif.is_read) {
      await api.markNotificationRead(notif.id).catch(() => {})
    }
    if (notif.link_tab) {
      setActiveTab(notif.link_tab)
    }
    setNotifOpen(false)
    loadNotifications()
  }

  async function handleMarkAllRead() {
    await api.markAllNotificationsRead().catch(() => {})
    loadNotifications()
  }

  async function handleDeleteNotification(id, e) {
    e.stopPropagation()
    await api.deleteNotification(id).catch(() => {})
    loadNotifications()
  }

  function handleNavigateToDoctors(specialty = 'all') {
    setDoctorSpecialtyFilter(specialty || 'all')
    setActiveTab('appointments')
  }

  function handleAskBot(promptText) {
    setPendingChatPrompt(promptText)
    setActiveTab('chat')
  }

  function handleUserChanged(nextUser) {
    setUser(nextUser)
    if (nextUser?.role === 'doctor') {
      setActiveTab('doctor')
    } else if (nextUser?.role === 'admin') {
      setActiveTab('admin')
    } else if (activeTab === 'doctor' || activeTab === 'admin') {
      setActiveTab('chat')
    }
  }

  const navItems = [...BASE_NAV_ITEMS]
  if (user?.role === 'doctor' || user?.role === 'admin') {
    navItems.push({ id: 'doctor', label: 'Doctor Dashboard', icon: Stethoscope })
  }
  if (user?.role === 'admin') {
    navItems.push({ id: 'admin', label: 'Admin Dashboard', icon: ShieldCheck })
  }

  const activeNav = navItems.find((n) => n.id === activeTab) || navItems[0]

  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <div>
          <div className="brand-block">
            <div className="brand-logo">
              <HeartPulse size={22} />
            </div>
            <div>
              <h1>MediBot</h1>
              <span>AI Healthcare Platform</span>
            </div>
          </div>

          <nav className="nav-menu" aria-label="Primary navigation">
            {navItems.map((item) => {
              const Icon = item.icon
              return (
                <button
                  key={item.id}
                  type="button"
                  className={`nav-btn ${activeTab === item.id ? 'active' : ''}`}
                  onClick={() => setActiveTab(item.id)}
                >
                  <Icon size={18} />
                  <span>{item.label}</span>
                </button>
              )
            })}
          </nav>
        </div>

        <div className="sidebar-footer">
          <div className="db-status-card">
            <Database size={15} />
            <div>
              <strong>Backend: {healthStatus.status === 'ok' ? 'Connected' : healthStatus.status}</strong>
              <span>DB: {healthStatus.db_engine}</span>
            </div>
          </div>

          {user && (
            <button
              type="button"
              className="patient-pill"
              onClick={() => setAuthModalOpen(true)}
              title="Switch account or role"
            >
              <UserCircle2 size={20} />
              <div>
                <strong>{user.full_name}</strong>
                <span>
                  {(user.role || 'patient').toUpperCase()} · {user.blood_group || 'O+'}
                </span>
              </div>
            </button>
          )}
        </div>
      </aside>

      <main className="app-main">
        <header className="top-bar">
          <div>
            <h2>{activeNav.label}</h2>
            <p className="top-sub">
              React.js + Python Flask + MySQL Healthcare Information, Triage, Records & Dashboards
            </p>
          </div>
          <div className="top-actions">
            <div className="notif-wrapper">
              <button
                type="button"
                className="btn btn-secondary btn-sm notif-bell-btn"
                onClick={() => setNotifOpen((prev) => !prev)}
                aria-label="Notifications"
              >
                <Bell size={15} />
                <span>Alerts</span>
                {unreadCount > 0 && <span className="notif-badge">{unreadCount}</span>}
              </button>

              {notifOpen && (
                <div className="notif-dropdown card">
                  <div className="notif-drop-head">
                    <strong>Notifications ({unreadCount} unread)</strong>
                    <div className="notif-head-actions">
                      {unreadCount > 0 && (
                        <button type="button" className="btn-link" onClick={handleMarkAllRead}>
                          <CheckCheck size={14} /> Mark all read
                        </button>
                      )}
                      <button type="button" className="icon-btn" onClick={() => setNotifOpen(false)}>
                        <X size={15} />
                      </button>
                    </div>
                  </div>
                  <div className="notif-list">
                    {notifications.length === 0 ? (
                      <p className="muted-text notif-empty">No notifications yet.</p>
                    ) : (
                      notifications.map((n) => (
                        <div
                          key={n.id}
                          className={`notif-item ${n.is_read ? 'read' : 'unread'}`}
                          onClick={() => handleOpenNotification(n)}
                        >
                          <div className="notif-item-top">
                            <span className={`notif-cat cat-${n.category}`}>{n.category}</span>
                            <button
                              type="button"
                              className="icon-btn"
                              onClick={(e) => handleDeleteNotification(n.id, e)}
                              title="Dismiss"
                            >
                              <Trash2 size={13} />
                            </button>
                          </div>
                          <strong>{n.title}</strong>
                          <p>{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setAuthModalOpen(true)}
            >
              <KeyRound size={15} />
              {user ? `Role: ${(user.role || 'patient').toUpperCase()}` : 'Sign In'}
            </button>

            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => handleAskBot('Analyze my latest health metrics')}
            >
              <Sparkles size={15} />
              Quick AI Checkup
            </button>
          </div>
        </header>

        <div className="content-area">
          {activeTab === 'chat' && (
            <ChatView
              onNavigateToDoctors={handleNavigateToDoctors}
              pendingPrompt={pendingChatPrompt}
              onClearPendingPrompt={() => setPendingChatPrompt('')}
            />
          )}
          {activeTab === 'records' && (
            <HealthRecordsView onRecordsChanged={loadNotifications} onAskBot={handleAskBot} />
          )}
          {activeTab === 'health' && <HealthDataView onAskBot={handleAskBot} />}
          {activeTab === 'appointments' && <AppointmentsView initialSpecialty={doctorSpecialtyFilter} />}
          {activeTab === 'insights' && (
            <InsightsProfileView
              user={user}
              onUserUpdated={handleUserChanged}
              onNavigateToDoctors={handleNavigateToDoctors}
              onAskBot={handleAskBot}
            />
          )}
          {activeTab === 'doctor' && <DoctorDashboardView onDataChanged={loadNotifications} />}
          {activeTab === 'admin' && <AdminDashboardView onDataChanged={loadNotifications} />}
        </div>
      </main>

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        user={user}
        onAuthenticated={handleUserChanged}
      />
    </div>
  )
}
