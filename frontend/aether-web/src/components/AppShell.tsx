import { useRef, type ReactNode } from 'react';
import {
  Avatar,
  Button,
  Caption1,
  Divider,
  Tab,
  TabList,
  Text,
  Toolbar,
  ToolbarButton,
  Tooltip,
} from '@fluentui/react-components';
import {
  AppsRegular,
  ChatRegular,
  ClockRegular,
  CodeRegular,
  EyeRegular,
  GridRegular,
  HeartPulseRegular,
  HomeRegular,
  MusicNote2Regular,
  SettingsRegular,
  SignOutRegular,
  WeatherMoonRegular,
  WeatherSunnyRegular,
} from '@fluentui/react-icons';
import { motion, useReducedMotion } from 'motion/react';
import { useLocation, useMatch, useNavigate } from 'react-router-dom';
import type { User } from '../api/types';
import { AETHERIA_BRAND } from '../brand';
import { DarmaGuide } from './DarmaGuide';

interface AppShellProps {
  user: User;
  isDark: boolean;
  onToggleTheme: () => void;
  onSignOut: () => void;
  children: ReactNode;
}

export function AppShell({ user, isDark, onToggleTheme, onSignOut, children }: AppShellProps) {
  const location = useLocation();
  const editorMatch = useMatch('/workspace/:id/editor');
  const lastWorkspaceId = useRef<string | undefined>(undefined);
  if (editorMatch?.params.id) lastWorkspaceId.current = editorMatch.params.id;
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();
  const selectedTab = location.pathname === '/'
    ? '/'
    : location.pathname.startsWith('/workspace/')
      ? '/editor'
      : location.pathname;

  return (
    <div className="app-frame" data-theme={isDark ? 'dark' : 'light'}>
      <header className="app-header">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true"><AppsRegular /></span>
          <Text weight="semibold">{AETHERIA_BRAND.systemName}</Text>
          <Caption1 className="environment-label">Engineering workspace</Caption1>
        </div>
        <Toolbar className="header-tools" aria-label="Account and appearance">
          <Tooltip content={isDark ? 'Switch to light theme' : 'Switch to dark theme'} relationship="label">
            <ToolbarButton
              aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
              icon={isDark ? <WeatherSunnyRegular /> : <WeatherMoonRegular />}
              onClick={onToggleTheme}
            />
          </Tooltip>
          <Avatar name={user.name} initials={user.initials} image={{ src: user.avatarUrl }} />
          <div className="account-label"><Text weight="semibold">{user.name}</Text><Caption1>{user.role}</Caption1></div>
          <Button appearance="subtle" icon={<SignOutRegular />} onClick={onSignOut}>Sign out</Button>
        </Toolbar>
      </header>

      <nav className="primary-nav" aria-label="Primary navigation">
        <TabList
          selectedValue={selectedTab}
          onTabSelect={(_event, data) => {
            const value = String(data.value);
            if (value === '/editor') {
              const workspaceId = editorMatch?.params.id ?? lastWorkspaceId.current;
              navigate(workspaceId ? `/workspace/${workspaceId}/editor` : '/');
            } else {
              navigate(value);
            }
          }}
        >
          <Tab value="/" icon={<GridRegular />}>Workspaces</Tab>
          <Tab value="/editor" icon={<CodeRegular />}>Editor</Tab>
          <Tab value="/chat" icon={<ChatRegular />}>Chat</Tab>
          <Tab value="/jobs" icon={<ClockRegular />}>Jobs and Previews</Tab>
          <Tab value="/settings" icon={<SettingsRegular />}>Settings</Tab>
          <Tab value="/autopilot" icon={<EyeRegular />}>Autopilot</Tab>
          <Tab value="/operator" icon={<GridRegular />}>{AETHERIA_BRAND.rdName}</Tab>
          <Tab value="/health" icon={<HeartPulseRegular />}>Health</Tab>
          <Tab value="/jambox" icon={<MusicNote2Regular />}>Jam Box</Tab>
          <Tab value="/foundation" icon={<HeartPulseRegular />}>Foundation</Tab>
        </TabList>
      </nav>

      <motion.main
        className="route-stage"
        key={location.pathname}
        initial={reduceMotion ? false : { opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: reduceMotion ? 0 : 0.2, ease: [0.2, 0, 0, 1] }}
      >
        {children}
      </motion.main>

      <DarmaGuide />

      <footer className="app-footer">
        <Divider />
        <div><HomeRegular /><Caption1>{AETHERIA_BRAND.systemName}</Caption1></div>
        <Caption1>Private workspace · All changes are auditable</Caption1>
      </footer>
    </div>
  );
}

export function PageLayout({ sidebar, children }: { sidebar: ReactNode; children: ReactNode }) {
  return (
    <div className="page-layout">
      <aside className="page-sidebar">{sidebar}</aside>
      <section className="page-content">{children}</section>
    </div>
  );
}

export function SidebarGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="sidebar-group">
      <Caption1 className="sidebar-label">{title}</Caption1>
      <div className="sidebar-items">{children}</div>
    </section>
  );
}