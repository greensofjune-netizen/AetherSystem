import type { ApiClient, ChatConversation, EditorFile, Job, ReferenceData, SequenceOutcome, Settings, TaskSequenceRun, TaskSequenceStepInput, User, Workspace } from './types';

type PreviewState = 'data' | 'empty' | 'error' | 'loading';

function getPreviewState(): PreviewState {
  return 'data';
}

const demoUser: User = {
  id: 'user-maya-chen', name: 'Maya Chen', initials: 'MC', email: 'maya.chen@aether.local',
  role: 'Workspace administrator', avatarUrl: 'https://i.pravatar.cc/96?u=maya-chen',
};
const accounts = new Map<string, { user: User; password: string }>([[demoUser.email, { user: demoUser, password: 'AetherDemo24!' }]]);
const referenceData: ReferenceData = {
  runtimes: ['TypeScript 24', 'Python 3.15'],
  languageModes: ['English', 'Latin', 'Egyptian transliteration'],
  organizations: ['Aetheria Engineering', 'Personal repositories'],
  reviewPolicies: ['Destructive actions require approval', 'All actions require approval', 'Production actions require approval'],
  retentionOptions: ['24 hours', '7 days', '30 days'],
};
let currentUser: User | null = demoUser;
let workspaces: Workspace[] = [
  { id: 'aether-website', name: 'Aetheria Website', branch: 'main', runtime: 'TypeScript 24', activity: 'Edited 8 minutes ago', status: 'Running' },
  { id: 'quantum-core', name: 'Quantum Core', branch: 'experiments/spike-grid', runtime: 'Python 3.15', activity: 'Validation passed 1 hour ago', status: 'Suspended' },
  { id: 'language-bridge', name: 'Language Bridge', branch: 'review/dialect', runtime: 'Python 3.15', activity: '3 files changed', status: 'Running' },
];
let editorFiles: EditorFile[] = [
  { path: 'src/aether_engine/master_desktop.py', language: 'Python', diagnostic: 'No diagnostics', state: 'Saved', revision: 1, content: 'from dataclasses import dataclass\n\n@dataclass\nclass MasterDesktop:\n    workspace: str\n    branch: str = "main"\n\n    def status(self) -> str:\n        return "ready"\n\ndesktop = MasterDesktop(workspace="Aether Website")\n' },
  { path: 'frontend/aether_client.js', language: 'JavaScript', diagnostic: '1 accessibility warning', state: 'Modified', revision: 2, content: 'export function connectAether(client) {\n  return client.connect({ workspace: "Aether Website" });\n}\n' },
  { path: 'tests/test_master_matrix.py', language: 'Python', diagnostic: '12 tests passing', state: 'Ready', revision: 1, content: 'def test_master_matrix_is_ready():\n    assert MasterDesktop("Aether Website").status() == "ready"\n' },
];
let conversations: ChatConversation[] = [
  { id: 'master-matrix-flow', title: 'Master Matrix event flow', languageMode: 'English', prompt: 'Explain the Master Matrix event flow', response: 'The event flow starts with a bounded workspace event, passes through the matrix coordinator, then records an auditable result for review.', responseState: 'Streaming', review: 'Not required' },
  { id: 'ecology-research', title: 'Ecology research', languageMode: 'Latin', prompt: 'Summarize the ecology research notes', response: 'A reviewed phrasebook summary is ready for display.', responseState: 'Reviewed phrasebook', review: 'Display safe' },
  { id: 'historical-phrase', title: 'Historical phrase', languageMode: 'Egyptian transliteration', prompt: 'Format the historical phrase', response: 'Unsupported generated form. The request was not rendered.', responseState: 'Unsupported generated form', review: 'Fail closed' },
];
let jobs: Job[] = [
  { id: '8f2a1c', name: 'Build website', commit: '8f2a1c', checks: 'vitest, pytest', preview: '24 min remaining', state: 'Running' },
  { id: 'c31dd9', name: 'Quantum bridge', commit: 'c31dd9', checks: 'browser smoke', preview: 'Approval required', state: 'Blocked' },
  { id: '5aa82b', name: 'Language bridge', commit: '5aa82b', checks: 'lint, unit', preview: 'Preview expired', state: 'Completed' },
];
let settings: Settings = {
  gitStatus: 'Connected', organization: 'Aetheria Engineering', reviewPolicy: 'Destructive actions require approval',
  retention: '24 hours', runningWorkspaces: 2, workspaceLimit: 3, monthlyComputePercent: 68, workspaceQuota: '2 of 3 running',
};

