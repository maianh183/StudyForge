import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { startQuiz } from './api'
import type { StudyProps, Exercise } from './course'
import RichContent from './RichContent'
import { request, toggle } from './learning'

const kinds = [
  'SINGLE_CHOICE',
  'MULTIPLE_CHOICE',
  'TRUE_FALSE',
  'SHORT_ANSWER',
  'FILL_IN_THE_BLANK',
  'NUMERICAL',
  'ESSAY',
  'CODE_ANALYSIS',
  'CODE_WRITING',
]
const difficultyOptions = ['easy', 'medium', 'hard'].map((x) => <option key={x}>{x}</option>)
function Draft({
  item,
  decide,
}: {
  item: Exercise
  decide: (approve: boolean, question: Exercise['question']) => void
}) {
  const [q, set] = useState(item.question)
  const [spec, update] = useState(JSON.stringify(q.answer_spec))
  const [opts, options] = useState(JSON.stringify(q.options))
  const [error, warn] = useState('')
  function approve() {
    try {
      decide(true, { ...q, answer_spec: JSON.parse(spec), options: JSON.parse(opts) })
    } catch {
      warn('Check the JSON in options and key.')
    }
  }
  return (
    <section className="card">
      <span className="pill">{q.origin}</span> · {item.provider} {item.key_state} · {item.status}
      <RichContent text={q.prompt} sources={item.links} />
      {q.options.map((o) => (
        <div key={o.id}>
          {o.id} · {o.label}
        </div>
      ))}
      {item.status === 'DRAFT' && (
        <>
          {item.original_key && <p>Original key · {item.original_key}</p>}
          <details>
            <summary>Edit question and options</summary>
            <label>
              Prompt
              <textarea value={q.prompt} onChange={(e) => set({ ...q, prompt: e.target.value })} />
            </label>
            <label>
              Type
              <select value={q.question_type} onChange={(e) => set({ ...q, question_type: e.target.value })}>
                {kinds.map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label>
              Options JSON
              <textarea value={opts} onChange={(e) => options(e.target.value)} />
            </label>
            <label>
              Maximum points
              <input
                type="number"
                value={q.max_points}
                onChange={(e) => set({ ...q, max_points: Number(e.target.value) })}
              />
            </label>
            <label>
              Explanation
              <textarea value={q.explanation} onChange={(e) => set({ ...q, explanation: e.target.value })} />
            </label>
          </details>
          <label>
            Answer specification · {q.question_type}
            <textarea value={spec} onChange={(e) => update(e.target.value)} />
          </label>
          {item.key_state === 'MISSING' && (
            <small>
              Supply the missing key before approval. Short answer example · {'{"accepted_answers":["猫"]}'}
            </small>
          )}
          {error && <p role="alert">{error}</p>}
          <div className="v-actions">
            <button className="primary" onClick={approve}>
              Approve question
            </button>
            <button onClick={() => decide(false, q)}>Reject</button>
          </div>
        </>
      )}
    </section>
  )
}
export default function Exercises({ course, chapter, run, options }: StudyProps) {
  const navigate = useNavigate()
  const [types, choose] = useState<string[]>([])
  const [difficulty, level] = useState('')
  const [count, amount] = useState(1)
  const [origin, filter] = useState('')
  const [seconds, time] = useState('')
  const [mode, select] = useState<'PRACTICE' | 'ASSESSMENT'>('ASSESSMENT')
  const root = '/courses/' + course.id
  const scope = root + '/chapters/' + chapter.id
  const items = course.exercises.filter((x) => x.chapter === chapter.id && x.status !== 'REJECTED')
  function generate(regenerate: boolean) {
    run('Generating supplemental exercises', () =>
      request(scope + '/generate', {
        count,
        difficulty: difficulty || 'medium',
        types: types.length ? types : ['SHORT_ANSWER'],
        options: { ...options, regenerate },
      }),
    )
  }
  function start(final: boolean) {
    run('Starting quiz', async () => {
      const result = await request<{ quiz_id: string }>(root + '/quizzes', {
        count,
        types,
        difficulty: difficulty || null,
        origin: origin || null,
        chapter: final ? null : chapter.id,
        mode,
        seconds: seconds ? Number(seconds) : null,
      })
      const session = await startQuiz(result.quiz_id, mode)
      navigate('/practice?session=' + session.id + '&course=' + course.id)
      return course
    })
  }
  return (
    <section className="card">
      <h2>Chapter exercises</h2>
      <p>Check the source first. Supplement only when needed. Mock suggestions are synthetic.</p>
      <button onClick={() => run('Reading source questions', () => request(scope + '/extract', {}))}>
        Extract source exercises
      </button>
      <fieldset>
        <legend>Generation and quiz settings</legend>
        <label>
          Question count{' '}
          <input type="number" min={1} max={500} value={count} onChange={(e) => amount(Number(e.target.value))} />
        </label>
        <label>
          Difficulty{' '}
          <select value={difficulty} onChange={(e) => level(e.target.value)}>
            <option value="">Any · generate medium</option>
            {difficultyOptions}
          </select>
        </label>
        <p>
          Types · all approved by default. Generation cycles through selected types in selection order, up to 30.
          Default is short answer.
        </p>
        {kinds.map((t) => (
          <label key={t}>
            <input type="checkbox" checked={types.includes(t)} onChange={() => choose(toggle(types, t))} />
            {t.replace(/_/g, ' ')}
          </label>
        ))}
        <div className="v-actions">
          <button onClick={() => generate(false)}>Generate supplemental questions</button>
          <button
            onClick={() => {
              if (confirm('Replace unapproved supplemental drafts for this chapter?')) generate(true)
            }}
          >
            Regenerate supplements
          </button>
        </div>
      </fieldset>
      {items.map((x) => (
        <Draft
          key={x.id}
          item={x}
          decide={(approve, question) =>
            run('Reviewing question', () =>
              request(root + '/exercises/' + x.id, {
                approve,
                question: approve ? question : undefined,
                version: course.version,
              }),
            )
          }
        />
      ))}
      <h3>Quiz · {items.filter((x) => x.status === 'APPROVED').length} approved in this chapter</h3>
      <div className="v-fields">
        <label>
          Origin
          <select value={origin} onChange={(e) => filter(e.target.value)}>
            <option value="">Mixed · source first</option>
            <option>SOURCE_EXTRACTED</option>
            <option>AI_GENERATED</option>
          </select>
        </label>
        <label>
          Feedback mode
          <select value={mode} onChange={(e) => select(e.target.value as typeof mode)}>
            <option>ASSESSMENT</option>
            <option>PRACTICE</option>
          </select>
        </label>
        <label>
          Seconds (optional)
          <input type="number" min={1} value={seconds} onChange={(e) => time(e.target.value)} />
        </label>
      </div>
      <div className="v-actions">
        <button className="primary" onClick={() => start(false)}>
          Start chapter quiz
        </button>
        <button onClick={() => start(true)}>Start course final</button>
      </div>
    </section>
  )
}
