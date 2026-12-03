import { useState, type FormEvent, type ReactNode } from 'react';
import type { ApiError } from '../api/client';
import { FormErrorCtx } from './formError';

/** Form that disables its controls only while the submit is in flight (Guidelines §7). */
export function AsyncForm({ onSubmit, className, children, error = null }: { onSubmit: (e: FormEvent<HTMLFormElement>) => unknown; className?: string; children: ReactNode; error?: ApiError | null }) {
  const [pending, setPending] = useState(false);
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (pending) return;
    setPending(true);
    try { await onSubmit(e); } finally { setPending(false); }
  };
  return (
    <form onSubmit={e => void submit(e)} className={className} aria-busy={pending}>
      <FormErrorCtx.Provider value={error}><fieldset disabled={pending} className="contents">{children}</fieldset></FormErrorCtx.Provider>
    </form>
  );
}
