import type { S } from '../api/client';
import { useT } from '../i18n/useT';
import { StatusBadge } from './StatusBadge';

/** Display-only: every number comes from the API (`display`, `weighted_points`, …). No client-side GPA arithmetic. */
export function GpaFigure({ g, compact }: { g: S['GpaResult']; compact?: boolean }) {
  const { t } = useT();
  if (g.status === 'available' && g.gpa) {
    return (
      <div className="flex flex-wrap items-baseline gap-1">
        <span className="text-2xl font-extrabold text-primaryDark">{g.gpa.display}</span>
        <StatusBadge tone="success">{t.b_available}</StatusBadge>
        {g.provisional_policies.length > 0 && <StatusBadge tone="warning">{t.b_provisional}: {g.provisional_policies.join(', ')}</StatusBadge>}
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-1">
      <div className="flex flex-wrap items-center gap-1">
        <span className="text-xl font-bold text-muted">—</span>
        <StatusBadge tone="error">{t.gpaUnavailable}</StatusBadge>
      </div>
      {!compact && <ul className="list-disc ps-3 text-sm text-error">{g.unavailable_reasons.map(r => <li key={r}><code>{r}</code></li>)}</ul>}
      {compact && <p className="text-xs text-error">{g.unavailable_reasons.join(', ')}</p>}
      {g.partial_estimate && (
        <div className="rounded-btn border border-warning/30 bg-warningBg p-1">
          <StatusBadge tone="warning">{t.b_partial}</StatusBadge>
          <span className="ms-1 text-base font-bold text-warning">{g.partial_estimate.estimate.display}</span>
          <p className="text-xs text-warning">{g.partial_estimate.warning}</p>
        </div>
      )}
    </div>
  );
}
