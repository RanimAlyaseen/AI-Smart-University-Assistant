import { useState, type FormEvent } from 'react';
import { ApiError } from '../../api/client';
import { useAuth } from '../../api/authContext';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { AsyncForm } from '../../components/AsyncForm';
import { Banner } from '../../components/Banner';
import { Button, Field, Input } from '../../components/ui';
import { SyntheticBanner } from '../../components/Notices';

export default function Login() {
  const { t, toggle } = useT();
  const tc = useCopy(copy);
  const { login, auth } = useAuth();
  const expired = auth.status === 'anon' && auth.expired;
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true); setMsg(null);
    try { await login(email, password); } catch (err) {
      const s = err instanceof ApiError ? err.status : 0;
      // 401 is identical for every failure (never reveal whether an account exists).
      setMsg(s === 429 ? t.loginRate : s === 403 ? t.loginOrigin : s === 0 ? t.errorNetwork : t.loginInvalid);
    } finally { setBusy(false); }
  };

  return (
    <div className="min-h-screen bg-bg">
      <SyntheticBanner />
      <div className="flex justify-end p-2"><button className="text-sm font-semibold text-primary" onClick={toggle}>{t.language}</button></div>
      <AsyncForm onSubmit={submit} className="mx-auto mt-6 flex w-full max-w-[400px] flex-col gap-2 rounded-card border border-line bg-white p-4">
        <h1 className="text-xl text-primaryDark">{t.appName}</h1>
        <h2 className="text-base text-muted">{tc.loginTitle}</h2>
        <Field label={tc.email} name="email"><Input type="email" required autoComplete="username" value={email} onChange={e => setEmail(e.target.value)} /></Field>
        <Field label={tc.password} name="password"><Input type="password" required minLength={10} autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} /></Field>
        {expired && !msg && <Banner tone="info" title={t.p_sessionEnded} />}
        {msg && <p role="alert" className="rounded-btn bg-errorBg p-1 text-sm font-semibold text-error">! {msg}</p>}
        <Button type="submit" disabled={busy}>{busy ? t.loading : tc.signIn}</Button>
      </AsyncForm>
    </div>
  );
}
