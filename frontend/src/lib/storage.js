const KEY = 'briefready:session:v2'

export function loadSession() {
  try {
    const raw = window.localStorage.getItem(KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function saveSession(session) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(session))
  } catch {
    /* storage can be full or blocked - the app still works without it */
  }
}

export function clearSession() {
  try {
    window.localStorage.removeItem(KEY)
  } catch {
    /* ignore */
  }
}
