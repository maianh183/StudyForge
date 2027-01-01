import { useEffect, useState } from 'react'
import { NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { getHealth, getProviderSettings } from './api'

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

function Settings() {
  const [settings, setSettings] = useState<{ primary_provider: string; fallback_providers: string[]; allow_paid_fallback: boolean } | null>(null)
  useEffect(() => { getProviderSettings().then(setSettings).catch(() => setSettings(null)) }, [])
  return <Page title="Settings" eyebrow="Workspace configuration"><div className="card settings"><div><span className="label">AI provider</span><h3>{settings?.primary_provider ?? 'Loading'}</h3><p>Credentials stay on the backend. The local mock provider works without an API key.</p></div><div className="setting-row"><span>Automatic fallback</span><span className={settings?.allow_paid_fallback ? 'pill warning' : 'pill'}>{settings?.allow_paid_fallback ? 'Paid fallback enabled' : 'Paid fallback off'}</span></div><div className="setting-row"><span>Fallback order</span><span>{settings?.fallback_providers.join(', ') || 'None configured'}</span></div></div></Page>
}

export default function App() {
  const location = useLocation()
  return <div className="app"><aside className="sidebar"><div className="brand"><div className="logo">S</div><div><strong>StudyForge</strong><small>Learn from your material</small></div></div><nav>{navigation.map(([path, label, icon]) => <NavLink key={path} to={path} className={({ isActive }) => isActive ? 'active' : ''}><span>{icon}</span>{label}</NavLink>)}</nav><div className="sidebar-foot"><span className="status-dot" />Local workspace<div className="version">Foundation · v0.1</div></div></aside><div className="content"><header><span className="mobile-title">{navigation.find(([path]) => path === location.pathname)?.[1] ?? 'StudyForge'}</span><span className="header-note">Document-first learning</span><button className="avatar" aria-label="Profile">L</button></header><Routes><Route path="/" element={<Dashboard />} /><Route path="/settings" element={<Settings />} /><Route path="/documents" element={<Placeholder title="Documents" eyebrow="Your library" text="Upload a document to start learning from it." action="Upload document" />} /><Route path="/courses" element={<Placeholder title="Courses" eyebrow="Structured learning" text="Generated courses will appear here." action="Create a course" />} /><Route path="/vocabulary" element={<Placeholder title="Vocabulary" eyebrow="Active recall" text="Create a vocabulary collection from a table or pasted text." action="New collection" />} /><Route path="/practice" element={<Placeholder title="Practice" eyebrow="Quiz engine" text="Choose a course or vocabulary collection to practice." action="Choose material" />} /><Route path="/review" element={<Placeholder title="Review" eyebrow="Targeted learning" text="Incorrect answers and weak areas will be collected here." action="View review queue" />} /><Route path="/statistics" element={<Placeholder title="Statistics" eyebrow="Learning progress" text="Your meaningful progress will appear after your first session." action="Start learning" />} /></Routes></div></div>
}
