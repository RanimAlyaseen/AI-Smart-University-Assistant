import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, ApiError, call, ifMatch, setCsrfToken } from '../api/client';

/** API client behaviour against a stubbed fetch: CSRF header, If-Match, problem parsing, 412. */
type Seen = { method: string; url: string; headers: Headers };
function stubFetch(respond: (r: Request) => Response) {
  const seen: Seen[] = [];
  vi.stubGlobal('fetch', vi.fn(async (input: Request | string, init?: RequestInit) => {
    const r = input instanceof Request ? input : new Request(input, init);
    seen.push({ method: r.method, url: r.url, headers: r.headers });
    return respond(r);
  }));
  return seen;
}
const json = (status: number, body: unknown, headers: Record<string, string> = {}) =>
  status === 204 ? new Response(null, { status }) : new Response(JSON.stringify(body), { status, headers: { 'content-type': status >= 400 ? 'application/problem+json' : 'application/json', ...headers } });

/** Per-request options: openapi-fetch keeps the fetch it captured at creation, so pass the stub explicitly. */
const o = () => ({ baseUrl: 'http://x/api/v1', fetch: globalThis.fetch });

vi.stubGlobal('document', { cookie: '' });
afterEach(() => { vi.unstubAllGlobals(); vi.stubGlobal('document', { cookie: '' }); setCsrfToken(null); });

describe('api client', () => {
  it('sends X-CSRF-Token on unsafe requests but not on GET or login', async () => {
    setCsrfToken('tok-123');
    const seen = stubFetch(() => json(204, {}));
    await api.GET('/me/profile', { ...o() });
    await api.POST('/auth/login', { ...o(), body: { email: 'a@b.test', password: 'xxxxxxxxxx' } });
    await api.POST('/auth/logout', { ...o() });
    expect(seen[0].headers.get('X-CSRF-Token')).toBeNull();
    expect(seen[1].headers.get('X-CSRF-Token')).toBeNull();
    expect(seen[2].headers.get('X-CSRF-Token')).toBe('tok-123');
  });
  it('sends If-Match on edits and returns the strong ETag', async () => {
    setCsrfToken('t');
    const seen = stubFetch(() => json(200, { row_version: 8 }, { ETag: '"8"' }));
    const r = await call(api.PATCH('/me/profile', { ...o(), params: { header: { 'If-Match': ifMatch(null, 7) } }, body: { display_name: 'x' } }));
    expect(seen[0].headers.get('If-Match')).toBe('"7"');
    expect(r.etag).toBe('"8"');
  });
  it('parses problem+json into a typed ApiError; 412 is stale', async () => {
    stubFetch(() => json(412, { type: 'x', title: 'Stale', status: 412, code: 'PRECONDITION_FAILED', trace_id: 'tr-1' }));
    const err = await call(api.PATCH('/me/profile', { ...o(), params: { header: { 'If-Match': '"1"' } }, body: {} })).catch(e => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.isStale).toBe(true);
    expect(err.problem.code).toBe('PRECONDITION_FAILED');
    expect(err.problem.trace_id).toBe('tr-1');
  });
  it('maps 422 errors[] to fields', async () => {
    stubFetch(() => json(422, { type: 'x', title: 'Invalid', status: 422, code: 'VALIDATION_FAILED', errors: [{ field: 'first_attempt.ects', message: 'must be ≤ 60', code: 'max' }] }));
    const err: ApiError = await call(api.POST('/me/course-records', { ...o(), body: { course_code: 'X', course_title: 'Y', entry_source: 'manual' } })).catch(e => e);
    expect(err.fieldError('ects')).toBe('must be ≤ 60');
  });
  it('403 CSRF_FAILED: refetches the session once and retries once with the new token', async () => {
    setCsrfToken('old');
    let calls = 0;
    const seen = stubFetch(r => {
      calls++;
      if (r.url.endsWith('/auth/session')) return json(200, { csrf_token: 'fresh', user: {} });
      return calls === 1 ? json(403, { type: 'x', title: 'CSRF', status: 403, code: 'CSRF_FAILED' }) : json(204, {});
    });
    const r = await api.POST('/auth/logout', { ...o() });
    expect(r.response.status).toBe(204);
    expect(seen.map(s => s.url.replace('http://x', ''))).toEqual(['/api/v1/auth/logout', '/api/v1/auth/session', '/api/v1/auth/logout']);
    expect(seen[2].headers.get('X-CSRF-Token')).toBe('fresh');
  });
});

describe('write notifications', () => {
  it('a successful write notifies this tab (Saved) and other tabs (Stale Tab)', async () => {
    const { onSaved } = await import('../api/client');
    let saved = 0;
    const off = onSaved(() => saved++);
    setCsrfToken('t');
    stubFetch(() => json(204, {}));
    await api.DELETE('/me/attempts/{attemptId}', { ...o(), params: { path: { attemptId: 'a1' }, header: { 'If-Match': '"1"' } } });
    off();
    expect(saved).toBe(1);
  });
});
