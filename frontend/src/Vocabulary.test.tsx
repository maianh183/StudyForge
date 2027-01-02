import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { it, expect, vi, afterEach } from 'vitest'
import App from './App'

const item = {
  id: 'c',
  name: 'Lesson one',
  description: 'Study',
  source_language: 'Japanese',
  meaning_language: 'Vietnamese',
  count: 1,
  groups: [],
  attempts: 1,
  correct: 0,
}
const row = {
  id: 'e',
  word: '学校',
  readings: ['がっこう'],
  meanings: ['Trường học'],
  example: '',
  group: '',
  tags: [],
  notes: '',
  source_language: '',
  meaning_language: '',
}
const session = {
  id: 's',
  state: 'IN_PROGRESS',
  mode: 'ASSESSMENT',
  questions: [
    { id: 'q', prompt: 'Give the meaning — 学校', question_type: 'SHORT_ANSWER', options: [], answer: 'previous' },
  ],
}
function setup(route = '/vocabulary') {
  const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    const response = (data: unknown) => Response.json(data)
    if (url.includes('/collections?')) return response([item])
    if (url.endsWith('/collections/c')) return response({ ...item, entries: [row] })
    if (url.endsWith('/mastery'))
      return response([
        { entry_id: 'e', direction: 'WORD_TO_MEANING', correct: 0, incorrect: 1, attempts: 1, weak: true },
      ])
    if (url.endsWith('/collections') || url.endsWith('/import')) return response(item)
    if (url.endsWith('/entries/e')) return response(row)
    if (url.endsWith('/documents')) return response([{ id: 'd', display_name: 'Spreadsheet' }])
    if (url.endsWith('/tables'))
      return response({
        warnings: ['Verify columns'],
        tables: [
          {
            id: 't',
            width: 2,
            header: 0,
            rows: [
              ['Term', 'Translation'],
              ['学校', ''],
            ],
            columns: { word: 0 },
          },
        ],
      })
    if (url.endsWith('/preview'))
      return response({
        warnings: [],
        rows: [{ index: 1, issues: ['Missing meanings'], entry: { word: '学校' }, original: ['学校', ''] }],
      })
    if (url.endsWith('/eligible')) return response({ eligible: 1, count: 1, warnings: ['Typing fallback'] })
    if (url.endsWith('/quizzes')) return response({ quiz_id: 'a' })
    if (url.endsWith('/sessions') || url.endsWith('/sessions/s')) return response(session)
    if (url.endsWith('/answers'))
      return response({
        ...session,
        questions: [{ ...session.questions[0], answer: JSON.parse(String(init?.body)).answer }],
      })
    if (url.endsWith('/submit'))
      return response({
        is_final: true,
        percentage: 100,
        correct_count: 1,
        earned_points: 1,
        max_points: 1,
        items: [
          { session_question_id: 'q', answer: 'Trường học', correct_answer: ['Trường học'], status: 'CORRECT' },
        ],
      })
    throw Error(url)
  })
  vi.stubGlobal('fetch', fetcher)
  render(
    <MemoryRouter initialEntries={[route]}>
      <App />
    </MemoryRouter>,
  )
  return fetcher
}
const click = async (name: string) => fireEvent.click(await screen.findByRole('button', { name }))
const change = (name: string, value: string) =>
  fireEvent.change(screen.getByLabelText(name), { target: { value } })
afterEach(() => vi.unstubAllGlobals())

it('selects a document and table, maps a column, retains a correction on back and imports selected rows', async () => {
  const calls = setup()
  await click('Import vocabulary')
  await screen.findByText('Spreadsheet')
  fireEvent.change(screen.getByRole('combobox', { name: 'Source document' }), { target: { value: 'd' } })
  await screen.findByText('Verify columns')
  expect(screen.getByRole('combobox', { name: 'Source table' })).toHaveValue('t')
  fireEvent.change(screen.getByRole('combobox', { name: 'Meanings' }), { target: { value: '1' } })
  await click('Preview entries')
  await screen.findByText('Missing meanings')
  expect(calls.mock.calls.some(([, init]) => init?.body?.toString().includes('"meanings":1'))).toBe(true)
  change('Meanings', 'Trường học')
  fireEvent.click(screen.getByRole('checkbox', { name: 'Row 2' }))
  await click('Back to mapping')
  await click('Preview entries')
  expect(await screen.findByDisplayValue('Trường học')).toBeInTheDocument()
  await click('Import 1 entry')
  await screen.findByText('Practice settings')
  expect(
    calls.mock.calls.some(
      ([url, init]) => String(url).endsWith('/import') && init?.body?.toString().includes('Trường học'),
    ),
  ).toBe(true)
})

it('creates a collection and updates an entry with alternate meanings', async () => {
  const calls = setup()
  await screen.findByText('Lesson one')
  await click('New collection')
  change('Collection name', 'Lesson one')
  await click('Create collection')
  await click('Edit')
  change('Meanings', 'Trường học|school')
  await click('Save entry')
  await waitFor(() =>
    expect(
      calls.mock.calls.some(
        ([, init]) => init?.method === 'PUT' && JSON.parse(String(init.body)).meanings.length === 2,
      ),
    ).toBe(true),
  )
})

it('filters incorrect directions, previews eligibility and resumes the shared player', async () => {
  const calls = setup()
  await click('Open collection')
  expect(await screen.findByText(/Word → Meaning 0\/1/)).toBeInTheDocument()
  await click('Review incorrect')
  fireEvent.change(screen.getByRole('combobox', { name: 'Format' }), { target: { value: 'typing' } })
  await screen.findByText('1 eligible questions')
  await screen.findByText('Typing fallback')
  await click('Start review')
  expect(await screen.findByDisplayValue('previous')).toBeInTheDocument()
  expect(
    calls.mock.calls.some(
      ([url, init]) => String(url).endsWith('/quizzes') && JSON.parse(String(init?.body)).review === 'incorrect',
    ),
  ).toBe(true)
  change('Your answer', 'Trường học')
  await click('Submit quiz')
  await click('Confirm submission')
  expect(await screen.findByText('100%')).toBeInTheDocument()
  expect(screen.getByText('Accepted · Trường học')).toBeInTheDocument()
})

it.each([true, false])('shows loading then empty or failure, success=%s', async (success) => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      success ? Response.json([]) : Response.json({ detail: 'Library unavailable' }, { status: 503 }),
    ),
  )
  render(
    <MemoryRouter initialEntries={['/vocabulary']}>
      <App />
    </MemoryRouter>,
  )
  expect(screen.getByRole('status')).toHaveTextContent('Loading collections')
  expect(
    await screen.findByText(success ? 'No vocabulary collections yet' : 'Library unavailable'),
  ).toBeInTheDocument()
})
