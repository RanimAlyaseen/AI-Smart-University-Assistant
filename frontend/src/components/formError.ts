import { createContext, useContext } from 'react';
import type { ApiError } from '../api/client';

/** The failed submit's problem, so each Field can show its own `errors[]` entry. */
export const FormErrorCtx = createContext<ApiError | null>(null);
export const useFormError = () => useContext(FormErrorCtx);
