import type { ReactNode } from 'react';

/**
 * The one Banner for the status vocabulary (Guidelines §3, Brief §6): degraded assistant, synthetic data,
 * stale plan, 412 changed-in-another-tab, session ended, affected plans. Icon + text, never colour alone.
 */
export type BannerTone = 'info' | 'warning' | 'error' | 'unresolved';
const tones: Record<BannerTone, { box: string; text: string; icon: string }> = {
  info: { box: 'border-info/30 bg-infoBg', text: 'text-info', icon: 'ⓘ' },
  warning: { box: 'border-warning/30 bg-warningBg', text: 'text-warning', icon: '⚠' },
  error: { box: 'border-error/30 bg-errorBg', text: 'text-error', icon: '!' },
  unresolved: { box: 'border-unresolved/30 bg-white bg-hatch', text: 'text-unresolved', icon: '?' },
};

export function Banner({ tone, title, children, action, role = 'status' }: { tone: BannerTone; title: ReactNode; children?: ReactNode; action?: ReactNode; role?: 'status' | 'alert' }) {
  const c = tones[tone];
  return (
    <div role={role} className={`mb-2 flex flex-wrap items-center justify-between gap-2 rounded-card border p-2 ${c.box}`}>
      <div className={c.text}>
        <p className="text-sm font-semibold"><span aria-hidden>{c.icon} </span>{title}</p>
        {children && <div className="text-xs">{children}</div>}
      </div>
      {action}
    </div>
  );
}
