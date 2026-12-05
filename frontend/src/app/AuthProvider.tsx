import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { api, call, setCsrfToken, setUnauthenticatedHandler, type S } from '../api/client';
import { AuthCtx, type AuthState } from '../api/authContext';


export function AuthProvider({ children }: { children: ReactNode }) {
  const [auth, setAuth] = useState<AuthState>({ status: 'checking' });
  const accept = (s: S['SessionInfo']) => { setCsrfToken(s.csrf_token); setAuth({ status: 'signed_in', session: s }); };

  useEffect(() => {
    setUnauthenticatedHandler(() => { setCsrfToken(null); setAuth({ status: 'anon', expired: true }); });
    call(api.GET('/auth/session')).then(r => accept(r.data)).catch(() => setAuth({ status: 'anon' }));
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const r = await call(api.POST('/auth/login', { body: { email, password } }));
    accept(r.data);
  }, []);
  const logout = useCallback(async () => {
    try { await api.POST('/auth/logout'); } finally { setCsrfToken(null); setAuth({ status: 'anon' }); }
  }, []);

  return <AuthCtx.Provider value={{ auth, login, logout }}>{children}</AuthCtx.Provider>;
}
