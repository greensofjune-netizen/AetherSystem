import { useEffect, useState } from 'react';
import { Badge, Button, Card, CardHeader, Caption1, Text } from '@fluentui/react-components';
import { ArrowClockwiseRegular, HeartPulseRegular } from '@fluentui/react-icons';
import { api } from '../api';
import type { AetherHealth } from '../api/types';
import { PageLayout, SidebarGroup } from '../components/AppShell';
import { SectionHeading } from '../components/DataState';

export function HealthPage() {
  const [health, setHealth] = useState<AetherHealth | null>(null);
  const [error, setError] = useState('');
  const [checking, setChecking] = useState(false);

  async function check() {
    setChecking(true);
    setError('');
    try {
      setHealth(await api.getHealth());
    } catch (cause) {
      setHealth(null);
      setError(cause instanceof Error ? cause.message : 'Health endpoint is unavailable.');
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => { void check(); }, []);

  return (
    <PageLayout sidebar={(
      <SidebarGroup title="Aetheria System">
        <span className="sidebar-entry active"><HeartPulseRegular />Live health</span>
      </SidebarGroup>
    )}>
      <div className="page-title-row">
        <SectionHeading icon={<HeartPulseRegular />} title="Deployment health" detail="Verified API and database availability" />
        <Button appearance="secondary" icon={<ArrowClockwiseRegular />} onClick={() => void check()} disabled={checking}>{checking ? 'Checking…' : 'Refresh'}</Button>
      </div>

      {error && <Card><CardHeader header={<Text weight="semibold">Health endpoint unavailable</Text>} /><div className="settings-card-body"><Caption1>{error}</Caption1></div></Card>}

      {health && (
        <>
          <Card>
            <CardHeader
              header={<Text weight="semibold">Aetheria API</Text>}
              description={<Badge appearance="filled" color={health.status === 'healthy' ? 'success' : 'warning'}>{health.status}</Badge>}
            />
            <div className="settings-card-body">
              {Object.entries(health.services).map(([name, value]) => (
                <div className="setting-row" key={name}>
                  <div><Text weight="semibold">{name}</Text></div>
                  <Text>{typeof value === 'string' ? value : JSON.stringify(value)}</Text>
                </div>
              ))}
            </div>
          </Card>
          <Caption1>Health is based only on a successful response from the configured API endpoint.</Caption1>
        </>
      )}
    </PageLayout>
  );
}
