import { useEffect, useState } from 'react'
import Header from './components/Header.jsx'
import IntakePanel from './components/IntakePanel.jsx'
import Workspace from './components/Workspace.jsx'
import { Toast } from './components/ui.jsx'
import { analyzeRequest, buildSRS, getCategories, getHealth } from './lib/api.js'

export default function App() {
  const [text, setText] = useState('')
  const [category, setCategory] = useState('auto')
  const [analysis, setAnalysis] = useState(null)
  const [categories, setCategories] = useState({})
  const [mode, setMode] = useState('offline')
  const [answers, setAnswers] = useState({})
  const [srs, setSrs] = useState(null)
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')
  const [session, setSession] = useState(0)

  useEffect(() => {
    Promise.allSettled([getHealth(), getCategories()]).then(([health, bank]) => {
      if (health.status === 'fulfilled') setMode(health.value.mode)
      if (bank.status === 'fulfilled') setCategories(bank.value)
    })
  }, [])

  useEffect(() => {
    if (!toast) return undefined
    const timeout = setTimeout(() => setToast(''), 2600)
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
      setSrs(result)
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
    setError('')
    setSession((value) => value + 1)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen">
      <Header mode={mode} onReset={handleReset} showReset={Boolean(analysis)} />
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
          setSrs={setSrs}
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
