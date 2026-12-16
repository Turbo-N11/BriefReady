import { useState } from 'react'
import { ArrowLeft, ChevronDown, CircleAlert, Plus, Undo2, X } from 'lucide-react'
import { EditableText } from './ui.jsx'
import ExportMenu from './ExportMenu.jsx'
import {
  IMPACT_LABELS, PROBABILITY_LABELS, RISK_LEVELS, RISK_ORDER, RISK_STATUSES,
  createRisk, removeRisk, riskLevel, updateRisk,
} from '../lib/risk.js'

const SELECT = 'rounded-lg border border-line bg-paper px-2 py-1 text-[11px] font-medium text-ink outline-none'
const RISK_LIMIT = 15

function RiskCard({ risk, onPatch, onRemove }) {
  const tone = RISK_LEVELS[risk.level] || RISK_LEVELS.medium
  const monitoring = risk.monitoring || {}
  const closed = risk.status === 'Closed'
  const patchMonitoring = (key) => (value) => onPatch({ monitoring: { ...monitoring, [key]: value } })

  return (
    <article id={risk.id} className={`avoid-break rounded-2xl border p-4 sm:p-5 ${closed ? 'border-dashed border-line bg-cream/20' : 'border-line/80 bg-cream/25'}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-muted">
            <span className="font-mono">{risk.id}</span>
            <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${tone.badge}`}>{tone.label}</span>
            <span>{risk.category}</span>
            <span className="font-mono text-ink/70">P{risk.probability} × I{risk.impact} = {risk.score}</span>
          </div>
          <EditableText as="h3" value={risk.title} onCommit={(value) => onPatch({ title: value })} className="mt-1.5 block font-serif text-[21px] leading-tight text-ink" />
        </div>
        <div className="flex items-center gap-1.5">
          <select
            value={risk.status}
            onChange={(event) => onPatch({ status: event.target.value })}
            aria-label={`Status for ${risk.id}`}
            className={SELECT}
          >
            {RISK_STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
          </select>
          <button
            type="button"
            onClick={onRemove}
            aria-label={`Remove ${risk.id}`}
            title="Remove risk"
            className="rounded-full p-1.5 text-muted/60 transition hover:bg-missing/10 hover:text-missing"
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      </div>

      <EditableText
        value={risk.description}
        multiline
        onCommit={(value) => onPatch({ description: value })}
        className="mt-2 block max-w-3xl text-sm leading-relaxed text-ink/80"
      />

      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-line/60 bg-paper/60 px-3 py-2 text-[11px] text-muted">
        <label className="flex items-center gap-1.5">
          Probability
          <select
            value={risk.probability}
            onChange={(event) => onPatch({ probability: Number(event.target.value) })}
            aria-label={`Probability for ${risk.id}`}
            className={SELECT}
          >
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} · {PROBABILITY_LABELS[n]}</option>)}
          </select>
        </label>
        <label className="flex items-center gap-1.5">
          Impact
          <select
            value={risk.impact}
            onChange={(event) => onPatch({ impact: Number(event.target.value) })}
            aria-label={`Impact for ${risk.id}`}
            className={SELECT}
          >
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} · {IMPACT_LABELS[n]}</option>)}
          </select>
        </label>
        <span className="flex items-center gap-1.5">
          Owner:
          <EditableText as="span" value={risk.owner} onCommit={(value) => onPatch({ owner: value })} className="font-medium text-ink" />
        </span>
      </div>

      <div className="mt-4 grid gap-4 border-t border-line/60 pt-4 lg:grid-cols-3">
        <div>
          <div className="eyebrow text-[10px]">Mitigation</div>
          <EditableText
            value={risk.mitigation}
            multiline
            onCommit={(value) => onPatch({ mitigation: value })}
            className="mt-1 block text-xs leading-relaxed text-ink/80"
          />
        </div>
        <div>
          <div className="eyebrow text-[10px]">Monitoring</div>
          <div className="mt-1 space-y-1.5 text-xs leading-relaxed text-ink/80">
            <div>
              <span className="block text-[10px] uppercase tracking-wide text-muted">Metric</span>
              <EditableText value={monitoring.metric} multiline onCommit={patchMonitoring('metric')} className="block" />
            </div>
            <div className="flex gap-1.5">
              <span className="text-muted">Cadence:</span>
              <EditableText as="span" value={monitoring.cadence} onCommit={patchMonitoring('cadence')} />
            </div>
            <div>
              <span className="text-muted">Threshold:</span>
              <EditableText as="span" value={monitoring.threshold} onCommit={patchMonitoring('threshold')} />
            </div>
          </div>
        </div>
        <div>
          <div className="eyebrow text-[10px]">Contingency</div>
          <EditableText
            value={risk.contingency}
            multiline
            onCommit={(value) => onPatch({ contingency: value })}
            className="mt-1 block text-xs leading-relaxed text-ink/80"
          />
        </div>
      </div>

      <div className="mt-3 text-[11px] leading-relaxed text-muted">
        <span className="font-medium text-ink/70">Trigger:</span>{' '}
        <EditableText as="span" value={risk.trigger} multiline onCommit={(value) => onPatch({ trigger: value })} />
      </div>
      {risk.basis?.length > 0 && (
        <p className="mt-2 text-[10.5px] leading-relaxed text-muted/80">Basis: {risk.basis.join(' · ')}</p>
      )}
    </article>
  )
}

