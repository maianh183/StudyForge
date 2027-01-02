import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'

describe('shared quiz practice', () => {
  beforeEach(() => {
    let seeded = false
    vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      if (url.endsWith('/quiz/definitions') && !init) return Promise.resolve(new Response(JSON.stringify(seeded ? [{ id: 'quiz-1', title: 'Synthetic Practice Set', description: 'Synthetic questions', question_count: 6, randomize_questions: false, randomize_options: false, feedback_policy: 'IMMEDIATE', created_at: new Date().toISOString() }] : []), { status: 200 }))
      if (url.endsWith('/quiz/synthetic')) { seeded = true; return Promise.resolve(new Response(JSON.stringify({ id: 'quiz-1', title: 'Synthetic Practice Set', description: 'Synthetic questions', question_count: 6, randomize_questions: false, randomize_options: false, feedback_policy: 'IMMEDIATE', created_at: new Date().toISOString() }), { status: 200 })) }
      return Promise.resolve(new Response(JSON.stringify({ primary_provider: 'mock', fallback_providers: [], allow_paid_fallback: false }), { status: 200 }))
    }))
  })

  it('loads a clearly labeled synthetic quiz set', async () => {
    render(<MemoryRouter initialEntries={['/practice']}><App /></MemoryRouter>)
    expect(await screen.findByText('No quizzes yet')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Load synthetic practice set/i }))
    await waitFor(() => expect(screen.getByText('Synthetic Practice Set')).toBeInTheDocument())
    expect(screen.getByText('6 questions')).toBeInTheDocument()
  })
})
