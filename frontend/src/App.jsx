import { useEffect, useMemo, useState } from 'react'
import { NavLink, Route, Routes, useNavigate, useSearchParams } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Activity, AlertTriangle, Bot, ChevronRight, CircleCheck, GitBranch,
  LayoutDashboard, Moon, Play, RefreshCw, Settings, Sun, Terminal,
  Workflow, XCircle,
} from 'lucide-react'
import { Area, AreaChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis, BarChart, Bar } from 'recharts'
import api from './services/api'
import { formatDuration } from './services/pipeline'
import { websocketUrl } from './services/websocket'
import './App.css'

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/organizations', label: 'Organizations', icon: GitBranch },
  { to: '/projects', label: 'Projects', icon: Workflow },
  { to: '/pipelines', label: 'Pipelines', icon: Activity },
  { to: '/runs', label: 'Pipeline Runs', icon: Play },
  { to: '/analysis', label: 'Failure Analysis', icon: AlertTriangle },
  { to: '/self-healing', label: 'Self-Healing', icon: Bot },
  { to: '/recoveries', label: 'Recovery History', icon: RefreshCw },
  { to: '/insights', label: 'AI Insights', icon: Terminal },
  { to: '/settings', label: 'Settings', icon: Settings },
]

function useApi(path, options = {}) {
  return useQuery({ queryKey: [path], queryFn: async () => (await api.get(path)).data, ...options })
}

function StatusBadge({ status }) {
  const normalized = String(status || 'unknown').toLowerCase()
  const tone = ['succeeded', 'success', 'recovered', 'healthy'].includes(normalized) ? 'success' : ['failed', 'recovery_failed'].includes(normalized) ? 'danger' : 'warning'
  return <span className={`badge ${tone}`}>{status || 'Unknown'}</span>
}

function PageHeader({ title, subtitle, action }) {
  return <div className="page-header"><div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>{action}</div>
}

function App() {
  const [dark, setDark] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const queryClient = useQueryClient()
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  }, [dark])

  useEffect(() => {
    const socket = new WebSocket(websocketUrl(import.meta.env.VITE_API_BASE_URL, location))
    socket.onmessage = () => queryClient.invalidateQueries()
    return () => socket.close()
  }, [queryClient])

  return (
    <div className="app-shell">
      <aside className={sidebarOpen ? 'sidebar open' : 'sidebar'}>
        <div className="brand"><div className="brand-mark"><Workflow size={20} /></div><span>SelfHeal<span>AI</span></span></div>
        <nav>{nav.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} onClick={() => setSidebarOpen(false)} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}><Icon size={18} /><span>{label}</span></NavLink>)}</nav>
        <div className="sidebar-footer"><span className="live-dot" /> Backend connected</div>
      </aside>
      <div className="main">
        <header className="topbar">
          <button className="icon-button menu-button" onClick={() => setSidebarOpen(!sidebarOpen)}>☰</button>
          <div className="environment"><span>Environment</span><strong>Production</strong></div>
          <button className="icon-button" onClick={() => setDark(!dark)} aria-label="Toggle theme">{dark ? <Sun size={18} /> : <Moon size={18} />}</button>
          <div className="avatar">IO</div>
        </header>
        <main className="content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/organizations" element={<Organizations />} />
            <Route path="/projects" element={<Projects />} />
            <Route path="/pipelines" element={<Pipelines />} />
            <Route path="/runs" element={<Runs />} />
            <Route path="/analysis" element={<Analysis />} />
            <Route path="/self-healing" element={<SelfHealing />} />
            <Route path="/recoveries" element={<RecoveryHistory />} />
            <Route path="/insights" element={<AiInsights />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}

