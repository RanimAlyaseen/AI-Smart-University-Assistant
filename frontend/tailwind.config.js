/** Design tokens — UI Design Tokens & Component Specs (Ghina). Do not add ad-hoc colours. */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    colors: {
      transparent: 'transparent',
      current: 'currentColor',
      primary: '#0B6B66',
      primaryDark: '#073B3A',
      soft: '#E7F5F3',
      text: '#1E2A2F',
      muted: '#5A6B6A',
      white: '#FFFFFF',
      bg: '#F8FAFC',
      line: '#E2E8F0',
      success: '#2F7A3E',
      warning: '#7A4A00',
      warningBg: '#FFF1D6',
      error: '#B72F3E',
      errorBg: '#FDF2F2',
      info: '#245B9F',
      infoBg: '#EFF6FF',
      unresolved: '#4F5B6E',
    },
    fontSize: { xs: ['12px', '18px'], sm: ['14px', '20px'], base: ['16px', '24px'], xl: ['24px', '32px'], '2xl': ['32px', '40px'], '3xl': ['40px', '48px'] },
    borderRadius: { none: '0', btn: '8px', card: '12px', full: '9999px' },
    spacing: { 0: '0', 1: '8px', 2: '16px', 3: '24px', 4: '32px', 5: '40px', 6: '48px', 8: '64px', 10: '80px', 30: '240px' },
    extend: {
      fontFamily: {
        en: ['Inter', 'system-ui', 'sans-serif'],
        arHead: ['Cairo', 'sans-serif'],
        arBody: ['Almarai', 'sans-serif'],
      },
      backgroundImage: {
        hatch: 'repeating-linear-gradient(135deg, rgba(79,91,110,.18) 0 4px, transparent 4px 8px)',
      },
    },
  },
  plugins: [],
};
