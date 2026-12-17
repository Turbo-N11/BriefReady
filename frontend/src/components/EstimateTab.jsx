import { useEffect, useState } from 'react'
import { ArrowLeft, Calculator, ChevronDown, CircleAlert, Clock, RefreshCw, Target, Undo2, Users, Wallet } from 'lucide-react'
import { estimateProject } from '../lib/api.js'
import ExportMenu from './ExportMenu.jsx'

const INR = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })
const NUM = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 })
const inr = (value) => INR.format(Number(value) || 0)
const num = (value) => NUM.format(Number(value) || 0)

const TYPE_LABELS = {
  ILF: 'Internal logical file',
  EIF: 'External interface file',
  EI: 'External input',
  EO: 'External output',
  EQ: 'External inquiry',
}

const STATUS_TONES = {
  above: 'border-missing/25 bg-missing/[0.08] text-missing',
  exceeds: 'border-missing/25 bg-missing/[0.08] text-missing',
  over: 'border-missing/25 bg-missing/[0.08] text-missing',
  conflict: 'border-missing/25 bg-missing/[0.08] text-missing',
  high: 'border-confirmed/25 bg-confirmed/[0.07] text-confirmed',
  medium: 'border-unclear/25 bg-unclear/[0.08] text-unclear',
  low: 'border-missing/25 bg-missing/[0.08] text-missing',
  tight: 'border-unclear/25 bg-unclear/[0.08] text-unclear',
  not_stated: 'border-unclear/25 bg-unclear/[0.08] text-unclear',
  unparsed: 'border-unclear/25 bg-unclear/[0.08] text-unclear',
  within: 'border-confirmed/25 bg-confirmed/[0.07] text-confirmed',
  fits: 'border-confirmed/25 bg-confirmed/[0.07] text-confirmed',
  no_ceiling: 'border-line bg-cream/50 text-muted',
  no_baseline: 'border-line bg-cream/50 text-muted',
}

const FIT_LABELS = {
  fits: 'Fits',
  over: 'Over',
  tight: 'Tight',
  not_stated: 'Not stated',
  no_ceiling: 'No ceiling',
  no_baseline: 'No baseline',
  conflict: 'Conflict',
  unparsed: 'Unreadable',
}

const FORM_FIELDS = [
  { key: 'blendedRate', label: 'Blended rate', unit: '₹ / hour', min: 100, max: 50000, step: 50, hint: 'What you charge per delivery hour.' },
  { key: 'productivity', label: 'Productivity', unit: 'hours / FP', min: 1, max: 80, step: 0.5, hint: 'Hours needed per adjusted function point.' },
  { key: 'teamSize', label: 'Team size', unit: 'people', min: 0.5, max: 50, step: 0.5, hint: 'People working in parallel.' },
  { key: 'hoursPerWeek', label: 'Hours per week per person', unit: 'hours', min: 5, max: 100, step: 1, hint: 'Available hours per person each week.' },
  { key: 'contingency', label: 'Contingency', unit: '%', min: 0, max: 100, step: 5, hint: 'Buffer added on top of effort cost.' },
]

function toForm(inputs = {}) {
  return {
    blendedRate: String(inputs.blendedRate ?? ''),
    productivity: String(inputs.productivity ?? ''),
    teamSize: String(inputs.teamSize ?? ''),
    hoursPerWeek: String(inputs.hoursPerWeek ?? ''),
    contingency: String(Math.round((inputs.contingency ?? 0) * 1000) / 10),
  }
}

function Stat({ label, value, hint, accent = false }) {
  return (
    <div className={`rounded-2xl border p-4 ${accent ? 'border-accent/25 bg-accentSoft/60' : 'border-line/80 bg-cream/40'}`}>
      <div className="eyebrow">{label}</div>
      <div className="mt-1.5 text-[22px] font-semibold leading-tight text-ink">{value}</div>
      {hint && <div className="mt-1 text-[11px] leading-relaxed text-muted">{hint}</div>}
    </div>
  )
}

