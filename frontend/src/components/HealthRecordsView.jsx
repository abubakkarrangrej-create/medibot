import React, { useEffect, useState } from 'react'
import { FileHeart, FileText, Pill, Plus, Sparkles, Stethoscope, Syringe, Trash2 } from 'lucide-react'
import { api } from '../api/client'

const RECORD_TYPES = [
  { id: 'all', label: 'All Records' },
  { id: 'lab_report', label: 'Lab Reports' },
  { id: 'prescription', label: 'Prescriptions' },
  { id: 'diagnosis', label: 'Diagnoses' },
  { id: 'imaging', label: 'Imaging' },
  { id: 'vaccination', label: 'Vaccinations' },
  { id: 'note', label: 'Clinical Notes' },
]

function typeIcon(type) {
  if (type === 'prescription') return <Pill size={16} />
  if (type === 'vaccination') return <Syringe size={16} />
  if (type === 'diagnosis') return <Stethoscope size={16} />
  if (type === 'lab_report') return <FileHeart size={16} />
  return <FileText size={16} />
}

export default function HealthRecordsView({ onRecordsChanged, onAskBot }) {
  const [records, setRecords] = useState([])
  const [typeFilter, setTypeFilter] = useState('all')
  const [loading, setLoading] = useState(false)
  const [explainingId, setExplainingId] = useState(null)
  const [feedback, setFeedback] = useState({ type: '', text: '' })

  const [form, setForm] = useState({
    record_type: 'lab_report',
    title: '',
    recorded_date: new Date().toISOString().slice(0, 10),
    diagnosis: '',
    lab_values: '',
    prescribed_medications: '',
    summary: '',
  })

  useEffect(() => {
    loadRecords()
  }, [typeFilter])

  async function loadRecords() {
    setLoading(true)
    try {
      const res = await api.getRecords(typeFilter)
      setRecords(res.records || [])
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    } finally {
      setLoading(false)
    }
  }

  async function handleAddRecord(e) {
    e.preventDefault()
    setFeedback({ type: '', text: '' })
    try {
      await api.addRecord(form)
      setForm({
        record_type: 'lab_report',
        title: '',
        recorded_date: new Date().toISOString().slice(0, 10),
        diagnosis: '',
        lab_values: '',
        prescribed_medications: '',
        summary: '',
      })
      setFeedback({ type: 'success', text: 'Medical record saved to your health vault.' })
      await loadRecords()
      onRecordsChanged && onRecordsChanged()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleDelete(id) {
    try {
      await api.deleteRecord(id)
      await loadRecords()
      onRecordsChanged && onRecordsChanged()
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  async function handleExplain(id) {
    setExplainingId(id)
    setFeedback({ type: '', text: '' })
    try {
      const res = await api.explainRecord(id)
      setRecords((prev) => prev.map((r) => (r.id === id ? res.record : r)))
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    } finally {
      setExplainingId(null)
    }
  }

  return (
    <div className="records-layout">
      <div className="records-main">
        <div className="card records-toolbar">
          <div>
            <h3>Electronic Health Records</h3>
            <p className="muted-text">Store lab panels, prescriptions, immunizations, and request AI explanations.</p>
          </div>
          <div className="type-pills">
            {RECORD_TYPES.map((rt) => (
              <button
                key={rt.id}
                type="button"
                className={`range-btn ${typeFilter === rt.id ? 'active' : ''}`}
                onClick={() => setTypeFilter(rt.id)}
              >
                {rt.label}
              </button>
            ))}
          </div>
        </div>

        {feedback.text && (
          <div className={`alert-banner ${feedback.type === 'error' ? 'error' : 'success'}`}>
            {feedback.text}
          </div>
        )}

        <div className="records-list">
          {loading ? (
            <div className="card empty-state">Loading health records...</div>
          ) : records.length === 0 ? (
            <div className="card empty-state">No records found for this category yet.</div>
          ) : (
            records.map((rec) => (
              <article key={rec.id} className="card record-card">
                <div className="record-head">
                  <div className="record-title-wrap">
                    <span className="record-icon">{typeIcon(rec.record_type)}</span>
                    <div>
                      <div className="record-badges">
                        <span className="doc-specialty-pill">{rec.record_type.replace('_', ' ')}</span>
                        <span className="muted-text">{rec.recorded_date}</span>
                        {rec.doctor_name && <span className="muted-text">· {rec.doctor_name}</span>}
                      </div>
                      <h4>{rec.title}</h4>
                    </div>
                  </div>
                  <div className="record-actions">
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={explainingId === rec.id}
                      onClick={() => handleExplain(rec.id)}
                    >
                      <Sparkles size={14} />
                      {explainingId === rec.id ? 'Explaining...' : rec.ai_explanation ? 'Refresh AI Explain' : 'Explain with AI'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => onAskBot(`Please review my health record: ${rec.title} (${rec.lab_values || rec.diagnosis || rec.summary})`)}
                    >
                      Ask Chatbot
                    </button>
                    <button
                      type="button"
                      className="icon-btn danger"
                      title="Delete record"
                      onClick={() => handleDelete(rec.id)}
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>

                {rec.diagnosis && (
                  <p className="record-field">
                    <strong>Diagnosis / Assessment:</strong> {rec.diagnosis}
                  </p>
                )}
                {rec.lab_values && (
                  <p className="record-field">
                    <strong>Lab Values:</strong> <code>{rec.lab_values}</code>
                  </p>
                )}
                {rec.prescribed_medications && (
                  <p className="record-field">
                    <strong>Medications / Plan:</strong> {rec.prescribed_medications}
                  </p>
                )}
                {rec.summary && <p className="record-summary">{rec.summary}</p>}

                {rec.ai_explanation && (
                  <div className="ai-explain-box">
                    <div className="ai-explain-head">
                      <Sparkles size={14} />
                      <strong>MediBot AI Plain-Language Explanation</strong>
                    </div>
                    <p>{rec.ai_explanation}</p>
                  </div>
                )}
              </article>
            ))
          )}
        </div>
      </div>

      <aside className="card log-form-card">
        <div className="panel-header-row">
          <h4>Add Health Record</h4>
          <Plus size={16} className="teal-icon" />
        </div>
        <form onSubmit={handleAddRecord} className="metrics-form">
          <label>
            Record Type
            <select
              value={form.record_type}
              onChange={(e) => setForm({ ...form, record_type: e.target.value })}
            >
              {RECORD_TYPES.filter((t) => t.id !== 'all').map((t) => (
                <option key={t.id} value={t.id}>
                  {t.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Title
            <input
              type="text"
              required
              placeholder="e.g., Complete Blood Count (CBC)"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </label>
          <label>
            Date
            <input
              type="date"
              required
              value={form.recorded_date}
              onChange={(e) => setForm({ ...form, recorded_date: e.target.value })}
            />
          </label>
          <label>
            Diagnosis / Finding
            <input
              type="text"
              placeholder="Optional diagnosis or note"
              value={form.diagnosis}
              onChange={(e) => setForm({ ...form, diagnosis: e.target.value })}
            />
          </label>
          <label>
            Lab Values / Metrics
            <input
              type="text"
              placeholder="e.g., HbA1c: 5.4%, Vitamin D: 34 ng/mL"
              value={form.lab_values}
              onChange={(e) => setForm({ ...form, lab_values: e.target.value })}
            />
          </label>
          <label>
            Medications / Instructions
            <input
              type="text"
              placeholder="Optional medication or dosage"
              value={form.prescribed_medications}
              onChange={(e) => setForm({ ...form, prescribed_medications: e.target.value })}
            />
          </label>
          <label>
            Summary Notes
            <textarea
              rows="2"
              placeholder="Additional notes..."
              value={form.summary}
              onChange={(e) => setForm({ ...form, summary: e.target.value })}
            />
          </label>
          <button className="btn btn-primary full-width" type="submit">
            Save Health Record
          </button>
        </form>
      </aside>
    </div>
  )
}
