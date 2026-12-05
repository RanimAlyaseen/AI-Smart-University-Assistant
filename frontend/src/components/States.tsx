import { useEffect, useRef, type ReactNode } from 'react';
import { ApiError } from '../api/client';
import { useT } from '../i18n/useT';
import type { ResourceState } from '../api/useResource';
import { Button } from './ui';
import { Banner } from './Banner';
import { problemMessage } from '../lib/problems';

/** Spec §3 Screen States 1–4 — applied on every screen. */
export function Loading({ label }: { label?: string }) {
  const { t } = useT();
  return <div role="status" className="flex items-center gap-1 p-3 text-sm text-muted"><span className="spinner" aria-hidden />{label ?? t.loading}</div>;
}

export function Empty({ message, cta }: { message: string; cta?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-card border border-line bg-white p-4 text-center">
      <span aria-hidden className="flex h-5 w-5 items-center justify-center rounded-full bg-infoBg text-base font-bold text-info">i</span>
      <p className="text-sm text-muted">{message}</p>
      {cta}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: ApiError; onRetry?: () => void }) {
  const { t } = useT();
  return (
    <div role="alert" className="rounded-card bg-errorBg p-3">
      <p className="flex items-center gap-1 text-base font-bold text-error"><span aria-hidden className="flex h-3 w-3 items-center justify-center rounded-full bg-error text-xs text-white">!</span>{t.errorTitle}</p>
      <p className="mt-1 text-sm text-error">{problemMessage(error, t)}{error.problem?.code ? ` (${error.problem.code})` : ''}</p>
      {error.problem?.trace_id && <p className="text-xs text-error">trace: {error.problem.trace_id}</p>}
      {onRetry && <Button className="mt-2" variant="danger" onClick={onRetry}>{t.retry}</Button>}
    </div>
  );
}

export function StaleBanner({ onReload }: { onReload: () => void }) {
  const { t } = useT();
  return <Banner tone="info" role="alert" title={t.staleTitle} action={<Button onClick={onReload}>{t.reload}</Button>}>{t.staleBody}</Banner>;
}

/** Wrap a resource: Loading / Error / Stale banner / content (content decides Empty). */
export function Screen<T>({ res, stale, reload, children }: { res: ResourceState<T>; stale?: boolean; reload: () => void; children: (d: T, etag: string | null) => ReactNode }) {
  if (res.kind === 'loading') return <Loading />;
  if (res.kind === 'error') return <ErrorState error={res.error} onRetry={reload} />;
  return <>{stale && <StaleBanner onReload={reload} />}{children(res.data, res.etag)}</>;
}

/** Inline error for a failed action (form submit etc.). */
/** Error summary for a failed action: receives focus so keyboard and screen-reader users land on it (Guidelines §7). */
export function ActionError({ error }: { error: ApiError | null }) {
  const { t } = useT();
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { if (error) ref.current?.focus(); }, [error]);
  if (!error) return null;
  return (
    <div ref={ref} tabIndex={-1} role="alert" aria-label={t.errorSummary} className="rounded-btn bg-errorBg p-1 text-sm text-error">
      <strong>! {problemMessage(error, t)}</strong>
      {error.fieldErrors.length > 0 && <ul className="list-disc ps-3">{error.fieldErrors.map((f, i) => <li key={i}>{f.field}: {f.message}</li>)}</ul>}
    </div>
  );
}