function Dashboard() {
  const summary = useApi('/api/v1/dashboard/summary')
  const trends = useApi('/api/v1/dashboard/trends')
  const categories = useApi('/api/v1/dashboard/failure-categories')
  const incidents = useApi('/api/v1/incidents')
  const s = summary.data || {}
  const cards = [
    ['Total Pipelines', s.total_pipelines, Activity], ['Successful Runs', s.successful_runs, CircleCheck],
    ['Failed Runs', s.failed_runs, XCircle], ['Running', s.running_pipelines, RefreshCw],
    ['Active Failures', s.active_failures, AlertTriangle], ['AI Analyzed', s.ai_analyzed_failures, Bot],
    ['Recoveries', s.recovery_attempts, RefreshCw], ['Verified', s.verified_recoveries, CircleCheck],
  ]
  return <>
    <PageHeader title="Operations Overview" subtitle={s.demo_mode ? 'Demo metrics - clearly labeled simulated data' : 'Live session metrics'} action={<span className="session-label">Current backend session</span>} />
    <div className="metric-grid">{cards.map(([label, value, Icon]) => <div className="metric-card" key={label}><div className="metric-icon"><Icon size={17} /></div><div><span>{label}</span><strong>{summary.isLoading ? '—' : value ?? 0}</strong></div></div>)}</div>
    <div className="chart-grid">
      <section className="panel"><div className="panel-header"><div><h2>Execution Trends</h2><p>Pipeline results over time</p></div></div><div className="chart"><ResponsiveContainer><AreaChart data={trends.data || []}><defs><linearGradient id="success" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#10b981" stopOpacity={0.25}/><stop offset="95%" stopColor="#10b981" stopOpacity={0}/></linearGradient></defs><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="date"/><YAxis/><Tooltip/><Legend/><Area type="monotone" dataKey="success" stroke="#10b981" fill="url(#success)"/><Area type="monotone" dataKey="failure" stroke="#ef4444" fillOpacity={0.08} fill="#ef4444"/></AreaChart></ResponsiveContainer></div></section>
      <section className="panel"><div className="panel-header"><div><h2>Failure Categories</h2><p>Current session distribution</p></div></div><div className="chart"><ResponsiveContainer><BarChart data={categories.data || []}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="category" hide/><YAxis/><Tooltip/><Bar dataKey="count" fill="#6366f1" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div></section>
    </div>
    <section className="panel"><div className="panel-header"><div><h2>Recent Failures</h2><p>Detected by monitoring or demo data</p></div></div><div className="table-wrap"><table><thead><tr><th>Incident</th><th>Pipeline</th><th>Category</th><th>Status</th><th></th></tr></thead><tbody>{(incidents.data || []).length ? incidents.data.map(i => <tr key={i.id}><td>{i.id}</td><td>{i.pipeline_name}</td><td>{i.failure_category}</td><td><StatusBadge status={i.status}/></td><td><ChevronRight size={16}/></td></tr>) : <tr><td colSpan="5" className="empty">No active incidents in this session</td></tr>}</tbody></table></div></section>
  </>
}

function Organizations() {
  const connection = useApi('/api/v1/azure-devops/connection')
  const c = connection.data || {}
  return <><PageHeader title="Organizations" subtitle="Azure DevOps connection scope"/><section className="panel"><div className="org-card"><div className="org-logo">AZ</div><div><h2>{c.organization || 'Not configured'}</h2><p>{c.connected ? 'Connected to Azure DevOps' : c.error || 'Connection unavailable'}</p></div><StatusBadge status={c.connected ? 'Connected' : 'Disconnected'}/></div></section></>
}

function Projects() {
  const projects = useApi('/api/v1/azure-devops/projects')
  return <><PageHeader title="Projects" subtitle="Accessible Azure DevOps projects"/><section className="panel table-wrap"><table><thead><tr><th>Project</th><th>State</th></tr></thead><tbody>{(projects.data || []).map(p => <tr key={p.id}><td>{p.name}</td><td><StatusBadge status={p.state || 'Active'}/></td></tr>)}</tbody></table></section></>
}

function Pipelines() {
  const pipelines = useApi('/api/v1/azure-devops/pipeline-summaries')
  const [search, setSearch] = useState('')
  const filtered = (pipelines.data || []).filter(p => p.name?.toLowerCase().includes(search.toLowerCase()))
  return <><PageHeader title="Pipelines" subtitle="Search and monitor pipeline definitions" action={<button className="secondary-button" onClick={() => pipelines.refetch()} disabled={pipelines.isFetching}><RefreshCw size={15}/> Refresh</button>}/><section className="panel"><input className="search" placeholder="Search pipelines..." value={search} onChange={e => setSearch(e.target.value)}/>{pipelines.isError && <p role="alert">Unable to load pipelines: {pipelines.error?.response?.data?.detail || pipelines.error.message}</p>}<div className="table-wrap"><table><thead><tr><th>Name</th><th>Project</th><th>Latest run</th><th>Status</th><th>Duration</th><th></th></tr></thead><tbody>{filtered.map(p => <tr key={p.id}><td><strong>{p.name}</strong></td><td>{p.project || '—'}</td><td>{p.latest_run ?? '—'}</td><td><StatusBadge status={p.status || 'unknown'}/></td><td>{p.duration || formatDuration(p.start_time, p.finish_time)}</td><td><button className="icon-button"><ChevronRight size={16}/></button></td></tr>)}</tbody></table></div></section></>
}

