import type {
  ApiClient,
  ChatConversation,
  PreviewApproval,
  ReferenceData,
  Settings,
  User,
  ValidationJob,
  Workspace,
  WorkspaceFile,
  WorkspacePreview,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE ?? '/api';

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = 'ApiError';
  }
}

type JsonObject = Record<string, unknown>;

function object(value: unknown, label: string): JsonObject {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw new Error(`Invalid ${label} response.`);
  }
  return value as JsonObject;
}

function text(value: unknown, label: string): string {
  if (typeof value !== 'string') throw new Error(`Invalid ${label} response.`);
  return value;
}

function integer(value: unknown, label: string): number {
  if (typeof value !== 'number' || !Number.isInteger(value)) {
    throw new Error(`Invalid ${label} response.`);
  }
  return value;
}

function strings(value: unknown, label: string): string[] {
  if (!Array.isArray(value) || !value.every((item) => typeof item === 'string')) {
    throw new Error(`Invalid ${label} response.`);
  }
  return value;
}

function user(value: unknown): User {
  const item = object(value, 'user');
  return {
    id: text(item.id, 'user id'),
    name: text(item.name, 'user name'),
    initials: text(item.initials, 'user initials'),
    email: text(item.email, 'user email'),
    role: text(item.role, 'user role'),
    avatarUrl: text(item.avatarUrl, 'user avatar'),
  };
}

function workspace(value: unknown): Workspace {
  const item = object(value, 'workspace');
  const status = text(item.status, 'workspace status');
  if (status !== 'Running' && status !== 'Suspended' && status !== 'Deleting') {
    throw new Error('Invalid workspace status response.');
  }
  return {
    id: text(item.id, 'workspace id'),
    name: text(item.name, 'workspace name'),
    branch: text(item.branch, 'workspace branch'),
    runtime: text(item.runtime, 'workspace runtime'),
    activity: text(item.activity, 'workspace activity'),
    status,
  };
}

function file(value: unknown): WorkspaceFile {
  const item = object(value, 'workspace file');
  if (item.kind !== 'file') throw new Error('Invalid workspace file kind response.');
  return {
    path: text(item.path, 'file path'),
    content: text(item.content, 'file content'),
    revision: integer(item.revision, 'file revision'),
    kind: 'file',
  };
}

function job(value: unknown): ValidationJob {
  const item = object(value, 'validation job');
  return {
    id: text(item.id, 'job id'),
    name: text(item.name, 'job name'),
    commit: text(item.commit, 'job commit'),
    checks: strings(item.checks, 'job checks'),
    preview: text(item.preview, 'job preview'),
    status: text(item.status, 'job status'),
  };
}

function conversation(value: unknown): ChatConversation {
  const item = object(value, 'chat conversation');
  return {
    id: text(item.id, 'message id'),
    title: text(item.title, 'message title'),
    languageMode: text(item.languageMode, 'language mode'),
    prompt: text(item.prompt, 'message prompt'),
    response: text(item.response, 'message response'),
    responseState: text(item.responseState, 'response state'),
    review: text(item.review, 'review state'),
  };
}

function previewApproval(value: unknown): PreviewApproval {
  const item = object(value, 'preview approval');
  const nullableText = (field: unknown, label: string) => {
    if (field === null) return null;
    return text(field, label);
  };
  return {
    approvalId: text(item.approvalId, 'approval id'),
    workspaceId: text(item.workspaceId, 'workspace id'),
    workspaceName: text(item.workspaceName, 'workspace name'),
    commit: text(item.commit, 'preview commit'),
    status: text(item.status, 'approval status'),
    createdAt: text(item.createdAt, 'approval creation time'),
    jobId: nullableText(item.jobId, 'preview job id'),
    jobStatus: nullableText(item.jobStatus, 'preview job status'),
    resultSummary: nullableText(item.resultSummary, 'preview result summary'),
  };
}

