import createClient, { type Middleware } from 'openapi-fetch';
import type { components, paths } from './schema';

export type S = components['schemas'];
export type Problem = S['Problem'];

/** CSRF token: the readable `sua_csrf` cookie, or the token returned by login/session (Blueprint §8). */
let csrfToken: string | null = null;
export const setCsrfToken = (t: string | null) => { csrfToken = t; };
function readCsrf(): string | null {
  const m = document.cookie.match(/(?:^|;\s*)sua_csrf=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : csrfToken;
}

/** Dev only: mock example selection via `Prefer: example=<name>` (Blueprint §8.2). Keyed by operation path. */
const mockExamples = new Map<string, string>();
export const setMockExample = (path: string, name: string | null) => {
  if (name) mockExamples.set(path, name); else mockExamples.delete(path);
};
export const getMockExample = (path: string) => mockExamples.get(path) ?? null;

let onUnauthenticated: () => void = () => {};
export const setUnauthenticatedHandler = (fn: () => void) => { onUnauthenticated = fn; };

const UNSAFE = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

/** Stale Tab (spec §3.4): every successful write is announced to the other open tabs, which then show the reload banner. */
const channel: BroadcastChannel | null = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel('sua-writes') : null;
const savedTarget = new EventTarget();
/** A successful write in THIS tab (drives the inline "Saved" confirmation). */
export function onSaved(fn: () => void): () => void {
  savedTarget.addEventListener('saved', fn);
  return () => savedTarget.removeEventListener('saved', fn);
}

export function onOtherTabWrite(fn: () => void): () => void {
  if (!channel) return () => {};
  const h = () => fn();
  channel.addEventListener('message', h);
  return () => channel.removeEventListener('message', h);
}

/** Body text of unsafe requests, so a 403 CSRF_FAILED can be retried once with a fresh token. */
const sentBodies = new WeakMap<Request, string | null>();

const middleware: Middleware = {
  async onRequest({ request, schemaPath }) {
    if (UNSAFE.has(request.method) && !request.url.endsWith('/auth/login')) {
      // Materialise the JSON body once (no stream tee), so it can be re-sent on a CSRF retry.
      const body = request.body ? await request.text() : null;
      request = new Request(request, { body });
      sentBodies.set(request, body);
    }
    if (UNSAFE.has(request.method) && !request.url.endsWith('/auth/login')) {
      const t = readCsrf();
      if (t) request.headers.set('X-CSRF-Token', t);
    }
    if (import.meta.env.DEV) {
      const ex = mockExamples.get(schemaPath);
      if (ex) request.headers.set('Prefer', `example=${ex}`);
    }
    return request;
  },
  async onResponse({ response, request }) {
    // 403 CSRF_FAILED / ORIGIN_REJECTED: refetch the session once and retry once (Guidelines §4).
    if (response.status === 403 && sentBodies.has(request)) {
      const code = (await response.clone().json().catch(() => null))?.code;
      if (code === 'CSRF_FAILED' || code === 'ORIGIN_REJECTED') {
        const s = await fetch(request.url.replace(/\/api\/v1\/.*$/, '/api/v1/auth/session'), { credentials: 'include' });
        if (s.ok) {
          setCsrfToken((await s.json()).csrf_token);
          const headers = new Headers(request.headers);
          const t = readCsrf();
          if (t) headers.set('X-CSRF-Token', t);
          return fetch(request.url, { method: request.method, headers, body: sentBodies.get(request), credentials: 'include' });
        }
      }
    }
    if (UNSAFE.has(request.method) && response.ok && !/\/auth\/|\/assistant\/|\/validate$/.test(request.url)) {
      channel?.postMessage({ at: Date.now() }); // other tabs show the Stale Tab banner
      savedTarget.dispatchEvent(new Event('saved')); // this tab shows the inline "Saved" confirmation
    }
    // 428 means the frontend forgot If-Match: a defect, so make it loud in development (Guidelines §4).
    if (response.status === 428 && import.meta.env.DEV) console.warn('[SUA] 428 Precondition Required — missing If-Match on', request.method, request.url);
    if (response.status === 401 && !request.url.endsWith('/auth/login') && !request.url.endsWith('/auth/session')) onUnauthenticated();
    return response;
  },
};

export const api = createClient<paths>({ baseUrl: '/api/v1', credentials: 'include' });
api.use(middleware);

/** A failed call, carrying the RFC 9457 problem body when present. */
export class ApiError extends Error {
  status: number;
  problem: Partial<Problem> | null;
  constructor(status: number, problem: Partial<Problem> | null) {
    super(problem?.title ?? `HTTP ${status}`);
    this.status = status;
    this.problem = problem;
  }
  get isStale() { return this.status === 412; }
  get fieldErrors() { return this.problem?.errors ?? []; }
  /** Server error for one field (`errors[].field` may be a path such as `first_attempt.ects`). */
  fieldError(name: string): string | undefined {
    return this.fieldErrors.find(f => f.field === name || f.field.endsWith(`.${name}`))?.message;
  }
}

type Res<T> = { data?: T; error?: unknown; response: Response };

/** Unwrap an openapi-fetch result: returns data + strong ETag, or throws ApiError. */
export async function call<T>(p: Promise<Res<T>>): Promise<{ data: T; etag: string | null }> {
  let r: Res<T>;
  try { r = await p; } catch { throw new ApiError(0, { title: 'Network error', code: 'INTERNAL_ERROR' }); }
  if (!r.response.ok) throw new ApiError(r.response.status, (r.error as Partial<Problem>) ?? null);
  return { data: r.data as T, etag: r.response.headers.get('ETag') };
}

/** Strong ETag for If-Match: prefer the header, else the resource's row_version (contract: ETag = "<row_version>"). */
export const ifMatch = (etag: string | null | undefined, rowVersion?: number) =>
  etag ?? (rowVersion ? `"${rowVersion}"` : '"1"');
