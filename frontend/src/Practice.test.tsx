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

  it('renders all mandatory question types in the player', async () => {
    const types = ['SINGLE_CHOICE', 'MULTIPLE_CHOICE', 'TRUE_FALSE', 'SHORT_ANSWER', 'FILL_IN_THE_BLANK', 'NUMERICAL']
    const session = { id: 'session-1', quiz_id: 'quiz-1', mode: 'PRACTICE', state: 'IN_PROGRESS', feedback_policy: 'IMMEDIATE', started_at: new Date().toISOString(), questions: types.map((type, index) => ({ id: `sq-${index}`, position: index, question_id: `q-${index}`, question_type: type, prompt: `Prompt ${type}`, options: type.includes('CHOICE') ? [{ id: 'a', label: 'Option A' }, { id: 'b', label: 'Option B' }] : [], max_points: 1 })) }
    vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/quiz/definitions')) return Promise.resolve(new Response(JSON.stringify([{ id: 'quiz-1', title: 'Renderer quiz', description: 'All types', question_count: 6, randomize_questions: false, randomize_options: false, feedback_policy: 'IMMEDIATE', created_at: new Date().toISOString() }]), { status: 200 }))
      if (url.includes('/sessions') && url.endsWith('/submit')) return Promise.resolve(new Response(JSON.stringify({ session_id: 'session-1', earned_points: 0, max_points: 6, percentage: 0, correct_count: 0, incorrect_count: 0, unanswered_count: 6, pending_count: 0, is_final: true, score_status: 'FINAL', items: [] }), { status: 200 }))
      if (url.includes('/sessions')) return Promise.resolve(new Response(JSON.stringify(session), { status: 200 }))
      return Promise.resolve(new Response('{}', { status: 200 }))
    }))
    render(<MemoryRouter initialEntries={['/practice']}><App /></MemoryRouter>)
    await screen.findByText('Renderer quiz')
    fireEvent.click(screen.getByRole('button', { name: 'Start quiz' }))
    for (let index = 0; index < types.length; index += 1) {
      expect(await screen.findByText(types[index].replace(/_/g, ' '))).toBeInTheDocument()
      if (index < types.length - 1) fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    }
  })
})
