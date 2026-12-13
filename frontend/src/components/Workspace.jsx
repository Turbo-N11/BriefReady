import { useEffect, useState } from 'react'
import { CircleAlert, X } from 'lucide-react'
import ClarifyTab from './ClarifyTab.jsx'
import BriefTab from './BriefTab.jsx'
import { LANGUAGE_LABELS } from '../lib/labels.js'

export default function Workspace({ requestText, analysis, categories, category, answers, requestAnswers, onAnswer, srs, setSrs, onUndo, canUndo, onGenerate, generating, error, onDismissError, onToast }) {
  const [view, setView] = useState(srs ? 'brief' : 'questions')

  useEffect(() => {
    if (srs) setView('brief')
  }, [srs])

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [view])

  const label = categories?.[category]?.label || category

  return (
    <main id="main" className="mx-auto max-w-[1180px] px-4 pb-24 pt-7 sm:px-6">
      {view === 'questions' && <h1 className="sr-only">A few questions about the request</h1>}

      <div className="no-print mb-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="pill capitalize">{label}</span>
          {analysis?.language && (
            <span className="pill" title="Language of your message. The brief is always written in English.">
              {LANGUAGE_LABELS[analysis.language] || analysis.language}
            </span>
          )}
          <span className="truncate text-xs text-muted">
            {view === 'questions' ? 'Answer what you know. Skip the rest.' : 'Edit anything, then export it.'}
          </span>
        </div>

        <nav aria-label="Steps" className="inline-flex items-center rounded-full border border-line/80 bg-paper/70 p-1 text-xs">
          <button
            onClick={() => setView('questions')}
            aria-current={view === 'questions' ? 'step' : undefined}
            className={`rounded-full px-3.5 py-1.5 font-medium transition ${view === 'questions' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}
          >
            Questions
          </button>
          <button
            onClick={() => srs && setView('brief')}
            disabled={!srs}
            aria-current={view === 'brief' ? 'step' : undefined}
            className={`rounded-full px-3.5 py-1.5 font-medium transition disabled:opacity-40 ${view === 'brief' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}
          >
            Brief
          </button>
        </nav>
      </div>

      {error && (
        <div role="alert" className="no-print mb-5 flex items-center justify-between gap-4 rounded-xl border border-missing/30 bg-missing/10 px-4 py-3 text-xs text-missing">
          <span className="flex items-center gap-2"><CircleAlert size={14} aria-hidden="true" />{error}</span>
          <button onClick={onDismissError} aria-label="Dismiss error" className="rounded-full p-1 transition hover:bg-ink/5"><X size={13} /></button>
        </div>
      )}

      {view === 'questions' ? (
        <ClarifyTab
          categories={categories}
          category={category}
          analysis={analysis}
          answers={answers}
          requestAnswers={requestAnswers}
          onAnswer={onAnswer}
          onGenerate={onGenerate}
          loading={generating}
        />
      ) : (
        <BriefTab
          srs={srs}
          setSrs={setSrs}
          onUndo={onUndo}
          canUndo={canUndo}
          analysis={analysis}
          onToast={onToast}
          onBack={() => setView('questions')}
        />
      )}
    </main>
  )
}
