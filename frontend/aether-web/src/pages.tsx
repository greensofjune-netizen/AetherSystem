import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Badge,
  Body1,
  Button,
  Card,
  CardFooter,
  CardHeader,
  CardPreview,
  Caption1,
  Dialog,
  DialogActions,
  DialogBody,
  DialogContent,
  DialogSurface,
  DialogTitle,
  Divider,
  Field,
  Input,
  MessageBar,
  Select,
  Table,
  TableBody,
  TableCell,
  TableHeader,
  TableHeaderCell,
  TableRow,
  Text,
  Textarea,
  Title1,
  Title2,
  Toolbar,
  ToolbarButton,
  Tooltip,
} from '@fluentui/react-components';
import {
  AddRegular,
  ArrowClockwiseRegular,
  ArrowRightRegular,
  BranchRegular,
  CheckmarkCircleRegular,
  ChatRegular,
  ClockRegular,
  CodeRegular,
  DocumentRegular,
  FolderOpenRegular,
  GridRegular,
  LockClosedRegular,
  PlayRegular,
  SearchRegular,
  SendRegular,
  ShieldCheckmarkRegular,
  SettingsRegular,
  WarningRegular,
} from '@fluentui/react-icons';
import { api } from './api';
import type {
  ChatConversation,
  ChatLanguageMode,
  Job,
  ReferenceData,
  Settings,
  Workspace,
} from './api/types';
import { useApiResource, type ApiResource } from './api/resource';
import { DataStatePanel, SectionHeading } from './components/DataState';
import { PageLayout, SidebarGroup } from './components/AppShell';

function ResourceBlock<T>({
  resource,
  retry,
  emptyTitle,
  emptyDescription,
  emptyAction,
  children,
}: {
  resource: ApiResource<T>;
  retry: () => void;
  emptyTitle?: string;
  emptyDescription?: string;
  emptyAction?: ReactNode;
  children: (value: T) => ReactNode;
}) {
  if (resource.kind !== 'data') {
    return (
      <DataStatePanel
        resource={resource}
        onRetry={retry}
        emptyTitle={emptyTitle}
        emptyDescription={emptyDescription}
        emptyAction={emptyAction}
      />
    );
  }
  return <>{children(resource.value)}</>;
}

function StatusBadge({ status }: { status: Workspace['status'] | Job['state'] }) {
  const color = status === 'Running' ? 'success' : status === 'Blocked' ? 'warning' : 'subtle';
  return <Badge appearance="filled" color={color}>{status}</Badge>;
}

function WorkspaceCreateDialog({
  referenceData,
  onCreated,
}: {
  referenceData: ReferenceData;
  onCreated: (workspace: Workspace) => void;
}) {
  const [open, setOpen] = useState(false);
  const [repository, setRepository] = useState('');
  const [branch, setBranch] = useState('main');
  const [runtime, setRuntime] = useState(referenceData.runtimes[0] ?? '');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setPending(true);
    try {
      const workspace = await api.createWorkspace({ repository, branch, runtime });
      onCreated(workspace);
      setOpen(false);
      setRepository('');
      setBranch('main');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to create the workspace.');
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <Button appearance="primary" icon={<AddRegular />} onClick={() => setOpen(true)}>Create workspace</Button>
      <Dialog open={open} onOpenChange={(_event, data) => setOpen(data.open)}>
        <DialogSurface>
          <form onSubmit={submit}>
            <DialogBody>
              <DialogTitle>Create a workspace</DialogTitle>
              <DialogContent className="dialog-form">
                <Field label="Repository" required>
                  <Input value={repository} onChange={(_event, data) => setRepository(data.value)} placeholder="Repository or project name" required />
                </Field>
                <Field label="Branch" required>
                  <Input value={branch} onChange={(_event, data) => setBranch(data.value)} required />
                </Field>
                <Field label="Runtime" required>
                  <Select value={runtime} onChange={event => setRuntime(event.target.value)} required>
                    {referenceData.runtimes.map(option => <option key={option} value={option}>{option}</option>)}
                  </Select>
                </Field>
                {error && <MessageBar intent="error">{error}</MessageBar>}
              </DialogContent>
              <DialogActions>
                <Button appearance="secondary" type="button" onClick={() => setOpen(false)}>Cancel</Button>
                <Button appearance="primary" type="submit" disabled={pending}>{pending ? 'Creating…' : 'Create isolated workspace'}</Button>
              </DialogActions>
            </DialogBody>
          </form>
        </DialogSurface>
      </Dialog>
    </>
  );
}

