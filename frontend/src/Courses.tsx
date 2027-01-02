import Exercises from './Exercises'
import Lessons from './Lessons'
import { useState, useEffect } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import { listDocuments, type StudyDocument } from './api'
import { request, toggle, type Consent, type Usage } from './learning'
import { Sharing } from './AISettings'
import Outline from './Outline'
import type { Course, Card, Action } from './course'
import './course.css'

type Job = { id: string; status: string; stage: string; task_category: string; error_category?: string }
export function Activity({ busy }: { busy: string }) {
  const [jobs, set] = useState<Job[]>([])
  const [usage, show] = useState<Usage>()
  useEffect(() => {
    let active = true
    const refresh = () => {
      request<Job[]>('/ai/jobs')
        .then((rows) => {
          if (active && Array.isArray(rows)) set(rows)
        })
        .catch(() => {})
      request<Usage[]>('/ai/usage')
        .then((rows) => {
          if (active) show(rows[0])
        })
        .catch(() => {})
    }
    refresh()
    const timer = busy ? setInterval(refresh, 1200) : undefined
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [busy])
  return (
    <div aria-live="polite">
      {busy && <p>{busy}…</p>}
      {jobs.length > 0 && (
        <details open={!!busy}>
          <summary>
            Latest job · {jobs[0].status} · {jobs[0].stage}
          </summary>
          {usage && (
            <small>
              {usage.provider} · {usage.total_tokens ?? 'Unknown'} tokens ·{' '}
              {usage.estimated_cost == null ? 'Cost unknown' : 'Estimated USD ' + usage.estimated_cost}
            </small>
          )}
          {jobs.slice(0, 5).map((j) => (
            <p key={j.id}>
              {j.task_category} · {j.status} · {j.error_category || j.stage}{' '}
              {['RUNNING', 'PENDING'].includes(j.status) && (
                <button onClick={() => void request('/ai/jobs/' + j.id + '/cancel', {}).finally(() => set([]))}>
                  Cancel
                </button>
              )}
            </p>
          ))}
        </details>
      )}
    </div>
  )
}

export default function Courses() {
  const [params, navigate] = useSearchParams()
  const id = params.get('id')
  const [cards, library] = useState<Card[]>([])
  const [search, find] = useState('')
  const [docs, documents] = useState<StudyDocument[]>([])
  const [selected, select] = useState<string[]>([])
  const [title, name] = useState('')
  const [description, describe] = useState('')
  const [goals, objectives] = useState('')
  const [options, consent] = useState<Consent>({ authorize: [] })
  const [draft, set] = useState<Course>()
  const [index, chapter] = useState(0)
  const [busy, working] = useState('')
  const [error, warn] = useState('')
  const [retry, retryWith] = useState<() => void>()
  useEffect(() => {
    let active = true
    const report = (e: Error) => {
      if (active) warn(e.message)
    }
    // A create response already contains the editable outline. Fetching it again
    // could overwrite edits made while a slower GET is still in flight.
    if (id && draft?.id === id) return
    if (id)
      request<Course>('/courses/' + id)
        .then((c) => {
          if (active) set(c)
        })
        .catch(report)
    else {
      request<Card[]>('/courses?search=' + encodeURIComponent(search))
        .then((items) => {
          if (active) library(items)
        })
        .catch(report)
      listDocuments()
        .then((rows) => {
          if (active) documents(rows.filter((x) => x.processing_status.startsWith('COMPLETED')))
        })
        .catch(report)
    }
    return () => {
      active = false
    }
  }, [id, search, draft?.id])
  const run: Action = async (label, fn) => {
    working(label)
    warn('')
    retryWith(undefined)
    try {
      const c = await fn()
      set(c)
      if (id !== c.id) {
        chapter(0)
        navigate({ id: c.id })
      }
    } catch (e) {
      warn(String(e))
      retryWith(() => () => run(label, fn))
    } finally {
      working('')
    }
  }
  function save(approve: boolean) {
    if (!draft) return
    const { title, description, objectives, version, chapters, status } = draft
    run('Saving course', () =>
      request(
        '/courses/' + id,
        {
          title,
          description,
          objectives,
          version,
          chapters: status === 'PROPOSED' ? chapters : undefined,
          approve,
        },
        'PUT',
      ),
    )
  }
  const c = draft?.id === id ? draft : undefined
  const ch = c?.chapters[index] ?? c?.chapters[0]
  return (
    <main className="page vocabulary courses">
      <div className="eyebrow">Structured learning</div>
      <h1>{c?.title || 'Courses'}</h1>
      {id && (
        <Link
          to="/courses"
          onClick={() => {
            warn('')
            set(undefined)
            chapter(0)
            consent({ authorize: [] })
          }}
        >
          All courses
        </Link>
      )}
      <Activity busy={busy} />
      {error && (
        <div role="alert">
          {error} {retry && <button onClick={retry}>Retry</button>}
        </div>
      )}
      <fieldset disabled={!!busy} className="workspace">
        <Sharing
          value={options}
          onChange={(next) => {
            consent(next)
            retryWith(undefined)
          }}
        />
        {!id ? (
          <>
            <details className="card">
              <summary>Create a course</summary>
              <div className="v-fields">
                <label>
                  Course title
                  <input value={title} onChange={(e) => name(e.target.value)} />
                </label>
                <label>
                  Description
                  <input value={description} onChange={(e) => describe(e.target.value)} />
                </label>
                <label>
                  Learning objectives (one per line)
                  <textarea value={goals} onChange={(e) => objectives(e.target.value)} />
                </label>
              </div>
              {docs.length === 0 ? (
                <Link to="/documents">Add processed documents</Link>
              ) : (
                <fieldset>
                  <legend>Source documents</legend>
                  {docs.map((doc) => (
                    <label key={doc.id}>
                      <input
                        type="checkbox"
                        checked={selected.includes(doc.id)}
                        onChange={() => select(toggle(selected, doc.id))}
                      />
                      {doc.display_name}
                    </label>
                  ))}
                </fieldset>
              )}
              <button
                disabled={!selected.length || !title.trim()}
                className="primary"
                onClick={() =>
                  run('Planning chapters', () =>
                    request('/courses', {
                      title,
                      description,
                      objectives: goals.split('\n').filter(Boolean),
                      documents: selected,
                      options,
                    }),
                  )
                }
              >
                Generate outline
              </button>
            </details>
            <input
              aria-label="Search courses"
              placeholder="Search courses"
              value={search}
              onChange={(e) => find(e.target.value)}
            />
            {!cards.length && <p>No courses found.</p>}
            {cards.map((card) => (
              <article key={card.id} className="card">
                <small>
                  {card.status} · {card.chapter_count} chapters · {card.completed} / {card.lesson_count} lessons
                  complete
                </small>
                <h2>{card.title}</h2>
                <p>{card.description}</p>
                <p>{Object.values(card.documents).join(' · ')}</p>
                <div className="v-actions">
                  <Link to={'/courses?id=' + card.id}>Open and edit</Link>
                  <button
                    onClick={() => {
                      if (
                        confirm(
                          'Delete this course and archive its quizzes? Questions and historical results remain.',
                        )
                      )
                        request('/courses/' + card.id, undefined, 'DELETE')
                          .then(() => library(cards.filter((x) => x.id !== card.id)))
                          .catch((e) => warn(e.message))
                    }}
                  >
                    Delete
                  </button>
                </div>
              </article>
            ))}
          </>
        ) : c && ch ? (
          <>
            <details className="card">
              <summary>Edit course details</summary>
              <label>
                Title <input value={c.title} onChange={(e) => set({ ...c, title: e.target.value })} />
              </label>
              <label>
                Description
                <textarea value={c.description} onChange={(e) => set({ ...c, description: e.target.value })} />
              </label>
              <label>
                Objectives
                <textarea
                  value={c.objectives.join('\n')}
                  onChange={(e) => set({ ...c, objectives: e.target.value.split('\n') })}
                />
              </label>
              <button onClick={() => save(false)}>Save course</button>
            </details>
            {c.status === 'PROPOSED' ? (
              <>
                <Outline value={c} set={set} />
                <div className="v-actions">
                  <button onClick={() => save(false)}>Save draft</button>
                  <button className="primary" onClick={() => save(true)}>
                    Approve structure
                  </button>
                </div>
              </>
            ) : (
              <>
                <p>
                  {c.completed} of {c.lesson_count} lessons complete · {Object.values(c.documents).join(' · ')}
                </p>
                <div className="v-actions">
                  {c.chapters.map((x, i) => (
                    <button aria-pressed={ch === x} key={x.id} onClick={() => chapter(i)}>
                      {i + 1}. {x.title}
                    </button>
                  ))}
                </div>
                <h2>{ch.title}</h2>
                <Lessons key={ch.id} course={c} chapter={ch} run={run} options={options} />
                <Exercises key={'ex' + ch.id} course={c} chapter={ch} run={run} options={options} />
              </>
            )}
          </>
        ) : (
          <p>Loading course…</p>
        )}
      </fieldset>
    </main>
  )
}
