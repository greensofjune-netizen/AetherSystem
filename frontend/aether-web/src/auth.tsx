import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { api } from './api';
import type { CreateAccountRequest, LoginRequest, User } from './api/types';

type AuthStatus = 'loading' | 'ready' | 'error';

interface AuthContextValue {
  user: User | null;
  status: AuthStatus;
  error: string | null;
  login: (request: LoginRequest) => Promise<void>;
  createAccount: (request: CreateAccountRequest) => Promise<void>;
  logout: () => Promise<void>;
  clearError: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setStatus('loading');
    setError(null);
    api.getCurrentUser()
      .then(currentUser => {
        if (!active) return;
        setUser(currentUser);
        setStatus('ready');
      })
      .catch((cause: unknown) => {
        if (!active) return;
        setError(cause instanceof Error ? cause.message : 'Unable to load the current user.');
        setStatus('error');
      });
    return () => { active = false; };
  }, []);

  async function login(request: LoginRequest): Promise<void> {
    setStatus('loading');
    setError(null);
    try {
      setUser(await api.login(request));
      setStatus('ready');
    } catch (cause) {
      setStatus('ready');
      throw cause;
    }
  }

  async function createAccount(request: CreateAccountRequest): Promise<void> {
    setStatus('loading');
    setError(null);
    try {
      setUser(await api.createAccount(request));
      setStatus('ready');
    } catch (cause) {
      setStatus('ready');
      throw cause;
    }
  }

  async function logout(): Promise<void> {
    await api.logout();
    setUser(null);
    setStatus('ready');
  }

  return (
    <AuthContext.Provider value={{
      user,
      status,
      error,
      login,
      createAccount,
      logout,
      clearError: () => setError(null),
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used within AuthProvider.');
  return value;
}