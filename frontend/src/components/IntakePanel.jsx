import { useRef, useState } from 'react'
import { ArrowRight, FileText, FileUp, Loader2, MessagesSquare, ScanLine, TriangleAlert, X } from 'lucide-react'

const LIMIT = 12000

const EXAMPLES = [
  { label: 'Website', category: 'website', text: 'Build a modern website quickly. Need a few pages and a contact form. I will send the text later.' },
  { label: 'App', category: 'app', text: 'We need an app for clients to book sessions and pay. Should be simple, launch ASAP.' },
  { label: 'Service', category: 'service', text: 'I need someone to do a strategy thing for our brand. Make it good and send something next week.' },
  { label: 'Hinglish', category: 'app', text: 'meko ek app banani hai jisme payment aur booking ho. 5 lakh budget hai, 15 june tak launch. Android aur iOS dono par chalna chahiye.' },
  { label: 'हिंदी', category: 'website', text: 'मुझे एक वेबसाइट चाहिए जिसमें कॉन्टैक्ट फॉर्म हो और बजट 5000 रुपये है। जल्दी लॉन्च करना है।' },
]

const CATEGORY_OPTIONS = [
  { id: 'auto', label: 'Detect' },
  { id: 'website', label: 'Website' },
  { id: 'app', label: 'App' },
  { id: 'service', label: 'Service' },
]

const STEPS = [
  { icon: ScanLine, title: 'We read the message', body: 'Clear facts and vague words are separated, so nothing is guessed.' },
  { icon: MessagesSquare, title: 'You answer the gaps', body: 'One short question at a time. Skip anything you do not know.' },
  { icon: FileText, title: 'You get the brief', body: 'A calm, sourced document you can edit and send as Word, PDF or Markdown.' },
]

