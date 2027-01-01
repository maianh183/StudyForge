import { afterEach, describe, expect, it, vi } from 'vitest'
import { getHealth, getProviderSettings } from './api'

describe('API client', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('returns parsed health data on success', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(new Response(JSON.stringify({ status: 'ok', service: 'studyforge-api' }), { status: 200 }))))
    await expect(getHealth()).resolves.toEqual({ status: 'ok', service: 'studyforge-api' })
  })

  it('throws a useful error on failed requests', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(new Response('', { status: 503 }))))
    await expect(getProviderSettings()).rejects.toThrow('Provider settings are unavailable')
  })
})
