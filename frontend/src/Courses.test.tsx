import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { it, expect, vi, afterEach } from 'vitest'
import Courses from './Courses'
import AISettings from './AISettings'

const lesson = { title: 'Intro', sources: ['b'] }
const course = {
  id: 'a',
  title: 'Geometry',
  status: 'PROPOSED',
  documents: { doc: 'Notes' },
  objectives: [],
  chapters: [{ title: 'Shapes', lessons: [lesson] }],
  sources: [{ id: 'b', document: 'doc', text: 'Square' }],
  overlap: [],
  exercises: [],
  version: 1,
}
const doc = { id: 'doc', display_name: 'Notes', processing_status: 'COMPLETED' }
const reply = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status })
afterEach(() => {
  vi.unstubAllGlobals()
})

it('creates a proposal, edits its structure and reports validation errors', async () => {
  let submitted = ''
  let redundantRead = false
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      if (url.includes('/documents')) return reply([doc])
      if (init?.method === 'PUT') {
        submitted = String(init.body)
        return reply({ detail: 'Assign blocks first' }, 422)
      }
      if (url.endsWith('/courses/a')) redundantRead = true
      if (url.endsWith('/courses')) return reply(course)
      return reply([])
    }),
  )
  render(
    <MemoryRouter>
      <Courses />
    </MemoryRouter>,
  )
  await screen.findByText('No courses found.')
  fireEvent.click(screen.getByText('Create a course'))
  fireEvent.change(screen.getByLabelText('Course title'), { target: { value: 'Geometry' } })
  fireEvent.click(await screen.findByLabelText('Notes'))
  fireEvent.click(screen.getByText('Generate outline'))
  await screen.findByText('Add chapter')
  await waitFor(() => expect(screen.getByLabelText('Chapter 1')).toHaveValue('Shapes'))
  fireEvent.change(screen.getByLabelText('Chapter 1'), { target: { value: 'Angles' } })
  fireEvent.click(screen.getByText('Approve structure'))
  await screen.findByText(/Assign blocks first/)
  expect(redundantRead).toBe(false)
  expect(JSON.parse(submitted).chapters[0].title).toBe('Angles')
  expect(screen.getByText('Retry')).toBeInTheDocument()
})

it('navigates lessons, displays a running job, provenance and starts a shared quiz', async () => {
  const edition = {
    job: 'j',
    provider: 'mock',
    content: { objectives: ['Know this'], explanation: '$x^2$', summary: 'Done', sources: ['b'] },
  }
  const published = {
    ...course,
    status: 'APPROVED',
    chapters: [
      {
        id: 'ch',
        title: 'Numbers',
        lessons: [
          { ...lesson, id: 'one' },
          { ...lesson, id: 'two', title: 'Advanced', current: edition },
        ],
      },
    ],
    exercises: [
      {
        chapter: 'ch',
        id: 'q',
        status: 'APPROVED',
        links: ['b'],
        key_state: 'SOURCE',
        question: { prompt: 'Test?', origin: 'SOURCE_EXTRACTED', options: [] },
      },
    ],
  }
  const fetcher = vi.fn(async (url: string) => {
    if (url.endsWith('/courses/a')) return reply(published)
    if (url.endsWith('/ai/jobs')) return reply([{ id: 'j', status: 'RUNNING', stage: 'Requesting mock' }])
    if (url.endsWith('/quizzes')) return reply({ quiz_id: 'q' })
    if (url.endsWith('/sessions')) return reply({ id: 's' })
    return reply([])
  })
  vi.stubGlobal('fetch', fetcher)
  const { container } = render(
    <MemoryRouter initialEntries={['/courses?id=a']}>
      <Courses />
    </MemoryRouter>,
  )
  await screen.findByText(/Latest job · RUNNING/)
  fireEvent.click(await screen.findByText('Advanced · Ready'))
  expect(container.querySelector('.katex')).toBeTruthy()
  expect(screen.getByText('SOURCE_EXTRACTED', { selector: 'span' })).toBeInTheDocument()
  fireEvent.click(screen.getByText('Start chapter quiz'))
  await waitFor(() =>
    expect(fetcher.mock.calls.some(([url]) => url.endsWith('/quiz/definitions/q/sessions'))).toBe(true),
  )
})

it('shows actual usage, estimates and explicit test controls', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) =>
      url.endsWith('/usage')
        ? reply([
            {
              status: 'COMPLETED',
              model: 'selected',
              provider: 'gemini',
              total_tokens: 55,
              estimated_cost: 0.002,
            },
          ])
        : reply({
            primary_provider: 'mock',
            fallback_providers: [],
            enabled: [],
            models: {},
            rates: {},
            tasks: [],
            reserved: 0.002,
            requests: 1,
            providers: [{ provider: 'mock', operational: true }],
          }),
    ),
  )
  render(<AISettings />)
  expect(await screen.findByText(/55 tokens · Estimated USD 0.002/)).toBeInTheDocument()
  expect(screen.getByText('Test mock connection')).toBeInTheDocument()
})
