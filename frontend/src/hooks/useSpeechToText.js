import { useCallback, useEffect, useRef, useState } from 'react'
import { applySpeechPhrases, getSpeechRecognition, speechErrorMessage } from '../lib/speech.js'

const RESTART_RETRY_MS = 80

export default function useSpeechToText({ language = 'en-IN', onFinal, onError } = {}) {
  const [supported] = useState(() => Boolean(getSpeechRecognition()))
  const [listening, setListening] = useState(false)
  const [interim, setInterim] = useState('')
  const recognitionRef = useRef(null)
  const restartTimerRef = useRef(null)
  const shouldRunRef = useRef(false)
  const interimRef = useRef('')
  const finalRef = useRef(onFinal)
  const errorRef = useRef(onError)
  const abortingRef = useRef(false)
  const cancellingRef = useRef(false)
  finalRef.current = onFinal
  errorRef.current = onError

  const clearRestart = useCallback(() => {
    if (restartTimerRef.current !== null) {
      window.clearTimeout(restartTimerRef.current)
      restartTimerRef.current = null
    }
  }, [])

  const stop = useCallback(() => {
    shouldRunRef.current = false
    cancellingRef.current = false
    clearRestart()
    const recognition = recognitionRef.current
    if (!recognition) {
      interimRef.current = ''
      setListening(false)
      setInterim('')
      return
    }
    abortingRef.current = true
    try {
      recognition.stop()
    } catch {
      try { recognition.abort?.() } catch { /* recognition already ended */ }
      recognitionRef.current = null
      interimRef.current = ''
      setListening(false)
      setInterim('')
    }
  }, [clearRestart])

  const cancel = useCallback(() => {
    shouldRunRef.current = false
    abortingRef.current = true
    cancellingRef.current = true
    clearRestart()
    interimRef.current = ''
    setInterim('')
    const recognition = recognitionRef.current
    if (!recognition) {
      setListening(false)
      return
    }
    recognition.onresult = null
    setListening(false)
    try {
      if (recognition.abort) recognition.abort()
      else recognition.stop()
    } catch {
      recognitionRef.current = null
      setInterim('')
    }
  }, [clearRestart])

  const start = useCallback(() => {
    const Recognition = getSpeechRecognition()
    if (!Recognition) {
      errorRef.current?.(speechErrorMessage('not-supported'), 'not-supported')
      return false
    }
    if (shouldRunRef.current) return false
    if (recognitionRef.current) {
      try { recognitionRef.current.abort?.() } catch { /* recognition already ended */ }
      recognitionRef.current = null
    }
    clearRestart()
    shouldRunRef.current = true
    abortingRef.current = false
    cancellingRef.current = false
    interimRef.current = ''

    const fail = (code = 'not-supported') => {
      shouldRunRef.current = false
      clearRestart()
      recognitionRef.current = null
      interimRef.current = ''
      setListening(false)
      setInterim('')
      errorRef.current?.(speechErrorMessage(code), code)
    }

    const spawn = () => {
      if (!shouldRunRef.current) return false
      let recognition
      try {
        recognition = new Recognition()
      } catch {
        fail()
        return false
      }
      recognitionRef.current = recognition
      recognition.lang = language
      recognition.continuous = true
      recognition.interimResults = true
      recognition.maxAlternatives = 1
      applySpeechPhrases(recognition)

      recognition.onstart = () => {
        if (recognitionRef.current === recognition) setListening(true)
      }
      recognition.onresult = (event) => {
        if (recognitionRef.current !== recognition) return
        let pending = ''
        for (let index = event.resultIndex; index < event.results.length; index += 1) {
          const result = event.results[index]
          const transcript = result?.[0]?.transcript || ''
          if (!transcript) continue
          if (result.isFinal) finalRef.current?.(transcript)
          else pending += transcript
        }
        const live = pending.replace(/\s+/g, ' ').trimStart()
        interimRef.current = live
        setInterim(live)
      }
      recognition.onerror = (event) => {
        if (recognitionRef.current !== recognition) return
        const code = event.error || 'unknown'
        if (code === 'no-speech' || code === 'aborted') return
        shouldRunRef.current = false
        setListening(false)
        errorRef.current?.(speechErrorMessage(code), code)
      }
      recognition.onend = () => {
        if (recognitionRef.current !== recognition) return
        const pending = interimRef.current
        interimRef.current = ''
        if (pending && !cancellingRef.current) finalRef.current?.(pending)
        setInterim('')
        if (shouldRunRef.current) {
          try {
            recognition.start()
            return
          } catch {
            recognitionRef.current = null
            scheduleRetry()
            return
          }
        }
        recognitionRef.current = null
        setListening(false)
      }

      setListening(true)
      try {
        recognition.start()
        return true
      } catch {
        if (recognitionRef.current === recognition) recognitionRef.current = null
        fail()
        return false
      }
    }

    const scheduleRetry = () => {
      if (restartTimerRef.current !== null) return
      restartTimerRef.current = window.setTimeout(() => {
        restartTimerRef.current = null
        if (shouldRunRef.current) spawn()
      }, RESTART_RETRY_MS)
    }

    return spawn()
  }, [clearRestart, language])

  useEffect(() => () => {
    shouldRunRef.current = false
    clearRestart()
    const recognition = recognitionRef.current
    recognitionRef.current = null
    interimRef.current = ''
    if (!recognition) return
    abortingRef.current = true
    cancellingRef.current = true
    recognition.onstart = null
    recognition.onresult = null
    recognition.onerror = null
    recognition.onend = null
    try { recognition.abort?.() } catch { /* recognition already ended */ }
  }, [clearRestart])

  return { supported, listening, interim, start, stop, cancel }
}