function Runs() {
  const navigate = useNavigate()
  const pipelines = useApi('/api/v1/azure-devops/pipelines')
  const [selectedId, setSelectedId] = useState('')
  const pipelineId = selectedId || pipelines.data?.[0]?.id
  const runs = useApi(pipelineId ? `/api/v1/azure-devops/pipelines/${pipelineId}/runs` : '/api/v1/none', { enabled: !!pipelineId })
  return <><PageHeader title="Pipeline Runs" subtitle="Execution history from Azure DevOps"/><section className="panel table-wrap"><select className="search" aria-label="Pipeline" value={pipelineId || ''} onChange={e => setSelectedId(e.target.value)}>{(pipelines.data || []).map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select><table><thead><tr><th>Run ID</th><th>Status</th><th>Branch</th><th>Commit</th><th>Started</th><th></th></tr></thead><tbody>{(runs.data || []).map(r => <tr key={r.id}><td>{r.id}</td><td><StatusBadge status={r.result || r.status}/></td><td>{r.branch || r.sourceBranch || '—'}</td><td>{r.commit || r.sourceVersion || '—'}</td><td>{r.start_time || r.startTime || '—'}</td><td><button className="icon-button" aria-label={`Analyze run ${r.id}`} onClick={() => navigate(`/analysis?pipeline=${pipelineId}&run=${r.id}`)}><ChevronRight size={16}/></button></td></tr>)}</tbody></table></section></>
}

function Analysis() {
  const [params, setParams] = useSearchParams()
  const [result, setResult] = useState({})
  const pipelines = useApi('/api/v1/azure-devops/pipelines')
  const pipelineId = params.get('pipeline') || pipelines.data?.[0]?.id
  const runs = useApi(pipelineId ? `/api/v1/azure-devops/pipelines/${pipelineId}/runs` : '/api/v1/none', { enabled: !!pipelineId })
  const runId = Number(params.get('run') || (runs.data?.find(r => r.result === 'failed') || runs.data?.[0])?.id) || null
  const logsQuery = useApi(`/api/v1/azure-devops/runs/${runId}/logs`, { enabled: !!runId })
  const logs = logsQuery.data?.logs || ''
  const analysis = result.runId === runId ? result.data : null
  const analyze = async () => {
    try {
      const response = await api.post('/api/v1/ai/analyze', { run_id: runId, logs, category: 'network_timeout' })
      setResult({ runId, data: response.data })
    } catch (e) {
      setResult({ runId, error: e?.response?.data?.detail || 'AI analysis failed' })
    }
  }
  return <><PageHeader title="Failure Analysis" subtitle="Sanitized logs and structured AI findings" action={<button className="primary-button" onClick={analyze} disabled={!logs}><Bot size={15}/> Analyze with AI</button>}/><select className="search" aria-label="Pipeline" value={pipelineId || ''} onChange={e => setParams({ pipeline: e.target.value })}>{(pipelines.data || []).map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select><select className="search" aria-label="Run" value={runId || ''} onChange={e => setParams({ pipeline: pipelineId, run: e.target.value })}>{(runs.data || []).map(r => <option key={r.id} value={r.id}>Run {r.id} - {r.result || r.status}</option>)}</select>{result.runId === runId && result.error && <div className="toast">{result.error}</div>}<div className="analysis-grid"><section className="panel"><div className="panel-header"><h2>Sanitized Log Viewer</h2><StatusBadge status="Sanitized"/></div><pre className="log-viewer">{logs || (logsQuery.isLoading ? 'Loading logs...' : logsQuery.error?.response?.data?.detail || 'No logs available')}</pre></section><section className="panel"><div className="panel-header"><h2>AI Root Cause</h2></div>{analysis ? <div className="analysis-content"><span className="category">{analysis.failure_category}</span><h3>{analysis.root_cause}</h3><p>{analysis.explanation}</p><div className="confidence"><span>Confidence</span><strong>{Math.round(analysis.confidence * 100)}%</strong></div><h4>Recommended remediation</h4>{analysis.recommended_actions?.map((action, i) => <div className="recommendation" key={i}><CircleCheck size={16}/><span>{action.description}</span></div>)}</div> : <div className="empty-state"><Bot size={30}/><p>Run analysis to identify the root cause.</p></div>}</section></div></>
}

function SelfHealing() {
  const incidents = useApi('/api/v1/incidents')
  const [toast, setToast] = useState('')
  const recover = async () => {
    const item = (incidents.data || [])[0]
    if (!item) { setToast('Create or detect an incident before requesting recovery'); return }
    const recovery = await api.post('/api/v1/recoveries', { incident_id: item.id, action: 'retry_pipeline', retry_count: item.retry_count || 0 })
    setToast(`Recovery ${recovery.data.id} awaiting approval`)
  }
  return <><PageHeader title="Self-Healing Center" subtitle="Policy-controlled recovery operations" action={<button className="primary-button" onClick={recover}>Request Recovery</button>}/>{toast && <div className="toast">{toast}</div>}<section className="panel"><div className="panel-header"><h2>Active Incidents</h2></div><div className="table-wrap"><table><thead><tr><th>Incident</th><th>Pipeline</th><th>Category</th><th>Status</th><th>Retries</th></tr></thead><tbody>{(incidents.data || []).map(i => <tr key={i.id}><td>{i.id}</td><td>{i.pipeline_name}</td><td>{i.failure_category}</td><td><StatusBadge status={i.status}/></td><td>{i.retry_count}</td></tr>)}</tbody></table></div></section></>
}

function RecoveryHistory() {
  const navigate = useNavigate()
  const [items, setItems] = useState([])
  useEffect(() => { api.get('/api/v1/incidents').then(() => setItems([])).catch(() => setItems([])) }, [])
  return <><PageHeader title="Recovery History" subtitle="Temporary records for the current backend session"/><section className="panel"><div className="empty-state"><RefreshCw size={30}/><p>No durable recovery history is available. Records expire when the backend restarts.</p><button className="secondary-button" onClick={() => navigate('/self-healing')}>Open Self-Healing</button></div></section></>
}

function AiInsights() {
  const categories = useApi('/api/v1/dashboard/failure-categories')
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const ask = async () => {
    const result = await api.post('/api/v1/ai/chat', { message: question })
    setAnswer(result.data.answer)
  }
  return <><PageHeader title="AI Insights" subtitle="Grounded operational summaries"/><div className="insights-grid"><section className="panel"><h2>Recurring Categories</h2>{(categories.data || []).slice(0, 7).map((item, i) => <div className="category-row" key={i}><span>{item.category}</span><strong>{item.count}</strong></div>)}</section><section className="panel"><h2>AI Assistant</h2><div className="chat-box">{answer && <div className="chat-answer">{answer}</div>}<div className="chat-input"><input value={question} onChange={e => setQuestion(e.target.value)} placeholder="Why did my pipeline fail?"/><button className="primary-button" onClick={ask}>Ask</button></div></div></section></div></>
}

function SettingsPage() {
  const connection = useApi('/api/v1/azure-devops/connection')
  const monitoring = useApi('/api/v1/monitoring/status')
  const [testResult, setTestResult] = useState('')
  const test = async () => {
    try { const r = await api.post('/api/v1/azure-devops/test-connection'); setTestResult(r.data.connected ? 'Connection successful' : 'Connection unavailable') } catch (e) { setTestResult(e?.response?.data?.detail || 'Connection test failed') }
  }
  return <><PageHeader title="Settings" subtitle="Environment-backed configuration"/><div className="settings-grid"><section className="panel"><h2>Azure DevOps</h2><label>Organization URL</label><input value={connection.data?.organization || ''} readOnly/><label>Project</label><input value={connection.data?.project || ''} readOnly/><div className="settings-actions"><StatusBadge status={connection.data?.connected ? 'Connected' : 'Disconnected'}/><button className="secondary-button" onClick={test}>Test connection</button></div>{testResult && <p className="form-result">{testResult}</p>}</section><section className="panel"><h2>Monitoring & Recovery</h2><div className="setting-row"><span>Polling interval</span><strong>{monitoring.data?.interval_seconds || 60}s</strong></div><div className="setting-row"><span>Recovery mode</span><strong>Manual approval</strong></div><div className="setting-row"><span>Maximum retries</span><strong>2</strong></div><p className="notice">Changes require backend environment variables and restart.</p></section></div></>
}

export default App
