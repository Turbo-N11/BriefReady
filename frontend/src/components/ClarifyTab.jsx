import { useMemo, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, ChevronDown, CircleHelp, Loader2, Plus } from 'lucide-react'
import { PriorityDot } from './ui.jsx'

const UNDECIDED = 'Not decided yet'

function QuestionCard({ question, value, fromRequest, onAnswer }) {
  const [otherOpen, setOtherOpen] = useState(Boolean(value) && !question.options.includes(value) && value !== UNDECIDED)
  const isUndecided = value === UNDECIDED
  const hasAnswer = Boolean(value) && !isUndecided

  return (
    <div className={`rounded-xl border p-4 transition ${hasAnswer ? 'border-accent/35 bg-accentSoft/40' : isUndecided ? 'border-line bg-cream/40' : 'border-line bg-cream/50'}`}>
      <div className="flex items-start gap-2.5">
        <PriorityDot priority={question.priority} />
        <div className="min-w-0 flex-1">
          <div className="text-sm font-medium leading-snug text-ink">{question.text}</div>
          <div className="mt-1 text-[11px] leading-relaxed text-muted">{question.hint}</div>
        </div>
        {hasAnswer && (
          <span className={`flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider ${fromRequest ? 'bg-confirmed/10 text-confirmed' : 'bg-accent/10 text-accent'}`}>
            <Check size={10} /> {fromRequest ? 'from your message' : 'answered'}
          </span>
        )}
      </div>

      <div className="mt-3.5 flex flex-wrap gap-2">
        {question.options.filter((option) => option !== UNDECIDED).map((option) => {
          const selected = value === option
          return (
            <button
              key={option}
              onClick={() => onAnswer(question.id, selected ? '' : option)}
              className={`rounded-lg border px-2.5 py-1.5 text-[11px] transition ${selected ? 'border-accent/40 bg-accentSoft text-accent' : 'border-line bg-paper text-muted hover:border-ink/25 hover:text-ink'}`}
            >
              {option}
            </button>
          )
        })}
        <button
          onClick={() => setOtherOpen((open) => !open)}
          className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-[11px] transition ${otherOpen ? 'border-warm/40 bg-warm/[0.08] text-warm' : 'border-line bg-paper text-muted hover:text-ink'}`}
        >
          <Plus size={11} /> Something else
        </button>
        <button
          onClick={() => onAnswer(question.id, isUndecided ? '' : UNDECIDED)}
          className={`rounded-lg border px-2.5 py-1.5 text-[11px] transition ${isUndecided ? 'border-unclear/35 bg-unclear/[0.08] text-unclear' : 'border-line bg-paper text-muted hover:text-ink'}`}
        >
          I'll decide later
        </button>
      </div>

      {otherOpen && (
        <input
          autoFocus
          value={hasAnswer && !question.options.includes(value) ? value : ''}
          onChange={(event) => onAnswer(question.id, event.target.value)}
          placeholder="Type your answer…"
          className="mt-3 w-full rounded-lg border border-accent/30 bg-white px-3 py-2 text-xs text-ink outline-none placeholder:text-muted/60 focus:border-accent/60"
        />
      )}
    </div>
  )
}

export default function ClarifyTab({ categories, category, answers, requestAnswers, onAnswer, onGenerate, onBack, loading }) {
  const [showMore, setShowMore] = useState(false)
  const questions = categories?.[category]?.questions || []
  const essential = useMemo(() => questions.filter((question) => question.priority === 'high'), [questions])
  const extra = useMemo(() => questions.filter((question) => question.priority !== 'high'), [questions])

  const groupedExtra = useMemo(() => {
    const groups = []
    for (const question of extra) {
      let group = groups.find((entry) => entry.section === question.section)
      if (!group) {
        group = { section: question.section, questions: [] }
        groups.push(group)
      }
      group.questions.push(question)
    }
    return groups
  }, [extra])

  const answered = questions.filter((question) => answers[question.id] && answers[question.id] !== UNDECIDED)
  const undecided = questions.filter((question) => answers[question.id] === UNDECIDED)
  const progress = essential.length ? Math.round((essential.filter((question) => answers[question.id] && answers[question.id] !== UNDECIDED).length / essential.length) * 100) : 0

  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
      <section className="panel p-5 sm:p-6">
        <span className="eyebrow">A few quick questions</span>
        <div className="mt-2 flex flex-wrap items-baseline justify-between gap-3">
          <h3 className="font-serif text-2xl font-semibold text-ink">Answer what you know.</h3>
          <span className="font-mono text-[10px] uppercase tracking-wider text-muted">{categories?.[category]?.label} questions</span>
        </div>
        <p className="mt-1 text-xs leading-relaxed text-muted">
          Essentials first. Pick an option, write your own, or say “I'll decide later” — nothing is guessed for you.
        </p>

        <div className="mt-6 space-y-2.5">
          {essential.map((question) => (
            <QuestionCard key={question.id} question={question} value={answers[question.id]} fromRequest={Boolean(requestAnswers?.[question.id])} onAnswer={onAnswer} />
          ))}
        </div>

        {extra.length > 0 && (
          <div className="mt-6 border-t border-line pt-5">
            <button onClick={() => setShowMore((open) => !open)} className="flex w-full items-center justify-between rounded-lg border border-line bg-cream/60 px-4 py-3 text-left text-xs font-medium text-ink transition hover:border-ink/20">
              <span>A few more details (optional) · {extra.length} questions</span>
              <ChevronDown size={15} className={`text-muted transition ${showMore ? 'rotate-180' : ''}`} />
            </button>
            {showMore && (
              <div className="mt-4 space-y-6">
                {groupedExtra.map((group) => (
                  <div key={group.section}>
                    <div className="mb-3 font-mono text-[10px] uppercase tracking-[0.18em] text-accent/70">{group.section}</div>
                    <div className="space-y-2.5">
                      {group.questions.map((question) => (
                        <QuestionCard key={question.id} question={question} value={answers[question.id]} fromRequest={Boolean(requestAnswers?.[question.id])} onAnswer={onAnswer} />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      <aside className="space-y-5">
        <section className="panel p-5 xl:sticky xl:top-24">
          <div className="flex items-center justify-between">
            <span className="eyebrow">Where you are</span>
            <CircleHelp size={14} className="text-muted/60" />
          </div>
          <div className="mt-4 flex items-end gap-2">
            <span className="font-serif text-4xl font-semibold text-ink">{progress}%</span>
            <span className="pb-1.5 text-[11px] text-muted">of essentials decided</span>
          </div>
          <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-line">
            <div className="h-full rounded-full bg-accent transition-all duration-500" style={{ width: `${progress}%` }} />
          </div>

          <div className="mt-5 grid grid-cols-2 gap-2">
            <div className="rounded-lg border border-accent/20 bg-accentSoft/50 p-3">
              <div className="font-serif text-xl font-semibold text-accent">{answered.length}</div>
              <div className="mt-0.5 text-[10px] uppercase tracking-wider text-muted">Answered</div>
            </div>
            <div className="rounded-lg border border-unclear/20 bg-unclear/[0.06] p-3">
              <div className="font-serif text-xl font-semibold text-unclear">{undecided.length}</div>
              <div className="mt-0.5 text-[10px] uppercase tracking-wider text-muted">Left open</div>
            </div>
          </div>

          <div className="my-5 h-px bg-line" />
          <div className="eyebrow">Your answers</div>
          <div className="mt-3 max-h-64 space-y-2 overflow-y-auto pr-1">
            {answered.length || undecided.length ? (
              [...answered, ...undecided].slice(0, 12).map((question) => (
                <div key={question.id} className="rounded-lg bg-cream/70 px-3 py-2">
                  <div className="truncate text-[10px] text-muted">{question.text}</div>
                  <div className={`mt-0.5 truncate text-xs ${answers[question.id] === UNDECIDED ? 'text-unclear' : 'text-ink'}`}>{answers[question.id]}</div>
                  {requestAnswers?.[question.id] && <div className="mt-0.5 font-mono text-[9px] uppercase tracking-wider text-confirmed">from your message</div>}
                </div>
              ))
            ) : (
              <p className="text-[11px] leading-relaxed text-muted">Nothing answered yet. You can write the brief at any time — unanswered fields stay to be confirmed.</p>
            )}
          </div>

          <button onClick={onGenerate} disabled={loading} className="btn-primary mt-6 w-full !py-2.5 text-xs">
            {loading ? <Loader2 size={14} className="animate-spin" /> : <ArrowRight size={14} />}
            {loading ? 'Writing your brief…' : 'Write my brief'}
          </button>
          <button onClick={onBack} className="btn-ghost mt-2 w-full !py-2 text-xs">
            <ArrowLeft size={13} /> Back to what we found
          </button>
        </section>
      </aside>
    </div>
  )
}