function settings(value: unknown): Settings {
  const item = object(value, 'settings');
  return {
    gitStatus: text(item.gitStatus, 'Git status'),
    organization: text(item.organization, 'organization'),
    reviewPolicy: text(item.reviewPolicy, 'review policy'),
    retention: text(item.retention, 'retention'),
    runningWorkspaces: integer(item.runningWorkspaces, 'running workspace count'),
    workspaceLimit: integer(item.workspaceLimit, 'workspace limit'),
    monthlyComputePercent: integer(item.monthlyComputePercent, 'monthly compute percent'),
    workspaceQuota: text(item.workspaceQuota, 'workspace quota'),
  };
}

async function request(path: string, init: RequestInit = {}): Promise<unknown> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...init.headers },
  });
  if (response.status === 204) return undefined;

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    payload = undefined;
  }
  if (!response.ok) {
    const body = typeof payload === 'object' && payload !== null ? payload as JsonObject : {};
    const errorBody = typeof body.error === 'object' && body.error !== null ? body.error as JsonObject : {};
    const message = typeof errorBody.message === 'string' ? errorBody.message : response.statusText;
    throw new ApiError(response.status, message || 'The API request failed.');
  }
  return payload;
}

function jsonBody(value: unknown): string {
  return JSON.stringify(value);
}

function parseArray<T>(value: unknown, parse: (item: unknown) => T, label: string): T[] {
  if (!Array.isArray(value)) throw new Error(`Invalid ${label} response.`);
  return value.map(parse);
}

function referenceData(value: unknown): ReferenceData {
  const item = object(value, 'reference data');
  return {
    runtimes: strings(item.runtimes, 'runtimes'),
    languageModes: strings(item.languageModes, 'language modes'),
    organizations: strings(item.organizations, 'organizations'),
    reviewPolicies: strings(item.reviewPolicies, 'review policies'),
    retentionOptions: strings(item.retentionOptions, 'retention options'),
  };
}

function workspacePreview(value: unknown): WorkspacePreview | null {
  if (value === null) return null;
  const item = object(value, 'workspace preview');
  return {
    title: text(item.title, 'preview title'),
    description: text(item.description, 'preview description'),
    imageUrl: text(item.imageUrl, 'preview image URL'),
    url: text(item.url, 'preview URL'),
  };
}

