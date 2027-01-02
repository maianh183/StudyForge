import type { Consent } from './learning'
export type Block = { id: string; kind: string; text: string; document: string }
export type Lesson = { id?: string; title: string; sources: string[]; complete?: boolean }
export type Chapter = { id?: string; title: string; lessons: Lesson[] }
export type Card = {
  id: string
  title: string
  description: string
  chapter_count: number
  lesson_count: number
  completed: number
  documents: Record<string, string>
  status: string
}
export type Course = Card & {
  version: number
  provider: string
  objectives: string[]
  chapters: Chapter[]
  sources: Block[]
  overlap: string[]
}
export type Action = (label: string, fn: () => Promise<Course>) => void
export type StudyProps = { course: Course; chapter: Chapter; run: Action; options: Consent }
