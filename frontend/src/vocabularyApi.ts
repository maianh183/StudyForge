import { API_BASE } from './api'

export type Meta = { name: string; description: string; source_language: string; meaning_language: string }
export type Collection = Meta & { id: string; updated_at: string; count: number; groups: string[]; attempts: number; correct: number }
export type Entry = {
  word: string
  readings: string[]
  meanings: string[]
  group: string
  tags: string[]
  notes: string
  example: string
  source_language: string
  meaning_language: string
}
export type Row = Entry & {
  id: string
  source?: { document_id: string; row: number; reference: Record<string, unknown>; original: string[] }
}
export type Detail = Collection & { entries: Row[] }
export const directions = {
  WORD_TO_READING: 'Word → Reading',
  WORD_TO_MEANING: 'Word → Meaning',
  READING_TO_WORD: 'Reading → Word',
  MEANING_TO_WORD: 'Meaning → Word',
}
export type Direction = keyof typeof directions
export type Stat = {
  entry_id: string
  direction: Direction
  attempts: number
  correct: number
  incorrect: number
  weak: boolean
  recent: boolean
}
export type Table = {
  id: string
  rows: string[][]
  header: number | null
  columns: Record<string, number>
  source: Record<string, unknown>
  width: number
}
export type Preview = {
  rows: { index: number; entry: Partial<Entry>; issues: string[]; original: string[] }[]
  warnings: string[]
  columns: Record<string, number>
}
export type Availability = { eligible: number; count: number; warnings: string[] }

export async function vocab<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(API_BASE + '/vocabulary/' + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: JSON.stringify(body),
  })
  const data = await response.json()
  if (!response.ok)
    throw new Error(typeof data.detail === 'string' ? data.detail : (data.detail?.[0]?.msg ?? 'Request failed'))
  return data
}
