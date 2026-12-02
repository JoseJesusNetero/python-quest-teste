import * as Linking from 'expo-linking';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { api, ApiError, tokenStore, type ApiUser } from '@/lib/api';

export type Profile = {
  id: number;
  username: string;
  xp: number;
  stars: number;
  level: number;
};

export type RegisterResult = {
  email: string;
  email_sent: boolean;
  dev_confirm_url?: string;
  dev_token?: string;
};

type AuthContextValue = {
  session: string | null;
  user: ApiUser | null;
  profile: Profile | null;
  loading: boolean;
  profileLoading: boolean;
  linkError: string | null;
  clearLinkError: () => void;
  refreshProfile: () => Promise<void>;
  addXp: (amount: number) => Promise<Profile | null>;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (data: {
    username: string;
    email: string;
    password: string;
    confirm_password: string;
  }) => Promise<RegisterResult>;
  resend: (email: string) => Promise<RegisterResult>;
  confirmToken: (token: string) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const redirectTo = () => Linking.createURL('/auth/callback');

function tokenFromUrl(url: string | null): string | null {
  if (!url || !/auth\/callback/.test(url)) return null;
  const m = url.match(/[?&]token=([^&#]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<string | null>(null);
  const [user, setUser] = useState<ApiUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [linkError, setLinkError] = useState<string | null>(null);

  const clearLinkError = useCallback(() => setLinkError(null), []);

  const startSession = useCallback(async (token: string, u: ApiUser) => {
    await tokenStore.set(token);
    setUser(u);
    setSession(token);
  }, []);

  // Restore a saved session on launch
  useEffect(() => {
    let active = true;
    (async () => {
      const token = await tokenStore.get();
      if (token) {
        try {
          const { user: u } = await api<{ user: ApiUser }>('/me', { token });
          if (active) {
            setUser(u);
            setSession(token);
          }
        } catch (e) {
          if (e instanceof ApiError && e.status === 401) await tokenStore.clear();
        }
      }
      if (active) setLoading(false);
    })();
    return () => {
      active = false;
    };
  }, []);

  const confirmToken = useCallback(
    async (token: string) => {
      const res = await api<{ token: string; user: ApiUser }>('/confirm', { body: { token } });
      await startSession(res.token, res.user); // automatic login
    },
    [startSession]
  );

  // Confirmation link (web URL or deep link): confirm and log in automatically
  useEffect(() => {
    let active = true;
    const run = async (url: string | null) => {
      const token = tokenFromUrl(url);
      if (!token) return;
      try {
        await confirmToken(token);
      } catch (e) {
        if (active) setLinkError(e instanceof Error ? e.message : 'Não foi possível confirmar o e-mail.');
      }
    };
    Linking.getInitialURL().then(run);
    const sub = Linking.addEventListener('url', (e) => run(e.url));
    return () => {
      active = false;
      sub.remove();
    };
  }, [confirmToken]);

  const signIn = useCallback(
    async (email: string, password: string) => {
      const res = await api<{ token: string; user: ApiUser }>('/login', { body: { email, password } });
      await startSession(res.token, res.user);
    },
    [startSession]
  );

  const signUp = useCallback<AuthContextValue['signUp']>(
    (data) => api<RegisterResult>('/register', { body: { ...data, redirect_to: redirectTo() } }),
    []
  );

  const resend = useCallback(
    (email: string) => api<RegisterResult>('/resend', { body: { email, redirect_to: redirectTo() } }),
    []
  );

  const signOut = useCallback(async () => {
    const token = session;
    await tokenStore.clear();
    setSession(null);
    setUser(null);
    if (token) api('/logout', { method: 'POST', body: {}, token }).catch(() => {});
  }, [session]);

  const refreshProfile = useCallback(async () => {
    if (!session) return;
    try {
      const { user: u } = await api<{ user: ApiUser }>('/me', { token: session });
      setUser(u);
    } catch {
      /* keep the cached profile */
    }
  }, [session]);

  const addXp = useCallback(
    async (amount: number) => {
      const { user: u } = await api<{ user: ApiUser }>('/xp', { body: { amount }, token: session });
      setUser(u);
      return u;
    },
    [session]
  );

  const profile: Profile | null = user
    ? { id: user.id, username: user.username, xp: user.xp, stars: user.stars, level: user.level }
    : null;

  const value = useMemo(
    () => ({
      session,
      user,
      profile,
      loading,
      profileLoading: false,
      linkError,
      clearLinkError,
      refreshProfile,
      addXp,
      signIn,
      signUp,
      resend,
      confirmToken,
      signOut,
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [session, user, loading, linkError, clearLinkError, refreshProfile, addXp, signIn, signUp, resend, confirmToken, signOut]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
