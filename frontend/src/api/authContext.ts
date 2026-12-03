import { createContext, useContext } from 'react';
import type { S } from './client';

export type AuthState = { status: 'checking' } | { status: 'anon'; expired?: boolean } | { status: 'signed_in'; session: S['SessionInfo'] };
export type AuthApi = { auth: AuthState; login: (email: string, password: string) => Promise<void>; logout: () => Promise<void> };
export const AuthCtx = createContext<AuthApi>(null!);
export const useAuth = () => useContext(AuthCtx);
