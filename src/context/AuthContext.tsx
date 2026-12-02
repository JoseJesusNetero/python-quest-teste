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
  /** true when the server confirmed the account right away (local auto-confirm mode) */
  auto_confirmed?: boolean;
};

export type XpResult = { profile: Profile; awarded: boolean };

type AuthContextValue = {
  session: string | null;
  user: ApiUser | null;
  profile: Profile | null;
  loading: boolean;
  profileLoading: boolean;
  linkError: string | null;
  clearLinkError: () => void;
  refreshProfile: () => Promise<void>;
  /** Sends the XP to the API and updates the shared state right away (optimistic, then confirmed by the server). */
  addXp: (amount: number, source?: string) => Promise<XpResult>;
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

const XP_PER_LEVEL = 500;

const toProfile = (u: ApiUser): Profile => ({
  id: u.id,
  username: u.username,
  xp: u.xp,
  stars: u.stars,
  level: u.level,
});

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
    async (data) => {
      const res = await api<RegisterResult & { token?: string; user?: ApiUser }>('/register', {
        body: { ...data, redirect_to: redirectTo() },
      });
      // Local auto-confirm mode: the account is ready, start the session immediately
      if (res.auto_confirmed && res.token && res.user) await startSession(res.token, res.user);
      return res;
    },
    [startSession]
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
    async (amount: number, source?: string): Promise<XpResult> => {
      if (!session) throw new ApiError('unauthorized', 'Sessão expirada. Entre novamente.', 401);

      // 1) Optimistic: the counters (home + profile) move immediately
      const snapshot: { user: ApiUser | null } = { user: null };
      setUser((prev) => {
        snapshot.user = prev;
        if (!prev) return prev;
        const xp = prev.xp + amount;
        return { ...prev, xp, stars: prev.stars + 1, level: Math.floor(xp / XP_PER_LEVEL) + 1 };
      });

      try {
        // 2) The API persists it in the database and answers with the real profile
        const res = await api<{ user: ApiUser; awarded?: boolean }>('/xp', {
          body: { amount, source },
          token: session,
        });
        setUser(res.user); // 3) the server value wins (also undoes the optimistic bump if already awarded)
        return { profile: toProfile(res.user), awarded: res.awarded !== false };
      } catch (e) {
        setUser(snapshot.user); // roll back, nothing was saved
        throw e;
      }
    },
    [session]
  );

  const profile: Profile | null = user ? toProfile(user) : null;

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
