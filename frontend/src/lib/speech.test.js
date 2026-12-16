import test from 'node:test'
import assert from 'node:assert/strict'
import {
  SPEECH_LANGUAGES, appendTranscript, applySpeechPhrases, getSpeechRecognition, speechErrorMessage, speechRecognitionAvailable,
} from './speech.js'

test('getSpeechRecognition prefers the standard API and supports webkit fallback', () => {
  const Standard = function Standard() {}
  const Webkit = function Webkit() {}
  assert.equal(getSpeechRecognition({ SpeechRecognition: Standard, webkitSpeechRecognition: Webkit }), Standard)
  assert.equal(getSpeechRecognition({ webkitSpeechRecognition: Webkit }), Webkit)
  assert.equal(getSpeechRecognition({}), null)
  assert.equal(getSpeechRecognition(null), null)
  assert.equal(speechRecognitionAvailable({ webkitSpeechRecognition: Webkit }), true)
  assert.equal(speechRecognitionAvailable({}), false)
})

test('speechErrorMessage maps known errors and falls back safely', () => {
  assert.match(speechErrorMessage('not-allowed'), /permission was blocked/i)
  assert.match(speechErrorMessage('audio-capture'), /No microphone/i)
  assert.match(speechErrorMessage('no-speech'), /No speech/i)
  assert.match(speechErrorMessage('network'), /network connection/i)
  assert.match(speechErrorMessage('not-supported'), /Chrome, Edge or Safari/i)
  assert.match(speechErrorMessage('something-new'), /stopped unexpectedly/i)
})

test('appendTranscript inserts speech at the end with clean spacing', () => {
  assert.equal(appendTranscript('', '  Build a website.  '), 'Build a website.')
  assert.equal(appendTranscript('Build a website.', 'Need a contact form.'), 'Build a website. Need a contact form.')
  assert.equal(appendTranscript('Build a website.', 'Need   a\ncontact form.'), 'Build a website. Need a contact form.')
  assert.equal(appendTranscript('Line one\n', 'Line two'), 'Line one\nLine two')
  assert.equal(appendTranscript('Keep this.', '   '), 'Keep this.')
  assert.equal(appendTranscript(null, 'First words'), 'First words')
})

test('appendTranscript never exceeds the character limit', () => {
  assert.equal(appendTranscript('12345', '67890', 8), '12345 67')
  assert.equal(appendTranscript('', '1234567890', 5), '12345')
  assert.equal(appendTranscript('123456', 'more', 6), '123456')
})

test('listening languages cover English variants and Hindi', () => {
  assert.deepEqual(SPEECH_LANGUAGES.map((language) => language.id), ['en-IN', 'en-US', 'en-GB', 'hi-IN'])
})

test('applySpeechPhrases boosts brief terms when the browser supports phrases', () => {
  assert.equal(applySpeechPhrases({}, {}), false)
  const seen = []
  class FakePhrase {
    constructor(phrase, boost) { this.phrase = phrase; this.boost = boost; seen.push(this) }
  }
  const recognition = {}
  assert.equal(applySpeechPhrases(recognition, { SpeechRecognitionPhrase: FakePhrase }), true)
  assert.ok(recognition.phrases.length > 5)
  assert.ok(seen.some((entry) => entry.phrase === 'BriefReady' && entry.boost === 3))
  assert.equal(applySpeechPhrases({}, { SpeechRecognitionPhrase: class { constructor() { throw new Error('blocked') } } }), false)
})
