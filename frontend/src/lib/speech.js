export const SPEECH_LANGUAGES = [
  { id: 'en-IN', label: 'English / Hinglish' },
  { id: 'en-US', label: 'English (US)' },
  { id: 'en-GB', label: 'English (UK)' },
  { id: 'hi-IN', label: 'हिंदी' },
]

const SPEECH_PHRASES = [
  'BriefReady', 'Hinglish', 'website', 'web app', 'mobile app', 'contact form',
  'dashboard', 'admin panel', 'payment gateway', 'booking', 'e-commerce',
  'login', 'API', 'CRM', 'UPI', 'WhatsApp',
]

const SPEECH_ERRORS = {
  'not-supported': 'Voice input needs Chrome, Edge or Safari. You can keep typing instead.',
  'not-allowed': 'Microphone permission was blocked. Allow microphone access in your browser settings and try again.',
  'service-not-allowed': 'Speech recognition is blocked in this browser. Allow microphone access or type your message instead.',
  'audio-capture': 'No microphone was found. Check your device and try again.',
  'no-speech': 'No speech was detected. Try again a little closer to the microphone.',
  network: 'Speech recognition needs a network connection in this browser. Check your connection or type instead.',
  'language-not-supported': 'That dictation language is not supported by this browser. Try English / Hinglish or type instead.',
  aborted: 'Dictation stopped.',
  'bad-grammar': 'Speech recognition hit a language error. Try again or type instead.',
}

export function getSpeechRecognition(scope = typeof window === 'undefined' ? null : window) {
  if (!scope) return null
  return scope.SpeechRecognition || scope.webkitSpeechRecognition || null
}

export function speechRecognitionAvailable(scope = typeof window === 'undefined' ? null : window) {
  return Boolean(getSpeechRecognition(scope))
}

export function applySpeechPhrases(recognition, scope = typeof window === 'undefined' ? null : window) {
  const Phrase = scope?.SpeechRecognitionPhrase
  if (!recognition || typeof Phrase !== 'function') return false
  try {
    recognition.phrases = SPEECH_PHRASES.map((phrase) => new Phrase(phrase, 3))
    return true
  } catch {
    return false
  }
}

export function speechErrorMessage(code) {
  return SPEECH_ERRORS[code] || 'Voice input stopped unexpectedly. Try again or type instead.'
}

export function appendTranscript(current, addition, limit = 12000) {
  const existing = String(current ?? '')
  const next = String(addition ?? '').replace(/\s+/g, ' ').trim()
  if (!next) return existing
  if (!existing) return next.slice(0, Math.max(0, limit))
  const separator = /\s$/.test(existing) ? '' : ' '
  return (existing + separator + next).slice(0, Math.max(0, limit))
}
