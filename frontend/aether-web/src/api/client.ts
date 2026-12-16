import type {
  ApiClient,
  AutopilotModels,
  ChatConversation,
  ChatModelStatus,
  ChatLanguageMode,
  CreateAccountRequest,
  EditorFile,
  Job,
  JobState,
  PreviewApproval,
  LoginRequest,
  ReferenceData,
  Settings,
  User,
  Workspace,
  WorkspacePreview,
  WorkspaceOperatorBrief,
  WorkspaceOperatorEntry,
  OperatorCapability,
  OperatorCommandResult,
  OperatorTask,
  OperatorProof,
  OperatorDailyReview,
  OperatorTimelineEvent,
  RecoveryDrillCompletion,
  RecoveryDrillProtocol,
  RecoveryDrillRun,
  SequenceCalculationResult,
  SequenceOutcome,
  TaskSequenceCompletion,
  TaskSequencePlan,
  TaskSequenceRun,
  TaskSequenceStepInput,
  RepairPlan,
  RepairExecutionResult,
  RepairPatchResult,
  BluetoothStatus,
  BluetoothActionPolicy,
  DeviceInventory,
  SecuritySnapshot,
  CleanupPreview,
  ProblemSolvingPlan,
  WiFiStatus,
  WiFiActionPolicy,
  ScoutResult,
  ObserverResult,
  ReporterResult,
  ApprovalMatrix,
  DarmaPreviewSummary,
  WalkthroughActionAuthorization,
  WalkthroughVerificationResult,
} from './types';

type JsonObject = Record<string, unknown>;
type Parser<T> = (value: unknown) => T;

const baseUrl = import.meta.env.VITE_API_BASE ?? '/api';
function object(value: unknown): JsonObject {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw new Error('The API returned an invalid object.');
  }
  return value as JsonObject;
}

function string(value: unknown, fallback = ''): string {
  return typeof value === 'string' ? value : fallback;
}

function number(value: unknown, fallback = 0): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : fallback;
}

function stringArray(value: unknown): string[] {
  if (!Array.isArray(value) || !value.every(item => typeof item === 'string')) return [];
  return value;
}

async function request<T>(path: string, parse: Parser<T>, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, {
    ...init,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...init.headers },
  });
  const payload: unknown = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const body = typeof payload === 'object' && payload !== null ? payload as JsonObject : {};
    const detail = body.detail;
    const errorObject = typeof body.error === 'object' && body.error !== null
      ? body.error as JsonObject
      : {};
    const message = string(errorObject.message, string(detail, response.statusText));
    throw new Error(message || `Request failed with status ${response.status}.`);
  }
  return parse(payload);
}

function parseWorkspace(value: unknown): Workspace {
  const record = object(value);
  return {
    id: string(record.id, string(record.workspaceId)),
    name: string(record.name, string(record.repository)),
    branch: string(record.branch),
    runtime: string(record.runtime),
    activity: string(record.activity, string(record.createdAt)),
    status: string(record.status).toLowerCase() === 'suspended' ? 'Suspended' : 'Running',
  };
}

function parseUser(value: unknown): User {
  const record = object(value);
  return {
    id: string(record.id),
    name: string(record.name),
    initials: string(record.initials),
    email: string(record.email),
    role: string(record.role),
    avatarUrl: string(record.avatarUrl),
  };
}

function parseEditorFile(value: unknown): EditorFile {
  const record = object(value);
  const path = string(record.path);
  const extension = path.split('.').pop()?.toLowerCase();
  return {
    path,
    language: extension === 'py' ? 'Python' : extension === 'ts' || extension === 'tsx' ? 'TypeScript' : 'Text',
    diagnostic: 'Not validated',
    state: 'Saved',
    content: string(record.content),
    revision: number(record.revision, 1),
  };
}

function parseChat(value: unknown): ChatConversation {
  const record = object(value);
  const modes: ChatLanguageMode[] = ['English', 'Latin', 'Egyptian transliteration'];
  const candidate = string(record.languageMode);
  const languageMode = modes.includes(candidate as ChatLanguageMode) ? candidate as ChatLanguageMode : 'English';
  return {
    id: string(record.id, string(record.streamId)),
    title: string(record.prompt, 'Project message'),
    languageMode,
    prompt: string(record.prompt),
    response: string(record.response, string(record.content)),
    responseState: string(record.responseState, string(record.status)),
    review: string(record.review, 'pending'),
  };
}

function parseJob(value: unknown): Job {
  const record = object(value);
  const status = string(record.status).toLowerCase();
  const state: JobState = status === 'queued'
    ? 'Queued'
    : status === 'completed'
      ? 'Completed'
      : status === 'failed' ? 'Blocked' : 'Running';
  return {
    id: string(record.id, string(record.runId)),
    name: 'Workspace validation',
    commit: string(record.commit, 'working-tree'),
    checks: typeof record.checks === 'string' ? record.checks : stringArray(record.checks).join(', '),
    preview: string(record.preview, state),
    state,
    resultSummary: typeof record.resultSummary === 'string' ? record.resultSummary : null,
  };
}

