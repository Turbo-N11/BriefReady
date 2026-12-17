export const DEMO_CREDENTIALS = {
  name: 'Demo User',
  email: 'demo@briefready.app',
  password: 'demo1234',
}

const USERS_KEY = 'briefready:users:v1'
const AUTH_KEY = 'briefready:auth:v1'
const DEMO_ID = 'demo'
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function store() {
  if (typeof window === 'undefined' || !window.localStorage) {
    throw new Error('This browser is blocking local storage, so accounts cannot be saved.')
  }
  return window.localStorage
}

function readJSON(key, fallback) {
  try {
    const raw = store().getItem(key)
    return raw ? JSON.parse(raw) : fallback
  } catch {
    return fallback
  }
}

function writeJSON(key, value) {
  store().setItem(key, JSON.stringify(value))
}

function remove(key) {
  try {
    store().removeItem(key)
  } catch {
    /* storage can be blocked; signing out should still clear in-memory state */
  }
}

function readUsers() {
  const users = readJSON(USERS_KEY, [])
  return Array.isArray(users) ? users : []
}

function writeUsers(users) {
  writeJSON(USERS_KEY, users)
}

function newId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID()
  return `user-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

async function hashPassword(password) {
  const text = String(password ?? '')
  if (globalThis.crypto?.subtle && globalThis.TextEncoder) {
    const bytes = new TextEncoder().encode(text)
    const digest = await globalThis.crypto.subtle.digest('SHA-256', bytes)
    return Array.from(new Uint8Array(digest)).map((byte) => byte.toString(16).padStart(2, '0')).join('')
  }
  let hash = 2166136261
  for (let index = 0; index < text.length; index += 1) {
    hash ^= text.charCodeAt(index)
    hash = Math.imul(hash, 16777619)
  }
  return `fnv-${(hash >>> 0).toString(16)}`
}

async function ensureDemoUser() {
  const users = readUsers()
  if (!users.some((user) => user.email === DEMO_CREDENTIALS.email)) {
    users.push({
      id: DEMO_ID,
      name: DEMO_CREDENTIALS.name,
      email: DEMO_CREDENTIALS.email,
      passwordHash: await hashPassword(DEMO_CREDENTIALS.password),
      demo: true,
      createdAt: new Date().toISOString(),
    })
    writeUsers(users)
  }
  return users
}

export function loadAuth() {
  const session = readJSON(AUTH_KEY, null)
  if (!session || typeof session !== 'object' || !session.email) return null
  return session
}

function saveAuth(user) {
  const session = { id: user.id, name: user.name, email: user.email, demo: Boolean(user.demo) }
  writeJSON(AUTH_KEY, session)
  return session
}

export function signOut() {
  remove(AUTH_KEY)
}

export async function signIn(email, password) {
  const users = await ensureDemoUser()
  const normalized = String(email ?? '').trim().toLowerCase()
  const found = users.find((user) => user.email === normalized)
  if (!found || found.passwordHash !== await hashPassword(password)) {
    throw new Error('Email or password is incorrect.')
  }
  return saveAuth(found)
}

export async function signUp({ name, email, password }) {
  const cleanName = String(name ?? '').trim()
  const cleanEmail = String(email ?? '').trim().toLowerCase()
  const cleanPassword = String(password ?? '')
  if (cleanName.length < 2) throw new Error('Enter your name (at least 2 characters).')
  if (!EMAIL.test(cleanEmail)) throw new Error('Enter a valid email address.')
  if (cleanPassword.length < 8) throw new Error('Use a password with at least 8 characters.')
  const users = await ensureDemoUser()
  if (users.some((user) => user.email === cleanEmail)) throw new Error('An account with this email already exists.')
  const user = {
    id: newId(),
    name: cleanName,
    email: cleanEmail,
    passwordHash: await hashPassword(cleanPassword),
    demo: false,
    createdAt: new Date().toISOString(),
  }
  users.push(user)
  writeUsers(users)
  return saveAuth(user)
}
