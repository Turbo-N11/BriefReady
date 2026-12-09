import { Layers3, RotateCcw } from 'lucide-react'

export default function Header({ mode, onReset, showReset }) {
  const ai = mode === 'ai'
  return (
    <header className="no-print sticky top-0 z-50 border-b border-line bg-cream/85 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-[1600px] items-center justify-between gap-4 px-5 sm:px-8">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink text-cream shadow-soft">
            <Layers3 size={19} strokeWidth={2.2} />
          </div>
          <div className="leading-tight">
            <div className="font-serif text-[17px] font-semibold tracking-tight text-ink">BriefReady</div>
            <div className="font-mono text-[9px] uppercase tracking-[0.2em] text-muted">Project brief studio</div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="hidden items-center gap-2 rounded-full border border-line bg-paper px-3 py-1.5 sm:flex">
            <span className={`h-1.5 w-1.5 rounded-full ${ai ? 'animate-pulseSoft bg-confirmed' : 'bg-unclear'}`} />
            <span className="font-mono text-[10px] uppercase tracking-widest text-muted">
              {ai ? 'Grok 4.7 ready' : 'Offline review ready'}
            </span>
          </div>
          {showReset && (
            <button onClick={onReset} className="btn-ghost !px-3 !py-2 text-xs">
              <RotateCcw size={14} />
              <span className="hidden sm:inline">New brief</span>
            </button>
          )}
        </div>
      </div>
    </header>
  )
}
