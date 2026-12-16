import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { api } from './api';
import type {
  ChatConversation,
  PreviewApproval,
  ReferenceData,
  Settings as SettingsData,
  User,
  ValidationJob,
  Workspace,
  WorkspaceFile,
} from './api/types';
import './AetherApp.css';

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : 'The API request could not be completed.';
}

function DataState({ loading, error, empty, children }: {
  loading: boolean;
  error: string;
  empty: boolean;
  children: ReactNode;
}) {
  if (loading) return <div className="loading" aria-label="Loading"><span/><span/><span/></div>;
  if (error) return <div className="error-state" role="alert">{error}</div>;
  if (empty) return <div className="empty"><strong>No results yet</strong><p>There is no saved data for this view.</p></div>;
  return <>{children}</>;
}

function AuthGate({ onAuthenticated }: { onAuthenticated: (user: User) => void }) {
  const [registering, setRegistering] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = registering
        ? await api.createAccount({ name, email, password })
        : await api.login({ email, password });
      onAuthenticated(user);
    } catch (reason) {
      setError(errorText(reason));
    } finally {
      setLoading(false);
    }
  }

  return <section className="settings-layout">
    <form className="settings-form" onSubmit={submit}>
      <div className="eyebrow"><span/>Aether System</div>
      <h1>{registering ? 'Create your account' : 'Sign in'}</h1>
      {registering && <label>Name<input autoComplete="name" required value={name} onChange={(event) => setName(event.target.value)}/></label>}
      <label>Email<input type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)}/></label>
      <label>Password<input type="password" autoComplete={registering ? 'new-password' : 'current-password'} minLength={registering ? 8 : 1} required value={password} onChange={(event) => setPassword(event.target.value)}/></label>
      {error && <div className="error-state" role="alert">{error}</div>}
      <button className="primary" disabled={loading}>{loading ? 'Please wait…' : registering ? 'Create account' : 'Sign in'}</button>
      <button type="button" onClick={() => { setRegistering(!registering); setError(''); }}>
        {registering ? 'Use an existing account' : 'Create an account'}
      </button>
    </form>
  </section>;
}

function Shell({ page, user, onLogout, children }: {
  page: string;
  user: User;
  onLogout: () => void;
  children: ReactNode;
}) {
  const links = [
    ['workspaces', 'Workspaces', '/'],
    ['editor', 'Editor', '/workspace'],
    ['chat', 'Chat', '/chat'],
    ['jobs', 'Jobs', '/jobs'],
    ['settings', 'Settings', '/settings'],
  ];
  return <div className="app-shell">
    <header className="app-header">
      <div className="brand"><span className="brand-mark">A</span><strong>Aether System</strong></div>
      <div className="header-actions"><span>{user.name}</span><button className="avatar" title="Sign out" onClick={onLogout}>{user.initials}</button></div>
    </header>
    <nav className="app-nav" aria-label="Primary navigation">
      {links.map(([value, label, href]) => <a key={value} href={href} className={page === value ? 'active' : ''}>{label}</a>)}
      <a href="http://192.168.1.10" target="_blank" rel="noopener noreferrer">Dell laptop</a>
    </nav>
    <main>{children}</main>
  </div>;
}

