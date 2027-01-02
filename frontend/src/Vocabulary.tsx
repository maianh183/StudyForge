import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { createPastedDocument, listDocuments, startQuiz, uploadDocuments, type StudyDocument } from './api'
import {
  vocab,
  directions,
  type Availability,
  type Collection,
  type Detail,
  type Direction,
  type Entry,
  type Meta,
  type Preview,
  type Row,
  type Stat,
  type Table,
} from './vocabularyApi'
import './vocabulary.css'

const blankMeta: Meta = { name: '', description: '', source_language: '', meaning_language: '' }
const blankEntry: Entry = {
  word: '',
  readings: [],
  meanings: [],
  group: '',
  notes: '',
  example: '',
  tags: [],
  source_language: '',
  meaning_language: '',
}
const labels = {
  word: 'Word',
  readings: 'Readings',
  meanings: 'Meanings',
  group: 'Lesson',
  tags: 'Tags',
  example: 'Example',
  notes: 'Notes',
  source_language: 'Source language',
  meaning_language: 'Meaning language',
}
const fields = Object.keys(labels) as (keyof Entry)[]
const allDirections = Object.keys(directions) as Direction[]
function toggle<T>(list: T[], value: T) {
  return list.includes(value) ? list.filter((x) => x !== value) : [...list, value]
}
function valid(entry: Entry) {
  return entry.word.trim() && [...entry.readings, ...entry.meanings].some((x) => x.trim())
}
function clean(entry: Entry) {
  const result = { ...blankEntry }
  for (const field of fields) {
    const v = entry[field]
    Object.assign(result, { [field]: Array.isArray(v) ? v.map((x) => x.trim()).filter(Boolean) : v })
  }
  return result
}

function useAction() {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Request failed')
    } finally {
      setBusy(false)
    }
  }
  return {
    busy,
    run,
    message: (
      <>
        {busy && <p role="status">Loading…</p>}
        {error && (
          <p role="alert" className="error-banner">
            {error}
          </p>
        )}
      </>
    ),
  }
}

function Metadata({ value, onChange }: { value: Meta; onChange: (v: Meta) => void }) {
  return (
    <div className="v-fields">
      {(Object.keys(blankMeta) as (keyof Meta)[]).map((k, i) => (
        <label key={k}>
          {['Collection name', 'Description', 'Source language', 'Meaning language'][i]}
          <input
            value={value[k]}
            required={k === 'name'}
            onChange={(e) => onChange({ ...value, [k]: e.target.value })}
          />
        </label>
      ))}
    </div>
  )
}
function Editor({ value, onChange }: { value: Entry; onChange: (v: Entry) => void }) {
  function input(k: keyof Entry) {
    const v = value[k]
    return (
      <label key={k}>
        {labels[k]}
        <input
          value={Array.isArray(v) ? v.join('|') : v}
          onChange={(e) =>
            onChange({ ...value, [k]: Array.isArray(v) ? e.target.value.split('|') : e.target.value })
          }
        />
      </label>
    )
  }
  return (
    <>
      <div className="v-fields">{fields.slice(0, 4).map(input)}</div>
      <details>
        <summary>Tags, notes, example and languages</summary>
        <div className="v-fields">{fields.slice(4).map(input)}</div>
      </details>
      {!valid(value) && <small className="v-warning">Enter a word and at least one reading or meaning.</small>}
    </>
  )
}
function Warnings({ items }: { items: string[] }) {
  return items.length ? (
    <div className="v-warning" role="status">
      {items.slice(0, 6).map((w, i) => (
        <div key={i}>{w}</div>
      ))}
      {items.length > 6 && (
        <details>
          <summary>Show {items.length - 6} more</summary>
          {items.slice(6).map((w, i) => (
            <div key={i}>{w}</div>
          ))}
        </details>
      )}
    </div>
  ) : null
}

