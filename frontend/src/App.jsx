import { useCallback, useEffect, useRef, useState } from 'react'
import AuthScreen from './components/AuthScreen.jsx'
import Header from './components/Header.jsx'
import IntakePanel from './components/IntakePanel.jsx'
import Workspace from './components/Workspace.jsx'
import { Toast } from './components/ui.jsx'
import { analyzeRequest, buildSRS, getCategories, getHealth } from './lib/api.js'
import { DEMO_CREDENTIALS, loadAuth, signOut } from './lib/auth.js'
import { AI_NOTICES } from './lib/labels.js'
import { adoptLegacySession, clearSession, loadSession, saveSession } from './lib/storage.js'

export default function App() {
  const [user, setUser] = useState(() => loadAuth())

  if (!user) return <AuthScreen onAuth={setUser} />

  return (
    <BriefReadyApp
      key={user.id}
      user={user}
      onSignOut={() => {
        signOut()
        setUser(null)
      }}
    />
  )
}

function BriefReadyApp({ user, onSignOut }) {
  const [saved] = useState(() => loadSession(user.id) || (user.email === DEMO_CREDENTIALS.email ? adoptLegacySession(user.id) : null))
  const [text, setText] = useState(saved?.text || '')
  const [category, setCategory] = useState(saved?.category || 'auto')
  const [analysis, setAnalysis] = useState(saved?.analysis || null)
  const [categories, setCategories] = useState({})
  const [mode, setMode] = useState('offline')
  const [model, setModel] = useState('')
  const [answers, setAnswers] = useState(saved?.answers || {})
  const [srs, setSrs] = useState(saved?.srs || null)
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')
  const [session, setSession] = useState(0)
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || 'light')
  const history = useRef([])
  const srsRef = useRef(null)
  const [canUndo, setCanUndo] = useState(false)
  srsRef.current = srs

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    try { localStorage.setItem('briefready:theme', next) } catch { /* private mode */ }
    setTheme(next)
  }

  // Every edit to the brief is undoable (Ctrl/Cmd+Z), so a mis-click on delete costs nothing.
  const editSrs = useCallback((change) => {
    const previous = srsRef.current
    const next = typeof change === 'function' ? change(previous) : change
    if (previous && next !== previous) {
      history.current = [...history.current.slice(-39), previous]
      setCanUndo(true)
    }
    setSrs(next)
  }, [])

  const undo = useCallback(() => {
    const previous = history.current.pop()
    if (previous) setSrs(previous)
    setCanUndo(history.current.length > 0)
  }, [])

  useEffect(() => {
    Promise.allSettled([getHealth(), getCategories()]).then(([health, bank]) => {
      if (health.status === 'fulfilled') {
        setMode(health.value.mode)
        setModel(health.value.model || '')
      }
      if (bank.status === 'fulfilled') setCategories(bank.value)
    })
    if (saved?.analysis) setToast('Restored your last session')
  }, [saved])

  // Autosave so a refresh or closed tab never loses answers or edits to the brief.
  useEffect(() => {
    if (!text && !analysis) return
    saveSession(user.id, { text, category, analysis, answers, srs })
  }, [user.id, text, category, analysis, answers, srs])

  useEffect(() => {
    if (!toast) return undefined
    const timeout = setTimeout(() => setToast(''), 4200)
    return () => clearTimeout(timeout)
  }, [toast])

  const activeCategory = analysis?.category || (category === 'auto' ? 'website' : category)

  const handleAnalyze = async () => {
    setLoading(true)
    setError('')
    try {
      const result = await analyzeRequest(text.trim(), category)
      setAnalysis(result)
      setAnswers(result.suggestedAnswers || {})
      setSrs(null)
      setSession((value) => value + 1)
      if (AI_NOTICES[result.aiStatus]) setToast(AI_NOTICES[result.aiStatus])
    } catch (failure) {
      setError(failure.message)
    } finally {
      setLoading(false)
    }
  }

  const handleAnswer = (id, value) => {
    setAnswers((previous) => ({ ...previous, [id]: value }))
  }

  const handleGenerate = async () => {
    setGenerating(true)
    setError('')
    try {
      const result = await buildSRS(text.trim(), activeCategory, analysis, answers, analysis?.suggestedAnswers || {})
      history.current = []
      setCanUndo(false)
      setSrs(result)
      if (AI_NOTICES[result.aiStatus]) setToast(AI_NOTICES[result.aiStatus])
    } catch (failure) {
      setError(failure.message)
    } finally {
      setGenerating(false)
    }
  }

  const handleReset = () => {
    setText('')
    setCategory('auto')
    setAnalysis(null)
    setAnswers({})
    setSrs(null)
    history.current = []
    setCanUndo(false)
    setError('')
    clearSession(user.id)
    setSession((value) => value + 1)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen">
      <a href="#main" className="no-print sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-[200] focus:rounded-lg focus:bg-ink focus:px-3 focus:py-2 focus:text-cream">Skip to content</a>
      <Header mode={mode} model={model} onReset={handleReset} showReset={Boolean(analysis)} theme={theme} onToggleTheme={toggleTheme} user={user} onSignOut={onSignOut} />
      {analysis ? (
        <Workspace
          key={session}
          requestText={text}
          analysis={analysis}
          categories={categories}
          category={activeCategory}
          answers={answers}
          requestAnswers={analysis?.suggestedAnswers || {}}
          onAnswer={handleAnswer}
          srs={srs}
          setSrs={editSrs}
          onUndo={undo}
          canUndo={canUndo}
          onGenerate={handleGenerate}
          generating={generating}
          error={error}
          onDismissError={() => setError('')}
          onToast={setToast}
        />
      ) : (
        <IntakePanel
          text={text}
          setText={setText}
          category={category}
          setCategory={setCategory}
          onSubmit={handleAnalyze}
          loading={loading}
          error={error}
        />
      )}
      <Toast message={toast} />
    </div>
  )
}
