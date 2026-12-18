import { createContext, useContext, useEffect, useState, type FormEvent } from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes, useNavigate } from 'react-router-dom';
import { Button, createDarkTheme, createLightTheme, Field, FluentProvider, Input, MessageBar, Spinner, type BrandVariants } from '@fluentui/react-components';
import { AuthProvider, useAuth } from './auth';
import { AppShell } from './components/AppShell';
import { AETHERIA_BRAND } from './brand';
import { AutopilotPage } from './pages/AutopilotPage';
import { OperatorPage } from './pages/OperatorPage';
import { HealthPage } from './pages/HealthPage';
import { FoundationPage } from './pages/FoundationPage';
import { JamBoxPage } from './pages/JamBoxPage';
import { ChatPage, EditorPage, JobsPage, SettingsPage, WorkspacesPage } from './pages';
import type { CreateAccountRequest, LoginRequest } from './api/types';

const brandRamp: BrandVariants = {
  10: '#06152f', 20: '#0b2854', 30: '#103a79', 40: '#164b9d',
  50: '#1b5cc0', 60: '#216de0', 70: '#3e80e8', 80: '#5d93ed',
  90: '#7ba6f1', 100: '#98b9f4', 110: '#b2cbf7', 120: '#cadcf9',
  130: '#d8e6fb', 140: '#e4eefc', 150: '#eff5fd', 160: '#f8fbff',
};
const lightTheme = createLightTheme(brandRamp);
const darkTheme = createDarkTheme(brandRamp);
type ThemeSetting = 'light' | 'dark' | 'system';
interface ThemeContextValue { isDark: boolean; toggle: () => void }
const ThemeContext = createContext<ThemeContextValue | null>(null);

function readThemeSetting(): ThemeSetting {
  const stored = window.localStorage.getItem('app-theme');
  return stored === 'light' || stored === 'dark' || stored === 'system' ? stored : 'system';
}

function useThemeSetting(): ThemeContextValue {
  const [setting, setSetting] = useState<ThemeSetting>(readThemeSetting);
  const [systemDark, setSystemDark] = useState(() => window.matchMedia('(prefers-color-scheme: dark)').matches);
  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const onChange = (event: MediaQueryListEvent) => setSystemDark(event.matches);
    media.addEventListener('change', onChange);
    return () => media.removeEventListener('change', onChange);
  }, []);
  const isDark = setting === 'system' ? systemDark : setting === 'dark';
  return {
    isDark,
    toggle: () => {
      const next: ThemeSetting = isDark ? 'light' : 'dark';
      window.localStorage.setItem('app-theme', next);
      setSetting(next);
    },
  };
}

function AuthRoute({ mode }: { mode: 'login' | 'create' }) {
  const { user, status, login, createAccount } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);

  if (status === 'loading') return <div className="loading-screen"><Spinner label={`Opening ${AETHERIA_BRAND.name}`} /></div>;
  if (user) return <Navigate to="/" replace />;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setPending(true);
    try {
      if (mode === 'login') {
        const request: LoginRequest = { email, password };
        await login(request);
      } else {
        const request: CreateAccountRequest = { name, email, password };
        await createAccount(request);
      }
      navigate('/', { replace: true });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'The request could not be completed.');
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="auth-screen">
      <section className="auth-panel">
        <div className="auth-brand"><span className="brand-mark">A</span><strong>{AETHERIA_BRAND.systemName}</strong></div>
        <span className="eyebrow"><span />Workspace access</span>
        <h1>{mode === 'login' ? 'Sign in to your workspace' : `Create your ${AETHERIA_BRAND.name} account`}</h1>
        <p className="auth-copy">{mode === 'login' ? 'Continue to your isolated development environments.' : 'Set up an account to work with your team.'}</p>
        <form className="auth-form" onSubmit={submit}>
          {mode === 'create' && <Field label="Name" required><Input autoComplete="name" value={name} onChange={(_event, data) => setName(data.value)} required /></Field>}
          <Field label="Email" required><Input type="email" autoComplete="email" value={email} onChange={(_event, data) => setEmail(data.value)} required /></Field>
          <Field label="Password" required validationState={mode === 'create' && password.length > 0 && password.length < 8 ? 'error' : 'none'} validationMessage={mode === 'create' ? 'Use at least 8 characters.' : undefined}>
            <Input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={(_event, data) => setPassword(data.value)} minLength={8} required />
          </Field>
          {error && <MessageBar intent="error">{error}</MessageBar>}
          <Button appearance="primary" type="submit" disabled={pending}>{pending ? 'Working…' : mode === 'login' ? 'Sign in' : 'Create account'}</Button>
        </form>
        <p className="auth-switch">
          {mode === 'login' ? `New to ${AETHERIA_BRAND.name}?` : 'Already have an account?'}{' '}
          <button type="button" onClick={() => navigate(mode === 'login' ? '/create-account' : '/login')}>
            {mode === 'login' ? 'Create account' : 'Sign in'}
          </button>
        </p>
      </section>
      <aside className="auth-aside">
        <span className="eyebrow"><span />Bounded by design</span>
        <h2>One place to build, validate, and review.</h2>
        <p>Isolated workspaces keep code, execution, and previews inside an auditable workflow.</p>
      </aside>
    </main>
  );
}

function ProtectedLayout() {
  const { user, status, logout } = useAuth();
  const navigate = useNavigate();
  const theme = useContext(ThemeContext);
  const [signOutError, setSignOutError] = useState('');
  if (!theme) throw new Error('ProtectedLayout must be rendered inside ThemeContext.');
  if (status === 'loading') return <div className="loading-screen"><Spinner label={`Opening ${AETHERIA_BRAND.name}`} /></div>;
  if (!user) return <Navigate to="/login" replace />;

  async function signOut() {
    setSignOutError('');
    try {
      await logout();
      navigate('/login', { replace: true });
    } catch (cause) {
      setSignOutError(cause instanceof Error ? cause.message : 'Unable to sign out.');
    }
  }

  return (
    <AppShell user={user} isDark={theme.isDark} onToggleTheme={theme.toggle} onSignOut={() => { void signOut(); }}>
      {signOutError && <MessageBar intent="error">{signOutError}</MessageBar>}
      <Outlet />
    </AppShell>
  );
}

function RoutedApp() {
  return (
    <Routes>
      <Route path="/login" element={<AuthRoute mode="login" />} />
      <Route path="/create-account" element={<AuthRoute mode="create" />} />
      <Route path="/foundation" element={<FoundationPage />} />
      <Route element={<ProtectedLayout />}>
        <Route path="/" element={<WorkspacesPage />} />
        <Route path="/workspace/:id/editor" element={<EditorPage />} />
        <Route path="/chat" element={<ChatPage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/autopilot" element={<AutopilotPage />} />
        <Route path="/operator" element={<OperatorPage />} />
        <Route path="/health" element={<HealthPage />} />
        <Route path="/jambox" element={<JamBoxPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function AppRoot() {
  const theme = useThemeSetting();
  return (
    <ThemeContext.Provider value={theme}>
      <div className="theme-root" data-theme={theme.isDark ? 'dark' : 'light'}>
        <FluentProvider theme={theme.isDark ? darkTheme : lightTheme}>
          <BrowserRouter>
            <AuthProvider>
              <RoutedApp />
            </AuthProvider>
          </BrowserRouter>
        </FluentProvider>
      </div>
    </ThemeContext.Provider>
  );
}