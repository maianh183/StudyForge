export const API_BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api'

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

export async function listDocuments(search = '', skip = 0): Promise<StudyDocument[]> {
  const response = await fetch(`${API_BASE}/documents${skip || search ? `?skip=${skip}&search=${encodeURIComponent(search)}` : ''}`)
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

export type Quiz = { id: string; title: string; description?: string | null; question_count: number; randomize_questions: boolean; randomize_options: boolean; time_limit_seconds?: number | null; feedback_policy: 'IMMEDIATE' | 'AFTER_SUBMISSION'; created_at: string }
export type QuizQuestion = { id: string; position: number; question_id: string; question_type: string; prompt: string; options: Array<{ id: string; label: string }>; answer?: unknown; max_points: number; feedback_correct_answer?: unknown; feedback_status?: string | null; feedback_explanation?: string | null }
export type QuizSession = { id: string; quiz_id: string; mode: 'PRACTICE' | 'ASSESSMENT'; state: string; feedback_policy: string; questions: QuizQuestion[]; started_at: string; deadline_at?: string | null; remaining_seconds?: number | null; submitted_at?: string | null }
export type QuizResult = { session_id: string; earned_points: number; max_points: number; percentage?: number | null; correct_count: number; incorrect_count: number; unanswered_count: number; pending_count: number; is_final: boolean; score_status: string; items: Array<{ session_question_id: string; status: string; earned_points: number; max_points: number; answer?: unknown; correct_answer?: unknown; source?: Record<string,unknown>|null; explanation?: string | null }> }

export async function listQuizzes(): Promise<Quiz[]> {
  const response = await fetch(`${API_BASE}/quiz/definitions`)
  await ensureOk(response, 'Quizzes are unavailable')
  return response.json()
}

export async function createSyntheticQuiz(): Promise<Quiz> {
  const response = await fetch(`${API_BASE}/quiz/synthetic`, { method: 'POST' })
  await ensureOk(response, 'Synthetic quiz creation failed')
  return response.json()
}

export async function startQuiz(quizId: string, mode: 'PRACTICE' | 'ASSESSMENT' = 'PRACTICE'): Promise<QuizSession> {
  const response = await fetch(`${API_BASE}/quiz/definitions/${quizId}/sessions`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode }) })
  await ensureOk(response, 'Quiz could not be started')
  return response.json()
}

export async function getQuizSession(id: string): Promise<QuizSession> {
  const response = await fetch(`${API_BASE}/quiz/sessions/${id}`)
  await ensureOk(response, 'Quiz session is unavailable')
  return response.json()
}

export async function answerQuiz(sessionId: string, sessionQuestionId: string, answer: unknown): Promise<QuizSession> {
  const response = await fetch(`${API_BASE}/quiz/sessions/${sessionId}/answers`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session_question_id: sessionQuestionId, answer }) })
  await ensureOk(response, 'Answer could not be saved')
  return response.json()
}

export async function submitQuiz(sessionId: string): Promise<QuizResult> {
  const response = await fetch(`${API_BASE}/quiz/sessions/${sessionId}/submit`, { method: 'POST' })
  await ensureOk(response, 'Quiz submission failed')
  return response.json()
}

export async function getQuizResults(sessionId: string): Promise<QuizResult> {
  const response = await fetch(`${API_BASE}/quiz/sessions/${sessionId}/results`)
  await ensureOk(response, 'Results are unavailable')
  return response.json()
}

export async function retakeQuiz(sessionId: string): Promise<QuizSession> {
  const response = await fetch(`${API_BASE}/quiz/sessions/${sessionId}/retake`, { method: 'POST' })
  await ensureOk(response, 'Quiz retake failed')
  return response.json()
}
