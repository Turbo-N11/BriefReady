import { useEffect, useRef, useState } from 'react'
import { CircleAlert, X } from 'lucide-react'
import ClarifyTab from './ClarifyTab.jsx'
import BriefTab from './BriefTab.jsx'
import EstimateTab from './EstimateTab.jsx'
import RisksTab from './RisksTab.jsx'
import { LANGUAGE_LABELS } from '../lib/labels.js'

const HINTS = {
  questions: 'Answer what you know. Skip the rest.',
  brief: 'Edit anything, then export it.',
  estimate: 'Adjust assumptions to recalculate effort and cost.',
  risks: 'Score, mitigate and monitor delivery risks.',
}

export default function Workspace({ requestText, analysis, categories, category, answers, requestAnswers, onAnswer, srs, setSrs, onUndo, canUndo, onGenerate, generating, error, onDismissError, onToast }) {
  const [view, setView] = useState(srs ? 'brief' : 'questions')
  const previousSrs = useRef(srs)
  const wasGenerating = useRef(generating)

  // Newly generated briefs open on the Brief tab, but edits and undo keep the current tab.
  useEffect(() => {
    const changed = previousSrs.current !== srs
    const hadSrs = Boolean(previousSrs.current)
    const finished = wasGenerating.current && !generating
    previousSrs.current = srs
    wasGenerating.current = generating
    if (changed && srs && (!hadSrs || finished)) setView('brief')
  }, [srs, generating])

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [view])

  // Undo works on every tab, including scans of Estimate and Risks edits.
  useEffect(() => {
    const onKey = (event) => {
      const typing = ['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName)
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'z' && !event.shiftKey && !typing && canUndo) {
        event.preventDefault()
        onUndo()
        onToast('Undone')
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [canUndo, onUndo, onToast])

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
          <span className="hidden truncate text-xs text-muted sm:inline">{HINTS[view]}</span>
        </div>

        <nav aria-label="Steps" className="inline-flex max-w-full items-center overflow-x-auto rounded-full border border-line/80 bg-paper/70 p-1 text-xs">
          <button
            onClick={() => setView('questions')}
            aria-current={view === 'questions' ? 'step' : undefined}
            className={`shrink-0 rounded-full px-3.5 py-1.5 font-medium transition ${view === 'questions' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}
          >
            Questions
          </button>
          <button
            onClick={() => srs && setView('brief')}
            disabled={!srs}
            aria-current={view === 'brief' ? 'step' : undefined}
            className={`shrink-0 rounded-full px-3.5 py-1.5 font-medium transition disabled:opacity-40 ${view === 'brief' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}
          >
            Brief
          </button>
          <button
            onClick={() => srs && setView('estimate')}
            disabled={!srs}
            aria-current={view === 'estimate' ? 'step' : undefined}
            className={`shrink-0 rounded-full px-3.5 py-1.5 font-medium transition disabled:opacity-40 ${view === 'estimate' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}
          >
            Estimate
          </button>
          <button
            onClick={() => srs && setView('risks')}
            disabled={!srs}
            aria-current={view === 'risks' ? 'step' : undefined}
            className={`shrink-0 rounded-full px-3.5 py-1.5 font-medium transition disabled:opacity-40 ${view === 'risks' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}
          >
            Risks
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
      ) : view === 'brief' ? (
        <BriefTab
          srs={srs}
          setSrs={setSrs}
          onUndo={onUndo}
          canUndo={canUndo}
          analysis={analysis}
          onToast={onToast}
          onBack={() => setView('questions')}
        />
      ) : view === 'estimate' ? (
        <EstimateTab
          requestText={requestText}
          category={category}
          analysis={analysis}
          answers={answers}
          requestAnswers={requestAnswers}
          srs={srs}
          setSrs={setSrs}
          onUndo={onUndo}
          canUndo={canUndo}
          onToast={onToast}
          onBack={() => setView('brief')}
        />
      ) : (
        <RisksTab
          srs={srs}
          setSrs={setSrs}
          onUndo={onUndo}
          canUndo={canUndo}
          onOpenEstimate={() => setView('estimate')}
          onToast={onToast}
          onBack={() => setView('brief')}
        />
      )}
    </main>
  )
}
