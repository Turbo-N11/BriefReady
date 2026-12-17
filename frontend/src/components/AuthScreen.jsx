import { useState } from 'react'
import { ArrowRight, Check, Eye, EyeOff, Loader2, LockKeyhole, Mail, ShieldCheck, Sparkles, User } from 'lucide-react'
import Logo from './Logo.jsx'
import { DEMO_CREDENTIALS, signIn, signUp } from '../lib/auth.js'

const FEATURES = [
  'Reads English, हिंदी and Hinglish briefs.',
  'Turns vague scope into a sourced, editable SRS.',
  'Estimates effort, cost, budget fit and risks.',
]

export default function AuthScreen({ onAuth }) {
  const [mode, setMode] = useState('signin')
  const [name, setName] = useState('')
  const [email, setEmail] = useState(DEMO_CREDENTIALS.email)
  const [password, setPassword] = useState(DEMO_CREDENTIALS.password)
  const [confirm, setConfirm] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const switchMode = (next) => {
    setMode(next)
    setError('')
    if (next === 'signin') {
      setName('')
      setEmail(DEMO_CREDENTIALS.email)
      setPassword(DEMO_CREDENTIALS.password)
      setConfirm('')
    } else {
      setName('')
      setEmail('')
      setPassword('')
      setConfirm('')
    }
  }

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (mode === 'signup' && password !== confirm) {
      setError('The passwords do not match.')
      return
    }
    setLoading(true)
    try {
      const user = mode === 'signin'
        ? await signIn(email, password)
        : await signUp({ name, email, password })
      onAuth(user)
    } catch (failure) {
      setError(failure?.message || 'Could not sign in.')
    } finally {
      setLoading(false)
    }
  }

  const demoSignIn = async () => {
    setMode('signin')
    setEmail(DEMO_CREDENTIALS.email)
    setPassword(DEMO_CREDENTIALS.password)
    setError('')
    setLoading(true)
    try {
      onAuth(await signIn(DEMO_CREDENTIALS.email, DEMO_CREDENTIALS.password))
    } catch (failure) {
      setError(failure?.message || 'Could not open the demo account.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="mx-auto grid min-h-screen max-w-[1180px] items-center gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[minmax(0,1fr)_440px] lg:gap-16">
      <section className="hidden lg:block">
        <div className="flex items-center gap-2.5">
          <Logo size={34} />
          <span className="font-serif text-[30px] leading-none text-ink">BriefReady</span>
        </div>
        <div className="mt-10 max-w-xl">
          <div className="flex items-center gap-2.5">
            <span className="h-px w-7 bg-accent" aria-hidden="true" />
            <span className="eyebrow">Your project workspace</span>
          </div>
          <h1 className="mt-4 font-serif text-[52px] leading-[1.05] text-ink">
            Rough request in.
            <br />
            Clear brief out.
          </h1>
          <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-muted">
            Sign in to keep your brief, estimate and risk register together. The demo account is ready to use.
          </p>
          <ul className="mt-7 space-y-3">
            {FEATURES.map((feature) => (
              <li key={feature} className="flex items-start gap-2.5 text-sm text-ink/85">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accentSoft text-accent"><Check size={12} aria-hidden="true" /></span>
                {feature}
              </li>
            ))}
          </ul>
          <div className="mt-8 flex items-center gap-2 rounded-xl border border-line/70 bg-paper/70 px-3.5 py-3 text-[11px] leading-relaxed text-muted">
            <ShieldCheck size={15} className="shrink-0 text-accent" aria-hidden="true" />
            Demo accounts are stored locally in this browser only. Do not use a real password.
          </div>
        </div>
      </section>

      <section className="panel w-full p-5 shadow-soft sm:p-7">
        <div className="flex items-center gap-2.5 lg:hidden">
          <Logo size={28} />
          <span className="font-serif text-[24px] leading-none text-ink">BriefReady</span>
        </div>
        <div className="mt-5 flex rounded-full border border-line/80 bg-cream/50 p-1 lg:mt-0">
          <button type="button" onClick={() => switchMode('signin')} aria-pressed={mode === 'signin'} className={`flex-1 rounded-full px-3 py-2 text-xs font-semibold transition ${mode === 'signin' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}>
            Sign in
          </button>
          <button type="button" onClick={() => switchMode('signup')} aria-pressed={mode === 'signup'} className={`flex-1 rounded-full px-3 py-2 text-xs font-semibold transition ${mode === 'signup' ? 'bg-paper text-accent shadow-soft' : 'text-muted hover:text-ink'}`}>
            Create account
          </button>
        </div>

        <h2 className="mt-6 font-serif text-[30px] leading-tight text-ink">
          {mode === 'signin' ? 'Welcome back' : 'Create your account'}
        </h2>
        <p className="mt-1 text-xs leading-relaxed text-muted">
          {mode === 'signin' ? 'Your demo credentials are filled in automatically.' : 'Your briefs stay in this browser under this account.'}
        </p>

        <form onSubmit={submit} className="mt-5 space-y-3">
          {mode === 'signup' && (
            <label className="block">
              <span className="text-[11px] font-medium text-ink/80">Name</span>
              <span className="mt-1 flex items-center gap-2 rounded-xl border border-line bg-paper px-3 py-2 focus-within:border-accent/60">
                <User size={14} className="text-muted" aria-hidden="true" />
                <input value={name} onChange={(event) => setName(event.target.value)} autoComplete="name" required placeholder="Your name" className="w-full bg-transparent text-sm text-ink outline-none placeholder:text-muted/70" />
              </span>
            </label>
          )}

          <label className="block">
            <span className="text-[11px] font-medium text-ink/80">Email</span>
            <span className="mt-1 flex items-center gap-2 rounded-xl border border-line bg-paper px-3 py-2 focus-within:border-accent/60">
              <Mail size={14} className="text-muted" aria-hidden="true" />
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required placeholder="you@example.com" className="w-full bg-transparent text-sm text-ink outline-none placeholder:text-muted/70" />
            </span>
          </label>

          <label className="block">
            <span className="text-[11px] font-medium text-ink/80">Password</span>
            <span className="mt-1 flex items-center gap-2 rounded-xl border border-line bg-paper px-3 py-2 focus-within:border-accent/60">
              <LockKeyhole size={14} className="text-muted" aria-hidden="true" />
              <input type={showPassword ? 'text' : 'password'} value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={mode === 'signin' ? 'current-password' : 'new-password'} required minLength={mode === 'signup' ? 8 : undefined} placeholder="At least 8 characters" className="w-full bg-transparent text-sm text-ink outline-none placeholder:text-muted/70" />
              <button type="button" onClick={() => setShowPassword((value) => !value)} className="rounded-md p-0.5 text-muted transition hover:text-ink" aria-label={showPassword ? 'Hide password' : 'Show password'}>
                {showPassword ? <EyeOff size={14} /> : <Eye size={14} />}
              </button>
            </span>
          </label>

          {mode === 'signup' && (
            <label className="block">
              <span className="text-[11px] font-medium text-ink/80">Confirm password</span>
              <span className="mt-1 flex items-center gap-2 rounded-xl border border-line bg-paper px-3 py-2 focus-within:border-accent/60">
                <LockKeyhole size={14} className="text-muted" aria-hidden="true" />
                <input type={showPassword ? 'text' : 'password'} value={confirm} onChange={(event) => setConfirm(event.target.value)} autoComplete="new-password" required minLength={8} placeholder="Repeat your password" className="w-full bg-transparent text-sm text-ink outline-none placeholder:text-muted/70" />
              </span>
            </label>
          )}

          {error && <p role="alert" className="rounded-xl border border-missing/30 bg-missing/10 px-3 py-2 text-[11px] leading-relaxed text-missing">{error}</p>}

          <button type="submit" disabled={loading} className="btn-primary w-full !py-2.5 text-sm">
            {loading ? <Loader2 size={15} className="animate-spin" aria-hidden="true" /> : <ArrowRight size={15} aria-hidden="true" />}
            {loading ? 'Please wait…' : mode === 'signin' ? 'Sign in' : 'Create account'}
          </button>
        </form>

        <div className="mt-4 rounded-xl border border-accent/20 bg-accentSoft/40 px-3.5 py-3">
          <div className="flex items-center gap-2 text-[11px] font-semibold text-ink"><Sparkles size={13} className="text-accent" aria-hidden="true" /> Demo account</div>
          <p className="mt-1 font-mono text-[10.5px] leading-relaxed text-muted">{DEMO_CREDENTIALS.email} · {DEMO_CREDENTIALS.password}</p>
          <button type="button" onClick={demoSignIn} disabled={loading} className="mt-2 text-[11px] font-semibold text-accent transition hover:text-ink">Open demo account →</button>
        </div>

        <p className="mt-4 text-[10px] leading-relaxed text-muted/80">
          Accounts are stored in this browser for the demo. No password is sent to the server.
        </p>
      </section>
    </main>
  )
}