export function WorkspacesPage() {
  const navigate = useNavigate();
  const { resource, retry } = useApiResource('workspaces', () => api.listWorkspaces());
  const references = useApiResource('workspace-reference-data', () => api.getReferenceData());
  const [query, setQuery] = useState('');
  const [actionError, setActionError] = useState('');
  const total = resource.kind === 'data' ? resource.value.length : 0;
  const running = resource.kind === 'data' ? resource.value.filter(item => item.status === 'Running').length : 0;
  const suspended = resource.kind === 'data' ? resource.value.filter(item => item.status === 'Suspended').length : 0;

  async function changeWorkspace(workspace: Workspace, action: 'suspend' | 'resume' | 'delete') {
    if (action === 'delete' && !window.confirm(`Permanently delete ${workspace.name}? This cannot be undone.`)) return;
    setActionError('');
    try {
      if (action === 'delete') await api.deleteWorkspace(workspace.id);
      else if (action === 'suspend') await api.suspendWorkspace(workspace.id);
      else await api.resumeWorkspace(workspace.id);
      retry();
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : 'Workspace action failed.');
    }
  }

  return (
    <PageLayout sidebar={(
      <>
        <SidebarGroup title="Workspace">
          <span className="sidebar-entry active"><GridRegular />All workspaces</span>
          <span className="sidebar-entry"><ClockRegular />Recent</span>
          <span className="sidebar-entry"><ShieldCheckmarkRegular />Governed</span>
        </SidebarGroup>
        <Divider />
        <SidebarGroup title="Access">
          <span className="sidebar-entry"><FolderOpenRegular />Repositories</span>
          <span className="sidebar-entry"><LockClosedRegular />Policies</span>
        </SidebarGroup>
      </>
    )}>
      <section className="dashboard-hero">
        <div className="hero-mesh" aria-hidden="true" />
        <div className="hero-copy">
          <span className="eyebrow"><span />Engineering workspace</span>
          <Title1>Build with clear boundaries.</Title1>
          <Body1>Resume isolated environments, inspect changes, and validate before sharing.</Body1>
        </div>
        <div className="hero-actions">
          <ResourceBlock resource={references.resource} retry={references.retry}>
            {data => <WorkspaceCreateDialog referenceData={data} onCreated={workspace => navigate(`/workspace/${workspace.id}/editor`)} />}
          </ResourceBlock>
          <Button appearance="secondary" icon={<ArrowRightRegular />} onClick={() => navigate('/jobs')}>Review recent jobs</Button>
        </div>
      </section>

      <div className="page-title-row">
        <SectionHeading icon={<GridRegular />} title="Workspaces" detail="Isolated development environments" />
        <Toolbar aria-label="Workspace actions">
          <Tooltip content="Refresh workspace list" relationship="label">
            <ToolbarButton icon={<ArrowClockwiseRegular />} aria-label="Refresh workspace list" onClick={retry} />
          </Tooltip>
        </Toolbar>
      </div>

      <div className="metric-row" aria-label="Workspace summary">
        <Card className="metric-card"><span className="metric-icon"><GridRegular /></span><Caption1>Total</Caption1><strong>{total}</strong><Caption1>Isolated environments</Caption1></Card>
        <Card className="metric-card"><span className="metric-icon success"><CheckmarkCircleRegular /></span><Caption1>Running</Caption1><strong>{running}</strong><Caption1>Available now</Caption1></Card>
        <Card className="metric-card"><span className="metric-icon warning"><ClockRegular /></span><Caption1>Suspended</Caption1><strong>{suspended}</strong><Caption1>Resumable</Caption1></Card>
      </div>

      {actionError && <MessageBar intent="error">{actionError}</MessageBar>}
      <Card className="table-card">
        <CardHeader header={<Title2>All workspaces</Title2>} description="Your recent isolated environments" />
        <div className="table-toolbar">
          <Field label="Search workspaces" className="search-control">
            <Input contentBefore={<SearchRegular />} value={query} onChange={(_event, data) => setQuery(data.value)} placeholder="Name, branch, or runtime" />
          </Field>
          <Caption1>Workspace actions require review</Caption1>
        </div>
        <ResourceBlock
          resource={resource}
          retry={retry}
          emptyTitle="No workspaces match"
          emptyDescription="Create a workspace or change your search to see environments."
          emptyAction={references.resource.kind === 'data' ? (
            <WorkspaceCreateDialog referenceData={references.resource.value} onCreated={() => retry()} />
          ) : undefined}
        >
          {workspaces => {
            const filtered = workspaces.filter(workspace => `${workspace.name} ${workspace.branch} ${workspace.runtime}`.toLowerCase().includes(query.toLowerCase()));
            if (filtered.length === 0) return (
              <DataStatePanel
                resource={{ kind: 'empty' }}
                onRetry={retry}
                emptyTitle="No workspaces match"
                emptyDescription="Try a different search, or create a new workspace."
                emptyAction={references.resource.kind === 'data' ? <WorkspaceCreateDialog referenceData={references.resource.value} onCreated={() => retry()} /> : undefined}
              />
            );
            return (
              <div className="table-scroll">
                <Table aria-label="All workspaces">
                  <TableHeader><TableRow>
                    <TableHeaderCell>Workspace</TableHeaderCell><TableHeaderCell>Branch</TableHeaderCell>
                    <TableHeaderCell>Runtime</TableHeaderCell><TableHeaderCell>Latest activity</TableHeaderCell>
                    <TableHeaderCell>Status</TableHeaderCell><TableHeaderCell>Actions</TableHeaderCell>
                  </TableRow></TableHeader>
                  <TableBody>
                    {filtered.map(workspace => (
                      <TableRow key={workspace.id}>
                        <TableCell><div className="workspace-cell"><span className="workspace-glyph"><CodeRegular /></span><div><Text weight="semibold">{workspace.name}</Text><Caption1>Workspace {workspace.id.slice(-2).toUpperCase()}</Caption1></div></div></TableCell>
                        <TableCell><span className="inline-meta"><BranchRegular />{workspace.branch}</span></TableCell>
                        <TableCell>{workspace.runtime}</TableCell><TableCell>{workspace.activity}</TableCell>
                        <TableCell><StatusBadge status={workspace.status} /></TableCell>
                        <TableCell>
                          <div className="row-actions">
                            <Button size="small" appearance="secondary" icon={<ArrowRightRegular />} onClick={() => navigate(`/workspace/${workspace.id}/editor`)}>{workspace.status === 'Suspended' ? 'Resume' : 'Open'}</Button>
                            <Button size="small" appearance="subtle" onClick={() => void changeWorkspace(workspace, workspace.status === 'Running' ? 'suspend' : 'resume')}>
                              {workspace.status === 'Running' ? 'Suspend' : 'Start'}
                            </Button>
                            <Button size="small" appearance="subtle" className="danger-action" onClick={() => void changeWorkspace(workspace, 'delete')}>Delete</Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            );
          }}
        </ResourceBlock>
      </Card>
    </PageLayout>
  );
}

export function EditorPage() {
  const { id = '' } = useParams();
  const { resource, retry } = useApiResource(`editor-files-${id}`, () => id ? api.listEditorFiles(id) : Promise.resolve([]));
  const preview = useApiResource(`workspace-preview-${id}`, () => id ? api.getWorkspacePreview(id) : Promise.resolve(null));
  const [activePath, setActivePath] = useState('');
  const [content, setContent] = useState('');
  const [saveMessage, setSaveMessage] = useState('');
  const [saveError, setSaveError] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [jobMessage, setJobMessage] = useState('');

  const files = resource.kind === 'data' ? resource.value : [];
  useEffect(() => {
    if (!activePath && files[0]) setActivePath(files[0].path);
  }, [activePath, files]);
  const activeFile = files.find(file => file.path === activePath) ?? files[0];
  useEffect(() => {
    if (activeFile) setContent(activeFile.content);
  }, [activeFile?.path, activeFile?.content]);

  async function saveFile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeFile) return;
    setIsSaving(true);
    setSaveError('');
    setSaveMessage('');
    try {
      await api.saveEditorFile(id, activeFile.path, content, activeFile.revision);
      setSaveMessage('Saved');
      retry();
    } catch (cause) {
      setSaveError(cause instanceof Error ? cause.message : 'Unable to save this file.');
    } finally {
      setIsSaving(false);
    }
  }

  async function runValidation() {
    setJobMessage('');
    try {
      const job = await api.runValidation(id);
      setJobMessage(`Validation ${job.id} is running.`);
    } catch (cause) {
      setJobMessage(cause instanceof Error ? cause.message : 'Unable to start validation.');
    }
  }

  async function requestPreview() {
    setJobMessage('');
    try {
      const request = await api.requestPreview(id);
      setJobMessage(`Preview request ${request.approvalId.slice(0, 8)} is awaiting approval. Review it in Jobs and Previews.`);
    } catch (cause) {
      setJobMessage(cause instanceof Error ? cause.message : 'Unable to request a preview.');
    }
  }

  return (
    <div className="editor-page">
      <div className="page-title-row">
        <SectionHeading icon={<CodeRegular />} title="Workspace editor" detail={id || 'No workspace selected'} />
        <div className="editor-actions">
          <Badge appearance="filled" color={saveMessage ? 'success' : 'subtle'}>{saveMessage || activeFile?.state || 'Ready'}</Badge>
          <Button appearance="secondary" icon={<PlayRegular />} onClick={() => void runValidation()}>Run validation</Button>
          <Button appearance="secondary" onClick={() => void requestPreview()}>Request preview</Button>
        </div>
      </div>
      {jobMessage && <MessageBar intent="info">{jobMessage}</MessageBar>}
      <div className="editor-grid">
        <Card className="file-list-card">
          <CardHeader header={<Title2>Open files</Title2>} description={`${files.length} files in this workspace`} />
          <ResourceBlock resource={resource} retry={retry} emptyTitle="No files found" emptyDescription="This workspace has no files to edit yet.">
            {items => <div className="file-list">{items.map(file => (
              <Button
                key={file.path}
                appearance={activeFile?.path === file.path ? 'primary' : 'subtle'}
                className="file-list-item"
                icon={<DocumentRegular />}
                onClick={() => { setActivePath(file.path); setSaveMessage(''); }}
              >
                <span><strong>{file.path.split('/').at(-1)}</strong><small>{file.language} · {file.diagnostic}</small></span>
              </Button>
            ))}</div>}
          </ResourceBlock>
        </Card>

        <div className="editor-workbench">
          <Card className="code-card">
            <div className="editor-tabbar"><span className="editor-tab"><DocumentRegular />{activeFile?.path.split('/').at(-1) ?? 'No file selected'}</span><Caption1>{activeFile?.language ?? 'Workspace'}</Caption1></div>
            <ResourceBlock resource={resource} retry={retry} emptyTitle="Choose a file" emptyDescription="Files will appear here when the workspace is ready.">
              {() => (
                <form onSubmit={saveFile} className="code-form">
                  <Field label="File contents">
                    <Textarea className="code-editor" resize="vertical" value={content} onChange={(_event, data) => { setContent(data.value); setSaveMessage(''); }} spellCheck={false} />
                  </Field>
                  {saveError && <MessageBar intent="error">{saveError}</MessageBar>}
                  <div className="editor-actions"><Caption1>{activeFile?.diagnostic}</Caption1><Button type="submit" appearance="primary" icon={<CheckmarkCircleRegular />} disabled={isSaving}>{isSaving ? 'Saving…' : 'Save file'}</Button></div>
                </form>
              )}
            </ResourceBlock>
          </Card>

          <div className="editor-lower-grid">
            <Card className="preview-card">
              <CardHeader header={<Title2>Private preview</Title2>} description="Ephemeral workspace environment" />
              <ResourceBlock resource={preview.resource} retry={preview.retry} emptyTitle="Preview not available" emptyDescription="Run validation to request an ephemeral preview.">
                {item => <>
                  <CardPreview className="preview-image"><iframe className="workspace-preview" title="Isolated workspace preview" src={item.url} sandbox="allow-scripts" referrerPolicy="no-referrer" /></CardPreview>
                  <div className="preview-copy"><Text weight="semibold">{item.title}</Text><Caption1>{item.description}</Caption1><a href={item.url} target="_blank" rel="noreferrer">Open preview <ArrowRightRegular /></a></div>
                </>}
              </ResourceBlock>
            </Card>
            <Card className="diagnostics-card">
              <CardHeader header={<Title2>Selected file</Title2>} description="Workspace file details" />
              {activeFile ? <div className="diagnostic-row"><DocumentRegular /><span><Text weight="semibold">{activeFile.path}</Text><Caption1>{activeFile.language} · revision {activeFile.revision}</Caption1></span><Badge color="subtle">{activeFile.state}</Badge></div> : <Caption1>No file selected.</Caption1>}
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}

export function ChatPage() {
  const workspaces = useApiResource('chat-workspaces', () => api.listWorkspaces());
  const activeWorkspace = workspaces.resource.kind === 'data' ? workspaces.resource.value[0] : undefined;
  const workspaceId = activeWorkspace?.id ?? '';
  const { resource, retry } = useApiResource(`chat-conversations-${workspaceId}`, () => workspaceId ? api.listChatConversations(workspaceId) : Promise.resolve([]));
  const references = useApiResource('chat-reference-data', () => api.getReferenceData());
  const [message, setMessage] = useState('');
  const [languageMode, setLanguageMode] = useState<ChatLanguageMode>('English');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const conversations = resource.kind === 'data' ? resource.value : [];

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    if (!workspaceId) {
      setError('Create a workspace before starting a conversation.');
      return;
    }
    setPending(true);
    try {
      await api.sendChatMessage({ workspaceId, message, languageMode });
      setMessage('');
      retry();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to send the message.');
    } finally {
      setPending(false);
    }
  }

  return (
    <PageLayout sidebar={(
      <>
        <SidebarGroup title="Workspace">
          <span className="sidebar-entry active"><CodeRegular />{activeWorkspace?.name ?? 'No workspace available'}</span>
          <span className="sidebar-entry"><FolderOpenRegular />Source files</span>
          <span className="sidebar-entry"><ClockRegular />Review queue</span>
        </SidebarGroup>
        <Divider />
        <SidebarGroup title="This conversation">
          {conversations.map(conversation => <span className="sidebar-entry conversation-link" key={conversation.id}>{conversation.title}</span>)}
        </SidebarGroup>
      </>
    )}>
      <div className="page-title-row"><SectionHeading icon={<ChatRegular />} title="Project chat" detail={activeWorkspace ? `${activeWorkspace.name} / ${activeWorkspace.branch}` : 'No workspace selected'} /><Button appearance="secondary" icon={<AddRegular />} onClick={() => { setMessage(''); }}>New conversation</Button></div>
      <div className="chat-grid">
        <Card className="language-card">
          <CardHeader header={<Title2>Language mode</Title2>} description="Choose a reviewed response mode" />
          <ResourceBlock resource={references.resource} retry={references.retry} emptyTitle="Modes unavailable" emptyDescription="Language options could not be loaded.">
            {data => <Field label="Mode" validationState={languageMode === 'Egyptian transliteration' ? 'warning' : 'none'} validationMessage={languageMode === 'Egyptian transliteration' ? 'Unsupported generated forms are blocked from display.' : undefined}>
              <Select value={languageMode} onChange={event => setLanguageMode(event.target.value as ChatLanguageMode)}>
                {data.languageModes.map(mode => <option key={mode} value={mode}>{mode}</option>)}
              </Select>
            </Field>}
          </ResourceBlock>
          <Divider />
          <div className="mode-summary"><Caption1>Current mode</Caption1><Text weight="semibold">{languageMode}</Text><Caption1>Display policy</Caption1><Badge appearance="filled" color={languageMode === 'English' ? 'success' : 'warning'}>{languageMode === 'English' ? 'Not required' : 'Review required'}</Badge></div>
          <div className="mode-reference"><Text weight="semibold">Latin</Text><Caption1>Reviewed phrasebook · Display safe</Caption1><Text weight="semibold">Egyptian transliteration</Text><Caption1>Unsupported generated form · Fail closed</Caption1></div>
        </Card>

        <Card className="conversation-card">
          <CardHeader header={<Title2>Conversation</Title2>} description="Project context is limited to the selected workspace" />
          <ResourceBlock resource={resource} retry={retry} emptyTitle="Start with a question" emptyDescription="Messages for this workspace will appear here." emptyAction={<Button appearance="primary" onClick={() => document.getElementById('chat-prompt')?.focus()}>Write a prompt</Button>}>
            {items => <div className="conversation-list">{items.slice(0, 4).map((conversation: ChatConversation) => (
              <article className="chat-message" key={conversation.id}>
                <div className="message-author"><span className="assistant-mark">A</span><Text weight="semibold">Aether</Text><Caption1>{conversation.languageMode}</Caption1></div>
                <p className="user-prompt">{conversation.prompt}</p>
                <div className="assistant-response"><Body1>{conversation.response}</Body1><div className="response-meta"><Badge appearance="filled" color={conversation.responseState === 'Streaming' ? 'success' : 'warning'}>{conversation.responseState}</Badge><Caption1>{conversation.review}</Caption1></div></div>
              </article>
            ))}</div>}
          </ResourceBlock>
          <form className="chat-composer" onSubmit={sendMessage}>
            <Field label="Message" hint="Responses are grounded in the selected workspace and reviewed language mode.">
              <Textarea id="chat-prompt" value={message} onChange={(_event, data) => setMessage(data.value)} placeholder="Ask about the workspace…" rows={3} required />
            </Field>
            {error && <MessageBar intent="error">{error}</MessageBar>}
            <div className="composer-actions"><Caption1>{message.length}/2000</Caption1><Button type="submit" appearance="primary" icon={<SendRegular />} disabled={!workspaceId || pending || !message.trim() || message.length > 2000}>{pending ? 'Sending…' : 'Send message'}</Button></div>
          </form>
        </Card>
      </div>
    </PageLayout>
  );
}