function delay(milliseconds: number): Promise<void> {
  return new Promise(resolve => window.setTimeout(resolve, milliseconds));
}

function noRecords(): never {
  throw new Error('No preview records are available. Switch the preview state to Data to continue.');
}

async function withState<T>(read: () => T, empty: () => T): Promise<T> {
  const state = getPreviewState();
  await delay(state === 'loading' ? 1000 : 140);
  if (state === 'error') throw new Error('The Aetheria service could not complete this request.');
  return state === 'empty' ? empty() : read();
}

function updateQuota(): void {
  settings.workspaceQuota = `${settings.runningWorkspaces} of ${settings.workspaceLimit} running`;
}

export const mockClient: ApiClient = {
  getCleanupPreview: async () => ({ capturedAt: new Date(0).toISOString(), status: 'unavailable', fileCount: 0, totalBytes: 0, entriesSkipped: 0, truncated: false, actionsExecuted: false, limitations: ['Cleanup preview is unavailable in mock mode.'] }),
  getSecuritySnapshot: async () => ({ platform: 'mock', capturedAt: new Date(0).toISOString(), status: 'unavailable', antivirusEnabled: null, realTimeProtectionEnabled: null, recentDetectionsStatus: 'unavailable', recentDetections30Days: null, actionsExecuted: false, limitations: ['Security observations are unavailable in mock mode.'] }),
  planProblem: async (mode, question) => ({ mode, question, steps: [], workspaceSignals: { failedValidations: 0, failedPreviews: 0, pendingApprovals: 0 }, limitations: ['Problem-solving evidence requires live API mode.'], actionsExecuted: false }),
  getDeviceInventory: async () => ({ platform: 'mock', capturedAt: new Date(0).toISOString(), inventoryStatus: 'unavailable', devices: [], airdrop: 'not_configured', crossPlatformSharing: 'not_configured', hotspot: 'not_inspected', actionsExecuted: false }),
  getHealth: async () => ({ status: 'healthy', services: { database: 'connected', mode: 'mock' } }),
  getBluetoothStatus: async () => ({ available: false, platform: 'mock', capturedAt: new Date(0).toISOString(), devices: [], actionsExecuted: false, error: 'Bluetooth is unavailable in mock mode.' }),
  getWiFiStatus: async () => ({ available: false, platform: 'mock', capturedAt: new Date(0).toISOString(), interfaces: [], credentialsIncluded: false, actionsExecuted: false, error: 'Wi-Fi is unavailable in mock mode.' }),
  getWiFiActionPolicy: async action => ({ action, allowed: false, status: 'REQUIRES_HUMAN_APPROVAL', reason: 'Wi-Fi changes require explicit approval.' }),
  getBluetoothActionPolicy: async action => ({ action, allowed: false, status: action === 'inventory' ? 'ALLOWED' : 'REQUIRES_HUMAN_APPROVAL', reason: 'Bluetooth mutation and discovery require explicit approval.' }),
  runScout: async scope => ({ tool: 'scout', scope: scope ?? 'baseline', capturedAt: new Date(0).toISOString(), evidence: {}, evidenceSha256: 'mock', executedMutations: false }),
  runObserver: async (workspaceId, snapshot) => ({ tool: 'observer', observedAt: new Date(0).toISOString(), snapshot, snapshotSha256: 'mock', sourceTypes: Object.keys(snapshot), actionsExecuted: false, ...(workspaceId ? { ledgerId: 'mock' } : {}) }),
  runReporter: async (title, observations) => ({ tool: 'reporter', title, generatedAt: new Date(0).toISOString(), observations, status: 'UNVERIFIED', claimRule: 'Mock evidence is not verification.', actionsExecuted: false, reportSha256: 'mock' }),
  getApprovalMatrix: async () => ({ humanApprovalRequired: [{ action: 'cloud_deployment', reason: 'Cloud changes require explicit approval.' }], autonomousReadOnly: ['capturing evidence snapshots'] }),
  getFoundationStatus: async () => ({ foundationEdition: true, generatedAt: new Date(0).toISOString(), gates: [], claimRule: 'Mock evidence is not verification.' }),
  getFoundationRelease: async () => ({ release: 'Aetheria Foundation Edition', generatedAt: new Date(0).toISOString(), manifestSha256: '', verifiedClaims: [], unverifiedClaims: [] }),
  recordFoundationConsent: async (_scopes) => ({ consentId: 'mock-consent', scopes: _scopes, recorded: false }),
  getCurrentUser: () => withState(() => currentUser, () => null),
  login: input => withState(() => {
    const account = accounts.get(input.email.trim().toLowerCase());
    if (!account || account.password !== input.password) throw new Error('Email or password is incorrect.');
    currentUser = account.user;
    return account.user;
  }, noRecords),
  logout: () => withState(() => { currentUser = null; }, () => undefined),
  createAccount: input => withState(() => {
    const name = input.name.trim();
    const email = input.email.trim().toLowerCase();
    if (!name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || input.password.length < 8) throw new Error('Enter a name, valid email, and password with at least 8 characters.');
    if (accounts.has(email)) throw new Error('An account already exists for that email.');
    const user: User = { id: `user-${Date.now()}`, name, initials: name.split(/\s+/).map(part => part[0]).join('').slice(0, 2).toUpperCase(), email, role: 'Workspace member', avatarUrl: `https://i.pravatar.cc/96?u=${encodeURIComponent(email)}` };
    accounts.set(email, { user, password: input.password });
    currentUser = user;
    return user;
  }, noRecords),
  getReferenceData: () => withState(() => ({
    runtimes: [...referenceData.runtimes], languageModes: [...referenceData.languageModes],
    organizations: [...referenceData.organizations], reviewPolicies: [...referenceData.reviewPolicies],
    retentionOptions: [...referenceData.retentionOptions],
  }), () => ({ runtimes: [], languageModes: [], organizations: [], reviewPolicies: [], retentionOptions: [] })),
  listWorkspaces: () => withState(() => workspaces.map(item => ({ ...item })), () => []),
  createWorkspace: input => withState(() => {
    const name = input.repository.trim();
    const branch = input.branch.trim();
    if (!name || !branch || !referenceData.runtimes.includes(input.runtime)) throw new Error('Provide a repository, branch, and supported runtime.');
    if (settings.runningWorkspaces >= settings.workspaceLimit) throw new Error('Workspace quota reached.');
    const workspace: Workspace = { id: `workspace-${Date.now()}`, name, branch, runtime: input.runtime, activity: 'Created just now', status: 'Running' };
    workspaces = [workspace, ...workspaces];
    settings.runningWorkspaces += 1;
    updateQuota();
    return { ...workspace };
  }, noRecords),
  suspendWorkspace: id => withState(() => {
    const workspace = workspaces.find(item => item.id === id);
    if (!workspace) throw new Error('Workspace not found.');
    workspace.status = 'Suspended';
    settings.runningWorkspaces = Math.max(0, settings.runningWorkspaces - 1);
    updateQuota();
    return { ...workspace };
  }, noRecords),
  resumeWorkspace: id => withState(() => {
    const workspace = workspaces.find(item => item.id === id);
    if (!workspace) throw new Error('Workspace not found.');
    if (settings.runningWorkspaces >= settings.workspaceLimit) throw new Error('Workspace quota reached.');
    workspace.status = 'Running';
    settings.runningWorkspaces += 1;
    updateQuota();
    return { ...workspace };
  }, noRecords),
  deleteWorkspace: id => withState(() => {
    workspaces = workspaces.filter(item => item.id !== id);
    settings.runningWorkspaces = workspaces.filter(item => item.status === 'Running').length;
    updateQuota();
  }, () => undefined),
  listEditorFiles: _id => withState(() => editorFiles.map(item => ({ ...item })), () => []),
  saveEditorFile: (_id, path, content, expectedRevision) => withState(() => {
    const file = editorFiles.find(item => item.path === path);
    if (!file) {
      if (expectedRevision !== 0) throw new Error('The file changed; reload before saving.');
      const created: EditorFile = { path, language: 'Text', diagnostic: 'Not validated', state: 'Saved', revision: 1, content };
      editorFiles.push(created);
      return { ...created };
    }
    if (file.revision !== expectedRevision) throw new Error('The file changed; reload before saving.');
    file.content = content;
    file.state = 'Saved';
    file.diagnostic = 'No diagnostics';
    file.revision += 1;
    return { ...file };
  }, noRecords),
  getWorkspacePreview: _id => withState(() => null, () => null),
  listChatConversations: _id => withState(() => conversations.map(item => ({ ...item })), () => []),
  sendChatMessage: input => withState(() => {
    const message = input.message.trim();
    if (!message) throw new Error('Enter a message before sending.');
    const conversation: ChatConversation = { id: `conversation-${Date.now()}`, title: message.length > 38 ? `${message.slice(0, 38)}...` : message, languageMode: input.languageMode, prompt: message, response: `Aetheria prepared a ${input.languageMode} response grounded in the selected workspace context.`, responseState: input.languageMode === 'Egyptian transliteration' ? 'Unsupported generated form' : 'Streaming', review: input.languageMode === 'English' ? 'Not required' : 'Review required' };
    conversations = [conversation, ...conversations];
    return { ...conversation };
  }, noRecords),
  listJobs: () => withState(() => jobs.map(item => ({ ...item })), () => []),
  runValidation: workspaceId => withState(() => {
    const job: Job = { id: `run-${Date.now()}`, name: workspaceId === 'aether-website' ? 'Build website' : 'Workspace validation', commit: 'pending', checks: 'vitest, pytest', preview: 'Starting preview', state: 'Running' };
    jobs = [job, ...jobs];
    return { ...job };
  }, noRecords),
  requestPreview: async () => {
    throw new Error('Preview approval requires live API mode.');
  },
  listPreviewApprovals: async () => [],
  decidePreviewApproval: async () => {
    throw new Error('Preview approval requires live API mode.');
  },
  summarizePreviewApproval: async () => {
    throw new Error('Darma preview summaries require live API mode.');
  },
  getSettings: () => withState(() => ({ ...settings }), () => null),
  getChatStatus: async () => ({
    provider: 'local Ollama', model: 'not configured in mock mode', available: false, capabilities: [],
  }),
  saveSettings: input => withState(() => {
    settings = { ...input };
    updateQuota();
    return { ...settings };
  }, noRecords),
  getAutopilotModels: async () => ({
    provider: 'local Ollama', available: false, models: [], visionModel: null,
    engineCapabilities: [],
  }),
  verifyWalkthrough: async () => {
    throw new Error('Walkthrough verification requires live API mode.');
  },
  getWorkspaceOperatorBrief: async workspaceId => ({
    workspaceId,
    workspaceStatus: 'running',
    synchronicity: 'Mock mode has no live cross-signal analysis.',
    requirements: [{ priority: 10, action: 'complete', reason: 'Mock mode has no blocking requirements.' }],
    completionReady: true,
    signals: { validationFailed: 0, validationRunning: 0, previewFailed: 0, previewPending: 0, chatCount: 0 },
  }),
  listWorkspaceOperatorEntries: async () => [],
  addWorkspaceOperatorEntry: async (_workspaceId, entry) => ({
    id: 'mock-entry', ...entry, occurredAt: new Date(0).toISOString(), resolvedAt: null,
  }),
  getOperatorCapabilities: async () => [
    { id: 'command-bar', name: 'Workspace command bar', mode: 'approval-aware', status: 'available' },
    { id: 'recovery-drill-planner', name: 'Recovery drill protocols', mode: 'assigned-and-evidence-gated', status: 'available' },
    { id: 'task-sequence-planner', name: 'Dependency-aware task cascades', mode: 'bounded-advisory', status: 'available' },
    { id: 'calculation-recalibration', name: 'Numeric tolerance and recalibration check', mode: 'deterministic-bounded', status: 'available' },
  ],
  getRecoveryDrills: async () => [],
  getRecoveryDrillRuns: async () => [],
  assignRecoveryDrill: async () => { throw new Error('Recovery drill assignment requires live API mode.'); },
  completeRecoveryDrill: async () => { throw new Error('Recovery drill evidence requires live API mode.'); },
  planTaskSequence: async (_tasks: TaskSequenceStepInput[]) => { throw new Error('Task sequence planning requires live API mode.'); },
  checkSequenceCalculation: async (_expected: string, _actual: string, _tolerance: string, _attempt: number, _sequenceId?: string, _taskId?: string) => { throw new Error('Calculation checking requires live API mode.'); },
  completeTaskSequence: async (_sequenceId: string, _tasks: TaskSequenceStepInput[], _outcomes: Record<string, SequenceOutcome>, _evidence: Record<string, string>, _completionConfirmed: boolean) => { throw new Error('Sequence completion requires live API mode.'); },
  getTaskSequenceRuns: async (): Promise<TaskSequenceRun[]> => [],
  resolveOperatorCommand: async _message => ({ intent: 'Mock command resolution', action: 'clarify', executed: false, risk: 'bounded', confirmationRequired: false }),
  synthesizeOperatorTasks: async () => [],
  getOperatorProof: async () => ({ status: 'verified', snapshot: { runningWorkspaces: 0, suspendedWorkspaces: 0, failedValidations: 0, runningValidations: 0, failedPreviews: 0, pendingPreviews: 0, chatMessages: 0 } }),
  getOperatorDailyReview: async () => ({ generatedAt: new Date(0).toISOString(), summary: {}, topTasks: [], synchronicities: ['Mock mode has no live cross-signal analysis.'], proofStatus: 'ready' }),
  getOperatorTimeline: async () => [],
  recordOperatorCorrection: async () => ({ correctionRecorded: false }),
  createRepairPlan: async (workspaceId, symptom) => ({
    workspaceId,
    status: 'PROPOSED',
    symptom,
    workers: [{ role: 'diagnostician', purpose: 'Reproduce failures and isolate evidence', mode: 'read-only' }],
    actions: ['git_status', 'git_diff'],
    mutationTools: ['apply_workspace_patch', 'git_restore'],
    executed: false,
    approvalRequired: true,
    evidenceOnlyUntilApproved: true,
  }),
  executeRepairDiagnostics: async workspaceId => ({ workspaceId, ledgerId: 'mock-repair', results: [], mutationsExecuted: false }),
  applyRepairPatch: async (workspaceId, path, _content, expectedRevision, humanApproved) => {
    if (!humanApproved) throw new Error('Repair patch approval is required.');
    return { workspaceId, path, revision: expectedRevision + 1, mutationsExecuted: true, ledgerId: 'mock-repair-patch' };
  },
  authorizeWalkthroughAction: async action => ({
    action,
    status: 'REQUIRES_HUMAN_APPROVAL',
    allowed: false,
    executed: false,
    reason: 'Mock mode does not authorize or execute walkthrough actions.',
  }),
};