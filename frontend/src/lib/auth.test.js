import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'
import { DEMO_CREDENTIALS, loadAuth, signIn, signOut, signUp } from './auth.js'

const USERS_KEY = 'briefready:users:v1'

function memoryStorage() {
  const values = new Map()
  return {
    getItem: (key) => (values.has(key) ? values.get(key) : null),
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: (key) => values.delete(key),
  }
}

beforeEach(() => {
  globalThis.window = { localStorage: memoryStorage() }
  signOut()
})

test('the demo account signs in with the prefilled credentials', async () => {
  const user = await signIn(DEMO_CREDENTIALS.email, DEMO_CREDENTIALS.password)
  assert.equal(user.email, DEMO_CREDENTIALS.email)
  assert.equal(user.demo, true)
  assert.deepEqual(loadAuth(), user)
})

test('a wrong password is rejected without creating a session', async () => {
  await assert.rejects(() => signIn(DEMO_CREDENTIALS.email, 'not-the-password'), /incorrect/i)
  assert.equal(loadAuth(), null)
})

test('sign up creates an account, stores a hash and allows signing in', async () => {
  const created = await signUp({ name: 'Asha Rao', email: 'ASHA@example.com', password: 'briefpass123' })
  assert.equal(created.email, 'asha@example.com')
  assert.equal(created.demo, false)
  assert.equal(loadAuth().email, 'asha@example.com')

  const users = JSON.parse(globalThis.window.localStorage.getItem(USERS_KEY))
  const stored = users.find((user) => user.email === 'asha@example.com')
  assert.ok(stored.passwordHash)
  assert.notEqual(stored.passwordHash, 'briefpass123')

  signOut()
  const again = await signIn('asha@example.com', 'briefpass123')
  assert.equal(again.name, 'Asha Rao')
})

test('sign up validates names, emails, passwords and duplicate accounts', async () => {
  await assert.rejects(() => signUp({ name: 'A', email: 'a@example.com', password: 'briefpass123' }), /name/i)
  await assert.rejects(() => signUp({ name: 'Asha Rao', email: 'not-an-email', password: 'briefpass123' }), /valid email/i)
  await assert.rejects(() => signUp({ name: 'Asha Rao', email: 'asha@example.com', password: 'short' }), /8 characters/i)
  await signUp({ name: 'Asha Rao', email: 'asha@example.com', password: 'briefpass123' })
  await assert.rejects(() => signUp({ name: 'Asha Rao', email: 'asha@example.com', password: 'briefpass456' }), /already exists/i)
})

test('signing out clears only the active session', async () => {
  await signUp({ name: 'Asha Rao', email: 'asha@example.com', password: 'briefpass123' })
  signOut()
  assert.equal(loadAuth(), null)
  const users = JSON.parse(globalThis.window.localStorage.getItem(USERS_KEY))
  assert.ok(users.some((user) => user.email === 'asha@example.com'))
})