export function JobsPage() {
  const { resource, retry } = useApiResource('jobs', () => api.listJobs());
  const approvals = useApiResource('preview-approvals', () => api.listPreviewApprovals());
  const workspaces = useApiResource('job-workspaces', () => api.listWorkspaces());
  const activeWorkspace = workspaces.resource.kind === 'data' ? workspaces.resource.value[0] : undefined;
  const workspaceId = activeWorkspace?.id ?? '';
  const preview = useApiResource(`jobs-preview-image-${workspaceId}`, () => workspaceId ? api.getWorkspacePreview(workspaceId) : Promise.resolve(null));
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState(false);
  const [reviewingApproval, setReviewingApproval] = useState('');

  async function runValidation() {
    setPending(true);
    setMessage('');
    if (!workspaceId) {
      setMessage('Create a workspace before starting validation.');
      setPending(false);
      return;
    }
    try {
      await api.runValidation(workspaceId);
      setMessage('Validation run created.');
      retry();
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Could not create a validation run.');
    } finally {
      setPending(false);
    }
  }

  async function decidePreview(approvalId: string, decision: 'approve' | 'reject') {
    setReviewingApproval(approvalId);
    setMessage('');
    try {
      await api.decidePreviewApproval(approvalId, decision);
      setMessage(decision === 'approve' ? 'Static preview check approved and queued.' : 'Preview request rejected.');
      approvals.retry();
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Unable to review this preview request.');
    } finally {
      setReviewingApproval('');
    }
  }

  return (
    <PageLayout sidebar={(
      <>
        <SidebarGroup title="Jobs"><span className="sidebar-entry active"><ClockRegular />All jobs</span><span className="sidebar-entry"><PlayRegular />Running</span><span className="sidebar-entry"><ShieldCheckmarkRegular />Needs approval</span></SidebarGroup>
        <Divider />
        <SidebarGroup title="Views"><span className="sidebar-entry"><LockClosedRegular />Private previews</span></SidebarGroup>
      </>
    )}>
      <div className="page-title-row">
        <SectionHeading icon={<ClockRegular />} title="Jobs and Previews" detail="Validation runs and ephemeral environments" />
        <div className="toolbar-actions"><Button appearance="subtle" icon={<ArrowClockwiseRegular />} onClick={retry}>Refresh</Button><Button appearance="primary" icon={<PlayRegular />} disabled={pending || !workspaceId} onClick={() => void runValidation()}>{pending ? 'Starting…' : 'Run validation'}</Button></div>
      </div>
      {message && <MessageBar intent={message.includes('failed') || message.includes('Could not') ? 'error' : 'info'}>{message}</MessageBar>}
      {resource.kind === 'data' && resource.value.some(job => job.state === 'Blocked') && (
        <MessageBar intent="warning" icon={<WarningRegular />}>A validation run failed and requires review.</MessageBar>
      )}
      <Card className="table-card jobs-table-card">
        <CardHeader header={<Title2>Validation history</Title2>} description="Builds, test runs, and preview gates" />
        <ResourceBlock resource={resource} retry={retry} emptyTitle="No validation jobs" emptyDescription="Run validation to start a workspace check." emptyAction={<Button appearance="primary" icon={<PlayRegular />} onClick={() => void runValidation()}>Create validation run</Button>}>
          {items => <div className="table-scroll"><Table aria-label="Validation jobs"><TableHeader><TableRow><TableHeaderCell>Job</TableHeaderCell><TableHeaderCell>Validation</TableHeaderCell><TableHeaderCell>Preview</TableHeaderCell><TableHeaderCell>Status</TableHeaderCell><TableHeaderCell>Actions</TableHeaderCell></TableRow></TableHeader><TableBody>
            {items.map(job => <TableRow key={job.id}>
              <TableCell><Text weight="semibold">{job.id}</Text><Caption1 className="table-secondary">{job.name}</Caption1></TableCell>
              <TableCell>{job.checks}</TableCell><TableCell>{job.preview}</TableCell><TableCell><StatusBadge status={job.state} /></TableCell>
              <TableCell>{job.state === 'Running' ? <Button size="small" appearance="subtle" disabled>In progress</Button> : <Button size="small" appearance="subtle" onClick={() => void runValidation()}>Rebuild</Button>}</TableCell>
            </TableRow>)}
          </TableBody></Table></div>}
        </ResourceBlock>
      </Card>
      <div className="section-title-inline"><SectionHeading icon={<LockClosedRegular />} title="Preview queue" detail="Ephemeral environments" /></div>
      <ResourceBlock resource={approvals.resource} retry={approvals.retry} emptyTitle="No preview requests" emptyDescription="Request a preview from the editor to start the approval flow.">
        {requests => <div className="preview-queue">{requests.map(request => <Card className="preview-queue-card" key={request.approvalId}>
          <CardHeader header={<Text weight="semibold">{request.workspaceName}</Text>} description={`Commit ${request.commit} · ${request.jobStatus ?? request.status}`} />
          <div className="preview-copy">
            <Caption1>Verified worker result: {request.resultSummary ?? 'No worker result yet.'}</Caption1>
            {request.previewUrl && <a href={request.previewUrl} target="_blank" rel="noreferrer">Open isolated preview <ArrowRightRegular /></a>}
            {request.expiresAt && <Caption1>Expires {new Date(request.expiresAt).toLocaleString()}</Caption1>}
            {request.status === 'pending' && <div className="toolbar-actions">
              <Button appearance="primary" disabled={reviewingApproval === request.approvalId} onClick={() => void decidePreview(request.approvalId, 'approve')}>Approve static check</Button>
              <Button appearance="secondary" disabled={reviewingApproval === request.approvalId} onClick={() => void decidePreview(request.approvalId, 'reject')}>Reject</Button>
            </div>}
          </div>
        </Card>)}</div>}
      </ResourceBlock>
      <div className="preview-queue">
        <ResourceBlock resource={resource} retry={retry} emptyTitle="No previews" emptyDescription="Private preview environments appear here after validation.">
          {items => items.map(job => <Card className="preview-queue-card" key={job.id}>
            <ResourceBlock resource={preview.resource} retry={preview.retry} emptyTitle="">
              {image => <CardPreview className="queue-image"><img src={image.imageUrl} alt={`${job.name} preview thumbnail`} /></CardPreview>}
            </ResourceBlock>
            <CardHeader header={<Text weight="semibold">{job.name}</Text>} description={`Live validation preview for job ${job.id}.`} />
            <CardFooter><StatusBadge status={job.state} /><Caption1>{job.preview}</Caption1></CardFooter>
          </Card>)}
        </ResourceBlock>
      </div>
    </PageLayout>
  );
}

