import { useMemo, useState } from 'react'
import { ArrowRight, Clock3, Hash, Link2, Mail, Quote, TriangleAlert } from 'lucide-react'
import { FRIENDLY_LABELS } from '../lib/labels.js'
import { PriorityDot, StatusBadge } from './ui.jsx'

const FILTERS = [
  { id: 'all', label: 'Everything' },
  { id: 'confirmed', label: 'Clear' },
  { id: 'unclear', label: 'Needs a word' },
  { id: 'missing', label: 'Not said yet' },
]

function highlightText(text, vagueTerms, dates) {
  const phrases = [...vagueTerms.map((item) => item.quote), ...dates].filter(Boolean).sort((a, b) => b.length - a.length)
  if (!phrases.length) return text
  const escaped = phrases.map((phrase) => phrase.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  const matcher = new RegExp(`(${escaped.join('|')})`, 'gi')
  return text.split(matcher).map((part, index) => {
    const vague = vagueTerms.some((item) => item.quote.toLowerCase() === part.toLowerCase())
    if (!phrases.some((phrase) => phrase.toLowerCase() === part.toLowerCase())) return part
    return (
      <mark key={index} className={`rounded px-0.5 ${vague ? 'bg-unclear/15 text-unclear' : 'bg-accent/15 text-accent'}`}>
        {part}
      </mark>
    )
  })
}

export default function ReviewTab({ requestText, analysis, onGoClarify }) {
  const [filter, setFilter] = useState('all')
  const points = analysis?.points || []
  const signals = analysis?.signals || {}
  const counts = {
    all: points.length,
    confirmed: points.filter((point) => point.label === 'confirmed').length,
    unclear: points.filter((point) => point.label === 'unclear').length,
    missing: points.filter((point) => point.label === 'missing').length,
  }

  const visible = useMemo(
    () => (filter === 'all' ? points : points.filter((point) => point.label === filter)),
    [filter, points],
  )

  return (
    <div className="grid gap-5 xl:grid-cols-[300px_minmax(0,1fr)_320px]">
      <div className="space-y-5">
        <section className="panel p-5 xl:sticky xl:top-24">
          <div className="flex items-center justify-between">
            <span className="eyebrow">Your words</span>
            <Quote size={14} className="text-muted/60" />
          </div>
          <p className="mt-4 whitespace-pre-wrap font-mono text-[12px] leading-[1.8] text-ink/80">
            {highlightText(requestText, signals.vagueTerms || [], signals.dates || [])}
          </p>
          <div className="my-5 h-px bg-line" />
          <div className="space-y-4">
            <Signal icon={TriangleAlert} label="Words to pin down" items={(signals.vagueTerms || []).map((item) => item.quote)} tone="warm" />
            <Signal icon={Clock3} label="Dates or time boxes" items={signals.dates || []} tone="teal" />
            <Signal icon={Hash} label="Numbers" items={(signals.numbers || []).slice(0, 8)} tone="plain" />
            <Signal icon={Link2} label="Links" items={signals.urls || []} tone="plain" />
            <Signal icon={Mail} label="Emails" items={signals.emails || []} tone="plain" />
          </div>
        </section>
      </div>

      <section className="panel p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <span className="eyebrow">What we found</span>
            <h3 className="mt-2 font-serif text-2xl font-semibold text-ink">Here is what your request actually says.</h3>
            <p className="mt-1 text-xs text-muted">{analysis?.summary}</p>
          </div>
          <span className="chip">{analysis?.source === 'ai' ? 'Grok 4.7' : 'Offline review'}</span>
        </div>

        <div className="mt-5 flex flex-wrap gap-2">
          {FILTERS.map((option) => (
            <button
              key={option.id}
              onClick={() => setFilter(option.id)}
              className={`rounded-lg border px-3 py-1.5 text-[11px] font-medium transition ${filter === option.id ? 'border-accent/40 bg-accentSoft text-accent' : 'border-line bg-cream/50 text-muted hover:text-ink'}`}
            >
              {option.label} <span className="opacity-60">{counts[option.id]}</span>
            </button>
          ))}
        </div>

        <p className="mt-4 text-[11px] leading-relaxed text-muted">
          Clear = written down. Needs a word = written but vague. Not said yet = a decision the request never makes.
        </p>

        <div className="mt-4 space-y-3">
          {visible.map((point, index) => (
            <article key={point.id} className="animate-rise rounded-xl border border-line bg-cream/50 p-4 transition hover:border-ink/20 hover:bg-cream/80">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <PriorityDot priority={point.priority} />
                  <span className="font-mono text-[9px] uppercase tracking-[0.16em] text-muted">{String(index + 1).padStart(2, '0')}</span>
                </div>
                <StatusBadge label={point.label} />
              </div>
              <p className="mt-3 text-sm font-medium leading-relaxed text-ink">{point.text}</p>
              <p className="mt-1 text-[11px] text-muted">{FRIENDLY_LABELS[point.label]}</p>
              {point.quote && (
                <blockquote className="quote-mark mt-3 border-l-2 border-accent/50 bg-paper px-3 py-2">
                  “{point.quote}”
                </blockquote>
              )}
            </article>
          ))}
          {visible.length === 0 && (
            <div className="rounded-xl border border-dashed border-line px-4 py-10 text-center text-sm text-muted">Nothing in this group.</div>
          )}
        </div>
      </section>

      <div className="space-y-5">
        <section className="panel p-5 xl:sticky xl:top-24">
          <span className="eyebrow">Worth asking</span>
          <h3 className="mt-2 font-serif text-xl font-semibold text-ink">A few questions to settle</h3>
          <p className="mt-1 text-[11px] leading-relaxed text-muted">These unblock a realistic brief. Copy them and send as-is.</p>
          <ol className="mt-4 space-y-3">
            {(analysis?.questions || []).map((question, index) => (
              <li key={question.id} className="flex gap-3 text-xs leading-relaxed text-ink/80">
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border border-line bg-cream font-mono text-[9px] text-accent">{index + 1}</span>
                <span>{question.text}</span>
              </li>
            ))}
          </ol>
          <button onClick={onGoClarify} className="btn-primary mt-6 w-full !py-2.5 text-xs">
            Answer these now <ArrowRight size={14} />
          </button>
        </section>

        <section className="rounded-2xl border border-accent/20 bg-accentSoft/50 p-5">
          <div className="eyebrow !text-accent/70">You stay in control</div>
          <p className="mt-2 text-xs leading-relaxed text-ink/80">
            Answer only what you know. Anything you skip is written as <span className="font-semibold text-unclear">to be confirmed</span> — never filled in for you.
          </p>
        </section>
      </div>
    </div>
  )
}

function Signal({ icon: Icon, label, items, tone }) {
  const tones = {
    warm: 'text-unclear border-unclear/20 bg-unclear/[0.06]',
    teal: 'text-accent border-accent/20 bg-accent/[0.06]',
    plain: 'text-muted border-line bg-cream/60',
  }
  return (
    <div>
      <div className="flex items-center gap-2 text-[10px] uppercase tracking-wider text-muted"><Icon size={12} />{label}</div>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {items.length ? (
          items.map((item, index) => <span key={`${item}-${index}`} className={`rounded-md border px-2 py-1 font-mono text-[10px] ${tones[tone]}`}>{item}</span>)
        ) : (
          <span className="text-[11px] text-muted/60">None found</span>
        )}
      </div>
    </div>
  )
}
