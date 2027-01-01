import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'

const documentRecord = { id: 'doc-1', original_filename: 'vocabulary.csv', display_name: 'Vocabulary', file_type: 'csv', file_size: 120, processing_status: 'COMPLETED', extraction_warnings: [], error_message: null, created_at: '2027-01-01T00:00:00Z', updated_at: '2027-01-01T00:00:00Z' }

function mockDocumentApi({ uploadFailure = false } = {}) {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    if (url.endsWith('/documents') && (!init || init.method === 'GET')) return Promise.resolve(new Response(JSON.stringify([documentRecord]), { status: 200 }))
    if (url.endsWith('/documents/doc-1/content')) return Promise.resolve(new Response(JSON.stringify({ document: documentRecord, blocks: [{ id: 'block-1', block_type: 'TABLE', payload: { headers: ['Word', 'Meaning'], rows: [['学校', 'Trường học']] }, content: null, source_reference: { row: 1 }, warnings: [] }] }), { status: 200 }))
    if (url.endsWith('/documents/doc-1') && init?.method === 'PATCH') return Promise.resolve(new Response(JSON.stringify({ ...documentRecord, display_name: 'Renamed' }), { status: 200 }))
    if (url.endsWith('/documents/doc-1') && init?.method === 'DELETE') return Promise.resolve(new Response(null, { status: 204 }))
    if (url.endsWith('/documents/upload') && uploadFailure) return Promise.resolve(new Response(JSON.stringify({ detail: 'PDF content signature is invalid' }), { status: 400 }))
    return Promise.resolve(new Response(JSON.stringify({ status: 'ok', service: 'studyforge-api' }), { status: 200 }))
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('document management workflow', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('renders document metadata and processing status', async () => {
    mockDocumentApi()
    render(<MemoryRouter initialEntries={['/documents']}><App /></MemoryRouter>)
    expect(await screen.findByText('Vocabulary')).toBeInTheDocument()
    expect(screen.getByText('COMPLETED')).toBeInTheDocument()
  })

  it('shows structured table content in preview', async () => {
    mockDocumentApi()
    render(<MemoryRouter initialEntries={['/documents']}><App /></MemoryRouter>)
    await screen.findByText('Vocabulary')
    fireEvent.click(screen.getByRole('button', { name: 'Preview' }))
    expect(await screen.findByText('学校')).toBeInTheDocument()
    expect(screen.getByText('Trường học')).toBeInTheDocument()
  })

  it('shows backend upload validation errors', async () => {
    const fetchMock = mockDocumentApi({ uploadFailure: true })
    render(<MemoryRouter initialEntries={['/documents']}><App /></MemoryRouter>)
    await screen.findByText('Vocabulary')
    const input = document.querySelector('input[type="file"]') as HTMLInputElement
    fireEvent.change(input, { target: { files: [new File(['bad'], 'bad.pdf', { type: 'application/pdf' })] } })
    expect(await screen.findByText('PDF content signature is invalid')).toBeInTheDocument()
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/documents/upload'), expect.objectContaining({ method: 'POST', body: expect.any(FormData) })))
  })
})
