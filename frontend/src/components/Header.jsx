import { LogOut, Moon, Plus, Sun } from 'lucide-react'
import Logo from './Logo.jsx'

export default function Header({ mode, model, onReset, showReset, theme, onToggleTheme, user, onSignOut }) {
  const ai = mode === 'ai'
  return (
    <header className="no-print sticky top-0 z-50 border-b border-line/70 bg-cream/80 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between gap-4 px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-2.5">
          <Logo size={30} />
          <span className="font-serif text-[24px] leading-none text-ink">BriefReady</span>
          <span className="hidden border-l border-line pl-3 text-xs text-muted md:inline">Project briefs, quietly done</span>
        </div>

        <div className="flex items-center gap-1.5">
          <div
            className="hidden items-center gap-2 rounded-full border border-line/80 bg-paper/70 px-3 py-1.5 text-[11px] font-medium text-muted sm:flex"
            title={ai ? 'AI output is checked against your request' : 'No API key set: using the built-in rules'}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${ai ? 'animate-pulseSoft bg-confirmed' : 'bg-unclear'}`} aria-hidden="true" />
            {ai ? `${model || 'AI'} checked` : 'Guided rules'}
          </div>
          {user && (
            <span className="hidden items-center gap-1.5 md:flex" title={user.email}>
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-accentSoft text-[11px] font-semibold text-accent">
                {String(user.name || user.email || 'U').slice(0, 1).toUpperCase()}
              </span>
              <span className="hidden max-w-[110px] truncate text-xs font-medium text-ink lg:inline">{user.name}</span>
            </span>
          )}
          <button
            onClick={onToggleTheme}
            className="btn-ghost !rounded-full !p-2.5"
            aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            title="Toggle theme"
          >
            {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          {onSignOut && (
            <button
              onClick={onSignOut}
              className="btn-ghost !rounded-full !p-2.5"
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut size={15} />
            </button>
          )}
          {showReset && (
            <button onClick={onReset} className="btn-ghost !rounded-full !px-3.5 !py-2 text-xs">
              <Plus size={14} />
              <span className="hidden sm:inline">New brief</span>
            </button>
          )}
        </div>
      </div>
    </header>
  )
}
