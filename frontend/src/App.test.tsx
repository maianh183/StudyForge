import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'

describe('application shell', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/health')) return Promise.resolve(new Response(JSON.stringify({ status: 'ok', service: 'studyforge-api' }), { status: 200 }))
      if (url.includes('/documents')) return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }))
      return Promise.resolve(new Response(JSON.stringify({ primary_provider: 'mock', fallback_providers: [], allow_paid_fallback: false }), { status: 200 }))
    }))
  })

  it('renders the dashboard and primary navigation', async () => {
    render(<MemoryRouter><App /></MemoryRouter>)
    expect(screen.getByText('StudyForge')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Documents/i })).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('Backend connected')).toBeInTheDocument())
  })

  it('navigates through the primary navigation', async () => {
    render(<MemoryRouter><App /></MemoryRouter>)
    fireEvent.click(screen.getByRole('link', { name: /Documents/i }))
    expect(await screen.findByText('Your document library is empty')).toBeInTheDocument()
  })

  it('renders provider settings from the API', async () => {
    render(<MemoryRouter initialEntries={['/settings']}><App /></MemoryRouter>)
    expect(await screen.findByText('mock')).toBeInTheDocument()
    expect(screen.getByText('Paid fallback off')).toBeInTheDocument()
  })
})
