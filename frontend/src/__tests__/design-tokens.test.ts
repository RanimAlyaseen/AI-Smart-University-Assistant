import { describe, expect, it } from 'vitest';
import config from '../../tailwind.config.js';

/** "UI Design Tokens & Component Specs": the Tailwind theme must contain exactly these values. */
const spec = {
  primary: '#0B6B66', primaryDark: '#073B3A', soft: '#E7F5F3', text: '#1E2A2F', muted: '#5A6B6A', white: '#FFFFFF',
  bg: '#F8FAFC', line: '#E2E8F0', success: '#2F7A3E', warning: '#7A4A00', warningBg: '#FFF1D6', error: '#B72F3E',
  errorBg: '#FDF2F2', info: '#245B9F', infoBg: '#EFF6FF', unresolved: '#4F5B6E',
};

function luminance(hex: string) {
  const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(v => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
const contrast = (a: string, b: string) => { const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

describe('design tokens', () => {
  it('colour tokens match the spec exactly', () => {
    for (const [k, v] of Object.entries(spec)) expect(config.theme.colors[k as keyof typeof spec]).toBe(v);
  });
  it('font sizes are only 12/14/16/24/32/40 px', () => {
    const sizes = Object.values(config.theme.fontSize).map(v => (v as string[])[0]).sort();
    expect(sizes).toEqual(['12px', '14px', '16px', '24px', '32px', '40px'].sort());
  });
  it('spacing is on the 8 px grid', () => {
    for (const v of Object.values(config.theme.spacing) as string[]) {
      if (v === '0') continue;
      expect(parseInt(v, 10) % 8, `spacing ${v}`).toBe(0);
    }
  });
  it('radius: 12 px cards, 8 px buttons/badges', () => {
    expect(config.theme.borderRadius.card).toBe('12px');
    expect(config.theme.borderRadius.btn).toBe('8px');
  });
  it.each([
    ['warning on warningBg', spec.warning, spec.warningBg], ['error on errorBg', spec.error, spec.errorBg],
    ['info on infoBg', spec.info, spec.infoBg], ['white on success', spec.white, spec.success],
    ['white on unresolved', spec.white, spec.unresolved], ['muted on white', spec.muted, spec.white],
    ['primary on soft', spec.primary, spec.soft], ['white on primary', spec.white, spec.primary], ['text on bg', spec.text, spec.bg],
  ])('WCAG AA contrast >= 4.5:1 — %s', (_n, fg, bg) => {
    expect(contrast(fg, bg)).toBeGreaterThanOrEqual(4.5);
  });
});