export default function IntakePanel({ text, setText, category, setCategory, onSubmit, loading, error }) {
  const fileRef = useRef(null)
  const [note, setNote] = useState('')
  const length = text.length
  const tooShort = text.trim().length < 8
  const tooLong = length > LIMIT
  const canSubmit = !loading && !tooShort && !tooLong

  const submit = () => canSubmit && onSubmit()

  const readFile = async (event) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    if (file.size > 200 * 1024) return setNote('That file is too large. Paste the relevant part instead.')
    const content = (await file.text()).replace(/\r\n/g, '\n').trim()
    setText(content.slice(0, LIMIT))
    setNote(content.length > LIMIT ? `Only the first ${LIMIT.toLocaleString()} characters were loaded.` : `Loaded ${file.name}.`)
  }

  return (
    <main id="main" className="mx-auto max-w-[1040px] px-4 pb-24 pt-12 sm:px-6 sm:pt-16">
      <section className="mx-auto max-w-3xl">
        <div className="flex items-center gap-2.5">
          <span className="h-px w-7 bg-accent" aria-hidden="true" />
          <span className="eyebrow">Start with the message</span>
        </div>
        <h1 className="mt-4 font-serif text-[42px] leading-[1.08] text-ink sm:text-[58px]">
          A rough request in.
          <br />
          A clear brief out.
        </h1>
        <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-muted sm:text-base">
          Paste it in English, हिंदी or Hinglish, however incomplete. BriefReady keeps what was said, asks only what is missing
          &mdash; one question at a time &mdash; and writes the brief in English, where every line is sourced or marked to confirm.
        </p>
      </section>

      <section className="mt-9" onKeyDown={(event) => { if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) submit() }}>
        <div className="panel p-5 shadow-soft sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label htmlFor="request" className="text-sm font-semibold text-ink">What did they ask for?</label>
            <span className={`font-mono text-[10px] uppercase tracking-[0.08em] ${tooLong ? 'font-semibold text-missing' : 'text-muted'}`}>
              {length.toLocaleString()} / {LIMIT.toLocaleString()}
            </span>
          </div>

          <textarea
            id="request"
            value={text}
            onChange={(event) => setText(event.target.value)}
            rows={7}
            placeholder="Paste an email, a message, or a scribbled brief in English, हिंदी or Hinglish. It can be as vague as the client left it…"
            className="mt-3 w-full resize-y rounded-2xl border border-line bg-cream/50 p-4 text-[15px] leading-relaxed text-ink outline-none transition placeholder:text-muted/70 focus:border-accent focus:bg-paper focus:ring-4 focus:ring-accent/10"
          />

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <span className="mr-1 text-[11px] font-medium text-muted">Try an example</span>
            {EXAMPLES.map((example) => (
              <button
                key={example.label}
                onClick={() => { setText(example.text); setCategory(example.category) }}
                className="rounded-full border border-line px-3 py-1 text-xs text-muted transition hover:border-accent/40 hover:bg-accentSoft/50 hover:text-accent"
              >
                {example.label}
              </button>
            ))}
            <span className="mx-1 hidden h-4 w-px bg-line sm:block" />
            <input ref={fileRef} type="file" accept=".txt,.md,.eml,text/plain" onChange={readFile} className="sr-only" tabIndex={-1} aria-label="Load a text file" />
            <button onClick={() => fileRef.current?.click()} className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs text-muted transition hover:text-accent">
              <FileUp size={13} /> Load a file
            </button>
            {text && (
              <button onClick={() => { setText(''); setNote('') }} className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs text-muted transition hover:text-missing">
                <X size={13} /> Clear
              </button>
            )}
          </div>
          {note && <p role="status" className="mt-2 text-xs text-muted">{note}</p>}

          <div className="my-5 h-px bg-line/70" />

          <fieldset className="flex flex-wrap items-center justify-between gap-4">
            <legend className="sr-only">Project type</legend>
            <div>
              <div className="text-sm font-semibold text-ink">Project type</div>
              <p className="mt-0.5 text-xs text-muted">Sets the questions we ask.</p>
            </div>
            <div className="flex flex-wrap gap-1.5 rounded-full border border-line/70 bg-cream/50 p-1">
              {CATEGORY_OPTIONS.map((option) => (
                <button
                  key={option.id}
                  aria-pressed={category === option.id}
                  onClick={() => setCategory(option.id)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${category === option.id ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </fieldset>

          {error && (
            <div role="alert" className="mt-5 flex items-start gap-2 rounded-xl border border-missing/30 bg-missing/10 px-3.5 py-2.5 text-xs text-missing">
              <TriangleAlert size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
              {error}
            </div>
          )}

          <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-muted">
              {tooLong ? 'Too long: shorten it to fit the limit.' : tooShort && length > 0 ? 'Write a little more so there is something to read.' : <>Press <kbd className="rounded-md border border-line bg-cream px-1.5 py-0.5 font-mono text-[10px]">Ctrl</kbd> + <kbd className="rounded-md border border-line bg-cream px-1.5 py-0.5 font-mono text-[10px]">Enter</kbd> to begin.</>}
            </p>
            <button onClick={submit} disabled={!canSubmit} className="btn-primary">
              {loading ? <Loader2 size={16} className="animate-spin" /> : <ArrowRight size={16} />}
              {loading ? 'Reading…' : 'Find the gaps'}
            </button>
          </div>
        </div>
      </section>

      <section className="mt-10 grid gap-3 sm:grid-cols-3" aria-label="How it works">
        {STEPS.map(({ icon: Icon, title, body }) => (
          <div key={title} className="rounded-2xl border border-line/60 bg-paper/50 p-4">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accentSoft text-accent"><Icon size={17} aria-hidden="true" /></span>
            <h2 className="mt-3 text-sm font-semibold text-ink">{title}</h2>
            <p className="mt-1 text-xs leading-relaxed text-muted">{body}</p>
          </div>
        ))}
      </section>

      <p className="mt-8 text-center text-[11px] leading-relaxed text-muted/80">
        Nothing is invented. Your text stays in this browser and your own server; it only reaches an AI model if you add an API key.
      </p>
    </main>
  )
}