function parsePreviewApproval(value: unknown): PreviewApproval {
  const record = object(value);
  return {
    approvalId: string(record.approvalId),
    workspaceId: string(record.workspaceId),
    workspaceName: string(record.workspaceName),
    commit: string(record.commit),
    status: string(record.status) as PreviewApproval['status'],
    createdAt: string(record.createdAt),
    jobId: typeof record.jobId === 'string' ? record.jobId : null,
    jobStatus: typeof record.jobStatus === 'string' ? record.jobStatus : null,
    resultSummary: typeof record.resultSummary === 'string' ? record.resultSummary : null,
    previewUrl: typeof record.previewUrl === 'string' ? record.previewUrl : null,
    expiresAt: typeof record.expiresAt === 'string' ? record.expiresAt : null,
  };
}

function parseSettings(value: unknown): Settings | null {
  if (value === null) return null;
  const record = object(value);
  const runningWorkspaces = number(record.runningWorkspaces);
  const workspaceLimit = number(record.workspaceLimit);
  return {
    gitStatus: string(record.gitStatus),
    organization: string(record.organization),
    reviewPolicy: string(record.reviewPolicy),
    retention: string(record.retention),
    runningWorkspaces,
    workspaceLimit,
    monthlyComputePercent: number(record.monthlyComputePercent),
    workspaceQuota: string(record.workspaceQuota, `${runningWorkspaces} of ${workspaceLimit}`),
  };
}

function parseAutopilotModels(value: unknown): AutopilotModels {
  const record = object(value);
  const models = Array.isArray(record.models) ? record.models.map(item => {
    const model = object(item);
    return { name: string(model.name), capabilities: stringArray(model.capabilities) };
  }) : [];
  return {
    provider: string(record.provider),
    available: record.available === true,
    models,
    visionModel: typeof record.visionModel === 'string' ? record.visionModel : null,
    engineCapabilities: stringArray(record.engineCapabilities),
  };
}

function parseChatModelStatus(value: unknown): ChatModelStatus {
  const record = object(value);
  return {
    provider: string(record.provider),
    model: string(record.model),
    available: record.available === true,
    capabilities: stringArray(record.capabilities),
  };
}

function parseWalkthroughResult(value: unknown): WalkthroughVerificationResult {
  const record = object(value);
  const visionRecord = object(record.vision);
  const checks = parseArray(item => {
    const check = object(item);
    return {
      id: string(check.id),
      label: string(check.label),
      passed: check.passed === true,
      evidence: string(check.evidence),
    };
  })(record.checks);
  return {
    workflowId: string(record.workflowId) as WalkthroughVerificationResult['workflowId'],
    workflowTitle: string(record.workflowTitle),
    status: record.status === 'VERIFIED' ? 'VERIFIED' : 'INCOMPLETE',
    checks,
    voiceNoteReceived: record.voiceNoteReceived === true,
    screenshotReceived: record.screenshotReceived === true,
    vision: {
      status: string(visionRecord.status),
      ...(typeof visionRecord.model === 'string' ? { model: visionRecord.model } : {}),
      commentary: string(visionRecord.commentary),
    },
    actionsExecuted: false,
  };
}

function parseWorkspaceOperatorBrief(value: unknown): WorkspaceOperatorBrief {
  const record = object(value);
  const signals = object(record.signals);
  return {
    workspaceId: string(record.workspaceId),
    workspaceStatus: string(record.workspaceStatus),
    synchronicity: string(record.synchronicity),
    requirements: parseArray(item => {
      const requirement = object(item);
      return {
        priority: number(requirement.priority),
        action: string(requirement.action),
        reason: string(requirement.reason),
      };
    })(record.requirements),
    completionReady: record.completionReady === true,
    signals: {
      validationFailed: number(signals.validationFailed),
      validationRunning: number(signals.validationRunning),
      previewFailed: number(signals.previewFailed),
      previewPending: number(signals.previewPending),
      chatCount: number(signals.chatCount),
    },
  };
}

function parseWorkspaceOperatorEntry(value: unknown): WorkspaceOperatorEntry {
  const record = object(value);
  return {
    id: string(record.id),
    kind: record.kind as WorkspaceOperatorEntry['kind'],
    status: record.status as WorkspaceOperatorEntry['status'],
    title: string(record.title),
    details: object(record.details),
    severity: record.severity as WorkspaceOperatorEntry['severity'],
    source: string(record.source),
    occurredAt: string(record.occurredAt),
    resolvedAt: typeof record.resolvedAt === 'string' ? record.resolvedAt : null,
  };
}

function parseActionAuthorization(value: unknown): WalkthroughActionAuthorization {
  const record = object(value);
  return {
    action: string(record.action),
    status: string(record.status),
    allowed: record.allowed === true,
    executed: false,
    reason: string(record.reason),
  };
}

const parseArray = <T>(parse: Parser<T>): Parser<T[]> => value => {
  if (!Array.isArray(value)) throw new Error('The API returned an invalid list.');
  return value.map(parse);
};

