import { GanttChart } from 'lucide-react'

const BAR_STYLES = ['bg-accent', 'bg-accent/80', 'bg-warm/80', 'bg-accent/65', 'bg-accent/90']

const number = (value) => (Number.isInteger(value) ? String(value) : Number(value).toFixed(1))

function weekRange(phase) {
  const from = Math.floor(phase.start + 1)
  const to = Math.max(from, Math.ceil(phase.start + phase.weeks))
  return from === to ? `Wk ${from}` : `Wk ${from}\u2013${to}`
}

export default function TimelineChart({ timeline }) {
  if (!timeline?.phases?.length) return null
  const total = timeline.total || Math.max(...timeline.phases.map((phase) => phase.start + phase.weeks), 1)

  return (
    <div className="avoid-break mt-5 rounded-2xl border border-line/70 bg-cream/40 p-4 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-accentSoft text-accent">
            <GanttChart size={15} aria-hidden="true" />
          </span>
          <h3 className="text-sm font-semibold text-ink">Project timeline</h3>
        </div>
        <span className="pill">{timeline.basis === 'deadline' ? `To ${timeline.deadlineLabel}` : 'Indicative'}</span>
      </div>
      <p className="mt-1 text-xs text-muted">{number(total)}-week plan &middot; each bar is a phase</p>

      <div className="mt-4 hidden items-center justify-between border-b border-line/60 pb-1 font-mono text-[9px] uppercase tracking-[0.08em] text-muted/70 sm:flex">
        <span>Week 1</span>
        <span>Week {Math.ceil(total)}</span>
      </div>

      <div className="mt-2 space-y-2">
        {timeline.phases.map((phase, index) => (
          <div
            key={phase.id || phase.name}
            className="grid gap-1 sm:grid-cols-[minmax(0,180px)_minmax(0,1fr)_74px] sm:items-center sm:gap-3"
          >
            <div className="flex items-baseline justify-between gap-2 sm:block">
              <span className="text-xs font-medium leading-snug text-ink/85">{phase.name}</span>
              <span className="font-mono text-[10px] text-muted sm:hidden">{weekRange(phase)}</span>
            </div>
            <div className="relative h-5 overflow-hidden rounded-full bg-line/40">
              <div
                className={`gantt-bar absolute inset-y-0 rounded-full ${BAR_STYLES[index % BAR_STYLES.length]}`}
                style={{ left: `${(phase.start / total) * 100}%`, width: `${Math.max((phase.weeks / total) * 100, 1.5)}%` }}
                title={`${phase.name} \u00b7 ${weekRange(phase)}`}
              />
            </div>
            <span className="hidden text-right font-mono text-[10px] text-muted sm:block">{weekRange(phase)}</span>
          </div>
        ))}
      </div>

      {timeline.assumptions?.length > 0 && (
        <ul className="mt-4 space-y-1 border-t border-line/60 pt-3 text-[11px] leading-relaxed text-muted">
          {timeline.assumptions.map((assumption) => (
            <li key={assumption}>&middot; {assumption}</li>
          ))}
        </ul>
      )}
    </div>
  )
}
