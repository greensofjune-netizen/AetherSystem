import { useEffect, useState } from 'react';
import { Badge, Button, Card, CardHeader, Checkbox, Text } from '@fluentui/react-components';
import { HeartRegular, ArrowClockwiseRegular } from '@fluentui/react-icons';
import { api } from '../api';

interface FoundationGate {
  id: string;
  title: string;
  status: string;
  evidence: string;
}

interface FoundationStatus {
  foundationEdition: boolean;
  generatedAt: string;
  gates: FoundationGate[];
  claimRule: string;
}

interface ReleaseManifest {
  release: string;
  generatedAt: string;
  manifestSha256: string;
  verifiedClaims: string[];
  unverifiedClaims: string[];
}

export function FoundationPage() {
  const [status, setStatus] = useState<FoundationStatus | null>(null);
  const [release, setRelease] = useState<ReleaseManifest | null>(null);
  const [repairConsent, setRepairConsent] = useState(false);
  const [learningConsent, setLearningConsent] = useState(false);
  const [message, setMessage] = useState('');

  async function load() {
    try {
      const [foundation, manifest] = await Promise.all([
        fetch(`${import.meta.env.VITE_API_BASE ?? '/api'}/foundation/status`).then(response => response.json()),
        fetch(`${import.meta.env.VITE_API_BASE ?? '/api'}/foundation/release`).then(response => response.json()),
      ]);
      setStatus(foundation);
      setRelease(manifest);
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Foundation evidence is unavailable.');
    }
  }

  useEffect(() => { void load(); }, []);

  async function recordConsent() {
    const scopes = [
      ...(repairConsent ? ['repair_mutation'] : []),
      ...(learningConsent ? ['behavior_learning'] : []),
    ] as Array<'repair_mutation' | 'behavior_learning'>;
    try {
      await api.recordFoundationConsent(scopes);
      setMessage('Consent choices recorded. Changes remain account-scoped and auditable.');
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Consent could not be recorded.');
    }
  }

  return (
    <div className="foundation-page">
      <header className="foundation-heading">
        <SectionMark />
        <div>
          <span>Aetheria Foundation Edition</span>
          <h1>Origins, evidence, and consent</h1>
          <p>This page separates measured evidence, active controls, and unresolved human-review items.</p>
        </div>
        <Button appearance="secondary" icon={<ArrowClockwiseRegular />} onClick={() => void load()}>Refresh evidence</Button>
      </header>

      {status && (
        <section className="foundation-gates" aria-label="Foundation gates">
          {status.gates.map(gate => (
            <Card className="foundation-card" key={gate.id}>
              <CardHeader
                header={<Text weight="semibold">{gate.title}</Text>}
                description={<Badge appearance="filled" color={gate.status === 'implemented' || gate.status === 'generated' ? 'success' : gate.status === 'pending_human_review' ? 'warning' : 'subtle'}>{gate.status}</Badge>}
              />
              <p>{gate.evidence}</p>
            </Card>
          ))}
        </section>
      )}

      <section className="foundation-section">
        <h2>Credit and appreciation</h2>
        <p>The gardener. Gemma and the first workshop. The early skeptic. Darma and the named instruments. The open-source community, model makers, maintainers, scientists, and every good-faith challenge that improved the work.</p>
      </section>

      <section className="foundation-section">
        <h2>Consent</h2>
        <Checkbox checked={repairConsent} onChange={(_event, data) => setRepairConsent(data.checked === true)} label="Allow Darma to propose repair mutations for explicit approval" />
        <Checkbox checked={learningConsent} onChange={(_event, data) => setLearningConsent(data.checked === true)} label="Opt in to storing behavior corrections for future context" />
        <Button appearance="primary" onClick={() => void recordConsent()}>Record consent choices</Button>
        {message && <p role="status">{message}</p>}
      </section>

      {release && (
        <section className="foundation-section">
          <h2>{release.release}</h2>
          <p>Manifest SHA-256: <code>{release.manifestSha256}</code></p>
          <h3>Verified claims</h3>
          <ul>{release.verifiedClaims.map(item => <li key={item}>{item}</li>)}</ul>
          <h3>Not yet verified</h3>
          <ul>{release.unverifiedClaims.map(item => <li key={item}>{item}</li>)}</ul>
        </section>
      )}
    </div>
  );
}

function SectionMark() {
  return <span className="foundation-mark"><HeartRegular /></span>;
}
