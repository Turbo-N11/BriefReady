import { ArrowRight, ArrowUpRight, Check, FileText, Layers3, Loader2, MessageSquareText, Sparkles, TriangleAlert } from 'lucide-react'

const EXAMPLES = [
  { label: 'Website', text: 'Build a modern website quickly. Need a few pages and a contact form. I will send the text later.' },
  { label: 'App', text: 'We need an app for clients to book sessions and pay. Should be simple, launch ASAP.' },
  { label: 'Service', text: 'I need someone to do a strategy thing for our brand. Make it good and send something next week.' },
]

const CATEGORY_OPTIONS = [
  { id: 'auto', label: 'Not sure' },
  { id: 'website', label: 'Website' },
  { id: 'app', label: 'App' },
  { id: 'service', label: 'Service' },
]

export default function IntakePanel({ text, setText, category, setCategory, onSubmit, loading, error }) {
  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute left-[-12%] top-[-22%] h-[420px] w-[420px] animate-float rounded-full bg-accent/[0.07] blur-[110px]" />
      <div className="pointer-events-none absolute right-[-10%] top-[4%] h-[380px] w-[380px] animate-float rounded-full bg-warm/[0.07] blur-[130px]" style={{ animationDelay: '2s' }} />

      <main className="relative mx-auto max-w-[1280px] px-5 pb-20 pt-14 sm:px-8 sm:pt-20">
        <div className="mx-auto max-w-3xl text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-line bg-paper px-3 py-1.5">
            <Sparkles size={12} className="text-accent" />
            <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted">A clearer start to every project</span>
          </div>
          <h1 className="mt-7 font-serif text-4xl font-semibold leading-[1.12] tracking-tight text-ink sm:text-6xl">
            From a few words to a brief <span className="text-accent">everyone agrees on.</span>
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-muted sm:text-lg">
            Paste the message you received. BriefReady shows what is really said, asks about what is missing, and writes a clean project brief you can edit and send.
          </p>
        </div>

        <div className="mt-12 grid gap-5 lg:grid-cols-[minmax(0,1fr)_330px]">
          <section className="panel p-5 sm:p-7">
            <div className="flex items-center justify-between">
              <span className="eyebrow">Your request</span>
              <span className="font-mono text-[10px] text-muted">{text.length.toLocaleString()} characters</span>
            </div>

            <textarea
              value={text}
              onChange={(event) => setText(event.target.value)}
              rows={7}
              placeholder="Paste what the client or teammate sent you — even if it is vague..."
              className="mt-4 w-full resize-y rounded-xl border border-line bg-cream/60 p-4 text-[15px] leading-relaxed text-ink outline-none transition placeholder:text-muted/60 focus:border-accent/50 focus:bg-white focus:ring-2 focus:ring-accent/10"
            />

            <div className="mt-4 flex flex-wrap items-center gap-2">
              <span className="font-mono text-[10px] uppercase tracking-wider text-muted">Try one:</span>
              {EXAMPLES.map((example) => (
                <button
                  key={example.label}
                  onClick={() => { setText(example.text); setCategory(example.label.toLowerCase()) }}
                  className="rounded-full border border-line bg-cream/60 px-3 py-1 text-[11px] text-muted transition hover:border-accent/40 hover:text-accent"
                >
                  {example.label} example
                </button>
              ))}
            </div>

            <div className="my-6 h-px bg-line" />

            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="eyebrow">What kind of project?</div>
                <p className="mt-1 text-xs text-muted">This picks the questions we ask next.</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {CATEGORY_OPTIONS.map((option) => (
                  <button
                    key={option.id}
                    onClick={() => setCategory(option.id)}
                    className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${category === option.id ? 'border-accent/40 bg-accentSoft text-accent' : 'border-line bg-cream/50 text-muted hover:border-ink/20 hover:text-ink'}`}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </div>

            {error && (
              <div className="mt-5 flex items-start gap-2 rounded-lg border border-missing/20 bg-missing/[0.06] px-3 py-2 text-xs text-missing">
                <TriangleAlert size={14} className="mt-0.5 shrink-0" />
                {error}
              </div>
            )}

            <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
              <p className="flex items-center gap-2 text-[11px] text-muted">
                <Check size={14} className="text-accent" />
                Nothing is invented. Unstated details stay to be confirmed.
              </p>
              <button onClick={onSubmit} disabled={loading || text.trim().length < 8} className="btn-primary">
                {loading ? <Loader2 size={16} className="animate-spin" /> : <ArrowRight size={16} />}
                {loading ? 'Reading your request…' : "See what's clear"}
              </button>
            </div>
          </section>

          <aside className="space-y-4">
            <div className="panel p-5">
              <div className="eyebrow">What happens next</div>
              <h3 className="mt-2 font-serif text-xl font-semibold text-ink">Simple, and in your words.</h3>
              <div className="mt-4 space-y-4">
                {[
                  { n: '1', title: 'We read it carefully', body: 'You see what is said, what is fuzzy, and what is missing.' },
                  { n: '2', title: 'You answer a few questions', body: 'Pick an option, write your own, or say “not sure yet”.' },
                  { n: '3', title: 'You get a clean brief', body: 'Edit it, copy it, or send it straight to the client.' },
                ].map((step) => (
                  <div key={step.n} className="flex gap-3">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accentSoft font-mono text-[10px] font-semibold text-accent">{step.n}</span>
                    <div>
                      <div className="text-xs font-semibold text-ink">{step.title}</div>
                      <div className="mt-0.5 text-[11px] leading-relaxed text-muted">{step.body}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="panel p-5">
              <div className="eyebrow">You will get</div>
              <h3 className="mt-2 font-serif text-xl font-semibold text-ink">A brief both sides can sign.</h3>
              <ul className="mt-4 space-y-2.5 text-xs text-muted">
                {['Must-have features and acceptance checks', 'Budget, timing and definition of done', 'Questions ready to send to the client', 'An editable brief you can download'].map((item) => (
                  <li key={item} className="flex items-center gap-2"><Check size={14} className="text-accent" />{item}</li>
                ))}
              </ul>
            </div>
          </aside>
        </div>

        <div className="mt-16 grid gap-4 md:grid-cols-3" id="method">
          {[
            { icon: MessageSquareText, title: 'See the gaps', body: 'Every point shows the exact phrase it came from. No phrase, no fact.' },
            { icon: Layers3, title: 'Answer once', body: 'A guided set of questions — essentials first, extra details only if you want them.' },
            { icon: FileText, title: 'Send with confidence', body: 'A tidy brief with features, budget, timing and open items clearly marked.' },
          ].map((card, index) => (
            <div key={card.title} className="panel group p-5 transition hover:-translate-y-0.5 hover:border-accent/30">
              <div className="flex items-center justify-between">
                <card.icon size={20} className="text-accent" />
                <span className="font-mono text-[10px] text-muted/60">0{index + 1}</span>
              </div>
              <h3 className="mt-4 font-serif text-lg font-semibold text-ink">{card.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-muted">{card.body}</p>
              <ArrowUpRight size={14} className="mt-4 text-muted/50 transition group-hover:text-accent" />
            </div>
          ))}
        </div>
      </main>
    </div>
  )
}
