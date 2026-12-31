import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'

import { analyze, getAnalyzeErrorMessage } from './api.js'

const originalFetch = globalThis.fetch

afterEach(() => {
  globalThis.fetch = originalFetch
})

test('network failures are distinguished from server responses', async () => {
  globalThis.fetch = async () => {
    throw new TypeError('network down')
  }

  await assert.rejects(analyze('Build a website.'), (error) => {
    assert.equal(error.type, 'network')
    assert.equal(
      getAnalyzeErrorMessage(error),
      'Could not connect to the server. Check your connection and try again.',
    )
    return true
  })
})

test('request timeouts have their own error and message', async () => {
  globalThis.fetch = async () => {
    throw new DOMException('timeout', 'TimeoutError')
  }

  await assert.rejects(analyze('Build a website.'), (error) => {
    assert.equal(error.type, 'timeout')
    assert.match(getAnalyzeErrorMessage(error), /request timed out/i)
    return true
  })
})

test('HTTP errors preserve status and map known statuses safely', async () => {
  const expectedMessages = {
    500: /unexpected error/i,
    502: /analysis service could not process/i,
    504: /analysis took too long/i,
  }

  for (const [status, message] of Object.entries(expectedMessages)) {
    globalThis.fetch = async () => ({ ok: false, status: Number(status) })

    await assert.rejects(analyze('Build a website.'), (error) => {
      assert.equal(error.type, 'http')
      assert.equal(error.status, Number(status))
      assert.match(getAnalyzeErrorMessage(error), message)
      return true
    })
  }
})

test('malformed JSON gets an explicit response error', async () => {
  globalThis.fetch = async () => ({
    ok: true,
    json: async () => {
      throw new SyntaxError('invalid JSON')
    },
  })

  await assert.rejects(analyze('Build a website.'), (error) => {
    assert.equal(error.type, 'malformed-json')
    assert.match(getAnalyzeErrorMessage(error), /unreadable response/i)
    return true
  })
})

test('unexpected response structures are rejected before use', async () => {
  globalThis.fetch = async () => ({
    ok: true,
    json: async () => ({
      analysis_id: 'analysis-1',
      requirements: [{ id: 'r1', label: 'Website' }],
    }),
  })

  await assert.rejects(analyze('Build a website.'), (error) => {
    assert.equal(error.type, 'invalid-response')
    assert.match(getAnalyzeErrorMessage(error), /unexpected response/i)
    return true
  })
})

test('invalid optional requirement fields are rejected as a bad response', async () => {
  globalThis.fetch = async () => ({
    ok: true,
    json: async () => ({
      analysis_id: 'analysis-1',
      requirements: [
        { id: 'r1', label: 'Website', status: 'unclear', quote: 42 },
      ],
    }),
  })

  await assert.rejects(analyze('Build a website.'), (error) => {
    assert.equal(error.type, 'invalid-response')
    return true
  })
})
