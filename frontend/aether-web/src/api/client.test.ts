import { afterEach, describe, expect, it, vi } from 'vitest';
import { liveClient } from './client';

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

afterEach(() => vi.unstubAllGlobals());

describe('live API client', () => {
  it('returns a partial cleanup preview without claiming files were deleted', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({
      capturedAt: '2026-12-08T00:00:00Z', status: 'partial', fileCount: 2, totalBytes: 30,
      entriesSkipped: 1, truncated: true, actionsExecuted: false, limitations: ['Preview only'],
    }));
    vi.stubGlobal('fetch', fetchMock);
    await expect(liveClient.getCleanupPreview()).resolves.toMatchObject({
      status: 'partial', fileCount: 2, totalBytes: 30, truncated: true, actionsExecuted: false,
    });
    expect(fetchMock).toHaveBeenCalledWith('/api/local/cleanup-preview', expect.objectContaining({ credentials: 'include' }));
  });

  it('preserves unknown security observations instead of reporting a clean device', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({
      platform: 'Windows', capturedAt: '2026-12-08T00:00:00Z', status: 'unavailable',
      antivirusEnabled: null, realTimeProtectionEnabled: null, recentDetectionsStatus: 'unavailable',
      recentDetections30Days: null, actionsExecuted: false, limitations: ['Snapshot only'],
    }));
    vi.stubGlobal('fetch', fetchMock);
    await expect(liveClient.getSecuritySnapshot()).resolves.toMatchObject({
      status: 'unavailable', antivirusEnabled: null, recentDetections30Days: null, actionsExecuted: false,
    });
    expect(fetchMock).toHaveBeenCalledWith('/api/local/security-snapshot', expect.objectContaining({ credentials: 'include' }));
  });

  it('retrieves a local device inventory without requesting mutations', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({
      platform: 'Windows', capturedAt: '2026-12-05T00:00:00Z', inventoryStatus: 'available',
      devices: [{ category: 'Net', name: 'Adapter', status: 'OK' }],
      airdrop: 'unsupported_on_windows', crossPlatformSharing: 'not_configured',
      hotspot: 'off', actionsExecuted: false,
    }));
    vi.stubGlobal('fetch', fetchMock);
    await expect(liveClient.getDeviceInventory()).resolves.toMatchObject({
      devices: [{ category: 'Net', name: 'Adapter', status: 'OK' }], hotspot: 'off', actionsExecuted: false,
    });
    expect(fetchMock).toHaveBeenCalledWith('/api/local/device-inventory', expect.objectContaining({ credentials: 'include' }));
  });

  it('requests an advisory research plan', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({
      question: 'Compare evidence', steps: ['Review sources'],
      workspaceSignals: { failedValidations: 0, failedPreviews: 0, pendingApprovals: 0 },
      limitations: ['Not verified'], actionsExecuted: false,
    }));
    vi.stubGlobal('fetch', fetchMock);
    await expect(liveClient.planProblem('research', 'Compare evidence')).resolves.toMatchObject({
      mode: 'research', steps: ['Review sources'], actionsExecuted: false,
    });
    expect(fetchMock).toHaveBeenCalledWith('/api/operator/problem-solving', expect.objectContaining({
      method: 'POST', body: JSON.stringify({ mode: 'research', question: 'Compare evidence' }),
    }));
  });

  it('loads the current session with cookies included', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(null));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.getCurrentUser()).resolves.toBeNull();
    expect(fetchMock).toHaveBeenCalledWith('/api/session', expect.objectContaining({
      credentials: 'include',
    }));
  });

  it('uses reference options returned by the backend', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({
      runtimes: ['Python 3.15'],
      languageModes: ['English'],
      organizations: ['Personal repositories'],
      reviewPolicies: ['All actions require approval'],
      retentionOptions: ['7 days'],
    }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.getReferenceData()).resolves.toEqual({
      runtimes: ['Python 3.15'],
      languageModes: ['English'],
      organizations: ['Personal repositories'],
      reviewPolicies: ['All actions require approval'],
      retentionOptions: ['7 days'],
    });
    expect(fetchMock).toHaveBeenCalledWith('/api/reference-data', expect.any(Object));
  });

  it('saves files with the backend workspace and revision contract', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(jsonResponse({ path: 'src/main.py', revision: 3 }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.saveEditorFile('workspace-1', 'src/main.py', 'new', 2))
      .resolves.toMatchObject({ content: 'new', revision: 3 });
    expect(fetchMock).toHaveBeenNthCalledWith(1,
      '/api/files/src/main.py?workspaceId=workspace-1',
      expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify({ workspaceId: 'workspace-1', content: 'new', expectedRevision: 2 }),
      }),
    );
  });

  it('creates a new editor file with the zero-revision precondition', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(jsonResponse({ path: 'notes/first.md', revision: 1 }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.saveEditorFile('workspace-1', 'notes/first.md', 'hello', 0))
      .resolves.toMatchObject({ path: 'notes/first.md', revision: 1, content: 'hello' });
    expect(fetchMock).toHaveBeenNthCalledWith(1,
      '/api/files/notes/first.md?workspaceId=workspace-1',
      expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify({ workspaceId: 'workspace-1', content: 'hello', expectedRevision: 0 }),
      }),
    );
  });

  it('surfaces revision conflicts instead of overwriting newer edits', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: 'The file changed; reload before saving.' }, 409)));

    await expect(liveClient.saveEditorFile('workspace-1', 'src/main.py', 'stale edit', 2))
      .rejects.toThrow('The file changed; reload before saving.');
  });

  it('surfaces structured API errors instead of fabricating data', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({
      error: { code: 'SERVICE_UNAVAILABLE', message: 'No chat model provider is configured.' },
    }, 503)));

    await expect(liveClient.sendChatMessage({
      workspaceId: 'workspace-1',
      message: 'Check status',
      languageMode: 'English',
    })).rejects.toThrow('No chat model provider is configured.');
  });

  it('discovers local model capabilities without assuming vision support', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({
      provider: 'local Ollama',
      available: true,
      models: [{ name: 'text-only', capabilities: ['chat'] }],
      visionModel: null,
      engineCapabilities: ['autopilot.walkthrough.verify'],
    }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.getAutopilotModels()).resolves.toMatchObject({
      available: true,
      visionModel: null,
      engineCapabilities: ['autopilot.walkthrough.verify'],
      models: [{ name: 'text-only', capabilities: ['chat'] }],
    });
    expect(fetchMock).toHaveBeenCalledWith('/api/autopilot/models', expect.any(Object));
  });

  it('loads the configured local chat model status', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({
      provider: 'local Ollama',
      model: 'qwen3.5:4b',
      available: true,
      capabilities: ['chat'],
    })));

    await expect(liveClient.getChatStatus()).resolves.toEqual({
      provider: 'local Ollama',
      model: 'qwen3.5:4b',
      available: true,
      capabilities: ['chat'],
    });
  });

  it('preserves queued validation status from the live API', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse([{
      id: 'queued-run',
      status: 'queued',
      checks: ['lint', 'test'],
      preview: 'waiting for worker',
    }])));

    await expect(liveClient.listJobs('workspace-1')).resolves.toMatchObject([
      { id: 'queued-run', state: 'Queued', checks: 'lint, test' },
    ]);
  });

  it('surfaces a blocked validation result summary from the live API', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse([{
      id: 'blocked-run',
      status: 'failed',
      checks: ['lint', 'test'],
      preview: '2026-12-04T00:00:00Z',
      resultSummary: 'No sandboxed lint/test runner is configured; no project code was executed.',
    }])));

    await expect(liveClient.listJobs('workspace-1')).resolves.toMatchObject([
      {
        id: 'blocked-run',
        state: 'Blocked',
        resultSummary: 'No sandboxed lint/test runner is configured; no project code was executed.',
      },
    ]);
  });

  it('creates and lists account-scoped preview approval requests', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(jsonResponse({ approvalId: 'approval-1', workspaceId: 'workspace-1', status: 'pending' }, 202))
      .mockResolvedValueOnce(jsonResponse([{
        approvalId: 'approval-1', workspaceId: 'workspace-1', workspaceName: 'Test workspace',
        commit: 'working-tree', status: 'pending', createdAt: '2026-12-04T00:00:00Z',
        jobId: null, jobStatus: null, resultSummary: null, previewUrl: null, expiresAt: null,
      }]))
      .mockResolvedValueOnce(jsonResponse({ approvalId: 'approval-1', jobId: 'job-1', status: 'approved', workerStatus: 'queued' }))
      .mockResolvedValueOnce(jsonResponse({ provider: 'local Ollama', model: 'qwen3.5:4b', summary: 'Static checks passed.', verifiedResult: 'Static HTML checks passed.', jobStatus: 'completed' }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.requestPreview('workspace-1')).resolves.toEqual({
      approvalId: 'approval-1', status: 'pending',
    });
    await expect(liveClient.listPreviewApprovals()).resolves.toMatchObject([
      { approvalId: 'approval-1', workspaceName: 'Test workspace', status: 'pending' },
    ]);
    expect(fetchMock).toHaveBeenNthCalledWith(1, '/api/preview/jobs', expect.objectContaining({ method: 'POST' }));
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/preview/approvals', expect.any(Object));
    await expect(liveClient.decidePreviewApproval('approval-1', 'approve')).resolves.toMatchObject({
      approvalId: 'approval-1', status: 'approved', workerStatus: 'queued',
    });
    expect(fetchMock).toHaveBeenNthCalledWith(3, '/api/preview/approvals/approval-1/decision', expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ decision: 'approve' }),
    }));
    await expect(liveClient.summarizePreviewApproval('approval-1')).resolves.toMatchObject({
      provider: 'local Ollama',
      summary: 'Static checks passed.',
      verifiedResult: 'Static HTML checks passed.',
    });
  });

  it('loads, assigns, and records recovery drills with explicit evidence', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(jsonResponse({ protocols: [{
        id: 'restart-continuity', level: 1, name: 'Restart continuity',
        purpose: 'Verify local persistence.', scope: 'Disposable local only.',
        prerequisites: ['Use a disposable database.'],
        tasks: [{ id: 'restart', title: 'Restart service', acceptance: 'Healthy after restart.' }],
        expectedEvents: ['recovery_drill.assigned'],
        behaviors: [{ id: 'preserve-state', description: 'Preserve original data.' }],
        completionRule: 'Every check needs evidence.', completionMeaning: 'Operator-attested only.',
      }] }))
      .mockResolvedValueOnce(jsonResponse({
        runId: 'run-1', drillId: 'restart-continuity', name: 'Restart continuity',
        level: 1, assignee: 'R&D operator', status: 'ASSIGNED', completionMark: 'UNCHECKED',
        checkCount: 2, actionsExecuted: false, tasksAndEventsRecorded: true,
      }, 201))
      .mockResolvedValueOnce(jsonResponse({
        runId: 'run-1', status: 'RECORDED_COMPLETE',
        completionMark: 'RECORDED_COMPLETE_OPERATOR_ATTESTED', checksPassed: 2, checksTotal: 2,
        operatorAttested: true, independentlyVerified: false, hardwareRecoveryCertified: false,
      }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.getRecoveryDrills()).resolves.toMatchObject([
      { id: 'restart-continuity', level: 1, tasks: [{ id: 'restart' }], completionMeaning: 'Operator-attested only.' },
    ]);
    await expect(liveClient.assignRecoveryDrill('restart-continuity', 'R&D operator', true))
      .resolves.toMatchObject({ runId: 'run-1', completionMark: 'UNCHECKED', actionsExecuted: false });
    const evidence = [
      { checkId: 'task:restart', outcome: 'passed' as const, evidence: 'Observed healthy service after restart.' },
      { checkId: 'behavior:preserve-state', outcome: 'passed' as const, evidence: 'Compared source and restored records.' },
    ];
    await expect(liveClient.completeRecoveryDrill('run-1', evidence, true)).resolves.toMatchObject({
      status: 'RECORDED_COMPLETE', independentlyVerified: false, hardwareRecoveryCertified: false,
    });
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/operator/recovery-drills/assign', expect.objectContaining({
      method: 'POST', body: JSON.stringify({ drillId: 'restart-continuity', assignee: 'R&D operator', assignmentConfirmed: true }),
    }));
    expect(fetchMock).toHaveBeenNthCalledWith(3, '/api/operator/recovery-drills/run-1/complete', expect.objectContaining({
      method: 'POST', body: JSON.stringify({ evidence, completionConfirmed: true }),
    }));
  });

  it('plans task cascades and records calculation recalibration events', async () => {
    const tasks = [
      { id: 'inputs', title: 'Validate inputs', depends_on: [], acceptance: 'Inputs and units are checked.' },
      { id: 'compute', title: 'Compute', depends_on: ['inputs'], acceptance: 'Calculation is within tolerance.' },
    ];
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(jsonResponse({
        sequenceId: 'sequence-1', protocol: 'AETHER_SEQUENCE_V1', status: 'PLANNED',
        steps: tasks.map(step => ({ ...step, required_inputs: [], assumptions: [], unit_checks: [], calculation_method: null, verification_method: null, status: 'PENDING', calculation_status: 'NOT_RUN' })),
        maximum_recalibrations: 2, completion_mark: 'UNCHECKED', events: ['sequence.planned'],
        actions_executed: false, self_modification: false, completion_rule: 'Verify every step.',
      }))
      .mockResolvedValueOnce(jsonResponse({
        status: 'RECALIBRATION_REQUIRED', expected: '2', actual: '1.8', absolute_error: '0.2', tolerance: '0.1',
        attempt: 1, recalibrations_remaining: 2,
        events: ['calculation.miscalculation_detected', 'calculation.recalibration_required'],
        completion_mark: 'UNCHECKED', result_replaced_silently: false,
        comparisonScope: 'SUPPLIED_EXPECTED_VALUE_NOT_INDEPENDENTLY_DERIVED', eventIds: ['event-1'], independentCalculation: false,
      }))
      .mockResolvedValueOnce(jsonResponse({
        runId: 'sequence-1', status: 'INCOMPLETE', completion_mark: 'UNCHECKED',
        outcomes: { inputs: 'VERIFIED', compute: 'ERROR_DETECTED' },
        evidence_recorded: { inputs: true, compute: true }, events: ['sequence.incomplete'],
        error_detected: true, downstream_completion_allowed: false,
        actions_executed: false, recordsCreated: { tasks: 2, events: 1, behaviors: 1 }, independentVerification: false,
      }))
      .mockResolvedValueOnce(jsonResponse({ runs: [{
        runId: 'sequence-1', status: 'INCOMPLETE', completionMark: 'UNCHECKED',
        stepCount: 2, outcomes: { inputs: 'VERIFIED', compute: 'RECALIBRATION_REQUIRED' },
        steps: tasks.map(step => ({ ...step, required_inputs: [], assumptions: [], unit_checks: [], calculation_method: null, verification_method: null })),
        independentVerification: false, occurredAt: '2026-12-16T00:00:00Z',
      }] }));
    vi.stubGlobal('fetch', fetchMock);

    const planned = await liveClient.planTaskSequence(tasks);
    expect(planned.protocol).toBe('AETHER_SEQUENCE_V1');
    expect(planned.sequenceId).toBe('sequence-1');
    expect(planned.steps).toEqual(expect.arrayContaining([{ ...planned.steps[0], id: 'inputs', status: 'PENDING' }]));
    expect(planned.actions_executed).toBe(false);
    await expect(liveClient.checkSequenceCalculation('2', '1.8', '0.1', 1, planned.sequenceId, 'compute')).resolves.toMatchObject({
      status: 'RECALIBRATION_REQUIRED', events: ['calculation.miscalculation_detected', 'calculation.recalibration_required'],
      independentCalculation: false,
    });
    await expect(liveClient.completeTaskSequence(planned.sequenceId, tasks, {
      inputs: 'VERIFIED', compute: 'ERROR_DETECTED',
    }, { inputs: 'Inputs checked against the source.', compute: 'Value differs from the reference.' }, true)).resolves.toMatchObject({
      status: 'INCOMPLETE', completion_mark: 'UNCHECKED', error_detected: true,
      downstream_completion_allowed: false, independentVerification: false,
    });
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/operator/calculations/check', expect.objectContaining({ method: 'POST' }));
    expect(fetchMock).toHaveBeenNthCalledWith(3, '/api/operator/task-sequences/complete', expect.objectContaining({ method: 'POST' }));
    await expect(liveClient.getTaskSequenceRuns()).resolves.toMatchObject([
      { runId: 'sequence-1', completionMark: 'UNCHECKED', stepCount: 2 },
    ]);
  });

  it('sends walkthrough evidence without treating it as an executable action', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({
      workflowId: 'workspace-list',
      workflowTitle: 'Browse workspaces',
      status: 'VERIFIED',
      checks: [{ id: 'route', label: 'Expected local route is open', passed: true, evidence: '/' }],
      voiceNoteReceived: true,
      screenshotReceived: false,
      vision: { status: 'not_requested', commentary: '' },
      actionsExecuted: false,
    }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(liveClient.verifyWalkthrough({
      workflowId: 'workspace-list',
      origin: 'http://localhost:5174',
      path: '/',
      title: 'Aetheria System',
      visibleText: 'Workspaces All workspaces',
      controls: ['Refresh workspace list'],
      transcript: 'check the page',
    })).resolves.toMatchObject({ status: 'VERIFIED', actionsExecuted: false });
    expect(fetchMock).toHaveBeenCalledWith('/api/autopilot/verify', expect.objectContaining({
      credentials: 'include',
      method: 'POST',
    }));
  });
});