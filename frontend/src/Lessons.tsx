import { useState } from 'react'
import type { Content, Course, Edition, StudyProps } from './course'
import RichContent from './RichContent'
import { request } from './learning'

const fields = [
  'prerequisites',
  'definitions',
  'explanation',
  'examples',
  'supplemental',
  'limitations',
  'summary',
] as const
function Reader({ edition, course, save }: { edition: Edition; course: Course; save?: (c: Content) => void }) {
  const [content, change] = useState(edition.content)
  const [editing, edit] = useState(false)
  return (
    <article className="card">
      <span className="pill">
        {edition.edited
          ? 'User edited'
          : edition.provider === 'mock'
            ? 'Source excerpt · mock'
            : 'AI explanation · ' + edition.provider}
      </span>
      <h3>Learning objectives</h3>
      {editing ? (
        <textarea
          aria-label="Objectives"
          value={content.objectives.join('\n')}
          onChange={(e) => change({ ...content, objectives: e.target.value.split('\n') })}
        />
      ) : (
        <ul>
          {content.objectives.map((o, i) => (
            <li key={i}>{o}</li>
          ))}
        </ul>
      )}
      {fields.map((k) =>
        editing ? (
          <label key={k}>
            {k}
            <textarea value={content[k]} onChange={(e) => change({ ...content, [k]: e.target.value })} />
          </label>
        ) : (
          content[k] && (
            <section key={k}>
              <h3>{k === 'supplemental' ? 'Supplemental knowledge' : k[0].toUpperCase() + k.slice(1)}</h3>
              <RichContent text={content[k]} />
            </section>
          )
        ),
      )}
      <details>
        <summary>Source references · {content.sources.length}</summary>
        {course.sources
          .filter((b) => content.sources.includes(b.id))
          .map((b) => (
            <div key={b.id}>
              <small>
                {course.documents[b.document]} · {b.id}
              </small>
              <pre>{b.text}</pre>
            </div>
          ))}
      </details>
      {save && (
        <div className="v-actions">
          <button onClick={() => edit(!editing)}>{editing ? 'Preview edits' : 'Edit lesson'}</button>
          <button className="primary" onClick={() => save(content)}>
            Publish lesson
          </button>
        </div>
      )}
    </article>
  )
}
export default function Lessons({ course, chapter, run, options }: StudyProps) {
  const [index, set] = useState(0)
  const lesson = chapter.lessons[index]
  const root = '/courses/' + course.id + '/lessons/'
  const path = root + lesson.id
  function update(body: object) {
    run('Saving lesson', () => request(path, { ...body, version: course.version }, 'PUT'))
  }
  const missing = chapter.lessons.filter((l) => !l.current && !l.draft)
  const edition = lesson.draft || lesson.current
  return (
    <section>
      <div className="v-actions">
        {chapter.lessons.map((l, i) => (
          <button key={l.id} aria-pressed={index === i} onClick={() => set(i)}>
            {l.title} · {l.draft ? 'Draft' : l.complete ? 'Complete' : l.current ? 'Ready' : 'Planned'}
          </button>
        ))}
      </div>
      {missing.length > 0 && (
        <button
          onClick={() =>
            run('Preparing chapter drafts', async () => {
              let latest = course
              for (const l of missing) latest = await request<Course>(root + l.id, options)
              return latest
            })
          }
        >
          Generate missing lessons ({missing.length})
        </button>
      )}
      <h3>{lesson.title}</h3>
      <div className="v-actions">
        <button
          onClick={() => run('Preparing lesson', () => request(path, { ...options, regenerate: !!edition }))}
        >
          {edition ? 'Regenerate draft' : 'Generate lesson'}
        </button>
        {lesson.current && (
          <button className="primary" onClick={() => update({ complete: !lesson.complete })}>
            {lesson.complete ? 'Mark incomplete' : 'Mark complete'}
          </button>
        )}
      </div>
      {lesson.draft && <h3>Draft preview</h3>}
      {edition && (
        <Reader
          key={edition.job + course.version}
          edition={edition}
          course={course}
          save={(content) => update({ content })}
        />
      )}
      {lesson.draft && lesson.current && (
        <details>
          <summary>Published version</summary>
          <Reader edition={lesson.current} course={course} />
        </details>
      )}
      {lesson.history?.map((item, i) => (
        <details key={item.job + i}>
          <summary>Previous version {i + 1}</summary>
          <Reader edition={item} course={course} />
        </details>
      ))}
    </section>
  )
}
