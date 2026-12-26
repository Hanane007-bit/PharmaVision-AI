import test from 'node:test'
import assert from 'node:assert/strict'
import { loadMedications } from '../src/services/catalogue.js'

test('le catalogue transmet le jeton administrateur', async () => {
  const originalFetch = globalThis.fetch
  try {
    globalThis.fetch = async (url, options) => {
      assert.equal(url, '/api/medications?limit=1000')
      assert.equal(options.headers.Authorization, 'Bearer jeton-test')
      return { ok: true, status: 200, json: async () => [{ id: 1, name: 'Test' }] }
    }
    assert.deepEqual(await loadMedications('/api', 'jeton-test'), [{ id: 1, name: 'Test' }])
  } finally { globalThis.fetch = originalFetch }
})

test('le catalogue explique une session expirée ou un accès refusé', async () => {
  const originalFetch = globalThis.fetch
  try {
    globalThis.fetch = async () => ({ ok: false, status: 401 })
    await assert.rejects(loadMedications('/api', ''), /session a expiré/i)
    globalThis.fetch = async () => ({ ok: false, status: 403 })
    await assert.rejects(loadMedications('/api', 'jeton-test'), /administrateurs/i)
  } finally { globalThis.fetch = originalFetch }
})
