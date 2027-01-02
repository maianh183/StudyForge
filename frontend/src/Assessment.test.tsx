import { render, fireEvent, screen, waitFor } from '@testing-library/react'
import { it, expect, vi } from 'vitest'
import { Assessment } from './Assessment'
it('keeps proposed scores pending until the reviewer accepts', async () => {
  const refresh = vi.fn(async () => {})
  const fetcher = vi.fn(
    async (input: string) =>
      new Response(
        JSON.stringify(
          input.endsWith('propose')
            ? [{ id: 1, provider: 'mock', status: 'PROPOSED', points: 1, explanation: 'Evidence' }]
            : [],
        ),
      ),
  )
  vi.stubGlobal('fetch', fetcher)
  render(<Assessment id="x" max={2} pending refresh={refresh} />)
  fireEvent.click(screen.getByText('Request AI suggestion'))
  await screen.findByText('Evidence')
  expect(fetcher.mock.calls.some(([url]) => url.endsWith('/grade'))).toBe(false)
  fireEvent.click(screen.getByText('Accept proposal'))
  await waitFor(() => expect(refresh).toHaveBeenCalledTimes(2))
  vi.unstubAllGlobals()
})