const post = (body: unknown): RequestInit => ({ method: 'POST', body: JSON.stringify(body) });

export const liveClient: ApiClient = {
  getCleanupPreview: () => request('/local/cleanup-preview', value => {
    const record = object(value);
    const nonnegativeInteger = (item: unknown) => {
      if (typeof item !== 'number' || !Number.isSafeInteger(item) || item < 0) throw new Error('The cleanup preview is invalid.');
      return item;
    };
    if (record.actionsExecuted !== false || typeof record.truncated !== 'boolean') throw new Error('The cleanup preview is invalid.');
    return {
      capturedAt: string(record.capturedAt), status: string(record.status, 'unavailable'),
      fileCount: nonnegativeInteger(record.fileCount), totalBytes: nonnegativeInteger(record.totalBytes),
      entriesSkipped: nonnegativeInteger(record.entriesSkipped), truncated: record.truncated,
      actionsExecuted: false, limitations: stringArray(record.limitations),
    } satisfies CleanupPreview;
  }),
  getSecuritySnapshot: () => request('/local/security-snapshot', value => {
    const record = object(value);
    if (record.actionsExecuted !== false) throw new Error('The security snapshot has an invalid action status.');
    return {
      platform: string(record.platform),
      capturedAt: string(record.capturedAt),
      status: string(record.status, 'unavailable'),
      antivirusEnabled: typeof record.antivirusEnabled === 'boolean' ? record.antivirusEnabled : null,
      realTimeProtectionEnabled: typeof record.realTimeProtectionEnabled === 'boolean' ? record.realTimeProtectionEnabled : null,
      recentDetectionsStatus: string(record.recentDetectionsStatus, 'unavailable'),
      recentDetections30Days: typeof record.recentDetections30Days === 'number' && Number.isSafeInteger(record.recentDetections30Days) && record.recentDetections30Days >= 0 ? record.recentDetections30Days : null,
      limitations: stringArray(record.limitations),
      actionsExecuted: false,
    } satisfies SecuritySnapshot;
  }),
  planProblem: (mode, question) => request('/operator/problem-solving', value => {
    const record = object(value);
    const signals = object(record.workspaceSignals);
    return {
      mode,
      question: string(record.question),
      steps: stringArray(record.steps),
      workspaceSignals: {
        failedValidations: number(signals.failedValidations),
        failedPreviews: number(signals.failedPreviews),
        pendingApprovals: number(signals.pendingApprovals),
      },
      limitations: stringArray(record.limitations),
      actionsExecuted: false,
    } satisfies ProblemSolvingPlan;
  }, post({ mode, question })),
  getDeviceInventory: () => request('/local/device-inventory', value => {
    const record = object(value);
    return {
      platform: string(record.platform),
      capturedAt: string(record.capturedAt),
      inventoryStatus: string(record.inventoryStatus),
      devices: parseArray(item => {
        const device = object(item);
        return { category: string(device.category), name: string(device.name), status: string(device.status) };
      })(record.devices),
      airdrop: string(record.airdrop),
      crossPlatformSharing: string(record.crossPlatformSharing),
      hotspot: string(record.hotspot),
      actionsExecuted: false,
    } satisfies DeviceInventory;
  }),
  getWiFiStatus: () => request('/wifi/status', value => {
    const record = object(value);
    return {
      available: record.available === true,
      platform: string(record.platform),
      capturedAt: string(record.capturedAt),
      interfaces: parseArray(item => {
        const iface = object(item);
        return {
          ...(typeof iface.name === 'string' ? { name: iface.name } : {}),
          ...(typeof iface.description === 'string' ? { description: iface.description } : {}),
          ...(typeof iface.state === 'string' ? { state: iface.state } : {}),
          ...(typeof iface.ssid === 'string' ? { ssid: iface.ssid } : {}),
          ...(typeof iface.band === 'string' ? { band: iface.band } : {}),
          ...(typeof iface.channel === 'string' ? { channel: iface.channel } : {}),
          ...(typeof iface.radioType === 'string' ? { radioType: iface.radioType } : {}),
          ...(typeof iface.authentication === 'string' ? { authentication: iface.authentication } : {}),
          ...(typeof iface.cipher === 'string' ? { cipher: iface.cipher } : {}),
          ...(typeof iface.receiveMbps === 'string' ? { receiveMbps: iface.receiveMbps } : {}),
          ...(typeof iface.transmitMbps === 'string' ? { transmitMbps: iface.transmitMbps } : {}),
          ...(typeof iface.signal === 'string' ? { signal: iface.signal } : {}),
        };
      })(record.interfaces),
      credentialsIncluded: false,
      actionsExecuted: false,
      ...(typeof record.error === 'string' ? { error: record.error } : {}),
    } satisfies WiFiStatus;
  }),
  getWiFiActionPolicy: action => request('/wifi/action-policy', value => {
    const record = object(value);
    return { action: string(record.action), allowed: record.allowed === true, status: string(record.status), reason: string(record.reason) } satisfies WiFiActionPolicy;
  }, post({ action })),
  getBluetoothStatus: () => request('/bluetooth/status', value => {
    const record = object(value);
    return {
      available: record.available === true,
      platform: string(record.platform),
      capturedAt: string(record.capturedAt),
      ...(typeof record.bthservStatus === 'string' ? { bthservStatus: record.bthservStatus } : {}),
      devices: parseArray(item => {
        const device = object(item);
        return {
          ...(typeof device.friendlyName === 'string' ? { friendlyName: device.friendlyName } : {}),
          ...(typeof device.instanceId === 'string' ? { instanceId: device.instanceId } : {}),
          ...(typeof device.status === 'string' ? { status: device.status } : {}),
          ...(typeof device.present === 'boolean' ? { present: device.present } : {}),
        };
      })(record.devices),
      actionsExecuted: false,
      ...(typeof record.error === 'string' ? { error: record.error } : {}),
    } satisfies BluetoothStatus;
  }),
  getBluetoothActionPolicy: action => request('/bluetooth/action-policy', value => {
    const record = object(value);
    return { action: string(record.action), allowed: record.allowed === true, status: string(record.status), reason: string(record.reason) } satisfies BluetoothActionPolicy;
  }, post({ action })),
  runScout: scope => request('/operator/scout', value => {
    const record = object(value);
    return { tool: 'scout', scope: string(record.scope), capturedAt: string(record.capturedAt), evidence: object(record.evidence), evidenceSha256: string(record.evidenceSha256), executedMutations: false } satisfies ScoutResult;
  }, post({ scope: scope ?? 'baseline' })),
  runObserver: (workspaceId, snapshot) => request('/operator/observe', value => {
    const record = object(value);
    return { tool: 'observer', observedAt: string(record.observedAt), snapshot: object(record.snapshot), snapshotSha256: string(record.snapshotSha256), sourceTypes: parseArray(item => string(item))(record.sourceTypes), actionsExecuted: false, ...(typeof record.ledgerId === 'string' ? { ledgerId: record.ledgerId } : {}) } satisfies ObserverResult;
  }, post({ ...(workspaceId ? { workspaceId } : {}), snapshot })),
  runReporter: (title, observations, verified = false, workspaceId) => request('/operator/report', value => {
    const record = object(value);
    return { tool: 'reporter', title: string(record.title), generatedAt: string(record.generatedAt), observations: parseArray(item => item as unknown as ObserverResult)(record.observations), status: record.status === 'VERIFIED' ? 'VERIFIED' : 'UNVERIFIED', claimRule: string(record.claimRule), actionsExecuted: false, reportSha256: string(record.reportSha256), ...(typeof record.ledgerId === 'string' ? { ledgerId: record.ledgerId } : {}) } satisfies ReporterResult;
  }, post({ title, observations, verified, ...(workspaceId ? { workspaceId } : {}) })),
  getApprovalMatrix: () => request('/operator/approval-matrix', value => {
    const record = object(value);
    return {
      humanApprovalRequired: parseArray(item => { const boundary = object(item); return { action: string(boundary.action), reason: string(boundary.reason) }; })(record.humanApprovalRequired),
      autonomousReadOnly: parseArray(item => string(item))(record.autonomousReadOnly),
    } satisfies ApprovalMatrix;
  }),
  getHealth: () => request('/health', value => {
    const record = object(value);
    return {
      status: record.status === 'healthy' ? 'healthy' : record.status === 'degraded' ? 'degraded' : 'unhealthy',
      services: object(record.services),
    };
  }),
  getFoundationStatus: () => request('/foundation/status', value => {
    const record = object(value);
    return {
      foundationEdition: record.foundationEdition === true,
      generatedAt: string(record.generatedAt),
      gates: parseArray(item => {
        const gate = object(item);
        return { id: string(gate.id), title: string(gate.title), status: string(gate.status), evidence: string(gate.evidence) };
      })(record.gates),
      claimRule: string(record.claimRule),
    };
  }),
  getFoundationRelease: () => request('/foundation/release', value => {
    const record = object(value);
    return {
      release: string(record.release),
      generatedAt: string(record.generatedAt),
      manifestSha256: string(record.manifestSha256),
      verifiedClaims: parseArray(item => string(item))(record.verifiedClaims),
      unverifiedClaims: parseArray(item => string(item))(record.unverifiedClaims),
    };
  }),
  recordFoundationConsent: scopes => request('/foundation/consent', value => {
    const record = object(value);
    return { consentId: string(record.consentId), scopes: parseArray(item => string(item))(record.scopes), recorded: record.recorded === true };
  }, post({ scopes })),
  async getCurrentUser() {
    return request('/session', value => value === null ? null : parseUser(value));
  },
  async login(input: LoginRequest) {
    return request('/auth/login', parseUser, post(input));
  },
  async logout() {
    await request('/auth/logout', value => value, post({}));
  },
  async createAccount(input: CreateAccountRequest) {
    return request('/auth/register', parseUser, post(input));
  },
  async getReferenceData(): Promise<ReferenceData> {
    const record = await request('/reference-data', value => object(value));
    return {
      runtimes: stringArray(record.runtimes),
      languageModes: stringArray(record.languageModes) as ChatLanguageMode[],
      organizations: stringArray(record.organizations),
      reviewPolicies: stringArray(record.reviewPolicies),
      retentionOptions: stringArray(record.retentionOptions),
    };
  },
  listWorkspaces: () => request('/workspaces', parseArray(parseWorkspace)),
  async createWorkspace(input) {
    const created = await request('/workspaces', value => object(value), post(input));
    return request(`/workspaces/${encodeURIComponent(string(created.workspaceId))}`, parseWorkspace);
  },
  async suspendWorkspace(id) {
    await request(`/workspaces/${encodeURIComponent(id)}/suspend`, value => object(value), post({}));
    return request(`/workspaces/${encodeURIComponent(id)}`, parseWorkspace);
  },
  async resumeWorkspace(id) {
    await request(`/workspaces/${encodeURIComponent(id)}/resume`, value => object(value), post({}));
    return request(`/workspaces/${encodeURIComponent(id)}`, parseWorkspace);
  },
  async deleteWorkspace(id) {
    await request(`/workspaces/${encodeURIComponent(id)}`, value => object(value), { method: 'DELETE' });
  },
  async listEditorFiles(workspaceId) {
    const response = await request(`/files?workspaceId=${encodeURIComponent(workspaceId)}`, value => object(value));
    return parseArray(parseEditorFile)(response.entries);
  },
  async saveEditorFile(workspaceId, path, content, expectedRevision) {
    const encodedPath = path.split('/').map(encodeURIComponent).join('/');
    const response = await request(
      `/files/${encodedPath}?workspaceId=${encodeURIComponent(workspaceId)}`,
      value => object(value),
      { method: 'PUT', body: JSON.stringify({ workspaceId, content, expectedRevision }) },
    );
    return parseEditorFile({ ...response, content });
  },
  getWorkspacePreview(workspaceId) {
    return request(`/workspaces/${encodeURIComponent(workspaceId)}/preview`, value => {
      if (value === null) return null;
      const record = object(value);
      const url = string(record.url);
      if (!url) return null;
      return {
        title: string(record.title),
        description: string(record.description),
        imageUrl: string(record.imageUrl),
        url,
      } satisfies WorkspacePreview;
    });
  },
  listChatConversations: workspaceId => request(`/chat/messages?workspaceId=${encodeURIComponent(workspaceId)}`, parseArray(parseChat)),
  sendChatMessage: input => request('/chat/messages', parseChat, post(input)),
  listJobs: workspaceId => request(
    `/validation-runs${workspaceId ? `?workspaceId=${encodeURIComponent(workspaceId)}` : ''}`,
    parseArray(parseJob),
  ),
  async runValidation(workspaceId) {
    const created = await request('/validation-runs', value => object(value), post({ workspaceId, checks: ['lint', 'test'] }));
    const runId = string(created.runId);
    const runs = await request(`/validation-runs?workspaceId=${encodeURIComponent(workspaceId)}`, parseArray(parseJob));
    const run = runs.find(candidate => candidate.id === runId);
    if (!run) throw new Error('The validation run was not returned by the API.');
    return run;
  },
  async requestPreview(workspaceId) {
    const record = await request('/preview/jobs', value => object(value), post({ workspaceId }));
    return {
      approvalId: string(record.approvalId),
      status: string(record.status) as PreviewApproval['status'],
    };
  },
  listPreviewApprovals: () => request('/preview/approvals', parseArray(parsePreviewApproval)),
  async decidePreviewApproval(approvalId, decision) {
    const record = await request(
      `/preview/approvals/${encodeURIComponent(approvalId)}/decision`,
      value => object(value),
      post({ decision }),
    );
    return {
      approvalId: string(record.approvalId),
      status: string(record.status),
      ...(typeof record.jobId === 'string' ? { jobId: record.jobId } : {}),
      ...(typeof record.workerStatus === 'string' ? { workerStatus: record.workerStatus } : {}),
    };
  },
  summarizePreviewApproval: approvalId => request(
    `/preview/approvals/${encodeURIComponent(approvalId)}/darma-summary`,
    value => {
      const record = object(value);
      return {
        provider: string(record.provider),
        model: string(record.model),
        summary: string(record.summary),
        verifiedResult: string(record.verifiedResult),
        jobStatus: string(record.jobStatus),
      } satisfies DarmaPreviewSummary;
    },
    { method: 'POST' },
  ),
  getSettings: () => request('/settings', parseSettings),
  getChatStatus: () => request('/chat/status', parseChatModelStatus),
  saveSettings(settings) {
    return request('/settings', value => {
      const parsed = parseSettings(value);
      if (parsed === null) throw new Error('The API did not return saved settings.');
      return parsed;
    }, { method: 'PUT', body: JSON.stringify(settings) });
  },
  getAutopilotModels: () => request('/autopilot/models', parseAutopilotModels),
  verifyWalkthrough: input => request('/autopilot/verify', parseWalkthroughResult, post(input)),
  authorizeWalkthroughAction: action => request(
    '/autopilot/authorize-action',
    parseActionAuthorization,
    post({ action }),
  ),
  getWorkspaceOperatorBrief: workspaceId => request(
    `/workspaces/${encodeURIComponent(workspaceId)}/operator/brief`,
    parseWorkspaceOperatorBrief,
  ),
  listWorkspaceOperatorEntries: workspaceId => request(
    `/workspaces/${encodeURIComponent(workspaceId)}/operator/ledger`,
    value => parseArray(parseWorkspaceOperatorEntry)(object(value).entries),
  ),
  getOperatorCapabilities: () => request('/operator/capabilities', value => parseArray(item => {
    const capability = object(item);
    return { id: string(capability.id), name: string(capability.name), mode: string(capability.mode), status: string(capability.status) } satisfies OperatorCapability;
  })(object(value).capabilities)),
  getRecoveryDrills: () => request('/operator/recovery-drills', value => parseArray(item => {
    const protocol = object(item);
    return {
      id: string(protocol.id),
      level: number(protocol.level),
      name: string(protocol.name),
      purpose: string(protocol.purpose),
      scope: string(protocol.scope),
      prerequisites: parseArray(entry => string(entry))(protocol.prerequisites),
      tasks: parseArray(entry => {
        const task = object(entry);
        return { id: string(task.id), title: string(task.title), acceptance: string(task.acceptance) };
      })(protocol.tasks),
      expectedEvents: parseArray(entry => string(entry))(protocol.expectedEvents),
      behaviors: parseArray(entry => {
        const behavior = object(entry);
        return { id: string(behavior.id), description: string(behavior.description) };
      })(protocol.behaviors),
      completionRule: string(protocol.completionRule),
      completionMeaning: string(protocol.completionMeaning),
    } satisfies RecoveryDrillProtocol;
  })(object(value).protocols)),
  getRecoveryDrillRuns: () => request('/operator/recovery-drills/runs', value => parseArray(item => {
    const run = object(item);
    return {
      runId: string(run.runId),
      drillId: string(run.drillId),
      name: string(run.name),
      level: number(run.level),
      assignee: string(run.assignee),
      status: string(run.status),
      completionMark: string(run.completionMark),
      checkCount: number(run.checkCount),
      actionsExecuted: false,
      tasksAndEventsRecorded: run.tasksAndEventsRecorded === true,
      checks: parseArray(entry => {
        const check = object(entry);
        const rawOutcome = check.outcome;
        const outcome: 'passed' | 'failed' | 'blocked' | null =
          rawOutcome === 'passed' || rawOutcome === 'failed' || rawOutcome === 'blocked'
            ? rawOutcome
            : null;
        return {
          checkId: string(check.checkId),
          title: string(check.title),
          acceptance: string(check.acceptance),
          status: string(check.status),
          outcome,
          evidence: string(check.evidence),
        };
      })(run.checks),
      independentVerification: false,
    } satisfies RecoveryDrillRun;
  })(object(value).runs)),
  assignRecoveryDrill: (drillId, assignee, assignmentConfirmed) => request('/operator/recovery-drills/assign', value => {
    const run = object(value);
    return {
      runId: string(run.runId),
      drillId: string(run.drillId),
      name: string(run.name),
      level: number(run.level),
      assignee: string(run.assignee),
      status: string(run.status),
      completionMark: string(run.completionMark),
      checkCount: number(run.checkCount),
      actionsExecuted: false,
      tasksAndEventsRecorded: run.tasksAndEventsRecorded === true,
    } satisfies RecoveryDrillRun;
  }, post({ drillId, assignee, assignmentConfirmed })),
  completeRecoveryDrill: (runId, evidence, completionConfirmed) => request(
    `/operator/recovery-drills/${encodeURIComponent(runId)}/complete`,
    value => {
      const completion = object(value);
      return {
        runId: string(completion.runId),
        status: completion.status === 'RECORDED_COMPLETE' ? 'RECORDED_COMPLETE' : 'INCOMPLETE',
        completionMark: string(completion.completionMark),
        checksPassed: number(completion.checksPassed),
        checksTotal: number(completion.checksTotal),
        operatorAttested: true,
        independentlyVerified: false,
        hardwareRecoveryCertified: false,
      } satisfies RecoveryDrillCompletion;
    },
    post({ evidence, completionConfirmed }),
  ),
  planTaskSequence: tasks => request('/operator/task-sequences/plan', value => {
    const plan = object(value);
    return {
    sequenceId: string(plan.sequenceId),
      protocol: 'AETHER_SEQUENCE_V1',
      status: 'PLANNED',
      steps: parseArray(entry => {
        const step = object(entry);
        return {
          id: string(step.id),
          title: string(step.title),
          depends_on: parseArray(item => string(item))(step.depends_on),
          acceptance: string(step.acceptance),
          required_inputs: parseArray(item => string(item))(step.required_inputs),
          assumptions: parseArray(item => string(item))(step.assumptions),
          unit_checks: parseArray(item => string(item))(step.unit_checks),
          calculation_method: typeof step.calculation_method === 'string' ? step.calculation_method : null,
          verification_method: typeof step.verification_method === 'string' ? step.verification_method : null,
          status: 'PENDING' as const,
          calculation_status: 'NOT_RUN' as const,
        };
      })(plan.steps),
      maximum_recalibrations: number(plan.maximum_recalibrations),
      completion_mark: 'UNCHECKED',
      events: parseArray(item => string(item))(plan.events),
      actions_executed: false,
      self_modification: false,
      completion_rule: string(plan.completion_rule),
    } satisfies TaskSequencePlan;
  }, post({ tasks })),
  checkSequenceCalculation: (expected, actual, tolerance, attempt, sequenceId, taskId) => request(
    '/operator/calculations/check', value => {
      const result = object(value);
      return {
        status: result.status === 'VERIFIED' || result.status === 'BLOCKED_RECALIBRATION_LIMIT' ? result.status : 'RECALIBRATION_REQUIRED',
        expected: string(result.expected),
        actual: string(result.actual),
        absolute_error: string(result.absolute_error),
        tolerance: string(result.tolerance),
        attempt: number(result.attempt),
        sequenceId: typeof result.sequenceId === 'string' ? result.sequenceId : null,
        taskId: typeof result.taskId === 'string' ? result.taskId : null,
        recalibrations_remaining: number(result.recalibrations_remaining),
        events: parseArray(item => string(item))(result.events),
        completion_mark: result.completion_mark === 'CHECKED' ? 'CHECKED' : 'UNCHECKED',
        result_replaced_silently: false,
        comparisonScope: string(result.comparisonScope),
        eventIds: parseArray(item => string(item))(result.eventIds),
        independentCalculation: false,
      } satisfies SequenceCalculationResult;
    },
    post({ expected, actual, tolerance, attempt, sequenceId, taskId }),
  ),
  completeTaskSequence: (sequenceId, tasks, outcomes, evidence, completionConfirmed) => request(
    '/operator/task-sequences/complete', value => {
      const result = object(value);
      const rawOutcomes = object(result.outcomes);
      const parsedOutcomes: Record<string, SequenceOutcome> = {};
      for (const [stepId, outcome] of Object.entries(rawOutcomes)) {
        if (outcome !== 'VERIFIED' && outcome !== 'RECALIBRATION_REQUIRED' && outcome !== 'BLOCKED_RECALIBRATION_LIMIT' && outcome !== 'ERROR_DETECTED') {
          throw new Error('The API returned an unknown sequence outcome.');
        }
        parsedOutcomes[stepId] = outcome;
      }
      const records = object(result.recordsCreated);
      return {
        runId: string(result.runId),
        status: result.status === 'RECORDED_COMPLETE' ? 'RECORDED_COMPLETE' : 'INCOMPLETE',
        completion_mark: result.completion_mark === 'CHECKED' ? 'CHECKED' : 'UNCHECKED',
        outcomes: parsedOutcomes,
        evidence_recorded: object(result.evidence_recorded) as Record<string, boolean>,
        events: parseArray(item => string(item))(result.events),
        actions_executed: false,
        recordsCreated: { tasks: number(records.tasks), events: number(records.events), behaviors: number(records.behaviors) },
        error_detected: result.error_detected === true,
        downstream_completion_allowed: result.downstream_completion_allowed === true,
        independentVerification: false,
      } satisfies TaskSequenceCompletion;
    },
    post({ sequenceId, tasks, outcomes, evidence, completionConfirmed }),
  ),
  getTaskSequenceRuns: () => request('/operator/task-sequences/runs', value => parseArray(item => {
    const run = object(item);
    const rawOutcomes = object(run.outcomes);
    const outcomes: Record<string, SequenceOutcome> = {};
    for (const [stepId, outcome] of Object.entries(rawOutcomes)) {
      if (outcome !== 'VERIFIED' && outcome !== 'RECALIBRATION_REQUIRED' && outcome !== 'BLOCKED_RECALIBRATION_LIMIT' && outcome !== 'ERROR_DETECTED') {
        throw new Error('The API returned an unknown stored sequence outcome.');
      }
      outcomes[stepId] = outcome;
    }
    return {
      runId: string(run.runId),
      status: string(run.status),
      completionMark: string(run.completionMark),
      stepCount: number(run.stepCount),
      outcomes,
      steps: parseArray(entry => {
        const step = object(entry);
        return {
          id: string(step.id),
          title: string(step.title),
          depends_on: parseArray(dep => string(dep))(step.depends_on),
          acceptance: string(step.acceptance),
          required_inputs: parseArray(input => string(input))(step.required_inputs),
          assumptions: parseArray(assumption => string(assumption))(step.assumptions),
          unit_checks: parseArray(check => string(check))(step.unit_checks),
          calculation_method: typeof step.calculation_method === 'string' ? step.calculation_method : null,
          verification_method: typeof step.verification_method === 'string' ? step.verification_method : null,
        } satisfies TaskSequenceStepInput;
      })(run.steps),
      independentVerification: false,
      occurredAt: string(run.occurredAt),
    } satisfies TaskSequenceRun;
  })(object(value).runs)),
  resolveOperatorCommand: message => request('/operator/command', value => {
    const record = object(value);
    return { intent: string(record.intent), action: string(record.action), executed: false, risk: string(record.risk), confirmationRequired: record.confirmationRequired === true } satisfies OperatorCommandResult;
  }, post({ message })),
  synthesizeOperatorTasks: message => request('/operator/tasks', value => parseArray(item => {
    const task = object(item);
    return { priority: number(task.priority), title: string(task.title), acceptance: string(task.acceptance), source: string(task.source) } satisfies OperatorTask;
  })(object(value).tasks), post({ message })),
  getOperatorProof: () => request('/operator/proof', value => {
    const record = object(value);
    const snapshot = object(record.snapshot);
    return { status: record.status === 'verified' ? 'verified' : 'attention_required', snapshot: {
      runningWorkspaces: number(snapshot.runningWorkspaces), suspendedWorkspaces: number(snapshot.suspendedWorkspaces), failedValidations: number(snapshot.failedValidations), runningValidations: number(snapshot.runningValidations), failedPreviews: number(snapshot.failedPreviews), pendingPreviews: number(snapshot.pendingPreviews), chatMessages: number(snapshot.chatMessages),
    } } satisfies OperatorProof;
  }),
  getOperatorDailyReview: () => request('/operator/daily-review', value => {
    const record = object(value);
    return {
      generatedAt: string(record.generatedAt),
      summary: object(record.summary) as Record<string, number>,
      topTasks: parseArray(item => {
        const task = object(item);
        return { priority: number(task.priority), title: string(task.title), acceptance: string(task.acceptance), source: string(task.source) } satisfies OperatorTask;
      })(record.topTasks),
      synchronicities: parseArray(item => string(item))(record.synchronicities),
      proofStatus: record.proofStatus === 'ready' ? 'ready' : 'attention_required',
    } satisfies OperatorDailyReview;
  }),
  getOperatorTimeline: () => request('/operator/timeline', value => parseArray(item => {
    const event = object(item);
    return { id: string(event.id), kind: string(event.kind), status: string(event.status), title: string(event.title), severity: string(event.severity), source: string(event.source), occurredAt: string(event.occurredAt) } satisfies OperatorTimelineEvent;
  })(object(value).events)),
  recordOperatorCorrection: (correction, context = {}) => request('/operator/corrections', value => ({ correctionRecorded: object(value).correctionRecorded === true }), post({ correction, context })),
  createRepairPlan: (workspaceId, symptom) => request('/operator/repair/plan', value => {
    const record = object(value);
    const workers = parseArray(item => {
      const worker = object(item);
      return { role: string(worker.role), purpose: string(worker.purpose), mode: string(worker.mode) };
    })(record.workers);
    return {
      workspaceId: string(record.workspaceId),
      ...(typeof record.ledgerId === 'string' ? { ledgerId: record.ledgerId } : {}),
      status: 'PROPOSED',
      symptom: string(record.symptom),
      workers,
      actions: parseArray(item => string(item))(record.actions),
      mutationTools: parseArray(item => string(item))(record.mutationTools),
      executed: false,
      approvalRequired: record.approvalRequired === true,
      evidenceOnlyUntilApproved: record.evidenceOnlyUntilApproved === true,
    } satisfies RepairPlan;
  }, post({ workspaceId, symptom })),
  applyRepairPatch: (workspaceId, path, content, expectedRevision, humanApproved) => request('/operator/repair/patch', value => {
    const record = object(value);
    return {
      workspaceId: string(record.workspaceId),
      path: string(record.path),
      revision: number(record.revision),
      mutationsExecuted: true,
      ledgerId: string(record.ledgerId),
    } satisfies RepairPatchResult;
  }, post({ workspaceId, path, content, expectedRevision, humanApproved })),
  executeRepairDiagnostics: (workspaceId, actionIds) => request('/operator/repair/execute', value => {
    const record = object(value);
    const results = parseArray(item => {
      const result = object(item);
      return {
        action: string(result.action),
        success: result.success === true,
        summary: string(result.summary),
        ...(typeof result.exitCode === 'number' ? { exitCode: result.exitCode } : {}),
      };
    })(record.results);
    return { workspaceId: string(record.workspaceId), ledgerId: string(record.ledgerId), results, mutationsExecuted: false } satisfies RepairExecutionResult;
  }, post({ workspaceId, actionIds, humanApproved: false })),
  addWorkspaceOperatorEntry: (workspaceId, entry) => request(
    `/workspaces/${encodeURIComponent(workspaceId)}/operator/ledger`,
    parseWorkspaceOperatorEntry,
    post(entry),
  ),
};