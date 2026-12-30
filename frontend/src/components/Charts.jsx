import React, { useState } from 'react'

function formatShortDate(iso) {
  if (!iso) return ''
  const parts = iso.split('-')
  if (parts.length !== 3) return iso
  return `${parts[1]}/${parts[2]}`
}

export function MultiLineChart({
  title,
  subtitle,
  data,
  series,
  unit = '',
  yMinOverride,
  yMaxOverride,
  referenceBand,
}) {
  const [hoverIdx, setHoverIdx] = useState(null)

  const validData = data || []
  if (validData.length === 0) {
    return (
      <div className="chart-card">
        <div className="chart-header">
          <div>
            <h4>{title}</h4>
            {subtitle && <p className="chart-sub">{subtitle}</p>}
          </div>
        </div>
        <div className="chart-empty">No readings recorded yet.</div>
      </div>
    )
  }

  const width = 520
  const height = 220
  const pad = { top: 20, right: 18, bottom: 32, left: 42 }
  const innerW = width - pad.left - pad.right
  const innerH = height - pad.top - pad.bottom

  const allValues = []
  series.forEach((s) => {
    validData.forEach((d) => {
      if (d[s.key] !== null && d[s.key] !== undefined) {
        allValues.push(Number(d[s.key]))
      }
    })
  })

  if (allValues.length === 0) {
    return (
      <div className="chart-card">
        <div className="chart-header">
          <h4>{title}</h4>
        </div>
        <div className="chart-empty">No data points for this metric.</div>
      </div>
    )
  }

  const rawMin = Math.min(...allValues)
  const rawMax = Math.max(...allValues)
  const yMin = yMinOverride !== undefined ? yMinOverride : Math.floor(rawMin - Math.max(4, (rawMax - rawMin) * 0.2))
  const yMax = yMaxOverride !== undefined ? yMaxOverride : Math.ceil(rawMax + Math.max(4, (rawMax - rawMin) * 0.2))
  const ySpan = Math.max(1, yMax - yMin)

  const xFor = (idx) =>
    validData.length === 1 ? pad.left + innerW / 2 : pad.left + (idx / (validData.length - 1)) * innerW
  const yFor = (val) => pad.top + innerH - ((val - yMin) / ySpan) * innerH

  const gridTicks = 4
  const yTicks = Array.from({ length: gridTicks + 1 }, (_, i) =>
    Math.round(yMin + (ySpan * i) / gridTicks)
  )

  const hovered = hoverIdx !== null ? validData[hoverIdx] : null

  return (
    <div className="chart-card">
      <div className="chart-header">
        <div>
          <h4>{title}</h4>
          {subtitle && <p className="chart-sub">{subtitle}</p>}
        </div>
        <div className="chart-legend">
          {series.map((s) => (
            <span key={s.key} className="legend-item">
              <span className="legend-dot" style={{ backgroundColor: s.color }} />
              {s.label}
            </span>
          ))}
        </div>
      </div>

      <div className="chart-svg-wrap">
        <svg viewBox={`0 0 ${width} ${height}`} className="chart-svg" role="img" aria-label={title}>
          {referenceBand && (
            <rect
              x={pad.left}
              y={Math.max(pad.top, yFor(referenceBand.max))}
              width={innerW}
              height={Math.max(
                0,
                Math.min(pad.top + innerH, yFor(referenceBand.min)) -
                  Math.max(pad.top, yFor(referenceBand.max))
              )}
              fill="#10b981"
              opacity="0.09"
            />
          )}

          {yTicks.map((tick) => {
            const y = yFor(tick)
            return (
              <g key={tick}>
                <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#e2e8f0" strokeDasharray="3 3" />
                <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="10" fill="#64748b">
                  {tick}
                </text>
              </g>
            )
          })}

          {series.map((s) => {
            const pts = validData
              .map((d, i) => (d[s.key] !== null && d[s.key] !== undefined ? { x: xFor(i), y: yFor(d[s.key]), i } : null))
              .filter(Boolean)
            if (pts.length === 0) return null
            const polyline = pts.map((p) => `${p.x},${p.y}`).join(' ')
            const areaPath =
              series.length === 1 && pts.length > 1
                ? `M ${pts[0].x},${pad.top + innerH} L ${pts.map((p) => `${p.x},${p.y}`).join(' L ')} L ${
                    pts[pts.length - 1].x
                  },${pad.top + innerH} Z`
                : null

            return (
              <g key={s.key}>
                {areaPath && <path d={areaPath} fill={s.color} opacity="0.1" />}
                {pts.length > 1 && (
                  <polyline fill="none" stroke={s.color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" points={polyline} />
                )}
                {pts.map((p) => (
                  <circle
                    key={p.i}
                    cx={p.x}
                    cy={p.y}
                    r={hoverIdx === p.i ? 5.5 : 3.5}
                    fill="#ffffff"
                    stroke={s.color}
                    strokeWidth="2.2"
                  />
                ))}
              </g>
            )
          })}

          {validData.map((d, idx) => {
            const showLabel =
              validData.length <= 7 ||
              idx === 0 ||
              idx === validData.length - 1 ||
              idx % Math.ceil(validData.length / 5) === 0
            return (
              <g key={d.id || idx}>
                {showLabel && (
                  <text x={xFor(idx)} y={height - 8} textAnchor="middle" fontSize="10" fill="#64748b">
                    {formatShortDate(d.recorded_at)}
                  </text>
                )}
                <rect
                  x={xFor(idx) - Math.max(12, innerW / validData.length / 2)}
                  y={pad.top}
                  width={Math.max(24, innerW / validData.length)}
                  height={innerH}
                  fill="transparent"
                  onMouseEnter={() => setHoverIdx(idx)}
                  onMouseLeave={() => setHoverIdx(null)}
                />
              </g>
            )
          })}
        </svg>

        {hovered && (
          <div className="chart-tooltip">
            <strong>{hovered.recorded_at}</strong>
            {series.map((s) =>
              hovered[s.key] !== null && hovered[s.key] !== undefined ? (
                <span key={s.key}>
                  {s.label}: {hovered[s.key]} {unit}
                </span>
              ) : null
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export function BarGoalChart({ title, subtitle, data, valueKey, color, goalValue, unit = '' }) {
  const [hoverIdx, setHoverIdx] = useState(null)
  const validData = (data || []).filter((d) => d[valueKey] !== null && d[valueKey] !== undefined)

  if (validData.length === 0) {
    return (
      <div className="chart-card">
        <div className="chart-header">
          <h4>{title}</h4>
        </div>
        <div className="chart-empty">No readings recorded yet.</div>
      </div>
    )
  }

  const width = 520
  const height = 220
  const pad = { top: 20, right: 18, bottom: 32, left: 48 }
  const innerW = width - pad.left - pad.right
  const innerH = height - pad.top - pad.bottom

  const maxVal = Math.max(goalValue || 0, ...validData.map((d) => Number(d[valueKey]))) * 1.15
  const barGap = 6
  const barW = Math.max(8, Math.min(28, innerW / validData.length - barGap))
  const yFor = (val) => pad.top + innerH - (val / maxVal) * innerH
  const hovered = hoverIdx !== null ? validData[hoverIdx] : null

  return (
    <div className="chart-card">
      <div className="chart-header">
        <div>
          <h4>{title}</h4>
          {subtitle && <p className="chart-sub">{subtitle}</p>}
        </div>
        {goalValue && (
          <span className="goal-pill">
            Target: {goalValue.toLocaleString()} {unit}
          </span>
        )}
      </div>

      <div className="chart-svg-wrap">
        <svg viewBox={`0 0 ${width} ${height}`} className="chart-svg" role="img" aria-label={title}>
          {[0, 0.5, 1].map((frac) => {
            const val = Math.round(maxVal * frac)
            const y = yFor(val)
            return (
              <g key={frac}>
                <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#e2e8f0" strokeDasharray="3 3" />
                <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="10" fill="#64748b">
                  {val >= 1000 ? `${(val / 1000).toFixed(1)}k` : val}
                </text>
              </g>
            )
          })}

          {goalValue && (
            <line
              x1={pad.left}
              y1={yFor(goalValue)}
              x2={width - pad.right}
              y2={yFor(goalValue)}
              stroke="#0d9488"
              strokeWidth="1.5"
              strokeDasharray="5 4"
            />
          )}

          {validData.map((d, idx) => {
            const stepW = innerW / validData.length
            const x = pad.left + idx * stepW + (stepW - barW) / 2
            const val = Number(d[valueKey])
            const y = yFor(val)
            const barH = Math.max(2, pad.top + innerH - y)
            const metGoal = goalValue ? val >= goalValue : true
            const showLabel =
              validData.length <= 7 ||
              idx === 0 ||
              idx === validData.length - 1 ||
              idx % Math.ceil(validData.length / 5) === 0

            return (
              <g
                key={d.id || idx}
                onMouseEnter={() => setHoverIdx(idx)}
                onMouseLeave={() => setHoverIdx(null)}
              >
                <rect
                  x={x}
                  y={y}
                  width={barW}
                  height={barH}
                  rx="4"
                  fill={metGoal ? color : '#94a3b8'}
                  opacity={hoverIdx === idx ? 1 : 0.85}
                />
                {showLabel && (
                  <text x={x + barW / 2} y={height - 8} textAnchor="middle" fontSize="10" fill="#64748b">
                    {formatShortDate(d.recorded_at)}
                  </text>
                )}
              </g>
            )
          })}
        </svg>

        {hovered && (
          <div className="chart-tooltip">
            <strong>{hovered.recorded_at}</strong>
            <span>
              {Number(hovered[valueKey]).toLocaleString()} {unit}
            </span>
          </div>
        )}
      </div>
    </div>
  )
}
