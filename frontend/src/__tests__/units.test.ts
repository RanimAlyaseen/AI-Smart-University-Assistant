import { describe, expect, it } from 'vitest';
import { ApiError, ifMatch } from '../api/client';
import { toneFor } from '../components/tone';
import { problemMessage } from '../lib/problems';
import { ar, en } from '../i18n/strings';

describe('status badge mapping (spec §3)', () => {
  it.each([
    ['completed', 'success'], ['satisfied', 'success'],
    ['partial', 'warning'], ['provisional', 'warning'], ['insufficient_evidence', 'warning'],
    ['conflict', 'error'], ['conflicting_evidence', 'error'], ['conflicts_with_current_timetable', 'error'],
    ['unresolved', 'unresolved'], ['degraded_cited_passages', 'unresolved'],
  ])('%s → %s', (status, tone) => expect(toneFor(status)).toBe(tone));
});

describe('API client helpers', () => {
  it('If-Match prefers the ETag header, else the strong row_version form', () => {
    expect(ifMatch('"7"', 3)).toBe('"7"');
    expect(ifMatch(null, 3)).toBe('"3"');
  });
  it('412 is detected as a stale tab', () => {
    expect(new ApiError(412, null).isStale).toBe(true);
    expect(new ApiError(409, null).isStale).toBe(false);
  });
  it('RFC 9457 problems map to one message per code/status (lib/problems.ts)', () => {
    expect(problemMessage(new ApiError(401, null), en)).toBe(en.p_sessionEnded);
    expect(problemMessage(new ApiError(403, { code: 'FORBIDDEN' }), en)).toBe(en.p_forbidden);
    expect(problemMessage(new ApiError(404, { code: 'NOT_FOUND' }), en)).toBe(en.p_notFound);
    expect(problemMessage(new ApiError(409, { code: 'PLAN_PERIOD_OVERLAP' }), en)).toBe(en.p_planOverlap);
    expect(problemMessage(new ApiError(422, { code: 'PLAN_CONFLICT' }), en)).toBe(en.p_planConflict);
    expect(problemMessage(new ApiError(422, { code: 'PERSONAL_DATA_DETECTED' }), ar)).toBe(ar.personalData);
    expect(problemMessage(new ApiError(500, { title: 'Boom', detail: 'Try later' }), en)).toBe('Try later');
    expect(problemMessage(new ApiError(0, null), en)).toBe(en.errorNetwork);
    const e = new ApiError(422, { code: 'VALIDATION_FAILED', errors: [{ field: 'ects', message: 'too big', code: 'range' }] } as never);
    expect(e.fieldErrors).toHaveLength(1);
  });
});

describe('i18n', () => {
  it('Arabic has every English key — shared strings and every feature copy.ts', async () => {
    expect(Object.keys(ar).sort()).toEqual(Object.keys(en).sort());
    const copies = import.meta.glob<{ copy: { en: object; ar: object } }>('../features/*/copy.ts', { eager: true });
    expect(Object.keys(copies)).toHaveLength(10);
    for (const [file, m] of Object.entries(copies)) expect(Object.keys(m.copy.ar).sort(), file).toEqual(Object.keys(m.copy.en).sort());
  });
  it('assistant state labels match the spec wording', () => {
    expect(en.st_answered).toBe('Grounded with citations');
    expect(en.st_insufficient).toBe('Insufficient evidence');
    expect(en.st_conflicting).toBe('Conflicting sources');
    expect(en.st_degraded).toBe('Degraded mode (saved answers only)');
  });
});
