import React, { useEffect, useState } from 'react'
import { Activity, AlertTriangle, Droplets, Footprints, HeartPulse, Moon, Plus, Trash2 } from 'lucide-react'
import { api } from '../api/client'
import { BarGoalChart, MultiLineChart } from './Charts'

const INITIAL_FORM = {
  recorded_at: new Date().toISOString().slice(0, 10),
  heart_rate: '72',
  systolic_bp: '124',
  diastolic_bp: '80',
  blood_glucose: '95',
  spo2: '98',
  sleep_hours: '7.5',
  steps: '8500',
  notes: '',
}

export default function HealthDataView({ onAskBot }) {
  const [metrics, setMetrics] = useState([])
  const [summary, setSummary] = useState(null)
  const [daysFilter, setDaysFilter] = useState(14)
  const [form, setForm] = useState(INITIAL_FORM)
  const [submitting, setSubmitting] = useState(false)
  const [feedback, setFeedback] = useState('')

  useEffect(() => {
    loadMetrics()
  }, [daysFilter])

  async function loadMetrics() {
    try {
      const res = await api.getMetrics(daysFilter === 0 ? undefined : daysFilter)
      setMetrics(res.metrics || [])
      setSummary(res.summary || null)
    } catch (err) {
      setFeedback(err.message)
    }
  }

  async function handleAddMetric(e) {
    e.preventDefault()
    setSubmitting(true)
    setFeedback('')
    try {
      await api.addMetric(form)
      setForm({ ...INITIAL_FORM, recorded_at: new Date().toISOString().slice(0, 10) })
      setFeedback('Health reading saved to database.')
      await loadMetrics()
    } catch (err) {
      setFeedback(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleDelete(id) {
    try {
      await api.deleteMetric(id)
      await loadMetrics()
    } catch (err) {
      setFeedback(err.message)
    }
  }

  const latest = summary?.latest || {}
  const avgs = summary?.averages || {}
  const alerts = summary?.alerts || []

  return (
    <div className="health-layout">
      <div className="health-top-bar">
        <div>
          <h3>Health Data Visualization</h3>
          <p>Track vitals over time, spot clinical patterns, and share context with MediBot.</p>
        </div>
        <div className="range-controls">
          {[
            { label: '7 Days', val: 7 },
            { label: '14 Days', val: 14 },
            { label: 'All Logs', val: 0 },
          ].map((opt) => (
            <button
              key={opt.val}
              type="button"
              className={`range-btn ${daysFilter === opt.val ? 'active' : ''}`}
              onClick={() => setDaysFilter(opt.val)}
            >
              {opt.label}
            </button>
          ))}
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => onAskBot('Analyze my latest health metrics')}
          >
            AI Metric Review
          </button>
        </div>
      </div>

      {alerts.length > 0 && (
        <div className="alert-banner warning">
          <AlertTriangle size={16} />
          <div>{alerts.map((a) => a.message).join(' ')}</div>
        </div>
      )}

      <div className="kpi-grid">
        <div className="card kpi-card">
          <div className="kpi-icon teal">
            <Activity size={18} />
          </div>
          <div>
            <span className="kpi-label">Blood Pressure</span>
            <strong className="kpi-val">
              {latest.systolic_bp ? `${latest.systolic_bp}/${latest.diastolic_bp}` : '--'} <small>mmHg</small>
            </strong>
            <span className="kpi-sub">
              Avg {avgs.systolic_bp || '--'}/{avgs.diastolic_bp || '--'}
            </span>
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-icon rose">
            <HeartPulse size={18} />
          </div>
          <div>
            <span className="kpi-label">Resting Heart Rate</span>
            <strong className="kpi-val">
              {latest.heart_rate ?? '--'} <small>bpm</small>
            </strong>
            <span className="kpi-sub">Avg {avgs.heart_rate ?? '--'} bpm</span>
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-icon blue">
            <Droplets size={18} />
          </div>
          <div>
            <span className="kpi-label">Blood Glucose</span>
            <strong className="kpi-val">
              {latest.blood_glucose ?? '--'} <small>mg/dL</small>
            </strong>
            <span className="kpi-sub">SpO2: {latest.spo2 ?? '--'}%</span>
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-icon indigo">
            <Moon size={18} />
          </div>
          <div>
            <span className="kpi-label">Sleep & Steps</span>
            <strong className="kpi-val">
              {latest.sleep_hours ?? '--'} <small>hrs</small>
            </strong>
            <span className="kpi-sub">
              <Footprints size={12} /> {latest.steps ? latest.steps.toLocaleString() : '--'} steps
            </span>
          </div>
        </div>
      </div>

      <div className="charts-grid">
        <MultiLineChart
          title="Blood Pressure Trend"
          subtitle="Systolic & Diastolic (mmHg) · Green band = optimal target"
          data={metrics}
          unit="mmHg"
          yMinOverride={65}
          yMaxOverride={155}
          referenceBand={{ min: 75, max: 120 }}
          series={[
            { key: 'systolic_bp', label: 'Systolic', color: '#0d9488' },
            { key: 'diastolic_bp', label: 'Diastolic', color: '#0284c7' },
          ]}
        />

        <MultiLineChart
          title="Heart Rate & Oxygen Saturation"
          subtitle="Resting BPM and SpO2 (%)"
          data={metrics}
          series={[
            { key: 'heart_rate', label: 'Heart Rate (bpm)', color: '#e11d48' },
            { key: 'spo2', label: 'SpO2 (%)', color: '#059669' },
          ]}
        />

        <MultiLineChart
          title="Blood Glucose Trend"
          subtitle="mg/dL · Green band = normal fasting range (70-99)"
          data={metrics}
          unit="mg/dL"
          referenceBand={{ min: 70, max: 99 }}
          series={[{ key: 'blood_glucose', label: 'Glucose', color: '#7c3aed' }]}
        />

        <BarGoalChart
          title="Daily Physical Activity"
          subtitle="Steps per day · Dashed target = 8,000 steps"
          data={metrics}
          valueKey="steps"
          color="#0d9488"
          goalValue={8000}
          unit="steps"
        />
      </div>

      <div className="health-bottom-grid">
        <form className="card log-form" onSubmit={handleAddMetric}>
          <h4>Log New Health Reading</h4>
          {feedback && <div className="alert-banner success">{feedback}</div>}
          <div className="form-grid-2">
            <label>
              Date
              <input
                type="date"
                value={form.recorded_at}
                onChange={(e) => setForm({ ...form, recorded_at: e.target.value })}
                required
              />
            </label>
            <label>
              Heart Rate (bpm)
              <input
                type="number"
                value={form.heart_rate}
                onChange={(e) => setForm({ ...form, heart_rate: e.target.value })}
              />
            </label>
            <label>
              Systolic BP (mmHg)
              <input
                type="number"
                value={form.systolic_bp}
                onChange={(e) => setForm({ ...form, systolic_bp: e.target.value })}
              />
            </label>
            <label>
              Diastolic BP (mmHg)
              <input
                type="number"
                value={form.diastolic_bp}
                onChange={(e) => setForm({ ...form, diastolic_bp: e.target.value })}
              />
            </label>
            <label>
              Glucose (mg/dL)
              <input
                type="number"
                step="0.1"
                value={form.blood_glucose}
                onChange={(e) => setForm({ ...form, blood_glucose: e.target.value })}
              />
            </label>
            <label>
              SpO2 (%)
              <input
                type="number"
                value={form.spo2}
                onChange={(e) => setForm({ ...form, spo2: e.target.value })}
              />
            </label>
            <label>
              Sleep (hrs)
              <input
                type="number"
                step="0.1"
                value={form.sleep_hours}
                onChange={(e) => setForm({ ...form, sleep_hours: e.target.value })}
              />
            </label>
            <label>
              Daily Steps
              <input
                type="number"
                value={form.steps}
                onChange={(e) => setForm({ ...form, steps: e.target.value })}
              />
            </label>
          </div>
          <label>
            Notes
            <input
              type="text"
              placeholder="e.g., Morning fasting check"
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
            />
          </label>
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            <Plus size={16} />
            {submitting ? 'Saving...' : 'Add Reading'}
          </button>
        </form>

        <div className="card history-table-card">
          <h4>Recent Logged Readings</h4>
          <div className="table-scroll">
            <table className="metrics-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>BP</th>
                  <th>HR</th>
                  <th>Glucose</th>
                  <th>SpO2</th>
                  <th>Sleep</th>
                  <th>Steps</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {[...metrics].reverse().map((m) => (
                  <tr key={m.id}>
                    <td>{m.recorded_at}</td>
                    <td>{m.systolic_bp ? `${m.systolic_bp}/${m.diastolic_bp}` : '--'}</td>
                    <td>{m.heart_rate ?? '--'}</td>
                    <td>{m.blood_glucose ?? '--'}</td>
                    <td>{m.spo2 ? `${m.spo2}%` : '--'}</td>
                    <td>{m.sleep_hours ?? '--'}h</td>
                    <td>{m.steps ? m.steps.toLocaleString() : '--'}</td>
                    <td>
                      <button
                        type="button"
                        className="icon-btn danger"
                        title="Delete reading"
                        onClick={() => handleDelete(m.id)}
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
