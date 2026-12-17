const KEY = 'briefready:session:v3'
const LEGACY_KEY = 'briefready:session:v2'

function read(key) {
  try {
    const raw = window.localStorage.getItem(key)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function write(key, session) {
  try {
    window.localStorage.setItem(key, JSON.stringify(session))
  } catch {
    /* storage can be full or blocked - the app still works without it */
  }
}

function remove(key) {
  try {
    window.localStorage.removeItem(key)
  } catch {
    /* ignore */
  }
}

function scopedKey(userId) {
  return `${KEY}:${userId || 'guest'}`
}

export function loadSession(userId) {
  return read(scopedKey(userId))
}

export function adoptLegacySession(userId) {
  if (!userId) return null
  const existing = loadSession(userId)
  if (existing) return existing
  const legacy = read(LEGACY_KEY)
  if (legacy) {
    write(scopedKey(userId), legacy)
    remove(LEGACY_KEY)
  }
  return legacy
}

export function saveSession(userId, session) {
  write(scopedKey(userId), session)
}

export function clearSession(userId) {
  remove(scopedKey(userId))
}
