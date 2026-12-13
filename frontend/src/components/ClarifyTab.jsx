import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, ChevronLeft, Loader2, Plus } from 'lucide-react'
import { PriorityDot } from './ui.jsx'
import { UNDECIDED, isUndecided } from '../lib/labels.js'

const EXCLUSIVE = /^(none|no)\b/i

// Multi-select answers are stored as "A, B, custom text" so the backend sees one plain string.
function splitMulti(value, options) {
  const tokens = (value === UNDECIDED ? '' : value || '').split(',').map((token) => token.trim()).filter(Boolean)
  return { chosen: tokens.filter((token) => options.includes(token)), extra: tokens.filter((token) => !options.includes(token)) }
}

function QuestionCard({ question, value, fromRequest, requestAnswer, mode, position, total, canBack, onAnswer, onNext, onBack }) {
  const multi = Boolean(question.multi)
  const options = question.options.filter((option) => option !== UNDECIDED)
  const parsed = multi ? splitMulti(value, options) : null
  const isCustom = !multi && Boolean(value) && value !== UNDECIDED && !options.includes(value)
  const [otherOpen, setOtherOpen] = useState(multi ? parsed.extra.length > 0 : Boolean(isCustom))
  const [otherText, setOtherText] = useState(multi ? parsed.extra.join(', ') : isCustom ? value : '')
  const heading = useRef(null)
  const undecided = value === UNDECIDED
  const hasAnswer = !isUndecided(value)

  useEffect(() => {
    heading.current?.focus({ preventScroll: true })
  }, [question.id])

  const choose = (option) => {
    if (!multi) {
      onAnswer(question.id, value === option ? '' : option)
      setOtherOpen(false)
      return
    }
    const exclusive = EXCLUSIVE.test(option)
    let next
    if (parsed.chosen.includes(option)) next = parsed.chosen.filter((entry) => entry !== option)
    else next = exclusive ? [option] : [...parsed.chosen.filter((entry) => !EXCLUSIVE.test(entry)), option]
    const extras = exclusive ? [] : otherText.split(',').map((token) => token.trim()).filter(Boolean)
    if (exclusive) setOtherText('')
    onAnswer(question.id, [...next, ...extras].join(', '))
  }

  const changeOther = (text) => {
    if (!multi) return onAnswer(question.id, text)
    setOtherText(text)
    const extras = text.split(',').map((token) => token.trim()).filter(Boolean)
    return onAnswer(question.id, [...parsed.chosen, ...extras].join(', '))
  }

  useEffect(() => {
    const onKey = (event) => {
      if (event.metaKey || event.ctrlKey || event.altKey) return
      const tag = document.activeElement?.tagName
      if (['INPUT', 'TEXTAREA', 'SELECT', 'BUTTON', 'A'].includes(tag)) return
      if (event.key === 'Enter') {
        event.preventDefault()
        onNext()
      } else if (event.key === 'ArrowLeft' || event.key === 'Backspace') {
        if (canBack) {
          event.preventDefault()
          onBack()
        }
      } else if (/^[1-9]$/.test(event.key)) {
        const option = options[Number(event.key) - 1]
        if (option) {
          event.preventDefault()
          choose(option)
        }
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  return (
    <div className="panel animate-rise p-6 shadow-soft sm:p-8">
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded-full bg-accentSoft px-2.5 py-1 text-[11px] font-semibold text-accent">{question.section}</span>
        {multi && <span className="pill">Choose any</span>}
        {fromRequest && <span className="pill">From your message</span>}
        {hasAnswer && <span className="pill !border-confirmed/30 !bg-confirmed/10 !text-confirmed">Answered</span>}
      </div>

      <h2
        ref={heading}
        tabIndex={-1}
        className="mt-5 max-w-2xl font-serif text-[30px] leading-[1.14] text-ink outline-none sm:text-[38px]"
      >
        {question.text}
      </h2>
      <p className="mt-2.5 max-w-xl text-sm leading-relaxed text-muted">
        {question.hint}
        {multi && ' Pick every option that applies.'}
      </p>
      {fromRequest && requestAnswer && isUndecided(value) && (
        <p className="mt-2 text-xs text-accent">Your message already mentions: &ldquo;{requestAnswer}&rdquo;. Pick it below to keep it.</p>
      )}

      <div className={`mt-6 grid gap-2 ${options.length > 3 ? 'sm:grid-cols-2' : ''}`} role={multi ? 'group' : 'radiogroup'} aria-label={question.text}>
        {options.map((option) => {
          const selected = multi ? parsed.chosen.includes(option) : value === option
          return (
            <button
              key={option}
              type="button"
              role={multi ? 'checkbox' : 'radio'}
              aria-checked={selected}
              aria-pressed={multi ? selected : undefined}
              onClick={() => choose(option)}
              className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm transition ${selected ? 'border-accent bg-accentSoft/70 font-medium text-ink' : 'border-line bg-paper text-ink hover:border-accent/40 hover:bg-cream/60'}`}
            >
              <span className={`flex h-5 w-5 shrink-0 items-center justify-center ${multi ? 'rounded-md' : 'rounded-full'} border ${selected ? 'border-accent bg-accent' : 'border-line bg-paper'}`} aria-hidden="true">
                {selected && (multi ? <Check size={12} className="text-paper" /> : <span className="h-1.5 w-1.5 rounded-full bg-paper" />)}
              </span>
              <span className="min-w-0">{option}</span>
            </button>
          )
        })}
      </div>

      <div className="mt-3">
        <button
          type="button"
          onClick={() => setOtherOpen((open) => !open)}
          aria-expanded={otherOpen}
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${otherOpen ? 'border-accent/40 bg-accentSoft/60 text-accent' : 'border-line text-muted hover:border-accent/40 hover:text-accent'}`}
        >
          <Plus size={12} aria-hidden="true" /> Something else
        </button>
      </div>

      {otherOpen && (
        <div className="mt-3">
          <input
            autoFocus
            value={multi ? otherText : hasAnswer && !options.includes(value) ? value : ''}
            onChange={(event) => changeOther(event.target.value)}
            placeholder={multi ? 'Add your own, separated by commas…' : 'Type your answer…'}
            className="w-full rounded-xl border border-accent/40 bg-paper px-3.5 py-2.5 text-sm text-ink outline-none placeholder:text-muted/70 focus:border-accent focus:ring-4 focus:ring-accent/10"
          />
        </div>
      )}

      <div className="mt-7 flex flex-wrap items-center justify-between gap-3 border-t border-line/70 pt-5">
        <button onClick={onBack} disabled={!canBack} className="btn-ghost !border-transparent !bg-transparent text-xs text-muted hover:!bg-cream disabled:opacity-30">
          <ChevronLeft size={14} /> Back
        </button>
        <div className="flex items-center gap-2">
          <button onClick={() => { onAnswer(question.id, UNDECIDED); onNext() }} className="btn-ghost !border-transparent !bg-transparent text-xs text-muted hover:!bg-cream" title="Leave this to be confirmed">
            Leave open
          </button>
          <button onClick={onNext} className="btn-primary">
            {position + 1 === total && mode === 'extra' ? 'Finish' : 'Continue'}
            <ArrowRight size={15} aria-hidden="true" />
          </button>
        </div>
      </div>
      <p className="mt-3 hidden text-right text-[10px] text-muted/70 sm:block">
        <kbd className="rounded border border-line bg-cream px-1 py-0.5 font-mono">1–9</kbd> choose · <kbd className="rounded border border-line bg-cream px-1 py-0.5 font-mono">Enter</kbd> continue
      </p>
    </div>
  )
}

function DonePanel({ mode, essentials, extras, answers, loading, onGenerate, onExtras, onEssentials }) {
  const answered = essentials.filter((question) => !isUndecided(answers[question.id])).length
  const open = essentials.length - answered
  const optional = mode === 'essential'
  return (
    <div className="panel animate-rise p-7 text-center shadow-soft sm:p-10">
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-accentSoft text-accent">
        <Check size={22} aria-hidden="true" />
      </span>
      <h2 className="mt-4 font-serif text-[30px] leading-tight text-ink sm:text-[36px]">
        {optional ? 'That covers the essentials.' : 'Optional details done.'}
      </h2>
      <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-muted">
        {answered} answered, {open} left open. Anything left open is written as <span className="font-medium text-ink">to be confirmed</span> &mdash; never filled in for you.
      </p>
      <div className="mt-6 flex flex-col items-center justify-center gap-2 sm:flex-row">
        <button onClick={onGenerate} disabled={loading} className="btn-primary min-w-[180px]">
          {loading ? <Loader2 size={16} className="animate-spin" /> : <ArrowRight size={16} />}
          {loading ? 'Writing the brief…' : 'Write the brief'}
        </button>
        {optional && extras.length > 0 && (
          <button onClick={onExtras} className="btn-ghost text-xs">
            Answer optional details ({extras.length})
          </button>
        )}
        {!optional && (
          <button onClick={onEssentials} className="btn-ghost text-xs">Back to essentials</button>
        )}
      </div>
      <p className="mt-5 text-[11px] leading-relaxed text-muted/80">You can edit every line of the brief afterwards.</p>
    </div>
  )
}

export default function ClarifyTab({ categories, category, analysis, answers, requestAnswers, onAnswer, onGenerate, loading }) {
  const [mode, setMode] = useState('essential')
  const [index, setIndex] = useState(0)

  const questions = categories?.[category]?.questions || []
  const essentials = useMemo(() => questions.filter((question) => question.priority === 'high'), [questions])
  const extras = useMemo(() => questions.filter((question) => question.priority !== 'high'), [questions])
  const queue = mode === 'essential' ? essentials : extras
  const question = queue[index]

  const essentialAnswered = essentials.filter((entry) => !isUndecided(answers[entry.id])).length
  const answeredTrail = questions.filter((entry) => !isUndecided(answers[entry.id])).slice(0, 6)
  const heard = (analysis?.points || []).filter((point) => point.label === 'confirmed').slice(0, 4)
  const unclear = (analysis?.points || []).filter((point) => point.label === 'unclear').slice(0, 3)

  const next = () => setIndex((value) => Math.min(value + 1, queue.length))
  const back = () => {
    if (index > 0) setIndex((value) => value - 1)
    else if (mode === 'extra') {
      setMode('essential')
      setIndex(essentials.length)
    }
  }

  if (!questions.length) {
    return (
      <div className="panel p-8 text-center shadow-soft">
        <Loader2 size={18} className="mx-auto animate-spin text-accent" />
        <p className="mt-3 text-sm text-muted">Loading the question bank…</p>
        <button onClick={onGenerate} disabled={loading} className="btn-primary mt-5 text-xs">Write the brief now</button>
      </div>
    )
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_290px] lg:items-start">
      <section className="min-w-0">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-xs font-medium text-muted">
              {mode === 'essential' ? `Question ${Math.min(index + 1, queue.length)} of ${queue.length}` : `Optional detail ${Math.min(index + 1, queue.length)} of ${queue.length}`}
            </div>
            <div className="mt-2 h-1.5 w-44 overflow-hidden rounded-full bg-line/80">
              <div className="h-full rounded-full bg-accent transition-all duration-300" style={{ width: `${(Math.min(index + 1, queue.length) / queue.length) * 100}%` }} />
            </div>
          </div>
          <button onClick={onGenerate} disabled={loading} className="text-xs font-medium text-muted transition hover:text-accent">
            {loading ? 'Writing…' : 'Write the brief now'}
          </button>
        </div>

        <div className="mb-4 rounded-xl border border-line/70 bg-paper/60 px-4 py-3">
          <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
            <span className="eyebrow">Read-back</span>
            <span className="text-[11px] text-muted">
              {heard.length} clear{unclear.length ? ` · ${unclear.length} to check` : ''}
            </span>
          </div>
          <p className="mt-1.5 text-xs leading-relaxed text-muted">{analysis?.summary || 'Nothing has been read yet.'}</p>
          {unclear.length > 0 && (
            <p className="mt-1.5 text-[11px] leading-relaxed text-unclear">
              Needs a word: {unclear.map((point) => `\u201c${point.quote || point.text}\u201d`).join(', ')}
            </p>
          )}
        </div>

        {question ? (
          <QuestionCard
            key={`${mode}-${question.id}`}
            question={question}
            value={answers[question.id]}
            fromRequest={Boolean(requestAnswers?.[question.id])}
            requestAnswer={requestAnswers?.[question.id]}
            mode={mode}
            position={index}
            total={queue.length}
            canBack={index > 0 || mode === 'extra'}
            onAnswer={onAnswer}
            onNext={next}
            onBack={back}
          />
        ) : (
          <DonePanel
            mode={mode}
            essentials={essentials}
            extras={extras}
            answers={answers}
            loading={loading}
            onGenerate={onGenerate}
            onExtras={() => { setMode('extra'); setIndex(0) }}
            onEssentials={() => { setMode('essential'); setIndex(essentials.length) }}
          />
        )}

        {question && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted">
            <span>{essentialAnswered} of {essentials.length} essentials answered</span>
            {mode === 'essential' && extras.length > 0 && (
              <button
                onClick={() => { setMode('extra'); setIndex(0) }}
                className="font-medium text-muted underline-offset-4 transition hover:text-accent hover:underline"
              >
                Skip to optional details
              </button>
            )}
            {mode === 'extra' && (
              <button onClick={() => { setMode('essential'); setIndex(essentials.length) }} className="font-medium text-muted underline-offset-4 transition hover:text-accent hover:underline">
                Back to essentials
              </button>
            )}
          </div>
        )}
      </section>

      <aside className="hidden space-y-4 lg:sticky lg:top-24 lg:block">
        <section className="panel p-5">
          <div className="flex items-center justify-between">
            <span className="eyebrow">From the message</span>
            <span className="text-[11px] text-muted">{heard.length} clear</span>
          </div>
          <ul className="mt-3 space-y-2.5">
            {heard.map((point) => (
              <li key={point.id} className="flex gap-2.5">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-confirmed" aria-hidden="true" />
                <div className="min-w-0">
                  <p className="text-xs leading-snug text-ink">{point.text}</p>
                  {point.quote && <p className="mt-0.5 truncate text-[11px] italic text-muted">&ldquo;{point.quote}&rdquo;</p>}
                </div>
              </li>
            ))}
            {!heard.length && <li className="text-xs leading-relaxed text-muted">Nothing was clearly settled in the message. The questions will make up for it.</li>}
          </ul>
          {unclear.length > 0 && (
            <div className="mt-3 border-t border-line/70 pt-3">
              <span className="eyebrow">Needs a word</span>
              <ul className="mt-2 space-y-2">
                {unclear.map((point) => (
                  <li key={`${point.id}-${point.quote}`} className="text-[11px] leading-snug text-unclear">
                    &ldquo;{point.quote || point.text}&rdquo;
                    <span className="mt-0.5 block text-muted">{point.text}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>

        <section className="panel p-5">
          <span className="eyebrow">Your answers</span>
          <div className="mt-3 space-y-2">
            {answeredTrail.map((entry) => (
              <div key={entry.id} className="rounded-xl bg-cream/60 px-3 py-2">
                <div className="truncate text-[11px] text-muted">{entry.text}</div>
                <div className="mt-0.5 line-clamp-2 text-xs font-medium text-ink">{answers[entry.id]}</div>
              </div>
            ))}
            {!answeredTrail.length && <p className="text-xs leading-relaxed text-muted">Nothing yet. Anything you skip stays to be confirmed.</p>}
          </div>
          <div className="mt-4 h-px bg-line/70" />
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-xs text-muted">Essentials</span>
            <span className="font-mono text-xs text-ink">{essentialAnswered} / {essentials.length}</span>
          </div>
          <button onClick={onGenerate} disabled={loading} className="btn-primary mt-4 w-full text-xs">
            {loading ? <Loader2 size={14} className="animate-spin" /> : <ArrowRight size={14} />}
            {loading ? 'Writing…' : 'Write the brief'}
          </button>
          <p className="mt-3 text-[11px] leading-relaxed text-muted/80">Open items are never treated as facts.</p>
        </section>
      </aside>
    </div>
  )
}