export function SettingsPage() {
  const { resource, retry } = useApiResource('settings', () => api.getSettings());
  const references = useApiResource('settings-reference-data', () => api.getReferenceData());
  const [draft, setDraft] = useState<Settings | null>(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const settings = resource.kind === 'data' ? resource.value : null;

  useEffect(() => {
    if (settings) setDraft({ ...settings });
  }, [settings]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft) return;
    setPending(true);
    setError('');
    setMessage('');
    try {
      await api.saveSettings(draft);
      setMessage('Settings saved and synchronized.');
      retry();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to save settings.');
    } finally {
      setPending(false);
    }
  }

  return (
    <PageLayout sidebar={(
      <>
        <SidebarGroup title="Workspace"><span className="sidebar-entry active"><SettingsRegular />General</span><span className="sidebar-entry"><LockClosedRegular />Secrets</span><span className="sidebar-entry"><ClockRegular />Sync</span></SidebarGroup>
        <Divider />
        <SidebarGroup title="Integrations"><span className="sidebar-entry"><BranchRegular />GitHub</span><span className="sidebar-entry"><CodeRegular />Source control</span></SidebarGroup>
      </>
    )}>
      <div className="page-title-row"><SectionHeading icon={<SettingsRegular />} title="Workspace settings" detail="Manage integrations, review policy, and runtime capacity" /></div>
      <div className="settings-layout">
        <ResourceBlock resource={resource} retry={retry} emptyTitle="Settings unavailable" emptyDescription="Workspace settings could not be loaded.">
          {settingsData => <ResourceBlock resource={references.resource} retry={references.retry} emptyTitle="Configuration unavailable" emptyDescription="Settings options could not be loaded.">
            {options => {
              const current = draft ?? settingsData;
              const update = (patch: Partial<Settings>) => setDraft(value => ({ ...(value ?? settingsData), ...patch }));
              return <form className="settings-form" onSubmit={save}>
                <Card className="settings-card">
                  <CardHeader header={<div className="settings-card-heading"><BranchRegular /><Title2>Git integration</Title2></div>} description={<Badge appearance="filled" color="success">{settingsData.gitStatus}</Badge>} />
                  <div className="settings-card-body">
                    <div className="setting-row"><div><Text weight="semibold">Provider</Text><Caption1 className="setting-description">Signed in account</Caption1></div><div className="setting-control"><Text weight="semibold">GitHub OAuth</Text></div></div>
                    <div className="setting-row"><div><Text weight="semibold">Organization</Text><Caption1 className="setting-description">Repository access scope</Caption1></div><div className="setting-control"><Field label="Organization"><Select value={current.organization} onChange={event => update({ organization: event.target.value })}>{options.organizations.map(value => <option key={value} value={value}>{value}</option>)}</Select></Field></div></div>
                  </div>
                </Card>
                <Card className="settings-card">
                  <CardHeader header={<div className="settings-card-heading"><ShieldCheckmarkRegular /><Title2>Security and review</Title2></div>} description="Changes to protected actions are auditable" />
                  <div className="settings-card-body">
                    <div className="setting-row"><div><Text weight="semibold">Review policy</Text><Caption1 className="setting-description">Applies to code and environment actions</Caption1></div><div className="setting-control"><Field label="Review policy" validationState={current.reviewPolicy === 'Destructive actions require approval' ? 'warning' : 'none'} validationMessage={current.reviewPolicy === 'Destructive actions require approval' ? 'Protected and destructive actions require explicit approval.' : undefined}><Select value={current.reviewPolicy} onChange={event => update({ reviewPolicy: event.target.value })}>{options.reviewPolicies.map(value => <option key={value} value={value}>{value}</option>)}</Select></Field></div></div>
                    <div className="setting-row"><div><Text weight="semibold">Retention</Text><Caption1 className="setting-description">Inactive workspace runtime data</Caption1></div><div className="setting-control"><Field label="Retention"><Select value={current.retention} onChange={event => update({ retention: event.target.value })}>{options.retentionOptions.map(value => <option key={value} value={value}>{value}</option>)}</Select></Field></div></div>
                  </div>
                </Card>
                {(error || message) && <MessageBar intent={error ? 'error' : 'success'}>{error || message}</MessageBar>}
                <div className="form-actions"><Button appearance="secondary" type="button" onClick={() => setDraft({ ...settingsData })}>Discard changes</Button><Button appearance="primary" type="submit" disabled={pending}>{pending ? 'Saving…' : 'Save workspace settings'}</Button></div>
              </form>;
            }}
          </ResourceBlock>}
        </ResourceBlock>

        <Card className="quota-card">
          <CardHeader header={<div className="settings-card-heading"><GridRegular /><Title2>Workspace quota</Title2></div>} description="Current runtime capacity" />
          {settings && <div className="quota-content">
            <div className="quota-summary"><strong>{settings.runningWorkspaces} of {settings.workspaceLimit}</strong><Badge appearance="filled" color="subtle">running</Badge></div>
            <div className="quota-track" role="progressbar" aria-label="Running workspaces" aria-valuemin={0} aria-valuemax={settings.workspaceLimit} aria-valuenow={settings.runningWorkspaces}><span style={{ width: `${Math.min(100, settings.runningWorkspaces / settings.workspaceLimit * 100)}%` }} /></div>
            <div className="quota-row"><Caption1>Running workspaces</Caption1><Text>{settings.runningWorkspaces} / {settings.workspaceLimit}</Text></div>
            <div className="quota-row"><Caption1>Available slots</Caption1><Text>{settings.workspaceLimit - settings.runningWorkspaces}</Text></div>
            <div className="quota-row"><Caption1>Monthly compute</Caption1><Text>{settings.monthlyComputePercent}%</Text></div>
          </div>}
        </Card>
      </div>
      <Divider />
      <div className="settings-sync"><CheckmarkCircleRegular /><Caption1>All changes synchronize across workspaces · US East</Caption1></div>
    </PageLayout>
  );
}