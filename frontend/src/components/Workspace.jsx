import { useEffect, useState } from 'react'
import { BookOpenCheck, CircleAlert, FileText, ListChecks, SearchCheck, X } from 'lucide-react'
import ReviewTab from './ReviewTab.jsx'
import ClarifyTab from './ClarifyTab.jsx'
import BriefTab from './BriefTab.jsx'

const TABS = [
  { id: 'review', label: 'What we found', icon: SearchCheck },
  { id: 'clarify', label: 'Quick questions', icon: ListChecks },
  { id: 'brief', label: 'Your brief', icon: FileText },
]

export default function Workspace({ requestText, analysis, categories, category, answers, requestAnswers, onAnswer, srs, setSrs, onGenerate, generating, error, onDismissError, onToast }) {
  const [tab, setTab] = useState('review')

  useEffect(() => {
    if (srs) setTab('brief')
  }, [srs])

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [tab])

  const points = analysis?.points || []
  const counts = {
    confirmed: points.filter((point) => point.label === 'confirmed').length,
    unclear: points.filter((point) => point.label === 'unclear').length,
    missing: points.filter((point) => point.label === 'missing').length,
  }
  const questionCount = categories?.[category]?.questions?.length || 0
  const answeredCount = (categories?.[category]?.questions || []).filter((question) => answers[question.id] && answers[question.id] !== 'Not decided yet').length

  return (
    <main className="mx-auto max-w-[1600px] px-5 pb-20 pt-7 sm:px-8">
      <section className="panel mb-5 overflow-hidden">
        <div className="flex flex-wrap items-start justify-between gap-5 p-5 sm:p-6">
          <div className="min-w-0 max-w-2xl">
            <div className="eyebrow">Brief review · {analysis?.category || category}</div>
            <h1 className="mt-2 font-serif text-2xl font-semibold tracking-tight text-ink sm:text-3xl">Here's what we found.</h1>
            <p className="mt-2 line-clamp-2 border-l-2 border-accent/40 pl-3 font-mono text-[11px] leading-relaxed text-muted">“{requestText}”</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Stat label="Clear" value={counts.confirmed} tone="border-confirmed/20 bg-confirmed/[0.06] text-confirmed" />
            <Stat label="Needs a word" value={counts.unclear} tone="border-unclear/20 bg-unclear/[0.06] text-unclear" />
            <Stat label="Not said" value={counts.missing} tone="border-missing/20 bg-missing/[0.06] text-missing" />
            <Stat label="Answered" value={`${answeredCount}/${questionCount}`} tone="border-accent/20 bg-accentSoft/50 text-accent" />
          </div>
        </div>

        <div className="no-print flex flex-wrap gap-1 border-t border-line px-4 sm:px-5">
          {TABS.map((item) => {
            const active = tab === item.id
            return (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`relative flex items-center gap-2 px-4 py-3.5 text-xs font-medium transition ${active ? 'text-accent' : 'text-muted hover:text-ink'}`}
              >
                <item.icon size={15} />
                {item.label}
                {item.id === 'brief' && srs && <span className="h-1.5 w-1.5 rounded-full bg-confirmed" />}
                {active && <span className="absolute inset-x-3 bottom-0 h-0.5 rounded-t-full bg-accent" />}
              </button>
            )
          })}
          <div className="ml-auto flex items-center gap-2 py-3">
            <BookOpenCheck size={14} className="text-muted/60" />
            <span className="font-mono text-[10px] uppercase tracking-wider text-muted/70">Nothing assumed</span>
          </div>
        </div>
      </section>

      {error && (
        <div className="no-print mb-5 flex items-center justify-between gap-4 rounded-xl border border-missing/20 bg-missing/[0.06] px-4 py-3 text-xs text-missing">
          <span className="flex items-center gap-2"><CircleAlert size={14} />{error}</span>
          <button onClick={onDismissError} className="rounded-md p-1 hover:bg-ink/5"><X size={13} /></button>
        </div>
      )}

      <div className="animate-rise">
        {tab === 'review' && <ReviewTab requestText={requestText} analysis={analysis} onGoClarify={() => setTab('clarify')} />}
        {tab === 'clarify' && <ClarifyTab categories={categories} category={category} answers={answers} requestAnswers={requestAnswers} onAnswer={onAnswer} onGenerate={onGenerate} loading={generating} onBack={() => setTab('review')} />}
        {tab === 'brief' && <BriefTab srs={srs} setSrs={setSrs} analysis={analysis} onToast={onToast} onBack={() => setTab('clarify')} />}
      </div>
    </main>
  )
}

function Stat({ label, value, tone }) {
  return (
    <div className={`min-w-[86px] rounded-xl border px-3 py-2 ${tone}`}>
      <div className="font-serif text-lg font-semibold leading-none">{value}</div>
      <div className="mt-1.5 font-mono text-[9px] uppercase tracking-wider opacity-75">{label}</div>
    </div>
  )
}
