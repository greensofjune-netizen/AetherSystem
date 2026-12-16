import { useEffect, useState, type FormEvent } from 'react';
import {
  Badge,
  Button,
  Field,
  Input,
  MessageBar,
  Textarea,
} from '@fluentui/react-components';
import { ArrowClockwiseRegular, EyeRegular, MicRegular } from '@fluentui/react-icons';
import { api } from '../api';
import type {
  OperatorCapability,
  OperatorCommandResult,
  OperatorDailyReview,
  OperatorProof,
  OperatorTask,
  OperatorTimelineEvent,
  ProblemSolvingMode,
  ProblemSolvingPlan,
  DeviceInventory,
  RecoveryDrillEvidence,
  RecoveryDrillProtocol,
  RecoveryDrillRun,
  SequenceCalculationResult,
  SequenceOutcome,
  TaskSequenceCompletion,
  TaskSequencePlan,
  TaskSequenceRun,
  TaskSequenceStepInput,
} from '../api/types';
import { PageLayout, SidebarGroup } from '../components/AppShell';
import { SectionHeading } from '../components/DataState';

const initialSequenceTasks: TaskSequenceStepInput[] = [
  {
    id: 'inputs', title: 'Validate inputs and units', depends_on: [],
    acceptance: 'All required inputs, assumptions, and units are recorded.',
    required_inputs: ['input values', 'units'], assumptions: ['Inputs are current.'],
    unit_checks: ['Confirm all values use compatible units.'],
  },
  {
    id: 'calculate', title: 'Calculate result', depends_on: ['inputs'],
    acceptance: 'A result, method, units, and source are recorded.',
    calculation_method: 'Documented formula', verification_method: 'Compare supplied expected and observed values within tolerance; note an independent source when available.',
  },
  {
    id: 'verify', title: 'Verify against acceptance criteria', depends_on: ['calculate'],
    acceptance: 'Outcome, evidence source, and remaining uncertainty are recorded.',
    verification_method: 'Review acceptance evidence and disclose any unverified assumptions.',
  },
];