function Workspaces({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [items, setItems] = useState<Workspace[]>([]);
  const [reference, setReference] = useState<ReferenceData | null>(null);
  const [settings, setSettings] = useState<SettingsData | null>(null);
  const [jobs, setJobs] = useState<ValidationJob[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [creating, setCreating] = useState(false);
  const [repository, setRepository] = useState('');
  const [branch, setBranch] = useState('main');
  const [runtime, setRuntime] = useState('');

  async function refresh() {
    setLoading(true);
    setError('');
    try {
      const [workspaces, data, accountSettings, runs] = await Promise.all([
        api.listWorkspaces(), api.getReferenceData(), api.getSettings(), api.listJobs(),
      ]);
      setItems(workspaces);
      setReference(data);
      setSettings(accountSettings);
      setJobs(runs);
      setRuntime((current) => current || data.runtimes[0] || '');
    } catch (reason) {
      setError(errorText(reason));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void refresh(); }, []);

  async function createWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    try {
      const created = await api.createWorkspace({ repository, branch, runtime });
      window.location.assign(`/workspace/${encodeURIComponent(created.workspaceId)}/editor`);
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  async function changeStatus(workspace: Workspace) {
    setError('');
    try {
      if (workspace.status === 'Running') await api.suspendWorkspace(workspace.id);
      else await api.resumeWorkspace(workspace.id);
      await refresh();
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  return <Shell page="workspaces" user={user} onLogout={onLogout}>
    <section className="hero">
      <div className="eyebrow"><span/>Workspace control plane</div>
      <h1>Development workspaces</h1>
      <p>Manage isolated projects and review their live validation state.</p>
      <div className="hero-actions">
        <button className="primary" onClick={() => setCreating(!creating)}>Create workspace</button>
        <a href="http://192.168.1.10" target="_blank" rel="noopener noreferrer" style={{ color: '#fff', fontWeight: 700 }}>
          Open Dell laptop (same network only; not remote desktop)
        </a>
      </div>
    </section>
    {creating && <form className="settings-form" onSubmit={createWorkspace}>
      <label>Repository<input required value={repository} onChange={(event) => setRepository(event.target.value)} placeholder="owner/repository"/></label>
      <label>Branch<input required value={branch} onChange={(event) => setBranch(event.target.value)}/></label>
      <label>Runtime<select required value={runtime} onChange={(event) => setRuntime(event.target.value)}>{(reference?.runtimes ?? []).map((value) => <option key={value}>{value}</option>)}</select></label>
      <button className="primary">Create</button>
    </form>}
    <section className="kpis">
      <div><span>Running</span><strong>{items.filter((item) => item.status === 'Running').length}</strong></div>
      <div><span>Workspace quota</span><strong>{settings?.workspaceQuota ?? '—'}</strong></div>
      <div><span>Validation jobs</span><strong>{jobs.length}</strong></div>
    </section>
    <DataState loading={loading} error={error} empty={!items.length}>
      <div className="table-wrap"><table><thead><tr><th>Workspace</th><th>Branch</th><th>Runtime</th><th>Activity</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>{items.map((item) => <tr key={item.id}>
          <td><a href={`/workspace/${encodeURIComponent(item.id)}/editor`}><strong>{item.name}</strong></a></td><td>{item.branch}</td><td>{item.runtime}</td><td>{item.activity}</td>
          <td><span className={item.status === 'Running' ? 'badge success' : 'badge'}>{item.status}</span></td>
          <td><button onClick={() => void changeStatus(item)}>{item.status === 'Running' ? 'Suspend' : 'Resume'}</button></td>
        </tr>)}</tbody>
      </table></div>
    </DataState>
  </Shell>;
}

function Editor({ user, onLogout }: { user: User; onLogout: () => void }) {
  const workspaceId = decodeURIComponent(window.location.pathname.split('/')[2] ?? '');
  const [files, setFiles] = useState<WorkspaceFile[]>([]);
  const [path, setPath] = useState('');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(Boolean(workspaceId));
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [previewUrl, setPreviewUrl] = useState('');
  const [previewApprovalId, setPreviewApprovalId] = useState('');

  useEffect(() => {
    if (!workspaceId) return;
    Promise.all([api.listFiles(workspaceId), api.getWorkspacePreview(workspaceId)])
      .then(([items, preview]) => {
        setFiles(items);
        if (items[0]) { setPath(items[0].path); setContent(items[0].content); }
        setPreviewUrl(preview?.url ?? '');
      })
      .catch((reason: unknown) => setError(errorText(reason)))
      .finally(() => setLoading(false));
  }, [workspaceId]);

  async function saveFile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setNotice('');
    try {
      const cleanPath = path.trim();
      const existing = files.find((item) => item.path === cleanPath);
      const saved = await api.saveFile(cleanPath, {
        workspaceId,
        content,
        ...(existing ? { expectedRevision: existing.revision } : {}),
      });
      setFiles(await api.listFiles(workspaceId));
      setPath(saved.path);
      setNotice(`Saved revision ${saved.revision}.`);
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  async function requestPreview() {
    setError('');
    setNotice('');
    try {
      const preview = await api.requestPreview({ workspaceId });
      setPreviewUrl('');
      setPreviewApprovalId(preview.approvalId);
      setNotice('Preview request submitted for approval.');
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  return <Shell page="editor" user={user} onLogout={onLogout}>
    {!workspaceId ? <section className="page-heading"><div><h1>Select a workspace</h1><p>Open a workspace from the Workspaces page to edit its files.</p></div><a href="/">Workspaces</a></section> : <section className="editor-layout">
      <aside className="sidebar"><div className="sidebar-title">Workspace files</div>
        {files.map((item) => <button className={item.path === path ? 'sidebar-item active' : 'sidebar-item'} key={item.path} onClick={() => { setPath(item.path); setContent(item.content); }}>{item.path}</button>)}
        <button onClick={() => { setPath('src/new-file.py'); setContent(''); }}>New file</button>
      </aside>
      <div className="editor-body">
        <div className="toolbar"><button className="primary" onClick={() => document.getElementById('editor-save')?.click()}>Save</button><button onClick={() => void requestPreview()}>Request preview</button></div>
        {error && <div className="error-state" role="alert">{error}</div>}{notice && <p role="status">{notice}</p>}
        <DataState loading={loading} error="" empty={!files.length && !path && !error}>
          <form onSubmit={saveFile}>
            <label>File path<input required value={path} onChange={(event) => setPath(event.target.value)}/></label>
            <textarea aria-label="File contents" rows={24} value={content} onChange={(event) => setContent(event.target.value)}/>
            <button id="editor-save" className="primary">Save file</button>
          </form>
        </DataState>
      </div>
      <aside className="preview-pane"><div className="preview-toolbar"><strong>Private preview</strong></div>
        {previewUrl ? <a href={previewUrl} target="_blank" rel="noreferrer">Open preview</a> : previewApprovalId ? <div className="empty"><strong>Approval required</strong><p>Request {previewApprovalId.slice(0, 8)} is awaiting review.</p><a href="/jobs">Review in Jobs and Previews</a></div> : <div className="empty"><strong>No active preview</strong><p>Approved previews use an isolated, expiring local URL.</p></div>}
      </aside>
    </section>}
  </Shell>;
}

function Chat({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [reference, setReference] = useState<ReferenceData | null>(null);
  const [workspaceId, setWorkspaceId] = useState('');
  const [messages, setMessages] = useState<ChatConversation[]>([]);
  const [message, setMessage] = useState('');
  const [languageMode, setLanguageMode] = useState('English');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.listWorkspaces(), api.getReferenceData()]).then(([items, data]) => {
      setWorkspaces(items);
      setWorkspaceId(items[0]?.id ?? '');
      setReference(data);
      setLanguageMode(data.languageModes[0] ?? 'English');
    }).catch((reason: unknown) => setError(errorText(reason))).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!workspaceId) { setMessages([]); return; }
    api.listMessages(workspaceId).then(setMessages).catch((reason: unknown) => setError(errorText(reason)));
  }, [workspaceId]);

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    try {
      await api.sendMessage({ workspaceId, message, languageMode });
      setMessage('');
      setMessages(await api.listMessages(workspaceId));
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  return <Shell page="chat" user={user} onLogout={onLogout}>
    <section className="chat-layout"><aside className="chat-sidebar"><h3>Workspace</h3>
      <select aria-label="Workspace" value={workspaceId} onChange={(event) => setWorkspaceId(event.target.value)}>{workspaces.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select>
      <h3>Language mode</h3><select value={languageMode} onChange={(event) => setLanguageMode(event.target.value)}>{(reference?.languageModes ?? []).map((mode) => <option key={mode}>{mode}</option>)}</select>
    </aside><div className="chat-main"><h2>Project chat</h2>
      <DataState loading={loading} error="" empty={!messages.length && !error}>
        {messages.map((item) => <article className="message" key={item.id}><span className="badge">{item.languageMode} · {item.review}</span><p><strong>You</strong><br/>{item.prompt}</p><p><strong>Aether</strong><br/>{item.response}</p></article>)}
      </DataState>
      {error && <div className="error-state" role="alert">{error}</div>}
      <form onSubmit={send}><label>Message<input required value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Ask about this workspace"/></label><button className="primary" disabled={!workspaceId}>Send</button></form>
    </div></section>
  </Shell>;
}

function Jobs({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [items, setItems] = useState<ValidationJob[]>([]);
  const [approvals, setApprovals] = useState<PreviewApproval[]>([]);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [workspaceId, setWorkspaceId] = useState('');
  const [checks, setChecks] = useState('tests');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  async function refresh() {
    const [jobs, available, previewApprovals] = await Promise.all([
      api.listJobs(),
      api.listWorkspaces(),
      api.listPreviewApprovals(),
    ]);
    setItems(jobs);
    setApprovals(previewApprovals);
    setWorkspaces(available);
    setWorkspaceId((current) => current || available[0]?.id || '');
  }

  useEffect(() => { void refresh().catch((reason: unknown) => setError(errorText(reason))).finally(() => setLoading(false)); }, []);

  async function runValidation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    try {
      await api.createValidationRun({ workspaceId, checks: checks.split(',').map((check) => check.trim()).filter(Boolean) });
      await refresh();
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  async function decidePreview(approvalId: string, decision: 'approve' | 'reject') {
    setError('');
    try {
      await api.decidePreviewApproval(approvalId, decision);
      await refresh();
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  return <Shell page="jobs" user={user} onLogout={onLogout}>
    <section className="page-heading"><div><div className="eyebrow"><span/>CI and previews</div><h1>Jobs and previews</h1></div></section>
    <form className="settings-form" onSubmit={runValidation}>
      <label>Workspace<select required value={workspaceId} onChange={(event) => setWorkspaceId(event.target.value)}>{workspaces.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <label>Checks<input value={checks} onChange={(event) => setChecks(event.target.value)} placeholder="tests, lint"/></label>
      <button className="primary" disabled={!workspaceId}>Run validation</button>
    </form>
    <DataState loading={loading} error={error} empty={!items.length}>
      <div className="job-grid">{items.map((job) => <article key={job.id}><div className="card-row"><span className="badge">{job.id}</span><span className="badge">{job.status}</span></div><h3>{job.name}</h3><p>{job.checks.join(', ')}</p><div className="muted">{job.commit} · {job.preview}</div></article>)}</div>
    </DataState>
    <section className="jobs-section">
      <h2>Preview approvals</h2>
      {!approvals.length ? <p className="muted">No preview requests yet.</p> : <div className="job-grid">{approvals.map((approval) => <article key={approval.approvalId}>
        <div className="card-row"><span className="badge">{approval.workspaceName}</span><span className="badge">{approval.jobStatus ?? approval.status}</span></div>
        <h3>{approval.commit}</h3>
        <p>{approval.resultSummary ?? `Requested ${new Date(approval.createdAt).toLocaleString()}. Static validation only; preview serving is disabled.`}</p>
        {approval.status === 'pending' && <div className="card-row"><button className="primary" onClick={() => void decidePreview(approval.approvalId, 'approve')}>Approve static check</button><button onClick={() => void decidePreview(approval.approvalId, 'reject')}>Reject</button></div>}
      </article>)}</div>}
    </section>
  </Shell>;
}

function Settings({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [value, setValue] = useState<SettingsData | null>(null);
  const [reference, setReference] = useState<ReferenceData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    Promise.all([api.getSettings(), api.getReferenceData()]).then(([settings, data]) => {
      setValue(settings);
      setReference(data);
    }).catch((reason: unknown) => setError(errorText(reason))).finally(() => setLoading(false));
  }, []);

  function update<K extends keyof SettingsData>(key: K, next: SettingsData[K]) {
    setValue((current) => current ? { ...current, [key]: next } : current);
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!value) return;
    setError('');
    setNotice('');
    try {
      const saved = await api.saveSettings({
        gitStatus: value.gitStatus,
        organization: value.organization,
        reviewPolicy: value.reviewPolicy,
        retention: value.retention,
        runningWorkspaces: value.runningWorkspaces,
        workspaceLimit: value.workspaceLimit,
        monthlyComputePercent: value.monthlyComputePercent,
      });
      setValue(saved);
      setNotice('Settings saved.');
    } catch (reason) {
      setError(errorText(reason));
    }
  }

  return <Shell page="settings" user={user} onLogout={onLogout}>
    <section className="settings-layout"><aside className="sidebar"><div className="sidebar-title">ACCOUNT</div><div className="sidebar-item active">{user.email}</div></aside>
      <form className="settings-form" onSubmit={save}><h2>Git and workspace policy</h2>
        <DataState loading={loading} error={error} empty={!value}>{value && <>
          <label>Git integration status<input value={value.gitStatus} onChange={(event) => update('gitStatus', event.target.value)}/></label>
          <label>Organization<select value={value.organization} onChange={(event) => update('organization', event.target.value)}>{Array.from(new Set([value.organization, ...(reference?.organizations ?? [])])).map((item) => <option key={item}>{item}</option>)}</select></label>
          <label>Review policy<select value={value.reviewPolicy} onChange={(event) => update('reviewPolicy', event.target.value)}>{(reference?.reviewPolicies ?? [value.reviewPolicy]).map((item) => <option key={item}>{item}</option>)}</select></label>
          <label>Workspace quota<input type="number" min={1} max={100} value={value.workspaceLimit} onChange={(event) => update('workspaceLimit', Number(event.target.value))}/><small>{value.workspaceQuota}</small></label>
          <label>Retention<select value={value.retention} onChange={(event) => update('retention', event.target.value)}>{(reference?.retentionOptions ?? [value.retention]).map((item) => <option key={item}>{item}</option>)}</select></label>
          <label>Monthly compute limit (%)<input type="number" min={0} max={100} value={value.monthlyComputePercent} onChange={(event) => update('monthlyComputePercent', Number(event.target.value))}/></label>
          {notice && <p role="status">{notice}</p>}
          <button className="primary">Save settings</button>
        </>}</DataState>
      </form>
    </section>
  </Shell>;
}

export default function AetherAppPlain() {
  const [user, setUser] = useState<User | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [sessionError, setSessionError] = useState('');

  useEffect(() => {
    api.getCurrentUser().then(setUser).catch((reason: unknown) => setSessionError(errorText(reason))).finally(() => setCheckingSession(false));
  }, []);

  async function logout() {
    await api.logout();
    setUser(null);
  }

  if (checkingSession) return <div className="loading" aria-label="Loading"><span/><span/><span/></div>;
  if (sessionError) return <div className="error-state" role="alert">{sessionError} <button onClick={() => window.location.reload()}>Retry</button></div>;
  if (!user) return <AuthGate onAuthenticated={setUser}/>;

  const path = window.location.pathname;
  if (path.startsWith('/chat')) return <Chat user={user} onLogout={() => void logout()}/>;
  if (path.startsWith('/jobs')) return <Jobs user={user} onLogout={() => void logout()}/>;
  if (path.startsWith('/settings')) return <Settings user={user} onLogout={() => void logout()}/>;
  if (path.startsWith('/workspace')) return <Editor user={user} onLogout={() => void logout()}/>;
  return <Workspaces user={user} onLogout={() => void logout()}/>;
}