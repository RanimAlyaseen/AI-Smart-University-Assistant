import { useEffect, useState, type ReactNode } from 'react';
import { ar, en } from './strings';
import { I18nCtx, type Lang } from './useT';

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(() => {
    try { return (localStorage.getItem('sua_lang') as Lang) || 'en'; } catch { return 'en'; }
  });
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    try { localStorage.setItem('sua_lang', lang); } catch { /* ignore */ }
  }, [lang]);
  return <I18nCtx.Provider value={{ t: lang === 'ar' ? ar : en, lang, toggle: () => setLang(l => (l === 'en' ? 'ar' : 'en')) }}>{children}</I18nCtx.Provider>;
}