export default function RisksTab({ srs, setSrs, onUndo, canUndo, onOpenEstimate, onToast, onBack }) {
  const management = srs?.riskManagement
  const [filter, setFilter] = useState('all')

  if (!management) {
    return (
      <div className="panel flex flex-col items-center justify-center px-6 py-20 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-full bg-accentSoft text-accent"><CircleAlert size={22} aria-hidden="true" /></span>
        <p className="mt-4 max-w-md text-sm leading-relaxed text-muted">The risk register is generated with the cost estimate. Calculate the estimate to see RMMM risks and monitoring here.</p>
        <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
          <button onClick={onOpenEstimate} className="btn-primary text-xs">Open Estimate</button>
          <button onClick={onBack} className="btn-ghost text-xs"><ArrowLeft size={14} /> Back to the brief</button>
        </div>
      </div>
    )
  }

  const register = management.register || []
  const activeRegister = register.filter((risk) => risk.status !== 'Closed')
  const counts = management.counts || {}
  const overallTone = activeRegister.length ? (RISK_LEVELS[management.overallLevel] || RISK_LEVELS.low) : RISK_LEVELS.none
  const filtered = filter === 'all' ? register : register.filter((risk) => risk.level === filter)
  const monitoringRows = [...activeRegister].sort((left, right) => right.score - left.score)
  const atLimit = register.length >= RISK_LIMIT
  const nextId = `R-${String(register.reduce((highest, risk) => {
    const number = Number(String(risk.id || '').replace(/\D/g, '')) || 0
    return Math.max(highest, number)
  }, 0) + 1).padStart(3, '0')}`

  const patchRisk = (id, patch) => setSrs((previous) => (
    previous ? { ...previous, riskManagement: updateRisk(previous.riskManagement, id, patch) } : previous
  ))
  const handleAdd = () => {
    if (atLimit) return
    setSrs((previous) => {
      if (!previous) return previous
      const current = previous.riskManagement?.register || []
      if (current.length >= RISK_LIMIT) return previous
      return { ...previous, riskManagement: createRisk(previous.riskManagement) }
    })
    setFilter('all')
    onToast('Risk added — click its title to edit')
    const behavior = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
    window.setTimeout(() => document.getElementById(nextId)?.scrollIntoView({ behavior, block: 'center' }), 150)
  }
  const handleRemove = (id) => {
    setSrs((previous) => (previous ? { ...previous, riskManagement: removeRisk(previous.riskManagement, id) } : previous))
    onToast('Risk removed')
  }

  return (
    <div>
      <div className="no-print mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button onClick={onBack} className="btn-ghost !py-2 text-xs"><ArrowLeft size={13} /> Brief</button>
          <button
            onClick={() => { onUndo(); onToast('Undone') }}
            disabled={!canUndo}
            className="btn-ghost !rounded-full !p-2.5 disabled:opacity-30"
            title="Undo last change (Ctrl+Z)"
            aria-label="Undo last change"
          >
            <Undo2 size={14} aria-hidden="true" />
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="pill"><CircleAlert size={12} aria-hidden="true" /> SEI-style RMMM</span>
          <ExportMenu srs={srs} onToast={onToast} />
        </div>
      </div>

      <div className="space-y-5">
        <section className="sheet p-5 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="eyebrow">Risk management</div>
              <h1 className="mt-1 font-serif text-[32px] leading-tight text-ink sm:text-[42px]">Risks, monitoring and mitigations</h1>
              <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">{management.summary}</p>
            </div>
            <span className={`rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-wide ${overallTone.badge}`}>{activeRegister.length ? `Overall: ${overallTone.label}` : overallTone.label}</span>
          </div>

          <div className="mt-5 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setFilter('all')}
              aria-pressed={filter === 'all'}
              className={`min-w-[92px] rounded-xl border px-3 py-2 text-left transition ${filter === 'all' ? 'border-accent/50 bg-accentSoft/60' : 'border-line/70 bg-cream/30 hover:bg-cream'}`}
            >
              <div className="text-[10px] uppercase tracking-wide text-muted">All risks</div>
              <div className="mt-0.5 text-lg font-semibold leading-none text-ink">{register.length}</div>
            </button>
            {RISK_ORDER.map((level) => {
              const tone = RISK_LEVELS[level]
              const active = filter === level
              return (
                <button
                  key={level}
                  type="button"
                  onClick={() => setFilter(level)}
                  aria-pressed={active}
                  className={`min-w-[92px] rounded-xl border px-3 py-2 text-left transition ${active ? 'border-ink/30 bg-paper shadow-soft' : 'border-line/70 bg-cream/30 hover:bg-cream'}`}
                >
                  <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-muted">
                    <span className={`h-1.5 w-1.5 rounded-full ${tone.dot}`} />{tone.label}
                  </div>
                  <div className="mt-0.5 text-lg font-semibold leading-none text-ink">{counts[level] || 0}</div>
                </button>
              )
            })}
          </div>

          <div className="mt-5 grid gap-3 md:grid-cols-3">
            {[['Mitigation', 'mitigation'], ['Monitoring', 'monitoring'], ['Management', 'management']].map(([label, key]) => (
              <div key={key} className="rounded-xl border border-line/70 bg-cream/30 p-3.5">
                <div className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink/70">{label}</div>
                <p className="mt-1 text-xs leading-relaxed text-muted">{management.strategy?.[key]}</p>
              </div>
            ))}
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-[11px] text-muted">
            <span><strong className="font-medium text-ink/80">Review cadence:</strong> {management.reviewCadence}</span>
            <span>Score = probability × impact (1–5 each)</span>
          </div>

          {(management.assumptions || []).length > 0 && (
            <details className="group mt-3 text-[11px] leading-relaxed text-muted">
              <summary className="inline-flex cursor-pointer select-none items-center gap-1 font-medium text-ink/70 [&::-webkit-details-marker]:hidden">
                Scoring assumptions
                <ChevronDown size={12} className="transition-transform group-open:rotate-180" aria-hidden="true" />
              </summary>
              <ul className="mt-2 list-disc space-y-1 pl-4 marker:text-accent/50">
                {management.assumptions.map((line, index) => <li key={index}>{line}</li>)}
              </ul>
            </details>
          )}
        </section>

        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_350px]">
          <div className="min-w-0 space-y-5">
            <section className="panel p-5 sm:p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="eyebrow">Register</div>
                  <h2 className="mt-1 font-serif text-[26px] leading-tight text-ink">Scored risks and responses</h2>
                  <p className="mt-1 text-xs text-muted">
                    {atLimit
                      ? '15-risk limit reached · remove a risk to add another'
                      : `${filtered.length} of ${register.length} shown · click any text to edit; changes save automatically`}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleAdd}
                  disabled={atLimit}
                  title={atLimit ? 'Remove a risk before adding another' : undefined}
                  className="btn-primary !py-2 text-xs disabled:opacity-40"
                >
                  <Plus size={13} aria-hidden="true" /> Add risk
                </button>
              </div>
              {filtered.length === 0 ? (
                <p className="mt-5 rounded-xl border border-dashed border-line bg-cream/30 px-4 py-8 text-center text-xs text-muted">No {filter} risks in the register.</p>
              ) : (
                <div className="mt-4 space-y-3">
                  {filtered.map((risk) => (
                    <RiskCard
                      key={risk.id}
                      risk={risk}
                      onPatch={(patch) => patchRisk(risk.id, patch)}
                      onRemove={() => handleRemove(risk.id)}
                    />
                  ))}
                </div>
              )}
              <p className="mt-4 text-[11px] leading-relaxed text-muted">Closed risks stay in the register but are excluded from overall exposure, the heat map and the monitoring plan. Removed risks return if you recalculate the estimate.</p>
            </section>

            <section className="panel overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line/70 px-5 py-4 sm:px-6">
                <div>
                  <h2 className="font-serif text-[26px] leading-tight text-ink">Monitoring plan</h2>
                  <p className="mt-0.5 text-xs text-muted">What to watch, how often, and when to trigger the contingency.</p>
                </div>
                <span className="pill">Reviews: {management.reviewCadence}</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[720px] text-left text-xs">
                  <thead>
                    <tr className="border-b border-line/70 bg-cream/50 text-[10px] uppercase tracking-[0.1em] text-muted">
                      <th className="px-5 py-3 font-semibold sm:px-6">Ref</th>
                      <th className="px-3 py-3 font-semibold">Metric</th>
                      <th className="px-3 py-3 font-semibold">Cadence</th>
                      <th className="px-3 py-3 font-semibold">Threshold</th>
                      <th className="px-5 py-3 font-semibold sm:px-6">Owner</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line/60">
                    {monitoringRows.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="px-5 py-8 text-center text-xs text-muted sm:px-6">No active risks to monitor.</td>
                      </tr>
                    ) : monitoringRows.map((risk) => {
                      const tone = RISK_LEVELS[risk.level] || RISK_LEVELS.medium
                      const monitoring = risk.monitoring || {}
                      return (
                        <tr key={risk.id} className="align-top">
                          <td className="px-5 py-3 sm:px-6">
                            <span className="font-mono text-[11px] text-muted">{risk.id}</span>
                            <span className={`ml-2 inline-block h-1.5 w-1.5 rounded-full ${tone.dot}`} title={tone.label} />
                          </td>
                          <td className="px-3 py-3 text-ink/85">{monitoring.metric}</td>
                          <td className="px-3 py-3 text-muted">{monitoring.cadence}</td>
                          <td className="px-3 py-3 text-muted">{monitoring.threshold}</td>
                          <td className="px-5 py-3 text-muted sm:px-6">{risk.owner}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          </div>

          <aside className="order-first panel p-5 lg:order-none lg:sticky lg:top-24 lg:self-start">
            <h2 className="font-serif text-[24px] leading-tight text-ink">Risk heat map</h2>
            <p className="mt-1 text-xs leading-relaxed text-muted">Cells show how many active risks sit at each probability–impact pair; closed risks are excluded.</p>
            <div className="mt-4 space-y-1">
              <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.12em] text-muted"><span>Impact ↑</span><span>Probability →</span></div>
              <div className="grid grid-cols-[18px_repeat(5,minmax(0,1fr))] gap-1">
                <div />
                {[1, 2, 3, 4, 5].map((probability) => <div key={probability} className="text-center font-mono text-[10px] text-muted">{probability}</div>)}
                {[5, 4, 3, 2, 1].map((impact) => (
                  <div key={impact} className="contents">
                    <div className="flex items-center justify-center font-mono text-[10px] text-muted">{impact}</div>
                    {[1, 2, 3, 4, 5].map((probability) => {
                      const cellRisks = activeRegister.filter((risk) => risk.probability === probability && risk.impact === impact)
                      const score = probability * impact
                      const tone = RISK_LEVELS[riskLevel(score)] || RISK_LEVELS.medium
                      const detail = cellRisks.length
                        ? `${score} · ${tone.label}: ${cellRisks.map((risk) => `${risk.id} ${risk.title}`).join('; ')}`
                        : `${score} · ${tone.label}`
                      return (
                        <div
                          key={probability}
                          title={detail}
                          role="img"
                          aria-label={detail}
                          className={`print-exact flex h-9 items-center justify-center rounded-lg text-[11px] font-semibold ${tone.cell} ${cellRisks.length ? 'ring-2 ring-ink/10' : 'opacity-55'}`}
                        >
                          {cellRisks.length || ''}
                        </div>
                      )
                    })}
                  </div>
                ))}
              </div>
              <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[10px] text-muted">
                {RISK_ORDER.map((level) => (
                  <span key={level} className="inline-flex items-center gap-1">
                    <span className={`h-1.5 w-1.5 rounded-full ${RISK_LEVELS[level].dot}`} />{RISK_LEVELS[level].label}
                  </span>
                ))}
              </div>
            </div>
            <p className="mt-3 text-[10.5px] leading-relaxed text-muted">Low 1–4 · Medium 5–9 · High 10–14 · Critical 15–25. Trigger a response when a risk scores 10 or above or drifts upward across reviews.</p>
          </aside>
        </div>
      </div>
    </div>
  )
}
