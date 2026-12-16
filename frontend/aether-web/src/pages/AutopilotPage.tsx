import { useEffect, useRef, useState } from 'react';
import {
  Badge,
  Button,
  Checkbox,
  Field,
  MessageBar,
  Select,
  Textarea,
} from '@fluentui/react-components';
import {
  ArrowClockwiseRegular,
  EyeRegular,
  MicRegular,
  ShieldCheckmarkRegular,
} from '@fluentui/react-icons';
import { api } from '../api';
import type {
  AutopilotModels,
  WalkthroughActionAuthorization,
  WalkthroughVerificationRequest,
  WalkthroughVerificationResult,
  WorkspaceOperatorBrief,
  WorkspaceOperatorEntry,
  Workspace,
} from '../api/types';
import { PageLayout, SidebarGroup } from '../components/AppShell';
import { SectionHeading } from '../components/DataState';
import './autopilot.css';

const workflows = [
  { id: 'workspace-list', label: 'Browse workspaces', path: '/' },
  { id: 'workspace-editor', label: 'Inspect a workspace', path: '' },
  { id: 'jobs', label: 'Review validation jobs', path: '/jobs' },
  { id: 'settings', label: 'Review workspace settings', path: '/settings' },
] as const;

type WorkflowId = typeof workflows[number]['id'];

interface SpeechResultLike {
  0: { transcript: string };
}

interface SpeechEventLike {
  results: ArrayLike<SpeechResultLike>;
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: SpeechEventLike) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike;
  webkitSpeechRecognition?: new () => SpeechRecognitionLike;
};

function visibleControlLabels(document: Document): string[] {
  return Array.from(document.querySelectorAll<HTMLElement>(
    'button, a[href], [role="button"], input, select, textarea',
  )).flatMap(element => {
    const bounds = element.getBoundingClientRect();
    if (bounds.width === 0 || bounds.height === 0 || element.closest('[aria-hidden="true"]')) return [];
    const inputLabel = 'labels' in element
      ? Array.from((element as HTMLInputElement).labels ?? []).map(label => label.innerText).join(' ')
      : '';
    const label = element.getAttribute('aria-label') || inputLabel || element.innerText || element.textContent || '';
    const normalized = label.replace(/\s+/g, ' ').trim().slice(0, 200);
    return normalized ? [normalized] : [];
  }).slice(0, 250);
}

