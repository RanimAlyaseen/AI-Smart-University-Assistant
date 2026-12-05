import { createContext, useContext } from 'react';
import { en, type Strings } from './strings';

export type Lang = 'en' | 'ar';
export const I18nCtx = createContext<{ t: Strings; lang: Lang; toggle: () => void }>({ t: en, lang: 'en', toggle: () => {} });
export const useT = () => useContext(I18nCtx);

/** Pick a feature's copy (features/<area>/copy.ts) in the current UI language. */
export function useCopy<T>(copy: { en: T; ar: T }): T {
  return copy[useT().lang];
}
