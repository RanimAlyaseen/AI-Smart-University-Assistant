import { useCallback, useRef, useState, type ReactNode } from 'react';
import { useT } from '../i18n/useT';
import { Button } from './ui';

/**
 * Destructive actions are confirmed in a dialog that names what will be deleted (Guidelines §7).
 * Native <dialog>.showModal(): focus is trapped, Escape closes, focus returns to the trigger.
 */
export function useConfirm(): [(what: string) => Promise<boolean>, ReactNode] {
  const { t } = useT();
  const ref = useRef<HTMLDialogElement>(null);
  const resolver = useRef<(v: boolean) => void>(() => {});
  const [what, setWhat] = useState('');
  const confirm = useCallback((w: string) => {
    setWhat(w);
    ref.current?.showModal();
    return new Promise<boolean>(res => { resolver.current = res; });
  }, []);
  const close = (v: boolean) => { ref.current?.close(); resolver.current(v); };
  const dialog = (
    <dialog ref={ref} aria-labelledby="confirm-title" onCancel={() => resolver.current(false)}
      className="w-[min(90vw,420px)] rounded-card border border-line p-3 text-text backdrop:bg-primaryDark/40">
      <h2 id="confirm-title" className="text-base">{t.confirmDelete}</h2>
      <p className="mt-1 text-sm text-muted">{t.confirmDeleteBody} <strong className="text-text">{what}</strong></p>
      <div className="mt-3 flex justify-end gap-1">
        <Button variant="ghost" autoFocus onClick={() => close(false)}>{t.cancel}</Button>
        <Button variant="danger" onClick={() => close(true)}>{t.confirm}</Button>
      </div>
    </dialog>
  );
  return [confirm, dialog];
}
