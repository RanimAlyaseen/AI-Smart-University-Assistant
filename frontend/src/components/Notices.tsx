import type { S } from '../api/client';
import { useMarkSynthetic } from './synthetic';

import { useT } from '../i18n/useT';
import { StatusBadge } from './StatusBadge';

export function AdvisoryNotice({ advisory }: { advisory?: S['Advisory'] | null }) {
  const { t } = useT();
  if (!advisory) return null;
  return <p className="mt-2 rounded-btn bg-infoBg p-1 text-xs text-info"><strong>{t.advisory}:</strong> {advisory.notice}</p>;
}

export function RefStamp({ label, stamp }: { label: string; stamp?: S['ReferenceStamp'] | null }) {
  useMarkSynthetic(stamp?.is_synthetic);
  if (!stamp) return null;
  return (
    <span className="inline-flex flex-wrap items-center gap-1 text-xs text-muted">
      {label}: <code>{stamp.reference_key}</code> · {stamp.version_label} · {stamp.status}
      {stamp.is_synthetic && <StatusBadge tone="warning">SYNTHETIC</StatusBadge>}
    </span>
  );
}

export function SyntheticBanner() {
  const { t } = useT();
  return <div className="bg-warningBg px-2 py-1 text-center text-xs font-semibold text-warning">⚠ {t.syntheticBanner}</div>;
}

/** Marks synthetic data seen without rendering anything (e.g. synthetic period dates). */
export function SyntheticMark({ flag }: { flag?: boolean }) { useMarkSynthetic(flag); return null; }
