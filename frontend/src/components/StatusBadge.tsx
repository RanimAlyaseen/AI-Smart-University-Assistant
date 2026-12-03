import type { ReactNode } from 'react';

/** Spec §3 Status Badges. Every badge carries a text label, never colour alone. */
export type Tone = 'success' | 'warning' | 'error' | 'unresolved' | 'info' | 'neutral';
const tones: Record<Tone, string> = {
  success: 'text-white bg-success',
  warning: 'text-warning bg-warningBg border border-warning/30',
  error: 'text-error bg-errorBg border border-error/30',
  unresolved: 'text-white bg-unresolved bg-hatch',
  info: 'text-info bg-infoBg',
  neutral: 'text-muted bg-bg border border-line',
};
const icons: Partial<Record<Tone, string>> = { success: '✓', warning: '~', error: '!', unresolved: '?' };

export function StatusBadge({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-btn px-1 py-0 text-xs font-semibold ${tones[tone]}`}
      style={tone === 'unresolved' ? { backgroundImage: 'repeating-linear-gradient(135deg, rgba(0,0,0,.22) 0 4px, transparent 4px 8px)' } : undefined}>
      {icons[tone] && <span aria-hidden>{icons[tone]}</span>}
      {children}
    </span>
  );
}
