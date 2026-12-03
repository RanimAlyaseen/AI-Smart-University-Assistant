import { useEffect, useState } from 'react';
import { onSaved } from '../api/client';
import { useT } from '../i18n/useT';

/** Inline success confirmation for saves, announced politely to screen readers (Guidelines §5, §8). */
export function SaveToast() {
  const { t } = useT();
  const [shown, setShown] = useState(0);
  useEffect(() => onSaved(() => setShown(n => n + 1)), []);
  useEffect(() => {
    if (!shown) return;
    const h = setTimeout(() => setShown(0), 2500);
    return () => clearTimeout(h);
  }, [shown]);
  return (
    <div aria-live="polite" role="status" className="pointer-events-none fixed bottom-2 start-1/2 z-40 -translate-x-1/2 rtl:translate-x-1/2">
      {shown > 0 && <p className="rounded-btn bg-success px-2 py-1 text-sm font-semibold text-white shadow-lg">✓ {t.saved}</p>}
    </div>
  );
}
