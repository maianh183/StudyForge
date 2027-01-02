import type { Consent } from './learning'
export type Block = { id: string; kind: string; text: string; document: string }
export type Lesson = {
  id?: string
  title: string
  sources: string[]
  complete?: boolean
  current?: Edition
  draft?: Edition
  history?: Edition[]
}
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
  exercises: Exercise[]
  version: number
  provider: string
  objectives: string[]
  chapters: Chapter[]
  sources: Block[]
  overlap: string[]
}
export type Action = (label: string, fn: () => Promise<Course>) => void
export type StudyProps = { course: Course; chapter: Chapter; run: Action; options: Consent }

export type Content = {
  objectives: string[]
  prerequisites: string
  explanation: string
  definitions: string
  examples: string
  supplemental: string
  limitations: string
  summary: string
  sources: string[]
}
export type Edition = { content: Content; provider: string; model: string; job: string; edited: boolean }

export type Exercise = {
  chapter: string
  id: string
  key_state: string
  status: string
  provider?: string
  original_key?: string
  links: string[]
  question: {
    question_type: string
    prompt: string
    origin: string
    options: { id: string; label: string }[]
    answer_spec: object
    explanation: string
    max_points: number
  }
}