export function AutopilotPage() {
  const frameRef = useRef<HTMLIFrameElement>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const [workflowId, setWorkflowId] = useState<WorkflowId>('workspace-list');
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [workspaceId, setWorkspaceId] = useState('');
  const [models, setModels] = useState<AutopilotModels | null>(null);
  const [modelError, setModelError] = useState('');
  const [transcript, setTranscript] = useState('');
  const [includeTranscript, setIncludeTranscript] = useState(false);
  const [dictating, setDictating] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState('');
  const [screenshotBase64, setScreenshotBase64] = useState('');
  const [screenshotPreview, setScreenshotPreview] = useState('');
  const [analyzeScreenshot, setAnalyzeScreenshot] = useState(false);
  const [captureStatus, setCaptureStatus] = useState('');
  const [runPending, setRunPending] = useState(false);
  const [runError, setRunError] = useState('');
  const [result, setResult] = useState<WalkthroughVerificationResult | null>(null);
  const [proposedAction, setProposedAction] = useState('create_workspace');
  const [actionResult, setActionResult] = useState<WalkthroughActionAuthorization | null>(null);
  const [actionError, setActionError] = useState('');
  const [operatorBrief, setOperatorBrief] = useState<WorkspaceOperatorBrief | null>(null);
  const [operatorEntries, setOperatorEntries] = useState<WorkspaceOperatorEntry[]>([]);
  const [operatorError, setOperatorError] = useState('');

  useEffect(() => {
    let active = true;
    api.listWorkspaces()
      .then(items => {
        if (!active) return;
        setWorkspaces(items);
        setWorkspaceId(current => current || items[0]?.id || '');
      })
      .catch(() => {
        if (active) setWorkspaces([]);
      });
    api.getAutopilotModels()
      .then(value => { if (active) setModels(value); })
      .catch(cause => {
        if (active) setModelError(cause instanceof Error ? cause.message : 'Local model status is unavailable.');
      });
    return () => { active = false; };
  }, []);

  useEffect(() => () => recognitionRef.current?.stop(), []);

  useEffect(() => {
    if (!workspaceId) {
      setOperatorBrief(null);
      setOperatorEntries([]);
      return;
    }
    let active = true;
    setOperatorError('');
    Promise.all([
      api.getWorkspaceOperatorBrief(workspaceId),
      api.listWorkspaceOperatorEntries(workspaceId),
    ]).then(([brief, entries]) => {
      if (!active) return;
      setOperatorBrief(brief);
      setOperatorEntries(entries);
    }).catch(cause => {
      if (active) setOperatorError(cause instanceof Error ? cause.message : 'Workspace operator status is unavailable.');
    });
    return () => { active = false; };
  }, [workspaceId]);

  async function recordVoiceBehavior() {
    if (!workspaceId || !transcript.trim()) return;
    setOperatorError('');
    try {
      const entry = await api.addWorkspaceOperatorEntry(workspaceId, {
        kind: 'behavior',
        status: 'observed',
        title: 'Voice interaction observed',
        details: { transcript: transcript.trim().slice(0, 2000) },
        severity: 'info',
        source: 'browser_voice',
      });
      setOperatorEntries(current => [entry, ...current]);
      setVoiceStatus('Voice behavior was recorded in the workspace ledger.');
    } catch (cause) {
      setOperatorError(cause instanceof Error ? cause.message : 'Could not record the behavior.');
    }
  }

  const workflow = workflows.find(item => item.id === workflowId) ?? workflows[0];
  const targetPath = workflowId === 'workspace-editor'
    ? workspaceId ? `/workspace/${encodeURIComponent(workspaceId)}/editor` : ''
    : workflow.path;
  const targetUrl = targetPath ? new URL(targetPath, window.location.origin).toString() : '';

  function startDictation() {
    const speechWindow = window as SpeechWindow;
    const Recognition = speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;
    if (!Recognition) {
      setVoiceStatus('Speech recognition is not available in this browser.');
      return;
    }
    const recognition = new Recognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onresult = event => {
      const heard = Array.from(event.results).map(item => item[0].transcript).join(' ').trim();
      setTranscript(heard);
      setVoiceStatus(heard ? 'Transcript ready for your review.' : 'No speech was recognized.');
    };
    recognition.onerror = event => setVoiceStatus(`Speech recognition stopped: ${event.error}.`);
    recognition.onend = () => {
      setDictating(false);
      recognitionRef.current = null;
    };
    recognitionRef.current = recognition;
    setDictating(true);
    setVoiceStatus('Listening. Raw audio is not sent to Aetheria.');
    try {
      recognition.start();
    } catch (cause) {
      setDictating(false);
      setVoiceStatus(cause instanceof Error ? cause.message : 'Could not start speech recognition.');
    }
  }

  async function captureScreen() {
    setCaptureStatus('');
    setScreenshotBase64('');
    setScreenshotPreview('');
    if (!navigator.mediaDevices?.getDisplayMedia) {
      setCaptureStatus('Screen capture is not available in this browser.');
      return;
    }
    let stream: MediaStream | null = null;
    try {
      stream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
      const video = document.createElement('video');
      video.muted = true;
      video.srcObject = stream;
      await video.play();
      await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
      const scale = Math.min(1, 1280 / video.videoWidth);
      const canvas = document.createElement('canvas');
      canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
      canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
      const context = canvas.getContext('2d');
      if (!context) throw new Error('Screenshot capture is unavailable.');
      context.drawImage(video, 0, 0, canvas.width, canvas.height);
      const preview = canvas.toDataURL('image/jpeg', 0.65);
      const encoded = preview.split(',')[1] ?? '';
      if (encoded.length > 1_400_000) throw new Error('Screenshot exceeds the 1 MB limit.');
      setScreenshotBase64(encoded);
      setScreenshotPreview(preview);
      setCaptureStatus('One frame captured. Screen sharing has stopped.');
    } catch (cause) {
      setCaptureStatus(cause instanceof Error ? cause.message : 'Screen capture was cancelled or failed.');
    } finally {
      stream?.getTracks().forEach(track => track.stop());
    }
  }

  async function runVerification() {
    setRunPending(true);
    setRunError('');
    setResult(null);
    try {
      const frameWindow = frameRef.current?.contentWindow;
      const document = frameWindow?.document;
      if (!frameWindow || !document?.body || frameWindow.location.origin !== window.location.origin) {
        throw new Error('The local walkthrough page is not ready.');
      }
      const request: WalkthroughVerificationRequest = {
        workflowId,
        origin: frameWindow.location.origin,
        path: frameWindow.location.pathname,
        title: document.title,
        visibleText: (document.body.innerText || '').slice(0, 60_000),
        controls: visibleControlLabels(document),
        transcript: includeTranscript ? transcript.trim() : '',
        screenshotBase64,
        analyzeScreenshot: analyzeScreenshot && Boolean(screenshotBase64) && Boolean(models?.visionModel),
      };
      setResult(await api.verifyWalkthrough(request));
    } catch (cause) {
      setRunError(cause instanceof Error ? cause.message : 'Walkthrough verification failed.');
    } finally {
      setRunPending(false);
    }
  }

  async function checkActionGate() {
    setActionError('');
    setActionResult(null);
    try {
      setActionResult(await api.authorizeWalkthroughAction(proposedAction));
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : 'Could not check the action gate.');
    }
  }

  return (
    <PageLayout sidebar={(
      <SidebarGroup title="Autopilot">
        <span className="sidebar-entry active"><EyeRegular />Walkthrough</span>
        <span className="sidebar-entry"><ShieldCheckmarkRegular />Read-only verification</span>
      </SidebarGroup>
    )}>
      <div className="autopilot-page">
        <header className="page-title-row">
          <SectionHeading icon={<EyeRegular />} title="Walkthrough Autopilot" detail="Local observations and deterministic checks" />
          <Badge appearance="filled" color="success">Read-only</Badge>
        </header>

        <div className="autopilot-grid">
          <section className="autopilot-controls" aria-label="Walkthrough controls">
            <Field label="Workflow">
              <Select value={workflowId} onChange={event => {
                setWorkflowId(event.target.value as WorkflowId);
                setResult(null);
              }}>
                {workflows.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
              </Select>
            </Field>
            {workflowId === 'workspace-editor' && (
              <Field label="Workspace">
                <Select value={workspaceId} onChange={event => setWorkspaceId(event.target.value)}>
                  {workspaces.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
                </Select>
              </Field>
            )}
            <div className="autopilot-model-status" role="status">
              <span>Local vision model</span>
              <Badge appearance="filled" color={models?.visionModel ? 'success' : 'subtle'}>
                {models?.visionModel ?? (models?.available ? 'No vision capability' : modelError ? 'Unavailable' : 'Checking')}
              </Badge>
            </div>
            <div className="autopilot-model-status" role="status">
              <span>Engine sequence</span>
              <Badge appearance="outline">{models?.engineCapabilities.join(', ') || 'Unavailable'}</Badge>
            </div>
            <Button appearance="secondary" icon={<EyeRegular />} onClick={() => void captureScreen()}>
              Capture one screen frame
            </Button>
            {captureStatus && <p className="autopilot-muted" role="status">{captureStatus}</p>}
            {screenshotPreview && <img className="autopilot-screenshot" src={screenshotPreview} alt="Captured screen frame" />}
            <Checkbox
              checked={analyzeScreenshot}
              disabled={!models?.visionModel || !screenshotBase64}
              onChange={(_event, data) => setAnalyzeScreenshot(data.checked === true)}
              label="Request advisory analysis from local vision model"
            />
            <div className="autopilot-voice-row">
              <Button
                appearance="secondary"
                icon={<MicRegular />}
                disabled={dictating}
                onClick={startDictation}
              >
                {dictating ? 'Listening…' : 'Start voice note'}
              </Button>
              {dictating && <Button appearance="subtle" onClick={() => recognitionRef.current?.stop()}>Stop</Button>}
            </div>
            {voiceStatus && <p className="autopilot-muted" role="status">{voiceStatus}</p>}
            <Field label="Voice note" hint="Review and edit the transcript before including it.">
              <Textarea value={transcript} onChange={(_event, data) => setTranscript(data.value)} resize="vertical" />
            </Field>
            <Checkbox
              checked={includeTranscript}
              onChange={(_event, data) => setIncludeTranscript(data.checked === true)}
              label="Include this transcript as an untrusted note"
            />
            <p className="autopilot-privacy">Browser speech recognition may use its provider's speech service. Audio is not stored or sent to Aetheria. Screenshots are sent only to local Ollama when analysis is explicitly enabled.</p>
            {runError && <MessageBar intent="error">{runError}</MessageBar>}
            <Button appearance="primary" icon={<ArrowClockwiseRegular />} onClick={() => void runVerification()} disabled={runPending || !targetPath}>
              {runPending ? 'Verifying…' : 'Run read-only verification'}
            </Button>
          </section>

          <section className="autopilot-target" aria-label="Walkthrough page preview">
            <div className="autopilot-target-heading">
              <strong>{workflow.label}</strong>
              <span>{targetPath || 'No workspace available'}</span>
            </div>
            {targetUrl
              ? <iframe key={targetUrl} ref={frameRef} title={`${workflow.label} local page`} src={targetUrl} />
              : <div className="autopilot-no-target">Create or select a workspace to inspect its editor.</div>}
          </section>
        </div>

        <section className="autopilot-gates" aria-label="Action approval gate">
          <div>
            <strong>Action gate</strong>
            <p>Autopilot never clicks, submits, saves, deletes, or changes workspace state. This check only classifies an action; use the app's own controls to perform it.</p>
          </div>
          <Field label="Proposed action">
            <Select value={proposedAction} onChange={event => setProposedAction(event.target.value)}>
              <option value="inspect">Inspect page</option>
              <option value="navigate">Navigate locally</option>
              <option value="refresh">Refresh data</option>
              <option value="create_workspace">Create workspace</option>
              <option value="save_file">Save file</option>
              <option value="suspend_workspace">Suspend workspace</option>
              <option value="resume_workspace">Resume workspace</option>
              <option value="delete_workspace">Delete workspace</option>
              <option value="run_shell">Run a command</option>
            </Select>
          </Field>
          <Button appearance="secondary" onClick={() => void checkActionGate()}>Check approval requirement</Button>
          {actionResult && <MessageBar intent={actionResult.allowed ? 'success' : 'warning'}>{actionResult.status}: {actionResult.reason} No action was executed.</MessageBar>}
          {actionError && <MessageBar intent="error">{actionError}</MessageBar>}
        </section>

        {operatorBrief && (
          <section className="autopilot-gates" aria-label="Workspace operator brief">
            <div>
              <strong>Workspace operator brief</strong>
              <p>{operatorBrief.completionReady ? 'No blocking requirements detected.' : operatorBrief.requirements.map(item => item.reason).join(' ')}</p>
            </div>
            <Badge appearance="filled" color={operatorBrief.completionReady ? 'success' : 'warning'}>
              {operatorBrief.completionReady ? 'Completion ready' : `${operatorBrief.requirements.length} requirements`}
            </Badge>
            <p className="autopilot-muted">Synchronicity: {operatorBrief.synchronicity}</p>
            {operatorEntries.length > 0 && (
              <ul>
                {operatorEntries.slice(0, 5).map(entry => (
                  <li key={entry.id}><strong>{entry.kind}</strong> · {entry.title} · {entry.status}</li>
                ))}
              </ul>
            )}
            <Button
              appearance="secondary"
              icon={<MicRegular />}
              disabled={!transcript.trim() || !workspaceId}
              onClick={() => void recordVoiceBehavior()}
            >Record voice as behavior</Button>
          </section>
        )}
        {operatorError && <MessageBar intent="error">{operatorError}</MessageBar>}

        {result && (
          <section className="autopilot-results" aria-label="Walkthrough evidence">
            <div className="autopilot-results-heading">
              <div><strong>{result.workflowTitle}</strong><span>{result.checks.length} deterministic checks · actions executed: no</span></div>
              <Badge appearance="filled" color={result.status === 'VERIFIED' ? 'success' : 'warning'}>{result.status}</Badge>
            </div>
            <ul>
              {result.checks.map(check => <li key={check.id} data-passed={check.passed}>
                <span>{check.passed ? 'PASS' : 'CHECK'}</span><strong>{check.label}</strong><small>{check.evidence}</small>
              </li>)}
            </ul>
            {result.vision.commentary && <MessageBar intent="info">Advisory vision note ({result.vision.model ?? 'local model'}): {result.vision.commentary}</MessageBar>}
            {result.vision.status !== 'not_requested' && !result.vision.commentary && <p className="autopilot-muted">Vision status: {result.vision.status}.</p>}
            {result.voiceNoteReceived && <p className="autopilot-muted">An edited voice note was received as untrusted context; it did not control any action.</p>}
          </section>
        )}
      </div>
    </PageLayout>
  );
}