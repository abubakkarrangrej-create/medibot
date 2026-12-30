import React, { useEffect, useRef, useState } from 'react'
import {
  Bot,
  CalendarPlus,
  MessageSquarePlus,
  Send,
  ShieldAlert,
  Sparkles,
  User,
} from 'lucide-react'
import { api } from '../api/client'

const QUICK_PROMPTS = [
  'Analyze my latest health metrics',
  'I have a persistent headache and trouble sleeping',
  'How can I manage borderline blood pressure?',
  'What does elevated fasting blood glucose mean?',
]

function FormattedContent({ text }) {
  const lines = (text || '').split('\n')
  return (
    <div className="chat-formatted">
      {lines.map((line, i) => {
        const trimmed = line.trim()
        if (!trimmed) return <div key={i} className="chat-spacer" />
        if (trimmed.startsWith('- ')) {
          return (
            <div key={i} className="chat-bullet">
              <span className="bullet-dot">•</span>
              <span>{renderInline(trimmed.slice(2))}</span>
            </div>
          )
        }
        return <p key={i}>{renderInline(trimmed)}</p>
      })}
    </div>
  )
}

function renderInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|_[^_]+_)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>
    }
    if (part.startsWith('_') && part.endsWith('_')) {
      return (
        <em key={idx} className="chat-disclaimer">
          {part.slice(1, -1)}
        </em>
      )
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>
  })
}

export default function ChatView({ onNavigateToDoctors, pendingPrompt, onClearPendingPrompt }) {
  const [sessions, setSessions] = useState([])
  const [activeSession, setActiveSession] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    loadSessions()
  }, [])

  useEffect(() => {
    if (pendingPrompt && activeSession) {
      handleSend(pendingPrompt)
      onClearPendingPrompt && onClearPendingPrompt()
    }
  }, [pendingPrompt, activeSession])

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages])

  async function loadSessions() {
    try {
      const data = await api.getChatSessions()
      setSessions(data.sessions || [])
      if (data.sessions && data.sessions.length > 0) {
        await selectSession(data.sessions[0].id)
      }
    } catch (err) {
      setError(err.message)
    }
  }

  async function selectSession(id) {
    try {
      const data = await api.getChatSession(id)
      setActiveSession(data.session)
      setMessages(data.session.messages || [])
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleNewSession() {
    try {
      const data = await api.createChatSession('New Health Consultation')
      setSessions((prev) => [data.session, ...prev])
      setActiveSession(data.session)
      setMessages([])
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleSend(promptOverride) {
    const text = (promptOverride !== undefined ? promptOverride : input).trim()
    if (!text || sending) return
    setSending(true)
    setError('')
    if (promptOverride === undefined) setInput('')

    try {
      const res = await api.sendChatMessage({
        session_id: activeSession ? activeSession.id : undefined,
        message: text,
      })
      setActiveSession(res.session)
      setMessages((prev) => [...prev, res.user_message, res.assistant_message])
      setSessions((prev) => {
        const exists = prev.some((s) => s.id === res.session.id)
        if (!exists) return [res.session, ...prev]
        return [res.session, ...prev.filter((s) => s.id !== res.session.id)]
      })
    } catch (err) {
      setError(err.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="chat-layout">
      <aside className="chat-sessions-panel card">
        <div className="panel-header-row">
          <h3>Consultations</h3>
          <button className="btn btn-secondary btn-sm" onClick={handleNewSession} type="button">
            <MessageSquarePlus size={15} />
            New
          </button>
        </div>

        <div className="session-list">
          {sessions.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => selectSession(s.id)}
              className={`session-item ${activeSession?.id === s.id ? 'active' : ''}`}
            >
              <span className="session-title">{s.title}</span>
              <span className="session-meta">{s.message_count} messages</span>
            </button>
          ))}
        </div>

        <div className="safety-box">
          <ShieldAlert size={16} />
          <div>
            <strong>Emergency Notice</strong>
            <p>For severe chest pain, breathing distress, or stroke symptoms, call emergency services (911) immediately.</p>
          </div>
        </div>
      </aside>

      <section className="chat-main card">
        <header className="chat-header">
          <div className="chat-title-group">
            <div className="bot-avatar">
              <Bot size={20} />
            </div>
            <div>
              <h3>MediBot Clinical Assistant</h3>
              <p>Vitals-aware health information, symptom triage & specialist routing</p>
            </div>
          </div>
          <span className="status-pill">
            <Sparkles size={13} />
            AI Guidance Active
          </span>
        </header>

        <div className="chat-messages">
          {messages.length === 0 && (
            <div className="chat-welcome">
              <Bot size={36} className="welcome-icon" />
              <h4>How can MediBot assist your health today?</h4>
              <p>
                Ask about symptoms, preventive care, lab values, or let MediBot review your latest logged vitals.
              </p>
            </div>
          )}

          {messages.map((msg) => {
            const isBot = msg.sender === 'assistant'
            const meta = msg.metadata || {}
            return (
              <div key={msg.id} className={`message-row ${isBot ? 'bot' : 'user'}`}>
                <div className={`msg-icon ${isBot ? 'bot' : 'user'}`}>
                  {isBot ? <Bot size={16} /> : <User size={16} />}
                </div>
                <div className={`message-bubble ${isBot ? 'bot' : 'user'} triage-${msg.triage_level || 'info'}`}>
                  {isBot && msg.triage_level && (
                    <div className="bubble-badges">
                      <span className={`triage-badge triage-${msg.triage_level}`}>
                        {msg.triage_level.toUpperCase()} TRIAGE
                      </span>
                      {msg.recommended_specialty && (
                        <span className="specialty-badge">{msg.recommended_specialty}</span>
                      )}
                    </div>
                  )}

                  <FormattedContent text={msg.content} />

                  {isBot && msg.recommended_specialty && (
                    <div className="bubble-actions">
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() => onNavigateToDoctors(msg.recommended_specialty)}
                      >
                        <CalendarPlus size={14} />
                        Find {msg.recommended_specialty} Doctors
                      </button>
                    </div>
                  )}

                  {isBot && Array.isArray(meta.follow_ups) && meta.follow_ups.length > 0 && (
                    <div className="follow-up-chips">
                      {meta.follow_ups.map((chip, idx) => (
                        <button
                          key={idx}
                          type="button"
                          className="chip-btn"
                          onClick={() => handleSend(chip)}
                        >
                          {chip}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )
          })}
          {sending && (
            <div className="message-row bot">
              <div className="msg-icon bot">
                <Bot size={16} />
              </div>
              <div className="message-bubble bot typing">Analyzing health context...</div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {error && <div className="error-banner">{error}</div>}

        <div className="quick-prompts-row">
          {QUICK_PROMPTS.map((q) => (
            <button key={q} type="button" className="quick-prompt-pill" onClick={() => handleSend(q)}>
              {q}
            </button>
          ))}
        </div>

        <form
          className="chat-input-bar"
          onSubmit={(e) => {
            e.preventDefault()
            handleSend()
          }}
        >
          <input
            type="text"
            placeholder="Describe symptoms, ask about vitals, or request preventive tips..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button className="btn btn-primary" type="submit" disabled={sending || !input.trim()}>
            <Send size={16} />
            Send
          </button>
        </form>
      </section>
    </div>
  )
}
