export const SECTION_LABELS = {
  '1': 'The short version',
  '2': "What we're building",
  '3': "Who's involved",
  '4': 'Must-have features',
  '5': 'Quality and expectations',
  '6': 'Pages, screens and journeys',
  '7': 'Content and who provides it',
  '8': 'Look and feel',
  '9': 'Data and connections',
  '10': 'Open decisions',
  '11': "How we'll know it's done",
  '12': 'Timing',
  '13': 'Budget',
  '14': 'Not included',
  '15': 'Questions still to answer',
}

export const FRIENDLY_LABELS = {
  confirmed: 'Clear from your message',
  unclear: 'Needs a word',
  missing: 'Not said yet',
}

export const LANGUAGE_LABELS = {
  en: 'English',
  hi: 'हिंदी',
  hinglish: 'Hinglish',
}

export const SOURCE_LABELS = {
  'Original request': 'Your request',
  'Client answer': 'Your answer',
  'To be confirmed': 'To be confirmed',
  'Added manually': 'Added by you',
}

// Mirrors UNDECIDED_VALUES in backend/rules.py - a "maybe" must never count as an answer.
const UNDECIDED_VALUES = new Set([
  'not decided yet', 'not sure yet', 'not sure', 'not specified', 'not discussed',
  "i'll decide later", 'i\u2019ll decide later', 'decide later', 'tbd', 'unknown',
])

export const UNDECIDED = 'Not decided yet'

export const isUndecided = (value) => !value || !String(value).trim() || UNDECIDED_VALUES.has(String(value).trim().toLowerCase())

export const READINESS = {
  ready: { label: 'Ready to estimate', tone: 'border-confirmed/25 bg-confirmed/[0.07] text-confirmed' },
  nearly: { label: 'Nearly there', tone: 'border-unclear/25 bg-unclear/[0.08] text-unclear' },
  not_ready: { label: 'Needs more answers', tone: 'border-missing/25 bg-missing/[0.07] text-missing' },
}

export const AI_NOTICES = {
  no_key: '',
  offline: '',
  ok: '',
  auth: 'AI key was rejected - used the guided rules instead.',
  rate_limited: 'AI is rate limited right now - used the guided rules instead.',
  network: 'Could not reach the AI service - used the guided rules instead.',
  bad_response: 'AI gave an unusable answer - used the guided rules instead.',
  unverified: 'AI output did not match your request closely enough - used the guided rules instead.',
}
