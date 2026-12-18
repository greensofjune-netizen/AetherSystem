export type WorkspaceStatus = 'Running' | 'Suspended';
export type EditorFileState = 'Saved' | 'Modified' | 'Ready';
export type ChatLanguageMode = 'English' | 'Latin' | 'Egyptian transliteration';
export type JobState = 'Queued' | 'Running' | 'Blocked' | 'Completed';

export interface User {
  id: string;
  name: string;
  initials: string;
  email: string;
  role: string;
  avatarUrl: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface CreateAccountRequest {
  name: string;
  email: string;
  password: string;
}

export interface Workspace {
  id: string;
  name: string;
  branch: string;
  runtime: string;
  activity: string;
  status: WorkspaceStatus;
}

export interface EditorFile {
  path: string;
  language: string;
  diagnostic: string;
  state: EditorFileState;
  content: string;
  revision: number;
}

export interface WorkspacePreview {
  title: string;
  description: string;
  imageUrl: string;
  url: string;
}

export interface ChatConversation {
  id: string;
  title: string;
  languageMode: ChatLanguageMode;
  prompt: string;
  response: string;
  responseState: string;
  review: string;
}

export interface Job {
  id: string;
  name: string;
  commit: string;
  checks: string;
  preview: string;
  state: JobState;
  resultSummary?: string | null;
}

export type PreviewApprovalStatus = 'pending' | 'approved' | 'rejected';

export interface PreviewApproval {
  approvalId: string;
  workspaceId: string;
  workspaceName: string;
  commit: string;
  status: PreviewApprovalStatus;
  createdAt: string;
  jobId: string | null;
  jobStatus: string | null;
  resultSummary: string | null;
  previewUrl: string | null;
  expiresAt: string | null;
}

export interface DarmaPreviewSummary {
  provider: string;
  model: string;
  summary: string;
  verifiedResult: string;
  jobStatus: string;
}

export interface Settings {
  gitStatus: string;
  organization: string;
  reviewPolicy: string;
  retention: string;
  runningWorkspaces: number;
  workspaceLimit: number;
  monthlyComputePercent: number;
  workspaceQuota: string;
}

export interface ReferenceData {
  runtimes: string[];
  languageModes: ChatLanguageMode[];
  organizations: string[];
  reviewPolicies: string[];
  retentionOptions: string[];
}

export interface CreateWorkspaceRequest {
  repository: string;
  branch: string;
  runtime: string;
}

export interface SendChatMessageRequest {
  workspaceId: string;
  message: string;
  languageMode: ChatLanguageMode;
}

export interface ChatModelStatus {
  provider: string;
  model: string;
  available: boolean;
  capabilities: string[];
}

export interface AutopilotModel {
  name: string;
  capabilities: string[];
}

export interface AutopilotModels {
  provider: string;
  available: boolean;
  models: AutopilotModel[];
  visionModel: string | null;
  engineCapabilities: string[];
}

export interface WalkthroughVerificationRequest {
  workflowId: 'workspace-list' | 'workspace-editor' | 'jobs' | 'settings';
  origin: string;
  path: string;
  title: string;
  visibleText: string;
  controls: string[];
  transcript?: string;
  screenshotBase64?: string;
  analyzeScreenshot?: boolean;
}

export interface WalkthroughCheck {
  id: string;
  label: string;
  passed: boolean;
  evidence: string;
}

export interface WalkthroughVerificationResult {
  workflowId: string;
  workflowTitle: string;
  status: 'VERIFIED' | 'INCOMPLETE';
  checks: WalkthroughCheck[];
  voiceNoteReceived: boolean;
  screenshotReceived: boolean;
  vision: { status: string; model?: string; commentary: string };
  actionsExecuted: false;
}

export interface WorkspaceOperatorRequirement {
  priority: number;
  action: string;
  reason: string;
}

export interface WorkspaceOperatorBrief {
  workspaceId: string;
  workspaceStatus: string;
  synchronicity: string;
  requirements: WorkspaceOperatorRequirement[];
  completionReady: boolean;
  signals: {
    validationFailed: number;
    validationRunning: number;
    previewFailed: number;
    previewPending: number;
    chatCount: number;
  };
}

export interface WorkspaceOperatorEntry {
  id: string;
  kind: 'task' | 'event' | 'behavior' | 'synchronicity';
  status: 'open' | 'in_progress' | 'resolved' | 'observed';
  title: string;
  details: Record<string, unknown>;
  severity: 'info' | 'low' | 'medium' | 'high' | 'critical';
  source: string;
  occurredAt: string;
  resolvedAt: string | null;
}

export interface WalkthroughActionAuthorization {
  action: string;
  status: string;
  allowed: boolean;
  executed: false;
  reason: string;
}

export interface OperatorCapability {
  id: string;
  name: string;
  mode: string;
  status: string;
}

export interface RecoveryDrillProtocol {
  id: string;
  level: number;
  name: string;
  purpose: string;
  scope: string;
  prerequisites: string[];
  tasks: Array<{ id: string; title: string; acceptance: string }>;
  expectedEvents: string[];
  behaviors: Array<{ id: string; description: string }>;
  completionRule: string;
  completionMeaning: string;
}

export interface RecoveryDrillRun {
  runId: string;
  drillId: string;
  name: string;
  level: number;
  assignee: string;
  status: string;
  completionMark: string;
  checkCount: number;
  actionsExecuted: false;
  tasksAndEventsRecorded: boolean;
  checks?: Array<{
    checkId: string;
    title: string;
    acceptance: string;
    status: string;
    outcome: 'passed' | 'failed' | 'blocked' | null;
    evidence: string;
  }>;
  independentVerification?: false;
}

export interface RecoveryDrillEvidence {
  checkId: string;
  outcome: 'passed' | 'failed' | 'blocked';
  evidence: string;
}

export interface RecoveryDrillCompletion {
  runId: string;
  status: 'RECORDED_COMPLETE' | 'INCOMPLETE';
  completionMark: string;
  checksPassed: number;
  checksTotal: number;
  operatorAttested: true;
  independentlyVerified: false;
  hardwareRecoveryCertified: false;
}

export interface TaskSequenceStepInput {
  id: string;
  title: string;
  depends_on: string[];
  acceptance: string;
  required_inputs?: string[];
  assumptions?: string[];
  unit_checks?: string[];
  calculation_method?: string | null;
  verification_method?: string | null;
}

export type SequenceOutcome = 'VERIFIED' | 'RECALIBRATION_REQUIRED' | 'BLOCKED_RECALIBRATION_LIMIT' | 'ERROR_DETECTED';

export interface TaskSequencePlan {
  sequenceId: string;
  protocol: 'AETHER_SEQUENCE_V1';
  status: 'PLANNED';
  steps: Array<TaskSequenceStepInput & { status: 'PENDING'; calculation_status: 'NOT_RUN' }>;
  maximum_recalibrations: number;
  completion_mark: 'UNCHECKED';
  events: string[];
  actions_executed: false;
  self_modification: false;
  completion_rule: string;
}

export interface SequenceCalculationResult {
  sequenceId?: string | null;
  taskId?: string | null;
  status: 'VERIFIED' | 'RECALIBRATION_REQUIRED' | 'BLOCKED_RECALIBRATION_LIMIT';
  expected: string;
  actual: string;
  absolute_error: string;
  tolerance: string;
  attempt: number;
  recalibrations_remaining: number;
  events: string[];
  completion_mark: 'CHECKED' | 'UNCHECKED';
  result_replaced_silently: false;
  comparisonScope: string;
  eventIds: string[];
  independentCalculation: false;
}

export interface TaskSequenceCompletion {
  runId: string;
  status: 'RECORDED_COMPLETE' | 'INCOMPLETE';
  completion_mark: 'CHECKED' | 'UNCHECKED';
  outcomes: Record<string, SequenceOutcome>;
  evidence_recorded: Record<string, boolean>;
  events: string[];
  error_detected: boolean;
  downstream_completion_allowed: boolean;
  actions_executed: false;
  recordsCreated: { tasks: number; events: number; behaviors: number };
  independentVerification: false;
}

export interface TaskSequenceRun {
  runId: string;
  status: string;
  completionMark: string;
  stepCount: number;
  outcomes: Record<string, SequenceOutcome>;
  steps: TaskSequenceStepInput[];
  independentVerification: false;
  occurredAt: string;
}

export interface OperatorCommandResult {
  intent: string;
  action: string;
  executed: false;
  risk: string;
  confirmationRequired: boolean;
}

export interface OperatorTask {
  priority: number;
  title: string;
  acceptance: string;
  source: string;
}

export type ProblemSolvingMode = 'debugging' | 'research' | 'planning';

export interface ProblemSolvingPlan {
  mode: ProblemSolvingMode;
  question: string;
  steps: string[];
  workspaceSignals: { failedValidations: number; failedPreviews: number; pendingApprovals: number };
  limitations: string[];
  actionsExecuted: false;
}

export interface OperatorProof {
  status: 'verified' | 'attention_required';
  snapshot: {
    runningWorkspaces: number;
    suspendedWorkspaces: number;
    failedValidations: number;
    runningValidations: number;
    failedPreviews: number;
    pendingPreviews: number;
    chatMessages: number;
  };
}

export interface OperatorDailyReview {
  generatedAt: string;
  summary: Record<string, number>;
  topTasks: OperatorTask[];
  synchronicities: string[];
  proofStatus: 'ready' | 'attention_required';
}

export interface RepairPlan {
  workspaceId: string;
  ledgerId?: string;
  status: 'PROPOSED';
  symptom: string;
  workers: Array<{ role: string; purpose: string; mode: string }>;
  actions: string[];
  mutationTools: string[];
  executed: false;
  approvalRequired: boolean;
  evidenceOnlyUntilApproved: boolean;
}

export interface RepairPatchResult {
  workspaceId: string;
  path: string;
  revision: number;
  mutationsExecuted: true;
  ledgerId: string;
}

export interface RepairExecutionResult {
  workspaceId: string;
  ledgerId: string;
  results: Array<{ action: string; success: boolean; summary: string; exitCode?: number }>;
  mutationsExecuted: false;
}

export interface OperatorTimelineEvent {
  id: string;
  kind: string;
  status: string;
  title: string;
  severity: string;
  source: string;
  occurredAt: string;
}

export interface FoundationStatus {
  foundationEdition: boolean;
  generatedAt: string;
  gates: Array<{ id: string; title: string; status: string; evidence: string }>;
  claimRule: string;
}

export interface FoundationRelease {
  release: string;
  generatedAt: string;
  manifestSha256: string;
  verifiedClaims: string[];
  unverifiedClaims: string[];
}

export interface AetherHealth {
  status: 'healthy' | 'degraded' | 'unhealthy';
  services: Record<string, unknown>;
}

export interface ScoutResult {
  tool: 'scout'; scope: string; capturedAt: string; evidence: Record<string, unknown>; evidenceSha256: string; executedMutations: false;
}

export interface ObserverResult {
  tool: 'observer'; observedAt: string; snapshot: Record<string, unknown>; snapshotSha256: string; sourceTypes: string[]; actionsExecuted: false; ledgerId?: string;
}

export interface ReporterResult {
  tool: 'reporter'; title: string; generatedAt: string; observations: ObserverResult[]; status: 'VERIFIED' | 'UNVERIFIED'; claimRule: string; actionsExecuted: false; reportSha256: string; ledgerId?: string;
}

export interface DeviceInventory {
  platform: string;
  capturedAt: string;
  inventoryStatus: string;
  devices: Array<{ category: string; name: string; status: string }>;
  airdrop: string;
  crossPlatformSharing: string;
  hotspot: string;
  actionsExecuted: false;
}

export interface SecuritySnapshot {
  platform: string;
  capturedAt: string;
  status: string;
  antivirusEnabled: boolean | null;
  realTimeProtectionEnabled: boolean | null;
  recentDetectionsStatus: string;
  recentDetections30Days: number | null;
  actionsExecuted: false;
  limitations: string[];
}

export interface CleanupPreview {
  capturedAt: string;
  status: string;
  fileCount: number;
  totalBytes: number;
  entriesSkipped: number;
  truncated: boolean;
  actionsExecuted: false;
  limitations: string[];
}

export interface WiFiStatus {
  available: boolean;
  platform: string;
  capturedAt: string;
  interfaces: Array<{ name?: string; description?: string; state?: string; ssid?: string; band?: string; channel?: string; radioType?: string; authentication?: string; cipher?: string; receiveMbps?: string; transmitMbps?: string; signal?: string }>;
  credentialsIncluded: false;
  actionsExecuted: false;
  error?: string;
}

export interface WiFiActionPolicy {
  action: string;
  allowed: boolean;
  status: string;
  reason: string;
}

export interface BluetoothStatus {
  available: boolean;
  platform: string;
  capturedAt: string;
  bthservStatus?: string;
  devices: Array<{ friendlyName?: string; instanceId?: string; status?: string; present?: boolean }>;
  actionsExecuted: false;
  error?: string;
}

export interface BluetoothActionPolicy {
  action: string;
  allowed: boolean;
  status: string;
  reason: string;
}

export interface ApprovalMatrix {
  humanApprovalRequired: Array<{ action: string; reason: string }>;
  autonomousReadOnly: string[];
}

export interface ApiClient {
  getHealth(): Promise<AetherHealth>;
  getFoundationStatus(): Promise<FoundationStatus>;
  getFoundationRelease(): Promise<FoundationRelease>;
  recordFoundationConsent(scopes: Array<'repair_mutation' | 'external_write' | 'cloud_deployment' | 'behavior_learning'>): Promise<{ consentId: string; scopes: string[]; recorded: boolean }>;
  runScout(scope?: 'baseline' | 'git' | 'foundation' | 'api' | 'full'): Promise<ScoutResult>;
  runObserver(workspaceId: string | undefined, snapshot: Record<string, unknown>): Promise<ObserverResult>;
  runReporter(title: string, observations: ObserverResult[], verified?: boolean, workspaceId?: string): Promise<ReporterResult>;
  getApprovalMatrix(): Promise<ApprovalMatrix>;
  getBluetoothStatus(): Promise<BluetoothStatus>;
  getDeviceInventory(): Promise<DeviceInventory>;
  getSecuritySnapshot(): Promise<SecuritySnapshot>;
  getCleanupPreview(): Promise<CleanupPreview>;
  planProblem(mode: ProblemSolvingMode, question: string): Promise<ProblemSolvingPlan>;
  getWiFiStatus(): Promise<WiFiStatus>;
  getWiFiActionPolicy(action: 'inventory' | 'scan' | 'connect' | 'hotspot' | 'credentials'): Promise<WiFiActionPolicy>;
  getBluetoothActionPolicy(action: 'inventory' | 'discover' | 'pair' | 'connect'): Promise<BluetoothActionPolicy>;
  getCurrentUser(): Promise<User | null>;
  login(request: LoginRequest): Promise<User>;
  logout(): Promise<void>;
  createAccount(request: CreateAccountRequest): Promise<User>;
  getReferenceData(): Promise<ReferenceData>;
  listWorkspaces(): Promise<Workspace[]>;
  createWorkspace(request: CreateWorkspaceRequest): Promise<Workspace>;
  suspendWorkspace(id: string): Promise<Workspace>;
  resumeWorkspace(id: string): Promise<Workspace>;
  deleteWorkspace(id: string): Promise<void>;
  listEditorFiles(workspaceId: string): Promise<EditorFile[]>;
  saveEditorFile(workspaceId: string, path: string, content: string, expectedRevision: number): Promise<EditorFile>;
  getWorkspacePreview(workspaceId: string): Promise<WorkspacePreview | null>;
  listChatConversations(workspaceId: string): Promise<ChatConversation[]>;
  sendChatMessage(request: SendChatMessageRequest): Promise<ChatConversation>;
  listJobs(workspaceId?: string): Promise<Job[]>;
  runValidation(workspaceId: string): Promise<Job>;
  requestPreview(workspaceId: string): Promise<{ approvalId: string; status: PreviewApprovalStatus }>;
  listPreviewApprovals(): Promise<PreviewApproval[]>;
  decidePreviewApproval(approvalId: string, decision: 'approve' | 'reject'): Promise<{ approvalId: string; status: string; jobId?: string; workerStatus?: string }>;
  summarizePreviewApproval(approvalId: string): Promise<DarmaPreviewSummary>;
  getSettings(): Promise<Settings | null>;
  saveSettings(settings: Settings): Promise<Settings>;
  getChatStatus(): Promise<ChatModelStatus>;
  getAutopilotModels(): Promise<AutopilotModels>;
  verifyWalkthrough(request: WalkthroughVerificationRequest): Promise<WalkthroughVerificationResult>;
  authorizeWalkthroughAction(action: string): Promise<WalkthroughActionAuthorization>;
  getWorkspaceOperatorBrief(workspaceId: string): Promise<WorkspaceOperatorBrief>;
  listWorkspaceOperatorEntries(workspaceId: string): Promise<WorkspaceOperatorEntry[]>;
  addWorkspaceOperatorEntry(workspaceId: string, entry: Omit<WorkspaceOperatorEntry, 'id' | 'occurredAt' | 'resolvedAt'>): Promise<WorkspaceOperatorEntry>;
  getOperatorCapabilities(): Promise<OperatorCapability[]>;
  getRecoveryDrills(): Promise<RecoveryDrillProtocol[]>;
  getRecoveryDrillRuns(): Promise<RecoveryDrillRun[]>;
  assignRecoveryDrill(drillId: string, assignee: string, assignmentConfirmed: boolean): Promise<RecoveryDrillRun>;
  completeRecoveryDrill(runId: string, evidence: RecoveryDrillEvidence[], completionConfirmed: boolean): Promise<RecoveryDrillCompletion>;
  planTaskSequence(tasks: TaskSequenceStepInput[]): Promise<TaskSequencePlan>;
  checkSequenceCalculation(expected: string, actual: string, tolerance: string, attempt: number, sequenceId?: string, taskId?: string): Promise<SequenceCalculationResult>;
  completeTaskSequence(sequenceId: string, tasks: TaskSequenceStepInput[], outcomes: Record<string, SequenceOutcome>, evidence: Record<string, string>, completionConfirmed: boolean): Promise<TaskSequenceCompletion>;
  getTaskSequenceRuns(): Promise<TaskSequenceRun[]>;
  resolveOperatorCommand(message: string): Promise<OperatorCommandResult>;
  synthesizeOperatorTasks(message: string): Promise<OperatorTask[]>;
  getOperatorProof(): Promise<OperatorProof>;
  getOperatorDailyReview(): Promise<OperatorDailyReview>;
  getOperatorTimeline(): Promise<OperatorTimelineEvent[]>;
  recordOperatorCorrection(correction: string, context?: Record<string, unknown>): Promise<{ correctionRecorded: boolean }>;
  createRepairPlan(workspaceId: string, symptom: string): Promise<RepairPlan>;
  executeRepairDiagnostics(workspaceId: string, actionIds: string[]): Promise<RepairExecutionResult>;
  applyRepairPatch(workspaceId: string, path: string, content: string, expectedRevision: number, humanApproved: boolean): Promise<RepairPatchResult>;
}
