import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { request, type Consent } from './learning'
import { Sharing } from './AISettings'
import RichContent from './RichContent'

type RecordEntry = {
  id: number
  points: number
  status: string
  rubric: string
  feedback?: string
  provider?: string
  model?: string
  criteria?: string[]
  strengths?: string
  errors?: string
  uncertainty?: string
  explanation?: string
}

export function Pending() {
  const [items, set] = useState<{ session: string; id: string; prompt: string }[]>()
  const [error, warn] = useState('')
  useEffect(() => {
    request<NonNullable<typeof items>>('/quiz/reviews')
      .then(set)
      .catch((e) => warn(e.message))
  }, [])
  return (
    <main className="page courses">
      <div className="eyebrow">Assessment review</div>
      <h1>Pending responses</h1>
      {error ||
        (!items
          ? 'Loading…'
          : !items.length
            ? 'No pending responses.'
            : items.map((x) => (
                <article key={x.id} className="card">
                  <RichContent text={x.prompt} />
                  <Link to={'/practice?session=' + x.session}>Review submission</Link>
                </article>
              )))}
    </main>
  )
}

export function Assessment({
  id,
  max,
  pending,
  refresh,
}: {
  id: string
  max: number
  pending: boolean
  refresh: () => Promise<void>
}) {
  const path = '/quiz/reviews/' + id
  const [rows, set] = useState<RecordEntry[]>([])
  const [busy, working] = useState(false)
  const [error, say] = useState('')
  const [options, consent] = useState<Consent>({ authorize: [] })
  const [points, score] = useState('')
  const [feedback, note] = useState('')
  const [rubric, criteria] = useState('')
  const [proposal, setProposalId] = useState<number>()
  const latest = rows[0]
  useEffect(() => {
    request<RecordEntry[]>(path)
      .then(set)
      .catch((e) => say(e.message))
  }, [path])
  async function act(action: string, body: object) {
    working(true)
    say('')
    try {
      set(await request<RecordEntry[]>(path + '/' + action, body))
      await refresh()
    } catch (e) {
      say(String(e))
    } finally {
      working(false)
    }
  }
  return (
    <div className="vocabulary courses">
      {latest && (
        <>
          <h3>
            {latest.status} · {latest.points} / {max}
          </h3>
          {latest.provider && (
            <p>
              AI assistance · {latest.provider} · {latest.model}
            </p>
          )}
          {latest.status === 'PROPOSED' && (
            <section className="card">
              <p>Suggested only · human review required. No submitted code is executed.</p>
              {latest.criteria?.map((t, i) => (
                <RichContent key={i} text={t} />
              ))}
              <RichContent
                text={
                  '**Strengths** ' +
                  latest.strengths +
                  '\n\n**Missing concepts** ' +
                  latest.errors +
                  '\n\n' +
                  latest.explanation +
                  '\n\n' +
                  latest.uncertainty
                }
              />
              <div className="v-actions">
                <button
                  disabled={busy}
                  onClick={() =>
                    void act('grade', {
                      points: latest.points,
                      feedback: latest.explanation,
                      proposal: latest.id,
                      rubric: latest.rubric,
                    })
                  }
                >
                  Accept proposal
                </button>
                <button
                  onClick={() => {
                    setProposalId(latest.id)
                    score(String(latest.points))
                    criteria(latest.rubric)
                    note(latest.explanation || '')
                  }}
                >
                  Correct proposal
                </button>
              </div>
            </section>
          )}
          {latest.feedback && <RichContent text={latest.feedback} />}
        </>
      )}
      {busy && <p role="status">Saving review…</p>}
      {error && <p role="alert">{error}</p>}
      <details open={pending}>
        <summary>Manual review · up to {max} points</summary>
        <fieldset disabled={busy}>
          <label>
            Rubric
            <textarea value={rubric} onChange={(e) => criteria(e.target.value)} />
          </label>
          {pending && (
            <>
              <Sharing value={options} onChange={consent} />
              <button onClick={() => void act('propose', { options, rubric })}>Request AI suggestion</button>
            </>
          )}
          <label>
            Earned points{' '}
            <input
              type="number"
              step="any"
              min={0}
              max={max}
              value={points}
              onChange={(e) => score(e.target.value)}
            />
          </label>
          <label>
            Review feedback
            <textarea aria-label="Review feedback" value={feedback} onChange={(e) => note(e.target.value)} />
          </label>
          <button
            className="primary"
            disabled={!points || Number(points) > max || Number(points) < 0}
            onClick={() => void act('grade', { points: Number(points), feedback, rubric, proposal })}
          >
            Save grade
          </button>
        </fieldset>
      </details>
      {rows.length > 1 && (
        <details>
          <summary>Review history</summary>
          {rows.map((r) => (
            <p key={r.id}>
              {r.status} · {r.provider} {r.points} · {r.rubric} · {r.feedback || r.explanation}
            </p>
          ))}
        </details>
      )}
    </div>
  )
}
