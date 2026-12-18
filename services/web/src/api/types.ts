export type WorkspaceStatus = 'Running' | 'Suspended' | 'Deleting';

export interface User {
  id: string;
  name: string;
  initials: string;
  email: string;
  role: string;
  avatarUrl: string;
}

export interface Workspace {
  id: string;
  name: string;
  branch: string;
  runtime: string;
  activity: string;
  status: WorkspaceStatus;
}

export interface WorkspaceFile {
  path: string;
  content: string;
  revision: number;
  kind: 'file';
}

export interface ChatConversation {
  id: string;
  title: string;
  languageMode: string;
  prompt: string;
  response: string;
  responseState: string;
  review: string;
}

export interface PreviewApproval {
  approvalId: string;
  workspaceId: string;
  workspaceName: string;
  commit: string;
  status: string;
  createdAt: string;
  jobId: string | null;
  jobStatus: string | null;
  resultSummary: string | null;
}

export interface PreviewRequestResult {
  approvalId: string;
  workspaceId: string;
  status: string;
}

export interface ValidationJob {
  id: string;
  name: string;
  commit: string;
  checks: string[];
  preview: string;
  status: string;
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
  languageModes: string[];
  organizations: string[];
  reviewPolicies: string[];
  retentionOptions: string[];
}

export interface WorkspacePreview {
  title: string;
  description: string;
  imageUrl: string;
  url: string;
}

export interface ApiClient {
  health(): Promise<{ status: string; services: Record<string, string> }>;
  getCurrentUser(): Promise<User | null>;
  createAccount(input: { name: string; email: string; password: string }): Promise<User>;
  login(input: { email: string; password: string }): Promise<User>;
  logout(): Promise<void>;
  getReferenceData(): Promise<ReferenceData>;
  listWorkspaces(): Promise<Workspace[]>;
  createWorkspace(input: { repository: string; branch: string; runtime: string }): Promise<{ workspaceId: string; status: string }>;
  getWorkspace(id: string): Promise<Workspace & { workspaceId: string; retention: string; resources: Record<string, unknown> | null }>;
  suspendWorkspace(id: string): Promise<{ workspaceId: string; status: string }>;
  resumeWorkspace(id: string): Promise<{ workspaceId: string; status: string }>;
  deleteWorkspace(id: string): Promise<{ workspaceId: string; deleted: boolean }>;
  listFiles(workspaceId: string): Promise<WorkspaceFile[]>;
  saveFile(path: string, input: { workspaceId: string; content: string; expectedRevision?: number }): Promise<{ path: string; revision: number }>;
  createValidationRun(input: { workspaceId: string; commit?: string; checks: string[] }): Promise<{ runId: string; status: string }>;
  listValidationRuns(workspaceId?: string): Promise<ValidationJob[]>;
  listJobs(): Promise<ValidationJob[]>;
  approveJob(jobId: string): Promise<{ jobId: string; status: string }>;
  pushBranch(branch: string, input: { workspaceId: string; commit: string; protectedBranch: boolean }): Promise<{ pushId: string; status: string }>;
  listMessages(workspaceId: string): Promise<ChatConversation[]>;
  sendMessage(input: { workspaceId: string; message: string; languageMode: string }): Promise<ChatConversation>;
  requestPreview(input: { workspaceId: string; commit?: string }): Promise<PreviewRequestResult>;
  listPreviewApprovals(): Promise<PreviewApproval[]>;
  decidePreviewApproval(approvalId: string, decision: 'approve' | 'reject'): Promise<void>;
  getWorkspacePreview(workspaceId: string): Promise<WorkspacePreview | null>;
  approveDeployment(input: { deploymentId: string; environment: string }): Promise<{ deploymentId: string; status: string }>;
  getSettings(): Promise<Settings>;
  saveSettings(input: Omit<Settings, 'workspaceQuota'>): Promise<Settings>;
}