function FitMetric({ label, value, hint }) {
  return (
    <div className="rounded-xl border border-line/70 bg-paper/70 px-3 py-2.5">
      <div className="text-[10px] font-medium uppercase tracking-[0.08em] text-muted">{label}</div>
      <div className="mt-0.5 text-sm font-semibold text-ink">{value}</div>
      {hint && <div className="mt-0.5 text-[10px] leading-snug text-muted">{hint}</div>}
    </div>
  )
}

function FitStatus({ status }) {
  return (
    <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${STATUS_TONES[status] || STATUS_TONES.not_stated}`}>
      {FIT_LABELS[status] || status}
    </span>
  )
}

function Callout({ label, status, message }) {
  const tone = STATUS_TONES[status] || 'border-line bg-cream/50 text-muted'
  return (
    <div className={`rounded-xl border px-3.5 py-3 ${tone}`}>
      <div className="text-[11px] font-semibold uppercase tracking-[0.12em]">{label}</div>
      <p className="mt-1 text-xs leading-relaxed">{message}</p>
    </div>
  )
}

export default function EstimateTab({ requestText, category, analysis, answers, requestAnswers, srs, setSrs, onUndo, canUndo, onToast, onBack }) {
  const estimate = srs?.estimate
  const [form, setForm] = useState(() => toForm(estimate?.inputs))
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    setForm(toForm(estimate?.inputs))
  }, [estimate])

  const recalc = async (assumptions, message) => {
    setLoading(true)
    try {
      const result = await estimateProject((requestText || '').trim(), category, analysis, answers, requestAnswers || {}, assumptions)
      setSrs((previous) => (previous ? { ...previous, estimate: result.estimate, riskManagement: result.riskManagement } : previous))
      onToast(message)
    } catch (failure) {
      onToast(failure?.message || 'Could not recalculate the estimate')
    } finally {
      setLoading(false)
    }
  }

  const submit = (event) => {
    event.preventDefault()
    const assumptions = {}
    for (const field of FORM_FIELDS) {
      const raw = form[field.key]
      const value = Number(raw)
      if (raw === '' || !Number.isFinite(value) || value < field.min || value > field.max) {
        onToast(`Check ${field.label.toLowerCase()} (${field.min}-${field.max})`)
        return
      }
      assumptions[field.key] = field.key === 'contingency' ? value / 100 : value
    }
    recalc(assumptions, 'Estimate and risks recalculated')
  }

  const reset = () => recalc({}, 'Assumptions reset; estimate and risks updated')

  if (!estimate) {
    return (
      <div className="panel flex flex-col items-center justify-center px-6 py-20 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-full bg-accentSoft text-accent"><Calculator size={22} aria-hidden="true" /></span>
        <p className="mt-4 max-w-md text-sm leading-relaxed text-muted">No estimate yet for this brief. Calculate one from the current scope and answers, or open a brief first.</p>
        <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
          <button onClick={() => recalc({}, 'Estimate and risks generated')} disabled={loading} className="btn-primary text-xs">
            <RefreshCw size={13} className={loading ? 'animate-spin' : ''} aria-hidden="true" /> {loading ? 'Calculating…' : 'Calculate estimate'}
          </button>
          <button onClick={onBack} className="btn-ghost text-xs"><ArrowLeft size={14} /> Back to the brief</button>
        </div>
      </div>
    )
  }

  const fp = estimate.functionPoints || {}
  const effort = estimate.effort || {}
  const duration = estimate.duration || {}
  const cost = estimate.cost || {}
  const confidence = estimate.confidence || {}
  const budget = estimate.budget || {}
  const schedule = estimate.schedule || {}
  const fit = estimate.fit || {}
  const budgetFit = fit.budget || {}
  const scheduleFit = fit.schedule || {}
  const canApplyBudgetFit = budgetFit.status === 'over'
    && Number.isFinite(Number(budgetFit.requiredRate))
    && Number(budgetFit.requiredRate) >= 100
    && Number(budgetFit.requiredRate) <= 50000
  const canApplyScheduleFit = scheduleFit.status === 'over'
    && Number.isFinite(Number(scheduleFit.suggestedTeamSize))
    && Number(scheduleFit.suggestedTeamSize) <= 50
  const applyBudgetFit = () => {
    if (!canApplyBudgetFit) return
    const rate = Math.round(Number(budgetFit.requiredRate) * 10) / 10
    recalc({ ...(estimate.inputs || {}), blendedRate: rate }, `Budget-fit rate applied (${inr(rate)}/hour)`)
  }
  const applyScheduleFit = () => {
    if (!canApplyScheduleFit) return
    const team = Math.min(50, Math.max(0.5, Math.round(Number(scheduleFit.suggestedTeamSize) * 2) / 2))
    recalc({ ...(estimate.inputs || {}), teamSize: team }, `Deadline-fit team applied (${num(team)} ${team === 1 ? 'person' : 'people'})`)
  }
  const components = fp.components || []
  const counts = fp.counts || []
  const gsc = estimate.gsc || []
  const peopleLabel = Number(duration.teamSize) === 1 ? 'person' : 'people'
  const drivers = fp.drivers?.length
    ? fp.drivers
    : [...components]
      .sort((left, right) => right.weight - left.weight)
      .slice(0, 5)
      .map((component) => ({
        ...component,
        share: Math.round((component.weight / (fp.unadjusted || 1)) * 1000) / 10,
      }))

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
          <span className="pill"><Calculator size={12} aria-hidden="true" /> {estimate.method}</span>
          <span className="pill capitalize">Confidence: {confidence.level || 'low'}</span>
          <ExportMenu srs={srs} onToast={onToast} />
        </div>
      </div>

      <div className="space-y-5">
        <section className="sheet p-5 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="eyebrow">Planning estimate</div>
              <h1 className="mt-1 font-serif text-[32px] leading-tight text-ink sm:text-[42px]">Cost estimate</h1>
              <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">{estimate.disclaimer}</p>
            </div>
            <span className="pill capitalize">{cost.currency || 'INR'} · indicative</span>
          </div>

          <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Stat label="Adjusted function points" value={num(fp.adjusted)} hint={`${num(fp.unadjusted)} UFP × VAF ${num(fp.vaf)}`} />
            <Stat label="Effort (likely)" value={`${num(effort.likely)} h`} hint={`Range ${num(effort.low)}–${num(effort.high)} hours`} />
            <Stat label="Duration (likely)" value={`${num(duration.likely)} wk`} hint={`Range ${num(duration.low)}–${num(duration.high)} weeks · ${num(duration.teamSize)} ${peopleLabel}`} />
            <Stat label="Cost (likely)" value={inr(cost.likely)} hint={`${inr(cost.low)} – ${inr(cost.high)} incl. ${Math.round((cost.contingency || 0) * 100)}% contingency`} accent />
          </div>

          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <Callout label="Confidence" status={confidence.level} message={`${confidence.note || ''} Readiness ${confidence.score || 0}%.`} />
            <Callout label="Budget check" status={budget.status} message={budget.message} />
            <Callout label="Schedule check" status={schedule.status} message={schedule.message} />
          </div>

          <p className="mt-4 font-mono text-[10.5px] leading-relaxed text-muted/80">{estimate.formula}</p>
          <p className="mt-1 text-[10.5px] text-muted">This estimate and the risk register are included in Word, Markdown and print exports.</p>
        </section>

        {(budgetFit.ceiling || scheduleFit.plannedWeeks > 0) && (
          <section className="panel p-5 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="eyebrow">Constraint fit</div>
                <h2 className="mt-1 font-serif text-[26px] leading-tight text-ink">What the budget and deadline buy</h2>
                <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">See the gap against the stated constraints, then apply a transparent what-if to the rate or team size.</p>
              </div>
              <span className="pill"><Target size={12} aria-hidden="true" /> Current assumptions</span>
            </div>

            <div className="mt-4 grid gap-3 lg:grid-cols-2">
              <div className="rounded-2xl border border-line/80 bg-cream/30 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-sm font-semibold text-ink"><Wallet size={15} className="text-accent" aria-hidden="true" /> Budget</div>
                  <FitStatus status={budgetFit.status} />
                </div>
                {budgetFit.ceiling ? (
                  <>
                    <div className="mt-3 grid grid-cols-2 gap-2">
                      <FitMetric label="Affordable effort" value={`${num(budgetFit.affordableHours)} h`} hint={`≈ ${num(budgetFit.affordableAdjustedFp)} AFP`} />
                      <FitMetric label="Current effort" value={`${num(budgetFit.currentHours)} h`} hint={`${inr(cost.likely)} likely`} />
                    </div>
                    <p className="mt-3 text-[11px] leading-relaxed text-muted">{budgetFit.message}</p>
                    {budgetFit.status === 'over' && (
                      canApplyBudgetFit ? (
                        <button type="button" onClick={applyBudgetFit} disabled={loading} className="btn-ghost mt-3 !px-3 !py-1.5 text-[11px]">
                          <RefreshCw size={12} className={loading ? 'animate-spin' : ''} aria-hidden="true" /> Use {inr(budgetFit.requiredRate)}/hour budget-fit rate
                        </button>
                      ) : (
                        <p className="mt-2 text-[10.5px] leading-relaxed text-unclear">A budget-fit rate would be {inr(budgetFit.requiredRate)}/hour, outside the editable range.</p>
                      )
                    )}
                  </>
                ) : (
                  <p className="mt-3 text-[11px] leading-relaxed text-muted">{budgetFit.message}</p>
                )}
              </div>

              <div className="rounded-2xl border border-line/80 bg-cream/30 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-sm font-semibold text-ink"><Clock size={15} className="text-accent" aria-hidden="true" /> Schedule</div>
                  <FitStatus status={scheduleFit.status} />
                </div>
                {scheduleFit.plannedWeeks > 0 ? (
                  <>
                    <div className="mt-3 grid grid-cols-2 gap-2">
                      <FitMetric label="Plan needs" value={`${num(scheduleFit.requiredWeeklyHours)} h/wk`} hint={`${num(scheduleFit.plannedWeeks)}-week plan`} />
                      <FitMetric label="You have" value={`${num(scheduleFit.availableWeeklyHours)} h/wk`} hint={`${num(scheduleFit.currentTeamSize)} ${scheduleFit.currentTeamSize === 1 ? 'person' : 'people'}`} />
                    </div>
                    <p className="mt-3 text-[11px] leading-relaxed text-muted">{scheduleFit.message}</p>
                    {scheduleFit.status === 'over' && (
                      canApplyScheduleFit ? (
                        <button type="button" onClick={applyScheduleFit} disabled={loading} className="btn-ghost mt-3 !px-3 !py-1.5 text-[11px]">
                          <Users size={12} aria-hidden="true" /> Use {num(scheduleFit.suggestedTeamSize)}-person deadline-fit team
                        </button>
                      ) : (
                        <p className="mt-2 text-[10.5px] leading-relaxed text-unclear">Fitting this deadline needs {num(scheduleFit.requiredTeamSize)} people, beyond the editable team size.</p>
                      )
                    )}
                  </>
                ) : (
                  <p className="mt-3 text-[11px] leading-relaxed text-muted">{scheduleFit.message}</p>
                )}
              </div>
            </div>
          </section>
        )}

        <section className="panel p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <div className="eyebrow">Concentration</div>
              <h2 className="mt-1 font-serif text-[26px] leading-tight text-ink">Top cost drivers</h2>
              <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">Largest weighted components by share of unadjusted function points. Trim or phase these first if scope needs to shrink.</p>
            </div>
            <span className="pill">Top {drivers.length} of {components.length} components</span>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {drivers.map((driver, index) => (
              <div key={`${driver.type}-${driver.name}-${index}`} className="rounded-xl border border-line/70 bg-cream/30 p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[10px] font-semibold text-accent">{driver.type}</span>
                  <span className="font-mono text-[11px] font-semibold text-ink">{num(driver.share)}%</span>
                </div>
                <p className="mt-1.5 min-h-[2.2rem] text-xs font-medium leading-snug text-ink" title={driver.name}>{driver.name}</p>
                <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-line/70" aria-hidden="true">
                  <div className="h-full rounded-full bg-accent" style={{ width: `${Math.max(4, Number(driver.share) || 0)}%` }} />
                </div>
                <p className="mt-2 text-[10px] leading-snug text-muted">{driver.weight} FP · {TYPE_LABELS[driver.type] || driver.type}</p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-[10.5px] leading-relaxed text-muted">Shares use unadjusted function point weights; effort and cost inherit the same proportions.</p>
        </section>

        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
          <div className="min-w-0 space-y-5">
            <section className="panel overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line/70 px-5 py-4 sm:px-6">
                <div>
                  <h2 className="font-serif text-[26px] leading-tight text-ink">Function-point breakdown</h2>
                  <p className="mt-0.5 text-xs text-muted">Each component is triggered by a confirmed request point or an explicit answer.</p>
                </div>
                <span className="pill">IFPUG-style weights</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[620px] border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-line/70 bg-cream/50 text-[10px] uppercase tracking-[0.1em] text-muted">
                      <th className="px-5 py-3 font-semibold sm:px-6">Type</th>
                      <th className="px-3 py-3 font-semibold">Component</th>
                      <th className="px-3 py-3 font-semibold">Complexity</th>
                      <th className="px-3 py-3 text-right font-semibold">Weight</th>
                      <th className="px-5 py-3 font-semibold sm:px-6">Basis</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line/60">
                    {components.map((component) => (
                      <tr key={`${component.type}-${component.name}`} className="align-top">
                        <td className="px-5 py-3 align-top sm:px-6">
                          <span className="font-mono text-[11px] font-semibold text-accent">{component.type}</span>
                          <span className="mt-0.5 block text-[9.5px] leading-tight text-muted">{TYPE_LABELS[component.type] || ''}</span>
                        </td>
                        <td className="px-3 py-3 font-medium text-ink">{component.name}</td>
                        <td className="px-3 py-3 capitalize text-muted">{component.complexity}</td>
                        <td className="px-3 py-3 text-right font-mono text-ink">{component.weight}</td>
                        <td className="px-5 py-3 text-muted sm:px-6">{component.basis}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="grid grid-cols-2 gap-2 border-t border-line/70 bg-cream/30 p-4 sm:grid-cols-5 sm:p-5">
                {counts.map((row) => (
                  <div key={row.type} className="rounded-xl border border-line/70 bg-paper px-3 py-2.5" title={row.label}>
                    <div className="font-mono text-[10px] font-semibold text-accent">{row.type}</div>
                    <div className="mt-0.5 text-lg font-semibold leading-none text-ink">{row.subtotal}</div>
                    <div className="mt-1 text-[10px] text-muted">{row.low}L · {row.average}A · {row.high}H</div>
                  </div>
                ))}
              </div>
            </section>

            <details className="group panel p-5 sm:p-6">
              <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-2 [&::-webkit-details-marker]:hidden">
                <div>
                  <h2 className="font-serif text-[24px] leading-tight text-ink">Value adjustment factors</h2>
                  <p className="mt-0.5 text-xs text-muted">14 general system characteristics rated 0–5. Click to view the ratings.</p>
                </div>
                <span className="pill inline-flex items-center gap-1.5">
                  TDI {estimate.tdi} · VAF {num(fp.vaf)}
                  <ChevronDown size={12} className="transition-transform group-open:rotate-180" aria-hidden="true" />
                </span>
              </summary>
              <div className="mt-4 grid gap-x-6 gap-y-2 sm:grid-cols-2">
                {gsc.map((item) => (
                  <div key={item.id} className="flex items-start justify-between gap-3 border-b border-line/50 pb-2 text-xs">
                    <div>
                      <span className="font-medium text-ink">{item.factor}</span>
                      <span className="block text-[10.5px] leading-snug text-muted">{item.note}</span>
                    </div>
                    <span className="shrink-0 rounded-full bg-cream px-2 py-0.5 font-mono text-[10px] text-ink/80">{item.rating}/5</span>
                  </div>
                ))}
              </div>
              <p className="mt-4 rounded-xl bg-cream/60 px-3.5 py-2.5 font-mono text-[11px] text-ink/80">VAF = 0.65 + 0.01 × TDI = 0.65 + 0.01 × {estimate.tdi} = {num(fp.vaf)}</p>
            </details>

            <section className="panel p-5 sm:p-6">
              <div className="grid gap-6 sm:grid-cols-2">
                <div>
                  <h2 className="font-serif text-[24px] leading-tight text-ink">Estimate assumptions</h2>
                  <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-muted marker:text-accent/50">
                    {(estimate.assumptions || []).map((assumption, index) => <li key={index}>{assumption}</li>)}
                  </ul>
                </div>
                <div>
                  <h2 className="font-serif text-[24px] leading-tight text-ink">Not included</h2>
                  <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-muted marker:text-accent/50">
                    {(estimate.exclusions || []).map((exclusion, index) => <li key={index}>{exclusion}</li>)}
                  </ul>
                </div>
              </div>
              <div className="mt-4 flex items-start gap-2 rounded-xl bg-cream/50 px-3.5 py-2.5 text-[11px] leading-relaxed text-muted">
                <CircleAlert size={13} className="mt-0.5 shrink-0 text-unclear" aria-hidden="true" />
                Function points measure information-processing scope; this is a planning range to compare options, not a fixed quotation.
              </div>
            </section>
          </div>

          <div className="order-first space-y-5 lg:order-none">
            <section className="panel p-5">
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-serif text-[24px] leading-tight text-ink">Adjust assumptions</h2>
                <span className="pill">What-if</span>
              </div>
              <p className="mt-1 text-xs leading-relaxed text-muted">Change the planning inputs and recalculate effort, duration, cost and the RMMM register.</p>
              <form onSubmit={submit} className="mt-4 space-y-3">
                {FORM_FIELDS.map((field) => (
                  <label key={field.key} className="block">
                    <span className="flex items-center justify-between gap-2 text-[11px] font-medium text-ink/80">
                      <span>{field.label}</span>
                      <span className="font-normal text-muted">{field.unit}</span>
                    </span>
                    <input
                      type="number"
                      inputMode="decimal"
                      min={field.min}
                      max={field.max}
                      step={field.step}
                      value={form[field.key]}
                      onChange={(event) => setForm((previous) => ({ ...previous, [field.key]: event.target.value }))}
                      aria-describedby={`estimate-hint-${field.key}`}
                      className="mt-1 w-full rounded-xl border border-line bg-paper px-3 py-2 text-sm text-ink outline-none transition focus:border-accent/60"
                    />
                    <span id={`estimate-hint-${field.key}`} className="mt-0.5 block text-[10px] leading-snug text-muted">{field.hint}</span>
                  </label>
                ))}
                <div className="flex flex-wrap gap-2 pt-1">
                  <button type="submit" disabled={loading} className="btn-primary flex-1 !py-2 text-xs">
                    <RefreshCw size={13} className={loading ? 'animate-spin' : ''} aria-hidden="true" /> {loading ? 'Recalculating…' : 'Recalculate'}
                  </button>
                  <button type="button" onClick={reset} disabled={loading} className="btn-ghost !py-2 text-xs">Reset defaults</button>
                </div>
              </form>
              <p className="mt-3 text-[11px] leading-relaxed text-muted">Recalculating rebuilds both the estimate and the RMMM register. Manually added or edited risks are replaced.</p>
            </section>

            <section className="panel p-5">
              <div className="flex items-center gap-2">
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-accentSoft text-accent"><Clock size={14} aria-hidden="true" /></span>
                <h2 className="text-sm font-semibold text-ink">How this is calculated</h2>
              </div>
              <ol className="mt-3 space-y-2 text-[11px] leading-relaxed text-muted">
                <li><strong className="text-ink">1.</strong> Count ILF, EIF, EI, EO and EQ components, then apply low / average / high weights → UFP.</li>
                <li><strong className="text-ink">2.</strong> Rate the 14 general system characteristics 0–5 → TDI → VAF = 0.65 + 0.01 × TDI.</li>
                <li><strong className="text-ink">3.</strong> AFP = UFP × VAF. Effort = AFP × productivity.</li>
                <li><strong className="text-ink">4.</strong> Duration = effort ÷ capacity. <span className="inline-flex items-center gap-1"><Users size={11} aria-hidden="true" /> {num(duration.teamSize)} × {num(duration.hoursPerWeek)} h/week = {num(duration.capacity)} h/week</span>.</li>
                <li><strong className="text-ink">5.</strong> Cost = effort × blended rate × (1 + contingency); low/high use 80% and 130% of likely effort.</li>
              </ol>
            </section>
          </div>
        </div>
      </div>
    </div>
  )
}