export const liveClient: ApiClient = {
  async health() {
    const item = object(await request('/health'), 'health');
    const services = object(item.services, 'health services');
    const parsedServices = Object.fromEntries(
      Object.entries(services).map(([key, value]) => [key, text(value, `service ${key}`)]),
    );
    return { status: text(item.status, 'health status'), services: parsedServices };
  },
  async getCurrentUser() {
    const result = await request('/session');
    return result === null ? null : user(result);
  },
  async createAccount(input) {
    return user(await request('/auth/register', { method: 'POST', body: jsonBody(input) }));
  },
  async login(input) {
    return user(await request('/auth/login', { method: 'POST', body: jsonBody(input) }));
  },
  async logout() {
    await request('/auth/logout', { method: 'POST' });
  },
  async getReferenceData() {
    return referenceData(await request('/reference-data'));
  },
  async listWorkspaces() {
    return parseArray(await request('/workspaces'), workspace, 'workspaces');
  },
  async createWorkspace(input) {
    const item = object(await request('/workspaces', { method: 'POST', body: jsonBody(input) }), 'created workspace');
    return { workspaceId: text(item.workspaceId, 'workspace id'), status: text(item.status, 'workspace status') };
  },
  async getWorkspace(id) {
    const item = object(await request(`/workspaces/${encodeURIComponent(id)}`), 'workspace');
    const base = workspace(item);
    const resources = item.resources === null ? null : object(item.resources, 'workspace resources');
    return {
      ...base,
      workspaceId: text(item.workspaceId, 'workspace id'),
      retention: text(item.retention, 'retention'),
      resources,
    };
  },
  async suspendWorkspace(id) {
    const item = object(await request(`/workspaces/${encodeURIComponent(id)}/suspend`, { method: 'POST' }), 'suspended workspace');
    return { workspaceId: text(item.workspaceId, 'workspace id'), status: text(item.status, 'workspace status') };
  },
  async resumeWorkspace(id) {
    const item = object(await request(`/workspaces/${encodeURIComponent(id)}/resume`, { method: 'POST' }), 'resumed workspace');
    return { workspaceId: text(item.workspaceId, 'workspace id'), status: text(item.status, 'workspace status') };
  },
  async deleteWorkspace(id) {
    const item = object(await request(`/workspaces/${encodeURIComponent(id)}`, { method: 'DELETE' }), 'deleted workspace');
    if (typeof item.deleted !== 'boolean') throw new Error('Invalid workspace deletion response.');
    return { workspaceId: text(item.workspaceId, 'workspace id'), deleted: item.deleted };
  },
  async listFiles(workspaceId) {
    const query = new URLSearchParams({ workspaceId });
    const item = object(await request(`/files?${query}`), 'workspace files');
    return parseArray(item.entries, file, 'workspace files');
  },
  async saveFile(path, input) {
    const item = object(await request(`/files/${encodeURIComponent(path)}`, {
      method: 'PUT',
      body: jsonBody(input),
    }), 'saved file');
    return { path: text(item.path, 'file path'), revision: integer(item.revision, 'file revision') };
  },
  async createValidationRun(input) {
    const item = object(await request('/validation-runs', {
      method: 'POST',
      body: jsonBody({ ...input, commit: input.commit ?? 'working-tree' }),
    }), 'validation run');
    return { runId: text(item.runId, 'run id'), status: text(item.status, 'run status') };
  },
  async listValidationRuns(workspaceId) {
    const query = workspaceId ? `?${new URLSearchParams({ workspaceId })}` : '';
    return parseArray(await request(`/validation-runs${query}`), job, 'validation runs');
  },
  async listJobs() {
    return parseArray(await request('/jobs'), job, 'jobs');
  },
  async approveJob(jobId) {
    const item = object(await request(`/jobs/${encodeURIComponent(jobId)}/approve`, { method: 'POST' }), 'job approval');
    return { jobId: text(item.jobId, 'job id'), status: text(item.status, 'job status') };
  },
  async pushBranch(branch, input) {
    const item = object(await request(`/branches/${encodeURIComponent(branch)}/push`, {
      method: 'POST',
      body: jsonBody(input),
    }), 'branch push');
    return { pushId: text(item.pushId, 'push id'), status: text(item.status, 'push status') };
  },
  async listMessages(workspaceId) {
    const query = new URLSearchParams({ workspaceId });
    return parseArray(await request(`/chat/messages?${query}`), conversation, 'chat messages');
  },
  async sendMessage(input) {
    return conversation(await request('/chat/messages', { method: 'POST', body: jsonBody(input) }));
  },
  async requestPreview(input) {
    const item = object(await request('/preview/jobs', { method: 'POST', body: jsonBody(input) }), 'preview request');
    return {
      approvalId: text(item.approvalId, 'approval id'),
      workspaceId: text(item.workspaceId, 'workspace id'),
      status: text(item.status, 'approval status'),
    };
  },
  async listPreviewApprovals() {
    return parseArray(await request('/preview/approvals'), previewApproval, 'preview approvals');
  },
  async decidePreviewApproval(approvalId, decision) {
    await request(`/preview/approvals/${encodeURIComponent(approvalId)}/decision`, {
      method: 'POST',
      body: jsonBody({ decision }),
    });
  },
  async getWorkspacePreview(workspaceId) {
    return workspacePreview(await request(`/workspaces/${encodeURIComponent(workspaceId)}/preview`));
  },
  async approveDeployment(input) {
    const item = object(await request('/deployments/approve', { method: 'POST', body: jsonBody(input) }), 'deployment approval');
    return { deploymentId: text(item.deploymentId, 'deployment id'), status: text(item.status, 'deployment status') };
  },
  async getSettings() {
    return settings(await request('/settings'));
  },
  async saveSettings(input) {
    return settings(await request('/settings', { method: 'PUT', body: jsonBody(input) }));
  },
};