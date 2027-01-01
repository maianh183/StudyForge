const API_BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api'

export type DocumentStatus = 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'COMPLETED_WITH_WARNINGS' | 'FAILED'
export type StudyDocument = { id: string; original_filename: string; display_name: string; file_type: string; file_size: number; processing_status: DocumentStatus; extraction_warnings: string[]; error_message?: string | null; created_at: string; updated_at: string }
export type DocumentContent = { document: StudyDocument; blocks: Array<{ id: string; block_type: string; content?: string | null; payload?: Record<string, unknown> | null; source_reference?: Record<string, unknown> | null; warnings: string[] }> }

export async function getHealth(): Promise<{ status: string; service: string }> {
  const response = await fetch(`${API_BASE}/health`)
  if (!response.ok) throw new Error('Backend is unavailable')
  return response.json()
}

export async function getProviderSettings(): Promise<{ primary_provider: string; fallback_providers: string[]; allow_paid_fallback: boolean }> {
  const response = await fetch(`${API_BASE}/ai/settings`)
  if (!response.ok) throw new Error('Provider settings are unavailable')
  return response.json()
}

async function ensureOk(response: Response, fallback: string): Promise<void> {
  if (!response.ok) {
    let detail = fallback
    try { const body = await response.json() as { detail?: string }; detail = body.detail ?? detail } catch { /* response may not be JSON */ }
    throw new Error(detail)
  }
}

export async function listDocuments(search = ''): Promise<StudyDocument[]> {
  const response = await fetch(`${API_BASE}/documents${search ? `?search=${encodeURIComponent(search)}` : ''}`)
  await ensureOk(response, 'Documents are unavailable')
  return response.json()
}

export async function uploadDocuments(files: File[]): Promise<Array<{ document: StudyDocument; duplicate: boolean }>> {
  const body = new FormData()
  files.forEach((file) => body.append('files', file))
  const response = await fetch(`${API_BASE}/documents/upload`, { method: 'POST', body })
  await ensureOk(response, 'Document upload failed')
  return response.json()
}

export async function createPastedDocument(displayName: string, text: string): Promise<{ document: StudyDocument; duplicate: boolean }> {
  const response = await fetch(`${API_BASE}/documents/paste`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ display_name: displayName, text }) })
  await ensureOk(response, 'Pasted document creation failed')
  return response.json()
}

export async function getDocumentContent(id: string): Promise<DocumentContent> {
  const response = await fetch(`${API_BASE}/documents/${id}/content`)
  await ensureOk(response, 'Document preview is unavailable')
  return response.json()
}

export async function renameDocument(id: string, displayName: string): Promise<StudyDocument> {
  const response = await fetch(`${API_BASE}/documents/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ display_name: displayName }) })
  await ensureOk(response, 'Document rename failed')
  return response.json()
}

export async function retryDocument(id: string): Promise<StudyDocument> {
  const response = await fetch(`${API_BASE}/documents/${id}/retry`, { method: 'POST' })
  await ensureOk(response, 'Document retry failed')
  return response.json()
}

export async function deleteDocument(id: string): Promise<void> {
  const response = await fetch(`${API_BASE}/documents/${id}`, { method: 'DELETE' })
  await ensureOk(response, 'Document deletion failed')
}
