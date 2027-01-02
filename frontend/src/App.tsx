import { useCallback, useEffect, useState } from 'react'
import { NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { answerQuiz, createPastedDocument, createSyntheticQuiz, deleteDocument, getDocumentContent, getHealth, getProviderSettings, getQuizSession, listDocuments, listQuizzes, renameDocument, retryDocument, startQuiz, submitQuiz, uploadDocuments, type DocumentContent, type Quiz, type QuizQuestion, type QuizResult, type QuizSession, type StudyDocument } from './api'

const navigation = [
  ['/', 'Dashboard', '⌂'], ['/documents', 'Documents', '▤'], ['/courses', 'Courses', '◈'], ['/vocabulary', 'Vocabulary', '文'],
  ['/practice', 'Practice', '▶'], ['/review', 'Review', '↻'], ['/statistics', 'Statistics', '▥'], ['/settings', 'Settings', '⚙'],
]

function Page({ title, eyebrow, children }: { title: string; eyebrow: string; children?: React.ReactNode }) {
  return <main className="page"><div className="eyebrow">{eyebrow}</div><h1>{title}</h1>{children}</main>
}

function Dashboard() {
  const [health, setHealth] = useState('Checking backend')
  useEffect(() => { getHealth().then(() => setHealth('Backend connected')).catch(() => setHealth('Backend not running')) }, [])
  return <Page title="Good to see you" eyebrow="Your learning workspace"><div className="hero"><div><span className="pill">{health}</span><h2>Build understanding from your own material.</h2><p>Upload a document to begin a structured course or create a vocabulary collection for active recall.</p><button className="primary" onClick={() => window.location.assign('/documents')}>Add your first document</button></div><div className="hero-mark">SF</div></div><section className="grid three"><Stat label="Courses" value="0" note="Ready to build" /><Stat label="Vocabulary" value="0" note="Words to review" /><Stat label="Practice streak" value="—" note="Start when ready" /></section><section className="card empty"><div className="empty-icon">✦</div><h3>Your next learning session will appear here</h3><p>StudyForge keeps progress grounded in the documents you choose.</p></section></Page>
}

function Stat({ label, value, note }: { label: string; value: string; note: string }) { return <div className="card stat"><span>{label}</span><strong>{value}</strong><small>{note}</small></div> }

function Placeholder({ title, eyebrow, text, action }: { title: string; eyebrow: string; text: string; action: string }) { return <Page title={title} eyebrow={eyebrow}><div className="card empty"><div className="empty-icon">✦</div><h3>{text}</h3><button className="primary">{action}</button></div></Page> }

function formatBytes(bytes: number) { if (bytes < 1024) return `${bytes} B`; if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`; return `${(bytes / 1024 / 1024).toFixed(1)} MB` }

function DocumentsPage() {
  const [documents, setDocuments] = useState<StudyDocument[]>([])
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [preview, setPreview] = useState<DocumentContent | null>(null)
  const [pasteOpen, setPasteOpen] = useState(false)
  const [pasteName, setPasteName] = useState('Pasted notes')
  const [pasteText, setPasteText] = useState('')

  const load = useCallback(async (term = search) => { try { setError(''); setDocuments(await listDocuments(term)) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Documents are unavailable') } }, [search])
  useEffect(() => { void load('') }, [load])
  const handleUpload = async (files: File[]) => { if (!files.length) return; setBusy(true); setError(''); try { await uploadDocuments(files); await load() } catch (cause) { setError(cause instanceof Error ? cause.message : 'Document upload failed') } finally { setBusy(false) } }
  const handlePaste = async () => { if (!pasteText.trim()) return; setBusy(true); try { await createPastedDocument(pasteName, pasteText); setPasteText(''); setPasteOpen(false); await load() } catch (cause) { setError(cause instanceof Error ? cause.message : 'Pasted document creation failed') } finally { setBusy(false) } }
  const handleRename = async (document: StudyDocument) => { const name = window.prompt('Document name', document.display_name); if (!name?.trim()) return; try { await renameDocument(document.id, name.trim()); await load() } catch (cause) { setError(cause instanceof Error ? cause.message : 'Document rename failed') } }
  const handleDelete = async (document: StudyDocument) => { if (!window.confirm(`Delete ${document.display_name}?`)) return; try { await deleteDocument(document.id); await load() } catch (cause) { setError(cause instanceof Error ? cause.message : 'Document deletion failed') } }
  const handleRetry = async (document: StudyDocument) => { try { await retryDocument(document.id); await load() } catch (cause) { setError(cause instanceof Error ? cause.message : 'Document retry failed') } }
  return <Page title="Documents" eyebrow="Your library"><div className="document-toolbar"><div><p>Keep source material organized and review extracted structure before learning from it.</p></div><div className="toolbar-actions"><label className="primary upload-button">{busy ? 'Processing…' : 'Upload documents'}<input type="file" multiple accept=".pdf,.docx,.txt,.xlsx,.csv,.pptx" disabled={busy} onChange={(event) => { void handleUpload(Array.from(event.target.files ?? [])); event.currentTarget.value = '' }} /></label><button className="secondary" onClick={() => setPasteOpen((open) => !open)}>Paste text</button></div></div><div className="dropzone" onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); void handleUpload(Array.from(event.dataTransfer.files)) }}><strong>Drop documents here</strong><span>PDF, DOCX, TXT, XLSX, CSV, and PPTX up to the configured upload limit</span></div>{pasteOpen && <div className="card paste-card"><h3>Paste source text</h3><input value={pasteName} onChange={(event) => setPasteName(event.target.value)} aria-label="Pasted document name" /><textarea value={pasteText} onChange={(event) => setPasteText(event.target.value)} placeholder="Paste text to create a document" aria-label="Pasted document text" /><button className="primary" onClick={() => void handlePaste()} disabled={busy || !pasteText.trim()}>Create document</button></div>}<div className="library-header"><input value={search} onChange={(event) => setSearch(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') void load() }} placeholder="Search documents" aria-label="Search documents" /><span>{documents.length} document{documents.length === 1 ? '' : 's'}</span></div>{error && <div className="error-banner">{error}</div>}{!documents.length && !error ? <div className="card empty"><div className="empty-icon">✦</div><h3>Your document library is empty</h3><p>Upload a source document or paste text to begin.</p></div> : <div className="document-list">{documents.map((document) => <article className="card document-row" key={document.id}><div className="document-icon">{document.file_type.toUpperCase()}</div><div className="document-main"><strong>{document.display_name}</strong><span>{document.original_filename} · {formatBytes(document.file_size)}</span>{document.extraction_warnings.length > 0 && <small>{document.extraction_warnings.join(' ')}</small>}</div><span className={`status status-${document.processing_status.toLowerCase()}`}>{document.processing_status.replace(/_/g, ' ')}</span><div className="document-actions"><button onClick={() => { void getDocumentContent(document.id).then(setPreview).catch((cause) => setError(cause instanceof Error ? cause.message : 'Document preview is unavailable')) }}>Preview</button><button onClick={() => void handleRename(document)}>Rename</button>{document.processing_status === 'FAILED' && <button onClick={() => void handleRetry(document)}>Retry</button>}<button className="danger-link" onClick={() => void handleDelete(document)}>Delete</button></div></article>)}</div>}{preview && <div className="preview-panel card"><div className="preview-header"><div><span className="eyebrow">Document preview</span><h3>{preview.document.display_name}</h3></div><button onClick={() => setPreview(null)}>Close</button></div>{preview.blocks.map((block) => <div className="preview-block" key={block.id}>{block.block_type === 'TABLE' && block.payload ? <table><tbody>{[...(Array.isArray(block.payload.headers) ? [block.payload.headers] : []), ...(Array.isArray(block.payload.rows) ? block.payload.rows : [])].map((row, index) => <tr key={index}>{(Array.isArray(row) ? row : []).map((cell, cellIndex) => <td key={cellIndex}>{String(cell ?? '')}</td>)}</tr>)}</tbody></table> : <p>{block.content}</p>}{block.source_reference && <small>Source {JSON.stringify(block.source_reference)}</small>}</div>)}</div>}</Page>
}

function Settings() {
  const [settings, setSettings] = useState<{ primary_provider: string; fallback_providers: string[]; allow_paid_fallback: boolean } | null>(null)
  useEffect(() => { getProviderSettings().then(setSettings).catch(() => setSettings(null)) }, [])
  return <Page title="Settings" eyebrow="Workspace configuration"><div className="card settings"><div><span className="label">AI provider</span><h3>{settings?.primary_provider ?? 'Loading'}</h3><p>Credentials stay on the backend. The local mock provider works without an API key.</p></div><div className="setting-row"><span>Automatic fallback</span><span className={settings?.allow_paid_fallback ? 'pill warning' : 'pill'}>{settings?.allow_paid_fallback ? 'Paid fallback enabled' : 'Paid fallback off'}</span></div><div className="setting-row"><span>Fallback order</span><span>{settings?.fallback_providers.join(', ') || 'None configured'}</span></div></div></Page>
}

function QuestionInput({ question, onAnswer }: { question: QuizQuestion; onAnswer: (answer: unknown) => void }) {
  const current = question.answer
  if (question.question_type === 'TRUE_FALSE') return <div className="quiz-options"><button className={current === true ? 'quiz-option selected' : 'quiz-option'} onClick={() => onAnswer(true)}>True</button><button className={current === false ? 'quiz-option selected' : 'quiz-option'} onClick={() => onAnswer(false)}>False</button></div>
  if (['SINGLE_CHOICE', 'MULTIPLE_CHOICE'].includes(question.question_type)) {
    const selected = Array.isArray(current) ? current as string[] : current ? [current as string] : []
    return <div className="quiz-options">{question.options.map((option) => { const active = selected.includes(option.id); return <button key={option.id} className={active ? 'quiz-option selected' : 'quiz-option'} onClick={() => onAnswer(question.question_type === 'MULTIPLE_CHOICE' ? (active ? selected.filter((id) => id !== option.id) : [...selected, option.id]) : option.id)}>{option.label}</button> })}</div>
  }
  const value = Array.isArray(current) ? current.join(', ') : current ?? ''
  return <input className="quiz-input" value={String(value)} onChange={(event) => onAnswer(question.question_type === 'FILL_IN_THE_BLANK' ? event.target.value.split(',').map((item) => item.trim()) : question.question_type === 'NUMERICAL' ? Number(event.target.value) : event.target.value)} placeholder={question.question_type === 'FILL_IN_THE_BLANK' ? 'Enter answers separated by commas' : 'Your answer'} />
}

function SafeQuestionPrompt({ value }: { value: string }) {
  const lines = value.split('\n')
  let inCode = false
  return <div className="question-prompt">{lines.map((line, lineIndex) => {
    if (line.trim().startsWith('```')) { inCode = !inCode; return null }
    if (inCode) return <pre key={lineIndex}><code>{line}</code></pre>
    const list = line.match(/^\s*[-*]\s+(.*)$/)
    const inline = line.split(/(`[^`]+`)/g).map((part, index) => part.startsWith('`') && part.endsWith('`') ? <code key={index}>{part.slice(1, -1)}</code> : part)
    return list ? <li key={lineIndex}>{list[1]}</li> : <div key={lineIndex}>{inline}</div>
  })}</div>
}

function PracticePage() {
  const [quizzes, setQuizzes] = useState<Quiz[]>([])
  const [session, setSession] = useState<QuizSession | null>(null)
  const [result, setResult] = useState<QuizResult | null>(null)
  const [index, setIndex] = useState(0)
  const [mode, setMode] = useState<'PRACTICE' | 'ASSESSMENT'>('PRACTICE')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [remainingSeconds, setRemainingSeconds] = useState<number | null>(null)
  const load = useCallback(async () => { try { setQuizzes(await listQuizzes()) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Quiz library is unavailable') } }, [])
  useEffect(() => { void load() }, [load])
  useEffect(() => {
    if (!session?.deadline_at || session.state !== 'IN_PROGRESS') { setRemainingSeconds(session?.remaining_seconds ?? null); return }
    setRemainingSeconds(session.remaining_seconds ?? null)
    const interval = window.setInterval(() => {
      setRemainingSeconds((current) => {
        if (current === null) return null
        if (current <= 1) { void getQuizSession(session.id).then(setSession).catch((cause) => setError(cause instanceof Error ? cause.message : 'Quiz session is unavailable')); return 0 }
        return current - 1
      })
    }, 1000)
    return () => window.clearInterval(interval)
  }, [session?.id, session?.deadline_at, session?.state, session?.remaining_seconds])
  const ensureSynthetic = async () => { setBusy(true); setError(''); try { await createSyntheticQuiz(); await load() } catch (cause) { setError(cause instanceof Error ? cause.message : 'Synthetic quiz creation failed') } finally { setBusy(false) } }
  const begin = async (quiz: Quiz) => { setBusy(true); setError(''); try { setSession(await startQuiz(quiz.id, mode)); setResult(null); setIndex(0) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Quiz could not be started') } finally { setBusy(false) } }
  const save = async (answer: unknown) => { if (!session) return; try { setSession(await answerQuiz(session.id, session.questions[index].id, answer)) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Answer could not be saved') } }
  const finish = async () => { if (!session) return; setBusy(true); try { setResult(await submitQuiz(session.id)); setSession(null) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Quiz submission failed') } finally { setBusy(false) } }
  if (result) return <Page title="Practice result" eyebrow="Deterministic assessment"><div className="card result-card"><div className="result-score">{result.is_final ? `${result.percentage?.toFixed(0) ?? '0'}%` : 'Pending review'}</div><p>{result.score_status === 'PENDING_REVIEW' ? 'Provisional score' : `${result.earned_points} / ${result.max_points} points`}</p><div className="result-stats"><span>Correct <strong>{result.correct_count}</strong></span><span>Incorrect <strong>{result.incorrect_count}</strong></span><span>Unanswered <strong>{result.unanswered_count}</strong></span><span>Pending <strong>{result.pending_count}</strong></span></div><div className="result-items">{result.items.map((item, itemIndex) => <div key={item.session_question_id}><span>Question {itemIndex + 1}</span><strong>{item.status}</strong>{item.explanation && <small>{item.explanation}</small>}</div>)}</div><button className="primary" onClick={() => { setResult(null); void load() }}>Back to quiz library</button></div></Page>
  if (session) { const question = session.questions[index]; return <Page title="Quiz player" eyebrow={`${session.mode === 'PRACTICE' ? 'Practice' : 'Assessment'} · ${index + 1} of ${session.questions.length}`}><div className="quiz-progress"><span style={{ width: `${((index + 1) / session.questions.length) * 100}%` }} /></div>{remainingSeconds !== null && <div className="quiz-timer" aria-live="polite">Time remaining {Math.floor(remainingSeconds / 60)}:{String(remainingSeconds % 60).padStart(2, '0')}</div>}{session.state === 'EXPIRED' && <div className="error-banner">This quiz has expired. Your saved answers were preserved.</div>}<div className="card quiz-card"><div className="quiz-type">{question.question_type.replace(/_/g, ' ')}</div><SafeQuestionPrompt value={question.prompt} /><QuestionInput question={question} onAnswer={(answer) => { void save(answer) }} />{question.feedback_status && <div className="quiz-feedback"><strong>{question.feedback_status}</strong>{question.feedback_explanation && <span>{question.feedback_explanation}</span>}</div>}<div className="quiz-navigation"><button className="secondary" disabled={index === 0} onClick={() => setIndex((value) => value - 1)}>Previous</button>{index < session.questions.length - 1 ? <button className="primary" onClick={() => setIndex((value) => value + 1)}>Next</button> : <button className="primary" disabled={busy || session.state === 'EXPIRED'} onClick={() => void finish()}>Submit quiz</button>}</div></div><div className="quiz-dots">{session.questions.map((item, itemIndex) => <button key={item.id} className={item.answer !== undefined && item.answer !== null ? 'answered' : ''} onClick={() => setIndex(itemIndex)}>{itemIndex + 1}</button>)}</div></Page> }
  return <Page title="Practice" eyebrow="Shared quiz engine"><div className="document-toolbar"><div><p>Practice with persistent quizzes built from validated question banks.</p></div><button className="primary" disabled={busy} onClick={() => void ensureSynthetic()}>Load synthetic practice set</button></div>{error && <div className="error-banner">{error}</div>}{!quizzes.length ? <div className="card empty"><div className="empty-icon">✦</div><h3>No quizzes yet</h3><p>Load the clearly labeled synthetic set to verify the quiz engine.</p></div> : <div className="quiz-library">{quizzes.map((quiz) => <article className="card quiz-library-row" key={quiz.id}><div><span className="eyebrow">{quiz.feedback_policy === 'IMMEDIATE' ? 'Practice' : 'Assessment'}</span><h3>{quiz.title}</h3><p>{quiz.description}</p><small>{quiz.question_count} questions</small></div><div className="quiz-start"><select aria-label="Quiz mode" value={mode} onChange={(event) => setMode(event.target.value as 'PRACTICE' | 'ASSESSMENT')}><option value="PRACTICE">Practice mode</option><option value="ASSESSMENT">Assessment mode</option></select><button className="primary" onClick={() => void begin(quiz)}>Start quiz</button></div></article>)}</div>}</Page>
}

export default function App() {
  const location = useLocation()
  return <div className="app"><aside className="sidebar"><div className="brand"><div className="logo">S</div><div><strong>StudyForge</strong><small>Learn from your material</small></div></div><nav>{navigation.map(([path, label, icon]) => <NavLink key={path} to={path} className={({ isActive }) => isActive ? 'active' : ''}><span>{icon}</span>{label}</NavLink>)}</nav><div className="sidebar-foot"><span className="status-dot" />Local workspace<div className="version">Foundation · v0.1</div></div></aside><div className="content"><header><span className="mobile-title">{navigation.find(([path]) => path === location.pathname)?.[1] ?? 'StudyForge'}</span><span className="header-note">Document-first learning</span><button className="avatar" aria-label="Profile">L</button></header><Routes><Route path="/" element={<Dashboard />} /><Route path="/settings" element={<Settings />} /><Route path="/documents" element={<DocumentsPage />} /><Route path="/courses" element={<Placeholder title="Courses" eyebrow="Structured learning" text="Generated courses will appear here." action="Create a course" />} /><Route path="/vocabulary" element={<Placeholder title="Vocabulary" eyebrow="Active recall" text="Create a vocabulary collection from a table or pasted text." action="New collection" />} /><Route path="/practice" element={<PracticePage />} /><Route path="/review" element={<Placeholder title="Review" eyebrow="Targeted learning" text="Incorrect answers and weak areas will be collected here." action="View review queue" />} /><Route path="/statistics" element={<Placeholder title="Statistics" eyebrow="Learning progress" text="Your meaningful progress will appear after your first session." action="Start learning" />} /></Routes></div></div>
}
