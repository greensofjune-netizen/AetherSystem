import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Badge, Button, Textarea } from '@fluentui/react-components';
import { ChatSparkleRegular, DismissRegular, MicRegular } from '@fluentui/react-icons';
import { api } from '../api';
import type { RepairExecutionResult, RepairPlan, ObserverResult, ApprovalMatrix, DeviceInventory, ProblemSolvingMode } from '../api/types';
import { AETHERIA_BRAND } from '../brand';
import './darma-guide.css';

const greetings = [
  'What would you like to understand or finish?',
  'I can help organize the next verified step.',
  'Bring me a goal, an error, or a workspace question.',
];

export function DarmaGuide() {
  const [open, setOpen] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [message, setMessage] = useState('');
  const [reply, setReply] = useState(greetings[0]);
  const [busy, setBusy] = useState(false);
  const [repairPlan, setRepairPlan] = useState<RepairPlan | null>(null);
  const [repairExecution, setRepairExecution] = useState<RepairExecutionResult | null>(null);
  const [observerResult, setObserverResult] = useState<ObserverResult | null>(null);
  const [approvalMatrix, setApprovalMatrix] = useState<ApprovalMatrix | null>(null);
  const [deviceInventory, setDeviceInventory] = useState<DeviceInventory | null>(null);
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [feedbackText, setFeedbackText] = useState('');
  const [feedbackStatus, setFeedbackStatus] = useState('');
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  useEffect(() => {
    const greeting = greetings[Math.floor(Math.random() * greetings.length)] ?? greetings[0];
    setReply(greeting);
  }, []);

  useEffect(() => () => {
    window.speechSynthesis?.cancel();
  }, []);

  function speak(text: string) {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.96;
    utterance.pitch = 1.04;
    utterance.onstart = () => setSpeaking(true);
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    utteranceRef.current = utterance;
    window.speechSynthesis.speak(utterance);
  }

  async function checkDevices() {
    setBusy(true);
    setDeviceInventory(null);
    try {
      const inventory = await api.getDeviceInventory();
      setDeviceInventory(inventory);
      setReply(`Device inventory: ${inventory.inventoryStatus}. AirDrop: ${inventory.airdrop}. Cross-platform sharing: ${inventory.crossPlatformSharing}. Hotspot: ${inventory.hotspot}.`);
    } catch (cause) {
      setReply(cause instanceof Error ? cause.message : 'Local device inventory is unavailable.');
    } finally {
      setBusy(false);
    }
  }

  async function previewCleanup() {
    setBusy(true);
    try {
      const preview = await api.getCleanupPreview();
      const summary = preview.status === 'available' || preview.status === 'partial'
        ? ` ${preview.fileCount} top-level files, ${preview.totalBytes} bytes observed. Skipped entries: ${preview.entriesSkipped}. Truncated: ${preview.truncated ? 'yes' : 'no'}.`
        : '';
      setReply(`Temporary files preview at ${preview.capturedAt}: ${preview.status}.${summary} ${preview.limitations.join(' ')}`);
    } catch (cause) {
      setReply(cause instanceof Error ? cause.message : 'Local cleanup preview is unavailable.');
    } finally {
      setBusy(false);
    }
  }

  async function checkSecurity() {
    setBusy(true);
    try {
      const snapshot = await api.getSecuritySnapshot();
      const describe = (value: boolean | null) => value === null ? 'unknown' : value ? 'on' : 'off';
      const detections = snapshot.recentDetections30Days === null ? 'unavailable' : String(snapshot.recentDetections30Days);
      setReply(`Windows security snapshot at ${snapshot.capturedAt}: ${snapshot.status}. Antivirus: ${describe(snapshot.antivirusEnabled)}. Real-time protection: ${describe(snapshot.realTimeProtectionEnabled)}. Defender detections in the last 30 days: ${detections}. ${snapshot.limitations.join(' ')}`);
    } catch (cause) {
      setReply(cause instanceof Error ? cause.message : 'Local security observation is unavailable.');
    } finally {
      setBusy(false);
    }
  }

  async function checkWiFi() {
    setBusy(true);
    try {
      const status = await api.getWiFiStatus();
      const connected = status.interfaces.find(iface => iface.state?.toLowerCase() === 'connected');
      setReply(connected
        ? `Wi-Fi: connected to ${connected.ssid ?? 'a network'} on ${connected.band ?? 'an available band'} at ${connected.signal ?? 'unknown'} signal. Credentials are not included.`
        : `Wi-Fi inventory: ${status.available ? 'available, with no active interface reported.' : 'unavailable.'} No credentials were accessed.`);
    } catch (cause) {
      setReply(cause instanceof Error ? cause.message : 'Wi-Fi status could not be inspected safely.');
    } finally {
      setBusy(false);
    }
  }

  async function checkBluetooth() {
    setBusy(true);
    try {
      const status = await api.getBluetoothStatus();
      const inventoryPolicy = await api.getBluetoothActionPolicy('inventory');
      setReply(`Bluetooth inventory: ${status.available ? status.bthservStatus ?? 'available' : 'unavailable'}. ${status.devices.length} devices visible. Pairing and connecting remain approval-required.`);
      setObserverResult(null);
      setApprovalMatrix({ humanApprovalRequired: [{ action: 'bluetooth_pair', reason: 'Pairing requires device-specific approval.' }, { action: 'bluetooth_connect', reason: 'Connecting requires device-specific approval.' }], autonomousReadOnly: [inventoryPolicy.reason] });
    } catch (cause) {
      setReply(cause instanceof Error ? cause.message : 'Bluetooth status could not be inspected safely.');
    } finally {
      setBusy(false);
    }
  }

  async function submitFeedback(event: FormEvent) {
    event.preventDefault();
    const correction = feedbackText.trim();
    if (!correction || busy) return;
    setBusy(true);
    setFeedbackStatus('');
    try {
      const result = await api.recordOperatorCorrection(correction, {
        surface: 'darma-guide',
        category: 'companion-feedback',
      });
      if (!result.correctionRecorded) {
        throw new Error('Feedback was not saved; live account storage is unavailable.');
      }
      setFeedbackText('');
      setFeedbackStatus('Saved to your account-scoped operator ledger. This prototype does not guarantee a human reply.');
    } catch (cause) {
      setFeedbackStatus(cause instanceof Error ? cause.message : 'Feedback could not be saved.');
    } finally {
      setBusy(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    const question = message.trim();
    if (!question || busy) return;
    setBusy(true);
    try {
      if (/\b(preview|static html|preflight)\b/i.test(question)) {
        const approvals = await api.listPreviewApprovals();
        const latest = approvals[0];
        if (!latest) {
          setReply('No preview requests are recorded yet. Request one from the workspace editor; approval is required before static checks run.');
          return;
        }
        if (latest.status === 'pending') {
          setReply(`Preview ${latest.approvalId.slice(0, 8)} is awaiting human approval. No preview content has been served or verified yet.`);
          return;
        }
        if (!latest.resultSummary || !['completed', 'failed'].includes(latest.jobStatus ?? '')) {
          setReply(`Preview request ${latest.approvalId.slice(0, 8)} is ${latest.jobStatus ?? latest.status}. The worker has not produced a final result yet.`);
          return;
        }
        try {
          const summary = await api.summarizePreviewApproval(latest.approvalId);
          setReply(`Darma summary (AI-generated by ${summary.provider}, ${summary.model}): ${summary.summary} Verified worker result: ${summary.verifiedResult}${latest.previewUrl ? ` Preview URL: ${latest.previewUrl} (expires ${latest.expiresAt ?? 'soon'}).` : ''}`);
        } catch {
          setReply(`Verified worker result: ${latest.resultSummary} Darma's local model summary is unavailable.${latest.previewUrl ? ` Preview URL: ${latest.previewUrl} (expires ${latest.expiresAt ?? 'soon'}).` : ''}`);
        }
        setMessage('');
        return;
      }
      const problemMode: ProblemSolvingMode | null = /\b(debug|troubleshoot)\b/i.test(question)
        ? 'debugging'
        : /\b(research|compare evidence)\b/i.test(question)
          ? 'research'
          : /\b(plan|planning|break down)\b/i.test(question) ? 'planning' : null;
      if (problemMode) {
        const plan = await api.planProblem(problemMode, question);
        setReply(`${plan.steps.join(' ')} ${plan.limitations.join(' ')}`);
        setMessage('');
        return;
      }
      const requestedTools = /(scout|observe|observer|report|snapshot|approval|verify)/i.test(question);
      if (requestedTools) {
        const [scout, observer, matrix] = await Promise.all([
          api.runScout(/foundation|origin|credit/i.test(question) ? 'foundation' : 'baseline'),
          api.runObserver(undefined, { question, source: 'darma_guide', evidenceAvailable: true }),
          api.getApprovalMatrix(),
        ]);
        setObserverResult(observer);
        setApprovalMatrix(matrix);
        const report = await api.runReporter('Darma Scout and Observation Report', [observer], false);
        setReply(`Scout found ${Object.keys(scout.evidence).length} evidence surfaces. Observer recorded a hashable snapshot. Reporter returned ${report.status}. Human approval: ${matrix.humanApprovalRequired.length} mutation boundaries.`);
        return;
      }
      if (/(airdrop|dongle|hotspot|usb adapter)/i.test(question)) {
        await checkDevices();
        return;
      }
      const repairRequest = /(repair|debug|fix|500|error|fail|migration|build|test)/i.test(question);
      if (repairRequest) {
        const workspaces = await api.listWorkspaces();
        if (!workspaces.length) {
          setReply('No workspace is available. Create a workspace before requesting repair diagnostics. No action was executed.');
          return;
        }
        const plan = await api.createRepairPlan(workspaces[0].id, question);
        setRepairPlan(plan);
        setReply(`Four repair workers prepared a bounded plan: ${plan.workers.map(worker => worker.role).join(', ')}. Mutation remains approval-required.`);
        return;
      }
      const [command, tasks] = await Promise.all([
        api.resolveOperatorCommand(question),
        api.synthesizeOperatorTasks(question),
      ]);
      const taskText = tasks.length
        ? ` Suggested path: ${tasks.slice(0, 3).map(task => task.title).join('; ')}.`
        : '';
      const guidance = `${command.intent}.${taskText} No action was executed.`;
      setReply(guidance);
      setMessage('');
    } catch (cause) {
      setReply(cause instanceof Error ? cause.message : 'Darma could not inspect the workspace safely.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={`darma-guide ${open ? 'is-open' : ''}`} aria-label="Darma website guide">
      {open && (
        <section className="darma-panel" aria-label="Darma conversation">
          <header className="darma-panel-header">
            <div>
              <strong>Darma</strong>
              <span>Empathy &amp; adaptability guide</span>
            </div>
            <Badge appearance="filled" color="success">Table reviewed</Badge>
            <Button appearance="subtle" icon={<DismissRegular />} aria-label="Close Darma guide" onClick={() => setOpen(false)} />
          </header>
          <div className={`darma-stage ${speaking ? 'is-speaking' : ''}`}>
            <div className="darma-halo" />
            <img src="/darma_seed_origin_2026-11-23.jpeg" alt="Darma portrait" />
            <span className="darma-live-dot" />
          </div>
          <p className="darma-reply" aria-live="polite">{reply}</p>
          {deviceInventory && deviceInventory.devices.length > 0 && (
            <div className="darma-worker-results" aria-label="Local adapters">
              {deviceInventory.devices.map((device, index) => <p key={`${device.category}-${device.name}-${index}`}>{device.category}: {device.name || 'Unnamed adapter'} · {device.status}</p>)}
            </div>
          )}
          {repairPlan && (
            <div className="darma-workers" aria-label="Darma repair workers">
              {repairPlan.workers.map(worker => <span key={worker.role}><strong>{worker.role}</strong><small>{worker.mode}</small></span>)}
            </div>
          )}
          {observerResult && approvalMatrix && (
            <div className="darma-worker-results">
              <p><strong>Observer evidence</strong>: {observerResult.snapshotSha256.slice(0, 12)}</p>
              <p><strong>Human approval boundaries</strong>: {approvalMatrix.humanApprovalRequired.length}</p>
            </div>
          )}
          {repairExecution && (
            <div className="darma-worker-results">
              {repairExecution.results.map(result => <p key={result.action}><strong>{result.action}</strong>: {result.success ? 'PASS' : 'CHECK'}{result.exitCode !== undefined ? ` (${result.exitCode})` : ''}</p>)}
            </div>
          )}
          <div className="darma-actions">
            <Button appearance="secondary" disabled={busy} onClick={() => void checkBluetooth()}>Check Bluetooth</Button>
            <Button appearance="secondary" disabled={busy} onClick={() => void checkWiFi()}>Check Wi-Fi</Button>
            <Button appearance="secondary" disabled={busy} onClick={() => void checkDevices()}>Check devices</Button>
            <Button appearance="secondary" disabled={busy} onClick={() => void checkSecurity()}>Check Windows security</Button>
            <Button appearance="secondary" disabled={busy} onClick={() => void previewCleanup()}>Preview temporary files</Button>
            <Button appearance="secondary" disabled={busy} onClick={() => { setFeedbackOpen(value => !value); setFeedbackStatus(''); }}>Report a concern</Button>
            {repairPlan && (
              <Button appearance="primary" disabled={busy} onClick={async () => {
                setBusy(true);
                setRepairExecution(null);
                try {
                  const workspaces = await api.listWorkspaces();
                  if (!workspaces.length) throw new Error('No workspace is available.');
                  const execution = await api.executeRepairDiagnostics(workspaces[0].id, repairPlan.actions);
                  setRepairExecution(execution);
                  setReply(`Read-only repair diagnostics completed across ${execution.results.length} tools. No mutations were executed.`);
                } catch (cause) {
                  setReply(cause instanceof Error ? cause.message : 'Repair diagnostics could not run.');
                } finally {
                  setBusy(false);
                }
              }}>Run read-only diagnostics</Button>
            )}
            <Button appearance="secondary" icon={<MicRegular />} disabled={!reply} onClick={() => speak(reply)}>Listen</Button>
            <Button appearance="subtle" onClick={() => {
              window.speechSynthesis?.cancel();
              setSpeaking(false);
            }}>Stop speaking</Button>
          </div>
          {feedbackOpen && (
            <form className="darma-feedback" onSubmit={submitFeedback}>
              <Textarea
                aria-label="Concern or correction"
                maxLength={2000}
                value={feedbackText}
                onChange={(_event, data) => setFeedbackText(data.value)}
                placeholder="Describe a correction or concern (2,000 characters max)."
                resize="vertical"
              />
              <small>Saved to your account ledger. Do not include passwords, tokens, payment details, or emergency reports; this prototype is not a monitored support or emergency service.</small>
              {feedbackStatus && <p role="status">{feedbackStatus}</p>}
              <div className="darma-actions">
                <Button appearance="primary" type="submit" disabled={busy || !feedbackText.trim()}>Submit to my ledger</Button>
                <Button appearance="subtle" type="button" onClick={() => { setFeedbackOpen(false); setFeedbackStatus(''); }}>Cancel</Button>
              </div>
            </form>
          )}
          <form className="darma-form" onSubmit={submit}>
            <Textarea
              value={message}
              onChange={(_event, data) => setMessage(data.value)}
              placeholder="Ask Darma for guidance…"
              resize="vertical"
            />
            <Button appearance="primary" type="submit" disabled={busy || !message.trim()}>
              {busy ? 'Consulting…' : 'Ask Darma'}
            </Button>
          </form>
          <small className="darma-boundary">Guidance only. Darma does not execute actions or claim sentience.</small>
        </section>
      )}
      {!open && (
        <button className="darma-trigger" type="button" aria-label="Open Darma guide" onClick={() => setOpen(true)}>
          <span className="darma-trigger-portrait">
            <img src="/darma_seed_origin_2026-11-23.jpeg" alt="" />
            <span />
          </span>
          <span className="darma-trigger-copy"><strong>Darma</strong><small>{AETHERIA_BRAND.guideName}</small></span>
          <ChatSparkleRegular />
        </button>
      )}
    </div>
  );
}
