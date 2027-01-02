import type { Course } from './course'
function Controls({ index, list }: { index: number; list: unknown[] }) {
  function move(delta: number) {
    list.splice(index + delta, 0, ...list.splice(index, 1))
  }
  return (
    <>
      <button type="button" disabled={!index} onClick={() => move(-1)}>
        Move up
      </button>
      <button type="button" disabled={index === list.length - 1} onClick={() => move(1)}>
        Move down
      </button>
      <button type="button" disabled={list.length === 1} onClick={() => list.splice(index, 1)}>
        Remove
      </button>
    </>
  )
}

export default function Outline({ value, set }: { value: Course; set: (c: Course) => void }) {
  const d = structuredClone(value)
  // Publish a fresh draft after a structural control has edited its private copy.
  return (
    <section>
      <h2>Review outline · {d.provider}</h2>
      <p>Check the order and assign at least one source per lesson. Approval locks the structure.</p>
      {d.overlap.length > 0 && <p>{d.overlap.length} blocks repeat content. Check source assignments.</p>}
      <div
        onClick={(e) => {
          if ((e.target as Element).closest('button')) set(d)
        }}
      >
        {d.chapters.map((ch, i) => (
          <section className="card" key={i}>
            <div className="v-actions">
              <label>
                Chapter {i + 1}{' '}
                <input
                  value={ch.title}
                  onChange={(e) => {
                    ch.title = e.target.value
                    set(d)
                  }}
                />
              </label>
              <Controls index={i} list={d.chapters} />
            </div>
            {ch.lessons.map((l, j) => (
              <fieldset key={j}>
                <div className="v-actions">
                  <label>
                    Lesson {i + 1}.{j + 1}{' '}
                    <input
                      value={l.title}
                      onChange={(e) => {
                        l.title = e.target.value
                        set(d)
                      }}
                    />
                  </label>
                  <Controls index={j} list={ch.lessons} />
                </div>
                <details>
                  <summary>{l.sources.length} assigned blocks</summary>
                  {d.sources.map((b) => (
                    <div key={b.id}>
                      <label>
                        <input
                          type="checkbox"
                          checked={l.sources.includes(b.id)}
                          onChange={() => {
                            l.sources = l.sources.includes(b.id)
                              ? l.sources.filter((x) => x !== b.id)
                              : [...l.sources, b.id]
                            set(d)
                          }}
                        />
                        {d.documents[b.document]} · {b.text.slice(0, 160)}{' '}
                        {d.overlap.includes(b.id) ? '· repeated' : ''}
                      </label>
                    </div>
                  ))}
                </details>
              </fieldset>
            ))}
            <button onClick={() => ch.lessons.push({ title: 'New lesson', sources: [] })}>Add lesson</button>
          </section>
        ))}
        <button
          onClick={() =>
            d.chapters.push({ title: 'New chapter', lessons: [{ title: 'New lesson', sources: [] }] })
          }
        >
          Add chapter
        </button>
      </div>
    </section>
  )
}