function Importer({ open }: { open: (id: string) => void }) {
  const [docs, setDocs] = useState<StudyDocument[]>([])
  const [text, setText] = useState('')
  const [doc, setDoc] = useState('')
  const [tables, setTables] = useState<Table[]>([])
  const [warnings, setWarnings] = useState<string[]>([])
  const [table, setTable] = useState<Table>()
  const [header, setHeader] = useState<number | null>(null)
  const [columns, setColumns] = useState<Record<string, number>>({})
  const [preview, setPreview] = useState<Preview>()
  const [edits, setEdits] = useState<Record<number, Entry>>({})
  const [selected, setSelected] = useState<number[]>([])
  const [meta, setMeta] = useState(blankMeta)
  const [step, setStep] = useState(1)
  const { run, busy, message } = useAction()
  const [loadError, setLoadError] = useState('')
  useEffect(() => {
    listDocuments()
      .then(setDocs)
      .catch(() => setLoadError('Could not load documents'))
  }, [])
  function choose(t?: Table) {
    setTable(t)
    setHeader(t?.header ?? null)
    setColumns(t?.columns ?? {})
    setPreview(undefined)
    setEdits({})
  }
  async function read(document: StudyDocument) {
    if (!changed()) return
    setDoc(document.id)
    choose()
    setTables([])
    setWarnings([])
    setDocs((old) => (old.some((d) => d.id === document.id) ? old : [document, ...old]))
    setMeta((m) => ({ ...m, name: m.name || document.display_name }))
    const data = await vocab<{ tables: Table[]; warnings: string[] }>('documents/' + document.id + '/tables')
    setTables(data.tables)
    setWarnings(data.warnings)
    choose(data.tables[0])
  }
  const mapping = { document_id: doc, table_id: table?.id, header, columns }
  async function map() {
    const data = await vocab<Preview>('preview', 'POST', mapping)
    if (!data.rows.length) throw Error('No rows after this header. Choose a different row.')
    if (!preview) {
      setEdits(Object.fromEntries(data.rows.map((r) => [r.index, { ...blankEntry, ...r.entry }])))
      setSelected(data.rows.filter((r) => !r.issues.length).map((r) => r.index))
    }
    setPreview(data)
    setStep(2)
  }
  const changed = () => {
    if (!preview || window.confirm('Remapping will replace preview edits. Continue?')) {
      setPreview(undefined)
      return true
    }
    return false
  }
  return (
    <section className="card">
      <h2>{step === 1 ? '1 · Choose and map a table' : '2 · Check entries'}</h2>
      {step === 1 ? (
        <>
          <div className="v-fields">
            <label>
              Source document
              <select
                disabled={busy}
                value={doc}
                onChange={(e) => {
                  const d = docs.find((d) => d.id === e.target.value)
                  if (d) void run(() => read(d))
                }}
              >
                <option value="" disabled>
                  Choose a document
                </option>
                {docs.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.display_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Upload document
              <input
                type="file"
                disabled={busy}
                accept=".xlsx,.docx,.csv,.pdf,.txt"
                onChange={(e) => {
                  const file = e.target.files?.[0]
                  if (file) void run(async () => read((await uploadDocuments([file]))[0].document))
                }}
              />
            </label>
          </div>
          {loadError && <p role="alert">{loadError}</p>}
          {docs.length >= 50 && (
            <button
              className="secondary"
              disabled={busy}
              onClick={() => void run(async () => setDocs([...docs, ...(await listDocuments('', docs.length))]))}
            >
              More documents
            </button>
          )}
          <details>
            <summary>Paste tabular text</summary>
            <textarea
              aria-label="Tabular text"
              placeholder="Word,Reading,Meaning"
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
            <button
              disabled={busy || !text.trim()}
              className="secondary"
              onClick={() =>
                void run(async () => read((await createPastedDocument('Vocabulary rows', text)).document))
              }
            >
              Use pasted rows
            </button>
          </details>
          <Warnings items={warnings} />
          {table && (
            <>
              <div className="v-fields">
                <label>
                  Source table
                  <select
                    disabled={busy} value={table.id}
                    onChange={(e) => {
                      if (changed()) choose(tables.find((t) => t.id === e.target.value))
                    }}
                  >
                    {tables.map((t, i) => (
                      <option key={t.id} value={t.id}>
                        Table {i + 1} ·{' '}
                        {String(
                          t.source?.sheet_name ??
                            (t.source?.page_number ? 'Page ' + t.source.page_number : t.rows.length + ' rows'),
                        )}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Header row
                  <select
                    disabled={busy}
                    value={header ?? ''}
                    onChange={(e) => {
                      if (!changed()) return
                      const h = e.target.value === '' ? null : Number(e.target.value)
                      setHeader(h)
                      setColumns({})
                      void run(async () =>
                        setColumns(
                          (await vocab<Preview>('preview', 'POST', { ...mapping, header: h, columns: null }))
                            .columns,
                        ),
                      )
                    }}
                  >
                    <option value="">No header</option>
                    {table.rows.map((r, i) => (
                      <option key={i} value={i}>
                        {i + 1} · {r.join(' / ').slice(0, 80)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <div className="v-scroll">
                <table>
                  <tbody>
                    {table.rows.slice(header ?? 0, (header ?? 0) + 4).map((r, i) => (
                      <tr key={i}>
                        {r.map((c, j) => (
                          <td key={j}>{c}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="v-fields">
                {fields.map((field) => (
                  <label key={field}>
                    {labels[field]}
                    <select
                      value={columns[field] ?? ''}
                      onChange={(e) => {
                        if (!changed()) return
                        const next = { ...columns }
                        if (e.target.value === '') delete next[field]
                        else next[field] = Number(e.target.value)
                        setColumns(next)
                      }}
                    >
                      <option value="">Ignore</option>
                      {Array.from({ length: table.width }, (_, i) => (
                        <option key={i} value={i}>
                          {i + 1} · {table.rows[header ?? 0][i]}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
              <button disabled={busy} onClick={() => void run(map)} className="primary">
                Preview entries
              </button>
            </>
          )}
        </>
      ) : (
        preview && (
          <>
            <button className="secondary" onClick={() => setStep(1)}>
              Back to mapping
            </button>
            <Metadata value={meta} onChange={setMeta} />
            <Warnings items={preview.warnings} />
            <p>
              Separate alternatives with |. Flagged rows start unchecked. Select them to keep corrections or
              incomplete entries.
            </p>
            <button
              className="secondary"
              onClick={() =>
                setSelected(selected.length === preview.rows.length ? [] : preview.rows.map((r) => r.index))
              }
            >
              {selected.length === preview.rows.length ? 'Clear selection' : 'Select all'}
            </button>
            {preview.rows.map(({ index, issues, original }) => (
              <article className="v-row" key={index}>
                <label>
                  <input
                    type="checkbox"
                    checked={selected.includes(index)}
                    onChange={() => setSelected(toggle(selected, index))}
                  />
                  Row {index + 1}
                </label>{' '}
                <small>{original.join(' · ')}</small>
                <Warnings items={issues} />
                <Editor value={edits[index]} onChange={(v) => setEdits({ ...edits, [index]: v })} />
              </article>
            ))}
            <button
              disabled={busy || !meta.name.trim() || !selected.length || selected.some((i) => !valid(edits[i]))}
              className="primary"
              onClick={() =>
                void run(async () =>
                  open(
                    (
                      await vocab<Collection>('import', 'POST', {
                        mapping,
                        collection: meta,
                        entries: Object.fromEntries(selected.map((i) => [i, clean(edits[i])])),
                      })
                    ).id,
                  ),
                )
              }
            >
              Import {selected.length} {selected.length === 1 ? 'entry' : 'entries'}
            </button>
          </>
        )
      )}
      {message}
    </section>
  )
}

function PracticeConfig({
  item,
  selected,
  review,
  onReview,
}: {
  item: Detail
  selected: string[]
  review: string
  onReview: (r: string) => void
}) {
  const [dirs, setDirs] = useState(allDirections)
  const [format, setFormat] = useState('mixed')
  const [groups, setGroups] = useState<string[]>([])
  const [mode, setMode] = useState<'PRACTICE' | 'ASSESSMENT'>('PRACTICE')
  const [count, setCount] = useState('')
  const [shuffle, setShuffle] = useState(true)
  const [options, setOptions] = useState(true)
  const [sensitive, setSensitive] = useState(false)
  const { run, busy, message } = useAction()
  const navigate = useNavigate()
  const path = 'collections/' + item.id
  const config = {
    directions: dirs,
    entry_ids: selected,
    groups,
    format,
    mode,
    review,
    randomize_questions: shuffle,
    randomize_options: options,
    case_sensitive: sensitive,
  }
  const signature = JSON.stringify(config)
  const [result, setResult] = useState<{ signature: string; data?: Availability; error?: string }>()
  useEffect(() => {
    let active = true
    const timer = setTimeout(() => {
      if (dirs.length)
        vocab<Availability>(path + '/eligible', 'POST', JSON.parse(signature))
          .then((data) => {
            if (active) setResult({ signature, data })
          })
          .catch((e) => {
            if (active) setResult({ signature, error: e.message })
          })
    }, 120)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [signature, path, dirs.length])
  const latest = result?.signature === signature ? result : undefined
  const available = latest?.data
  const amount = count ? Number(count) : Math.min(available?.eligible ?? 0, 500)
  async function launch() {
    const quiz = await vocab<{ quiz_id: string }>(path + '/quizzes', 'POST', { ...config, count: amount })
    const session = await startQuiz(quiz.quiz_id, mode)
    navigate('/practice?session=' + session.id + '&collection=' + item.id)
  }
  return (
    <section className="card" id="configure">
      <h2>Practice settings</h2>
      <p>
        {selected.length ? selected.length + ' selected entries' : 'All entries'} · Choose one or more directions.
      </p>
      <div className="v-actions">
        {allDirections.map((d) => (
          <label key={d}>
            <input type="checkbox" checked={dirs.includes(d)} onChange={() => setDirs(toggle(dirs, d))} />
            {directions[d]}
          </label>
        ))}
      </div>
      {item.groups.length > 0 && (
        <fieldset>
          <legend>Lessons · leave empty for all</legend>
          {item.groups.map((g) => (
            <label key={g}>
              <input type="checkbox" checked={groups.includes(g)} onChange={() => setGroups(toggle(groups, g))} />
              {g}
            </label>
          ))}
        </fieldset>
      )}
      <div className="v-fields">
        <label>
          Format
          <select value={format} onChange={(e) => setFormat(e.target.value)}>
            <option value="mixed">Mixed</option>
            <option value="choice">Multiple choice</option>
            <option value="typing">Typing</option>
          </select>
        </label>
        <label>
          Feedback
          <select value={mode} onChange={(e) => setMode(e.target.value as typeof mode)}>
            <option value="PRACTICE">Immediate</option>
            <option value="ASSESSMENT">After submission</option>
          </select>
        </label>
        <label>
          Review filter
          <select value={review} onChange={(e) => onReview(e.target.value)}>
            <option value="all">All eligible</option>
            <option value="incorrect">Previously incorrect</option>
            <option value="recent">Incorrect in last 7 days</option>
            <option value="weak">Weak · below 75%</option>
          </select>
        </label>
        <label>
          Questions
          <input
            type="number"
            min={1}
            max={Math.min(500, available?.eligible ?? 500)}
            value={count}
            placeholder={String(amount)}
            onChange={(e) => setCount(e.target.value)}
          />
        </label>
      </div>
      <div className="v-actions">
        <label>
          <input type="checkbox" checked={shuffle} onChange={() => setShuffle(!shuffle)} />
          Shuffle questions
        </label>
        <label>
          <input type="checkbox" checked={options} onChange={() => setOptions(!options)} />
          Shuffle choices
        </label>
        <label>
          <input type="checkbox" checked={sensitive} onChange={() => setSensitive(!sensitive)} />
          Case-sensitive typing
        </label>
      </div>
      <p role="status">
        {!dirs.length
          ? 'Select a direction'
          : (latest?.error ?? (available ? available.eligible + ' eligible questions' : 'Checking availability…'))}
      </p>
      <Warnings items={available?.warnings ?? []} />
      <button
        disabled={
          busy ||
          !dirs.length ||
          !available ||
          !Number.isInteger(amount) ||
          amount < 1 ||
          amount > Math.min(500, available.eligible)
        }
        className="primary"
        onClick={() => void run(launch)}
      >
        {review === 'all' ? 'Start practice' : 'Start review'}
      </button>
      {message}
    </section>
  )
}

function CollectionPage({ id, back }: { id: string; back: () => void }) {
  const [item, setItem] = useState<Detail>()
  const [stats, setStats] = useState<Stat[]>([])
  const [editing, setEditing] = useState<Meta>()
  const [draft, setDraft] = useState<Entry>()
  const [editId, setEditId] = useState('')
  const [search, setSearch] = useState('')
  const [group, setGroup] = useState('')
  const [selected, setSelected] = useState<string[]>([])
  const [review, setReview] = useState('all')
  const { run, message, busy } = useAction()
  const path = 'collections/' + id
  async function reload() {
    const [detail, progress] = await Promise.all([vocab<Detail>(path), vocab<Stat[]>(path + '/mastery')])
    setItem(detail)
    setStats(progress)
    setSelected((old) => old.filter((k) => detail.entries.some((e) => e.id === k)))
  }
  useEffect(() => {
    void run(reload)
    // The page is keyed by collection ID and reloaded explicitly after edits.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])
  function edit(row?: Row) {
    setEditId(row?.id ?? '')
    setDraft(row ? clean(row) : blankEntry)
    setEditing(undefined)
  }
  function configure(filter: string) {
    setReview(filter)
    document.getElementById('configure')?.scrollIntoView?.()
  }
  const rows =
    item?.entries.filter(
      (e) =>
        (!group || group === e.group) &&
        [e.word, ...e.readings, ...e.meanings, ...e.tags, e.notes]
          .join(' ')
          .toLowerCase()
          .includes(search.toLowerCase()),
    ) ?? []
  return (
    <>
      <button className="secondary" onClick={back}>
        ← Collections
      </button>
      {message}
      {item && (
        <>
          <section className="card">
            <div className="v-actions">
              <span className="pill">
                {item.count} {item.count === 1 ? 'entry' : 'entries'}
              </span>
              <small>
                {item.source_language} → {item.meaning_language}
              </small>
            </div>
            <h2>{item.name}</h2>
            <p>{item.description}</p>
            <div className="v-actions">
              <button className="primary" onClick={() => configure('all')}>
                Practice
              </button>
              <button
                disabled={!stats.some((s) => s.incorrect)}
                className="secondary"
                onClick={() => configure('incorrect')}
              >
                Review incorrect
              </button>
              <button
                className="secondary"
                onClick={() => {
                  setEditing({
                    name: item.name,
                    description: item.description,
                    source_language: item.source_language,
                    meaning_language: item.meaning_language,
                  })
                  setDraft(undefined)
                }}
              >
                Edit collection
              </button>
              <button
                className="secondary danger-link"
                disabled={busy}
                onClick={() => {
                  if (window.confirm('Delete this collection and its entries? Quiz history will remain.'))
                    void run(async () => {
                      await vocab(path, 'DELETE')
                      back()
                    })
                }}
              >
                Delete collection
              </button>
            </div>
            {editing && (
              <>
                <Metadata value={editing} onChange={setEditing} />
                <button
                  className="primary"
                  disabled={busy || !editing.name.trim()}
                  onClick={() =>
                    void run(async () => {
                      await vocab(path, 'PUT', editing)
                      setEditing(undefined)
                      await reload()
                    })
                  }
                >
                  Save collection
                </button>
                <button className="secondary" onClick={() => setEditing(undefined)}>
                  Cancel
                </button>
              </>
            )}
          </section>
          <div className="v-grid">
            {allDirections.map((d) => {
              const values = stats.filter((s) => s.direction === d)
              return (
                <div key={d} className="card">
                  <small>{directions[d]}</small>
                  <h3>
                    {values.reduce((a, s) => a + s.correct, 0)} / {values.reduce((a, s) => a + s.attempts, 0)}{' '}
                    correct
                  </h3>
                  <small>{values.filter((s) => s.weak).length} weak entries</small>
                </div>
              )
            })}
          </div>
          <section className="card">
            <div className="v-actions">
              <input
                placeholder="Search words or tags"
                aria-label="Search words or tags"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <select aria-label="Filter lesson" value={group} onChange={(e) => setGroup(e.target.value)}>
                <option value="">All lessons</option>
                {item.groups.map((g) => (
                  <option key={g}>{g}</option>
                ))}
              </select>
              <button className="secondary" onClick={() => edit()}>
                Add entry
              </button>
            </div>
            {draft && (
              <article className="v-row">
                <h3>{editId ? 'Edit entry' : 'New entry'}</h3>
                <p>
                  Use | between alternatives. Changing words, readings, meanings or languages starts fresh mastery
                  for this entry.
                </p>
                <Editor value={draft} onChange={setDraft} />
                <button
                  className="primary"
                  disabled={busy || !valid(draft)}
                  onClick={() =>
                    void run(async () => {
                      await vocab(
                        path + '/entries' + (editId ? '/' + editId : ''),
                        editId ? 'PUT' : 'POST',
                        clean(draft),
                      )
                      setDraft(undefined)
                      await reload()
                    })
                  }
                >
                  Save entry
                </button>
                <button className="secondary" onClick={() => setDraft(undefined)}>
                  Cancel
                </button>
              </article>
            )}
            {!rows.length ? (
              <p>{item.count ? 'No matches' : 'Add a word to begin.'}</p>
            ) : (
              <div className="v-scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        'Practice',
                        'Word',
                        'Readings',
                        'Meanings',
                        'Lesson / notes',
                        'Correct / attempts',
                        'Actions',
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.id}>
                        <td>
                          <input
                            aria-label={'Select ' + r.word}
                            type="checkbox"
                            checked={selected.includes(r.id)}
                            onChange={() => setSelected(toggle(selected, r.id))}
                          />
                        </td>
                        <td>
                          <strong>{r.word}</strong>
                          {r.source && (
                            <details>
                              <summary>Row {r.source.row}</summary>
                              <small>
                                {r.source.document_id} · {JSON.stringify(r.source.reference)} ·{' '}
                                {r.source.original.join(' / ')}
                              </small>
                            </details>
                          )}
                        </td>
                        <td>{r.readings.join(' · ')}</td>
                        <td>{r.meanings.join(' · ')}</td>
                        <td>{[r.group, r.notes, ...r.tags].filter(Boolean).join(' · ')}</td>
                        <td>
                          {stats
                            .filter((s) => s.entry_id === r.id)
                            .map((s) => (
                              <div key={s.direction}>
                                {directions[s.direction]} {s.correct}/{s.attempts} {s.weak ? '· Weak' : ''}
                              </div>
                            ))}
                        </td>
                        <td>
                          <button className="secondary" onClick={() => edit(r)}>
                            Edit
                          </button>
                          <button
                            className="secondary danger-link"
                            disabled={busy}
                            onClick={() => {
                              if (window.confirm('Delete ' + r.word + '? Quiz history will remain.'))
                                void run(async () => {
                                  await vocab(path + '/entries/' + r.id, 'DELETE')
                                  setDraft(undefined)
                                  await reload()
                                })
                            }}
                          >
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
          <PracticeConfig
            key={item.id + item.updated_at}
            item={item}
            selected={selected}
            review={review}
            onReview={setReview}
          />
        </>
      )}
    </>
  )
}

function Library({ open }: { open: (id: string) => void }) {
  const [items, setItems] = useState<Collection[]>([])
  const [form, setForm] = useState<'new' | 'import'>()
  const [meta, setMeta] = useState(blankMeta)
  const [search, setSearch] = useState('')
  const [language, setLanguage] = useState('')
  const [page, setPage] = useState(0)
  const { message, run, busy } = useAction()
  const [loadError, setLoadError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    let active = true
    vocab<Collection[]>('collections?skip=' + page * 50 + '&search=' + encodeURIComponent(search))
      .then((data) => {
        if (active) {
          setItems(data)
          setLoadError('')
        }
      })
      .catch((e) => {
        if (active) setLoadError(e.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [search, page])
  const filtered = items.filter((i) => !language || i.source_language === language)
  return (
    <>
      <div className="v-actions">
        {form ? (
          <button className="secondary" onClick={() => setForm(undefined)}>
            ← Collections
          </button>
        ) : (
          <>
            <button className="primary" onClick={() => setForm('import')}>
              Import vocabulary
            </button>
            <button className="secondary" onClick={() => setForm('new')}>
              New collection
            </button>
            <input
              aria-label="Search collections"
              placeholder="Search collections"
              value={search}
              onChange={(e) => {
                setPage(0)
                setLanguage('')
                setSearch(e.target.value)
              }}
            />
            <select aria-label="Filter language" value={language} onChange={(e) => setLanguage(e.target.value)}>
              <option value="">All languages</option>
              {[...new Set(items.map((i) => i.source_language).filter(Boolean))].map((l) => (
                <option key={l}>{l}</option>
              ))}
            </select>
          </>
        )}
      </div>
      {form === 'import' ? (
        <Importer open={open} />
      ) : form === 'new' ? (
        <section className="card">
          <Metadata value={meta} onChange={setMeta} />
          <button
            className="primary"
            disabled={busy || !meta.name.trim()}
            onClick={() => void run(async () => open((await vocab<Collection>('collections', 'POST', meta)).id))}
          >
            Create collection
          </button>
          {message}
        </section>
      ) : (
        <>
          {loading ? (
            <p role="status">Loading collections…</p>
          ) : loadError ? (
            <p role="alert">{loadError}</p>
          ) : !filtered.length ? (
            <section className="card empty">
              <h3>{search || language || page ? 'No matching collections' : 'No vocabulary collections yet'}</h3>
              <p>Import a table or start with an empty collection.</p>
            </section>
          ) : (
            filtered.map((item) => (
              <article className="card" key={item.id}>
                <span className="pill">
                  {item.count} {item.count === 1 ? 'entry' : 'entries'}
                </span>{' '}
                <small>
                  {item.source_language} → {item.meaning_language}
                </small>
                <h2>{item.name}</h2>
                <p>{item.description}</p>
                <div className="v-actions">
                  <button className="secondary" onClick={() => open(item.id)}>
                    Open collection
                  </button>
                  <small>
                    {item.attempts ? item.correct + ' / ' + item.attempts + ' correct' : 'No attempts yet'}
                  </small>
                  <small>{item.groups.join(' · ')}</small>
                </div>
              </article>
            ))
          )}
          {page > 0 && (
            <button
              className="secondary"
              onClick={() => {
                setLanguage('')
                setPage(page - 1)
              }}
            >
              Previous
            </button>
          )}
          {items.length === 50 && (
            <button
              className="secondary"
              onClick={() => {
                setLanguage('')
                setPage(page + 1)
              }}
            >
              Next
            </button>
          )}
        </>
      )}
    </>
  )
}

export default function Vocabulary() {
  const [params] = useSearchParams()
  const id = params.get('collection')
  const navigate = useNavigate()
  return (
    <main className="page vocabulary">
      <div className="eyebrow">Language learning</div>
      <h1>Vocabulary</h1>
      {id ? (
        <CollectionPage key={id} id={encodeURIComponent(id)} back={() => navigate('/vocabulary')} />
      ) : (
        <Library open={(key) => navigate('/vocabulary?collection=' + key)} />
      )}
    </main>
  )
}