export function OperatorPage() {
  const [capabilities, setCapabilities] = useState<OperatorCapability[]>([]);
  const [proof, setProof] = useState<OperatorProof | null>(null);
  const [review, setReview] = useState<OperatorDailyReview | null>(null);
  const [timeline, setTimeline] = useState<OperatorTimelineEvent[]>([]);
  const [tasks, setTasks] = useState<OperatorTask[]>([]);
  const [toolStatus, setToolStatus] = useState('');
  const [problemPlan, setProblemPlan] = useState<ProblemSolvingPlan | null>(null);
  const [deviceInventory, setDeviceInventory] = useState<DeviceInventory | null>(null);
  const [commandResult, setCommandResult] = useState<OperatorCommandResult | null>(null);
  const [recoveryDrills, setRecoveryDrills] = useState<RecoveryDrillProtocol[]>([]);
  const [selectedDrillId, setSelectedDrillId] = useState('restart-continuity');
  const [drillAssignee, setDrillAssignee] = useState('R&D operator');
  const [assignedDrill, setAssignedDrill] = useState<RecoveryDrillRun | null>(null);
  const [drillEvidence, setDrillEvidence] = useState<RecoveryDrillEvidence[]>([]);
  const [drillStatus, setDrillStatus] = useState('No recovery drill assigned.');
  const [sequenceJson, setSequenceJson] = useState(JSON.stringify(initialSequenceTasks, null, 2));
  const [sequencePlan, setSequencePlan] = useState<TaskSequencePlan | null>(null);
  const [sequenceOutcomes, setSequenceOutcomes] = useState<Record<string, SequenceOutcome | ''>>({});
  const [sequenceEvidence, setSequenceEvidence] = useState<Record<string, string>>({});
  const [sequenceResult, setSequenceResult] = useState<TaskSequenceCompletion | null>(null);
  const [sequenceRuns, setSequenceRuns] = useState<TaskSequenceRun[]>([]);
  const [calculationExpected, setCalculationExpected] = useState('1.000');
  const [calculationActual, setCalculationActual] = useState('1.000');
  const [calculationTolerance, setCalculationTolerance] = useState('0.001');
  const [calculationAttempt, setCalculationAttempt] = useState(1);
  const [calculationResult, setCalculationResult] = useState<SequenceCalculationResult | null>(null);
  const [message, setMessage] = useState('');
  const [correction, setCorrection] = useState('');
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');

  async function load() {
    setError('');
    setStatus('Loading live R&D state…');
    try {
      const [capabilityRows, proofRow, reviewRow, timelineRows, drillProtocols, drillRuns, sequenceHistory] = await Promise.all([
        api.getOperatorCapabilities(),
        api.getOperatorProof(),
        api.getOperatorDailyReview(),
        api.getOperatorTimeline(),
        api.getRecoveryDrills(),
        api.getRecoveryDrillRuns(),
        api.getTaskSequenceRuns(),
      ]);
      setCapabilities(capabilityRows);
      setProof(proofRow);
      setReview(reviewRow);
      setTimeline(timelineRows);
      setRecoveryDrills(drillProtocols);
      setSequenceRuns(sequenceHistory);
      if (drillRuns.length) {
        const latestRun = drillRuns[0];
        setAssignedDrill(latestRun);
        setSelectedDrillId(latestRun.drillId);
        setDrillAssignee(latestRun.assignee);
        setDrillEvidence((latestRun.checks || []).map(check => ({
          checkId: check.checkId,
          outcome: check.outcome || 'passed',
          evidence: check.evidence,
        })));
        setDrillStatus(latestRun.completionMark.startsWith('RECORDED_COMPLETE')
          ? 'Restored the recorded completion mark from the operator ledger.'
          : 'Restored the assigned drill from the operator ledger.');
      }
      setTasks(reviewRow.topTasks);
      setStatus('Live R&D state loaded.');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load R&D state.');
      setStatus('');
    }
  }

  function drillChecks(protocol: RecoveryDrillProtocol): RecoveryDrillEvidence[] {
    return [
      ...protocol.tasks.map(task => ({ checkId: `task:${task.id}`, outcome: 'passed' as const, evidence: '' })),
      ...protocol.behaviors.map(behavior => ({ checkId: `behavior:${behavior.id}`, outcome: 'passed' as const, evidence: '' })),
    ];
  }

  async function assignRecoveryDrill() {
    const protocol = recoveryDrills.find(item => item.id === selectedDrillId);
    if (!protocol || !drillAssignee.trim()) return;
    if (!window.confirm(`Assign "${protocol.name}" to ${drillAssignee.trim()}? This creates task, behavior, and event records; it will not execute the drill.`)) return;
    setError('');
    try {
      const run = await api.assignRecoveryDrill(protocol.id, drillAssignee.trim(), true);
      setAssignedDrill(run);
      setDrillEvidence(drillChecks(protocol));
      setDrillStatus(`Assigned ${protocol.name}. Complete each task and behavior check with evidence.`);
      setTimeline(await api.getOperatorTimeline());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not assign the recovery drill.');
    }
  }

  async function completeRecoveryDrill() {
    if (!assignedDrill || drillEvidence.some(item => item.evidence.trim().length < 12)) return;
    if (!window.confirm('Record these operator-attested outcomes? A checkmark means evidence was recorded, not independently verified or hardware-certified.')) return;
    setError('');
    try {
      const result = await api.completeRecoveryDrill(assignedDrill.runId, drillEvidence, true);
      setAssignedDrill({ ...assignedDrill, status: result.status, completionMark: result.completionMark });
      setDrillStatus(result.status === 'RECORDED_COMPLETE'
        ? 'All protocol checks passed and operator evidence was recorded.'
        : 'Drill remains incomplete. Failed or blocked checks remain visible; correct and resubmit evidence when ready.');
      setTimeline(await api.getOperatorTimeline());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not record recovery drill evidence.');
    }
  }

  function updateDrillEvidence(index: number, patch: Partial<RecoveryDrillEvidence>) {
    setDrillEvidence(current => current.map((item, itemIndex) => itemIndex === index ? { ...item, ...patch } : item));
  }

  async function planSequence() {
    setError('');
    try {
      const tasks = JSON.parse(sequenceJson) as TaskSequenceStepInput[];
      const planned = await api.planTaskSequence(tasks);
      setSequencePlan(planned);
      setSequenceOutcomes(Object.fromEntries(planned.steps.map(step => [step.id, ''])));
      setSequenceEvidence(Object.fromEntries(planned.steps.map(step => [step.id, ''])));
      setSequenceResult(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not plan this task sequence.');
    }
  }

  async function checkCalculation(event: FormEvent) {
    event.preventDefault();
    setError('');
    try {
      const result = await api.checkSequenceCalculation(
        calculationExpected, calculationActual, calculationTolerance, calculationAttempt,
        sequencePlan?.sequenceId,
        sequencePlan?.steps.find(step => step.calculation_method)?.id,
      );
      setCalculationResult(result);
      setTimeline(await api.getOperatorTimeline());
      if (result.status === 'RECALIBRATION_REQUIRED') setCalculationAttempt(value => Math.min(3, value + 1));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not check this calculation.');
    }
  }

  async function completeSequence() {
    if (!sequencePlan) return;
    let tasks: TaskSequenceStepInput[];
    try {
      tasks = JSON.parse(sequenceJson) as TaskSequenceStepInput[];
    } catch {
      setError('The task sequence JSON is invalid; plan it again before completing.');
      return;
    }
    const outcomes = Object.fromEntries(Object.entries(sequenceOutcomes).filter((entry): entry is [string, SequenceOutcome] => entry[1] !== ''));
    if (Object.keys(outcomes).length !== sequencePlan.steps.length || sequencePlan.steps.some(step => (sequenceEvidence[step.id] || '').trim().length < 12)) return;
    if (!window.confirm('Record the sequence outcomes and evidence? This will create task, behavior, and event records; no task code is executed.')) return;
    setError('');
    try {
      const result = await api.completeTaskSequence(sequencePlan.sequenceId, tasks, outcomes, sequenceEvidence, true);
      setSequenceResult(result);
      const [updatedTimeline, updatedRuns] = await Promise.all([
        api.getOperatorTimeline(), api.getTaskSequenceRuns(),
      ]);
      setTimeline(updatedTimeline);
      setSequenceRuns(updatedRuns);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not complete the task sequence.');
    }
  }

  useEffect(() => { void load(); }, []);

  async function submitCommand(event: FormEvent) {
    event.preventDefault();
    if (!message.trim()) return;
    setError('');
    try {
      const [resolved, synthesized] = await Promise.all([
        api.resolveOperatorCommand(message),
        api.synthesizeOperatorTasks(message),
      ]);
      setCommandResult(resolved);
      setTasks(synthesized);
      const mode: ProblemSolvingMode | null = resolved.action === 'research_review'
        ? 'research'
        : resolved.action === 'root_cause' ? 'debugging' : resolved.action === 'task_synthesis' ? 'planning' : null;
      setProblemPlan(mode ? await api.planProblem(mode, message) : null);
      setStatus('Command resolved and tasks synthesized; no action was executed.');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not resolve the command.');
    }
  }

  async function runEvidenceTools() {
    setError('');
    setToolStatus('Running Scout, Observer, and Reporter…');
    try {
      const [scout, observer, matrix, report] = await Promise.all([
        api.runScout('full'),
        api.runObserver(undefined, { surface: 'aetheria-rd', status: 'active' }),
        api.getApprovalMatrix(),
        api.runReporter('Aetheria R&D Evidence Report', [], false),
      ]);
      void scout;
      void observer;
      setToolStatus(`Report: ${report.status}. Approval boundaries: ${matrix.humanApprovalRequired.length}. No mutation executed.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Evidence tools could not run.');
      setToolStatus('');
    }
  }

  async function checkDevices() {
    setError('');
    setDeviceInventory(null);
    try {
      setDeviceInventory(await api.getDeviceInventory());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Local device inventory is unavailable.');
    }
  }

  async function submitCorrection(event: FormEvent) {
    event.preventDefault();
    if (!correction.trim()) return;
    setError('');
    try {
      await api.recordOperatorCorrection(correction, { surface: 'operator-page' });
      setCorrection('');
      setStatus('Human correction recorded in the auditable ledger.');
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not record the correction.');
    }
  }

  return (
    <PageLayout sidebar={(
      <SidebarGroup title="Aetheria R&D">
        <span className="sidebar-entry active"><EyeRegular />Operator</span>
        <span className="sidebar-entry"><MicRegular />Voice and multimodal ready</span>
      </SidebarGroup>
    )}>
      <div className="autopilot-page">
        <header className="page-title-row">
          <SectionHeading icon={<EyeRegular />} title="Aetheria R&D Operator" detail="Command, evidence, learning, and proof" />
          {proof && <Badge appearance="filled" color={proof.status === 'verified' ? 'success' : 'warning'}>{proof.status}</Badge>}
          <Button appearance="secondary" icon={<ArrowClockwiseRegular />} onClick={() => void load()}>Refresh</Button>
        </header>

        {error && <MessageBar intent="error">{error}</MessageBar>}
        {status && <p className="autopilot-muted" role="status">{status}</p>}

        <section aria-label="Local devices">
          <Button appearance="secondary" onClick={() => void checkDevices()}>Check local devices</Button>
          {deviceInventory && (
            <div role="status">
              <p>Inventory: {deviceInventory.inventoryStatus} · Hotspot: {deviceInventory.hotspot}</p>
              <p>AirDrop: {deviceInventory.airdrop} · Cross-platform sharing: {deviceInventory.crossPlatformSharing}</p>
              <ul>{deviceInventory.devices.map((device, index) => <li key={`${device.category}-${device.name}-${index}`}>{device.category}: {device.name || 'Unnamed adapter'} · {device.status}</li>)}</ul>
            </div>
          )}
        </section>

        <div className="autopilot-grid">
          <section className="autopilot-controls" aria-label="R&D command bar">
            <form onSubmit={submitCommand}>
              <Field label="Ask Aetheria to inspect or plan">
                <Textarea value={message} onChange={(_event, data) => setMessage(data.value)} resize="vertical" />
              </Field>
              <Button appearance="primary" type="submit">Resolve command</Button>
            <Button appearance="secondary" onClick={() => void runEvidenceTools()}>Run Scout · Observe · Report</Button>
            {toolStatus && <p className="autopilot-muted" role="status">{toolStatus}</p>}
            </form>
            {commandResult && (
              <MessageBar intent={commandResult.confirmationRequired ? 'warning' : 'info'}>
                {commandResult.intent} · {commandResult.action} · confirmation: {commandResult.confirmationRequired ? 'required' : 'not required'}
              </MessageBar>
            )}
            {problemPlan && (
              <div aria-label="Suggested problem-solving steps">
                <ol>{problemPlan.steps.map(step => <li key={step}>{step}</li>)}</ol>
                <p className="autopilot-muted">{problemPlan.limitations.join(' ')}</p>
              </div>
            )}

            <form onSubmit={submitCorrection}>
              <Field label="Correct Aetheria or improve behavior">
                <Textarea value={correction} onChange={(_event, data) => setCorrection(data.value)} resize="vertical" />
              </Field>
              <Button appearance="secondary" type="submit">Record correction</Button>
            </form>
          </section>

          <section className="autopilot-target" aria-label="Proof and daily review">
            {proof && (
              <div>
                <strong>Proof snapshot</strong>
                <p>Workspaces: {proof.snapshot.runningWorkspaces} running · {proof.snapshot.suspendedWorkspaces} suspended</p>
                <p>Failed validations: {proof.snapshot.failedValidations} · running: {proof.snapshot.runningValidations}</p>
                <p>Failed previews: {proof.snapshot.failedPreviews} · pending approvals: {proof.snapshot.pendingPreviews}</p>
              </div>
            )}
            {review && (
              <div>
                <strong>Daily review</strong>
                {review.synchronicities.map(item => <p key={item}>{item}</p>)}
              </div>
            )}
          </section>
        </div>

        <section className="autopilot-gates" aria-label="Synthesized tasks">
          <div><strong>Synthesized tasks</strong><p>Tasks include acceptance evidence and never execute automatically.</p></div>
          {tasks.length > 0 ? <ul>{tasks.map(task => <li key={`${task.priority}-${task.title}`}><strong>{task.priority}. {task.title}</strong><br /><span>{task.acceptance}</span></li>)}</ul> : <p className="autopilot-muted">No tasks are pending.</p>}
        </section>

        <section className="autopilot-gates" aria-label="Recovery drill toolbox">
          <div>
            <strong>Recovery drill toolbox</strong>
            <p>Assigned protocols create auditable task, behavior, and event records. Drills run only in isolated disposable software environments; this panel does not touch hardware, Azure, or production.</p>
          </div>
          <label htmlFor="recovery-drill-select">Protocol</label>
          <select id="recovery-drill-select" value={selectedDrillId} onChange={event => setSelectedDrillId(event.target.value)}>
            {recoveryDrills.map(protocol => <option key={protocol.id} value={protocol.id}>Level {protocol.level}: {protocol.name}</option>)}
          </select>
          {recoveryDrills.find(item => item.id === selectedDrillId) && (
            <div>
              <p>{recoveryDrills.find(item => item.id === selectedDrillId)?.purpose}</p>
              <p className="autopilot-muted">{recoveryDrills.find(item => item.id === selectedDrillId)?.scope}</p>
              <p><strong>Prerequisites</strong></p>
              <ul>{recoveryDrills.find(item => item.id === selectedDrillId)?.prerequisites.map(item => <li key={item}>{item}</li>)}</ul>
              <ol>{recoveryDrills.find(item => item.id === selectedDrillId)?.tasks.map(task => <li key={task.id}><strong>{task.title}</strong>: {task.acceptance}</li>)}</ol>
              <p><strong>Expected events:</strong> {recoveryDrills.find(item => item.id === selectedDrillId)?.expectedEvents.join(' · ')}</p>
              <p><strong>Behavior checks</strong></p>
              <ul>{recoveryDrills.find(item => item.id === selectedDrillId)?.behaviors.map(item => <li key={item.id}>{item.description}</li>)}</ul>
              <p className="autopilot-muted">{recoveryDrills.find(item => item.id === selectedDrillId)?.completionRule} {recoveryDrills.find(item => item.id === selectedDrillId)?.completionMeaning}</p>
            </div>
          )}
          <label htmlFor="recovery-drill-assignee">Assigned to</label>
          <input id="recovery-drill-assignee" value={drillAssignee} maxLength={120} onChange={event => setDrillAssignee(event.target.value)} />
          <Button appearance="primary" onClick={() => void assignRecoveryDrill()}>Assign protocol and create records</Button>
          <p role="status">{drillStatus}</p>
          {assignedDrill && (
            <div>
              <p><strong>{assignedDrill.name}</strong> · {assignedDrill.assignee}</p>
              <Badge appearance="filled" color={assignedDrill.completionMark.startsWith('RECORDED_COMPLETE') ? 'success' : 'warning'}>
                {assignedDrill.completionMark.startsWith('RECORDED_COMPLETE') ? '✓ RECORDED COMPLETE · OPERATOR ATTESTED' : '□ INCOMPLETE'}
              </Badge>
              <p className="autopilot-muted">This mark records submitted software evidence only. It is not independent verification, hardware recovery, or certification.</p>
              <div>
                {drillEvidence.map((item, index) => {
                  const checkId = item.checkId.replace(/^(task|behavior):/, '');
                  const protocol = recoveryDrills.find(candidate => candidate.id === assignedDrill.drillId);
                  const task = protocol?.tasks.find(candidate => candidate.id === checkId);
                  const behavior = protocol?.behaviors.find(candidate => candidate.id === checkId);
                  return (
                    <fieldset key={item.checkId}>
                      <legend>{task?.title || behavior?.description || item.checkId}</legend>
                      {task && <p>{task.acceptance}</p>}
                      <label htmlFor={`drill-outcome-${index}`}>Outcome</label>
                      <select id={`drill-outcome-${index}`} value={item.outcome} onChange={event => updateDrillEvidence(index, { outcome: event.target.value as RecoveryDrillEvidence['outcome'] })}>
                        <option value="passed">Passed</option><option value="failed">Failed</option><option value="blocked">Blocked</option>
                      </select>
                      <label htmlFor={`drill-evidence-${index}`}>Evidence note (12 characters minimum)</label>
                      <textarea id={`drill-evidence-${index}`} rows={2} maxLength={2000} value={item.evidence} onChange={event => updateDrillEvidence(index, { evidence: event.target.value })} />
                    </fieldset>
                  );
                })}
              </div>
              <Button appearance="secondary" disabled={assignedDrill.completionMark.startsWith('RECORDED_COMPLETE') || drillEvidence.some(item => item.evidence.trim().length < 12)} onClick={() => void completeRecoveryDrill()}>
                Record drill outcomes
              </Button>
            </div>
          )}
        </section>

        <section className="autopilot-gates" aria-label="Task sequence and calculation toolbox">
          <div>
            <strong>Task sequence cascade</strong>
            <p>Plans dependency order only. It does not execute task code or modify itself. Completion requires an outcome and evidence note for every step.</p>
          </div>
          <Field label="Task sequence specification (JSON)">
            <Textarea value={sequenceJson} onChange={(_event, data) => setSequenceJson(data.value)} resize="vertical" />
          </Field>
          <Button appearance="secondary" onClick={() => void planSequence()}>Plan and validate sequence</Button>
          {sequencePlan && (
            <div>
              <p>{sequencePlan.steps.length} ordered steps · maximum {sequencePlan.maximum_recalibrations} recalibrations · no actions executed.</p>
              <ol>{sequencePlan.steps.map(step => <li key={step.id}><strong>{step.title}</strong> · depends on {step.depends_on.join(', ') || 'none'} · {step.acceptance}</li>)}</ol>
            </div>
          )}

          <form onSubmit={event => void checkCalculation(event)}>
            <strong>Numeric tolerance check</strong>
            <p>Compares supplied values; it does not independently derive the expected value.</p>
            <Field label="Expected value"><Input value={calculationExpected} onChange={(_event, data) => setCalculationExpected(data.value)} /></Field>
            <Field label="Observed value"><Input value={calculationActual} onChange={(_event, data) => setCalculationActual(data.value)} /></Field>
            <Field label="Absolute tolerance"><Input value={calculationTolerance} onChange={(_event, data) => setCalculationTolerance(data.value)} /></Field>
            <Field label="Attempt (1–3)"><Input type="number" min={1} max={3} value={String(calculationAttempt)} onChange={(_event, data) => setCalculationAttempt(Number(data.value))} /></Field>
            <Button appearance="secondary" type="submit">Check and record event</Button>
          </form>
          {calculationResult && (
            <MessageBar intent={calculationResult.status === 'VERIFIED' ? 'success' : 'warning'}>
              {calculationResult.status} · absolute error {calculationResult.absolute_error} · tolerance {calculationResult.tolerance} · events: {calculationResult.events.join(', ')}. The expected value was caller-supplied.
            </MessageBar>
          )}

          {sequencePlan && (
            <div aria-label="Sequence completion evidence">
              <strong>Completion evidence</strong>
              {sequencePlan.steps.map(step => (
                <fieldset key={step.id}>
                  <legend>{step.title}</legend>
                  <label htmlFor={`sequence-outcome-${step.id}`}>Outcome</label>
                  <select id={`sequence-outcome-${step.id}`} value={sequenceOutcomes[step.id] || ''} onChange={event => setSequenceOutcomes(current => ({ ...current, [step.id]: event.target.value as SequenceOutcome | '' }))}>
                    <option value="">Select outcome</option>
                    <option value="VERIFIED">Verified</option>
                    <option value="RECALIBRATION_REQUIRED">Recalibration required</option>
                    <option value="BLOCKED_RECALIBRATION_LIMIT">Blocked at recalibration limit</option>
                    <option value="ERROR_DETECTED">Error detected · stop and assess</option>
                  </select>
                  <label htmlFor={`sequence-evidence-${step.id}`}>Evidence note (12 characters minimum)</label>
                  <textarea id={`sequence-evidence-${step.id}`} rows={2} maxLength={2000} value={sequenceEvidence[step.id] || ''} onChange={event => setSequenceEvidence(current => ({ ...current, [step.id]: event.target.value }))} />
                </fieldset>
              ))}
              <Button appearance="primary" disabled={sequencePlan.steps.some(step => !sequenceOutcomes[step.id] || (sequenceEvidence[step.id] || '').trim().length < 12)} onClick={() => void completeSequence()}>
                Record sequence outcomes
              </Button>
              {sequenceResult && <Badge appearance="filled" color={sequenceResult.completion_mark === 'CHECKED' ? 'success' : 'warning'}>
                {sequenceResult.completion_mark === 'CHECKED' ? '✓ SEQUENCE RECORDED COMPLETE' : '□ SEQUENCE INCOMPLETE'}
              </Badge>}
              {sequenceResult && <p className="autopilot-muted">{sequenceResult.error_detected ? 'Error recorded. Stop affected work, disclose and contain impact, correct or recalibrate, then re-verify before resuming. ' : ''}Recorded with operator evidence; no independent verification is claimed.</p>}
            </div>
          )}
          {sequenceRuns.length > 0 && (
            <div aria-label="Persisted sequence completion marks">
              <strong>Recent sequence runs</strong>
              <ul>{sequenceRuns.slice(0, 5).map(run => (
                <li key={run.runId}>
                  <Badge appearance="filled" color={run.completionMark === 'CHECKED' ? 'success' : 'warning'}>
                    {run.completionMark === 'CHECKED' ? '✓ CHECKED' : '□ UNCHECKED'}
                  </Badge>
                  {' '}{run.stepCount} steps · {run.status.toLowerCase()} · operator evidence only
                </li>
              ))}</ul>
            </div>
          )}
        </section>

        <section className="autopilot-gates" aria-label="Timeline and capabilities">
          <div>
            <strong>Capability catalog</strong>
            <p>{capabilities.map(item => `${item.name} (${item.mode})`).join(' · ')}</p>
          </div>
          <div>
            <strong>Latest events</strong>
            {timeline.length ? <ul>{timeline.slice(0, 10).map(event => <li key={event.id}><strong>{event.kind}</strong> · {event.title} · {event.status}</li>)}</ul> : <p className="autopilot-muted">No recorded events.</p>}
          </div>
        </section>
      </div>
    </PageLayout>
  );
}
