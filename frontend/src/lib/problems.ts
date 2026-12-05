import type { ApiError } from '../api/client';
import type { Strings } from '../i18n/strings';

/**
 * One place that maps RFC 9457 problems (status + code from openapi.yaml) to user-facing messages
 * (Frontend Guidelines §4). The server's `detail` is shown when the code has no specific message.
 */
export function problemMessage(e: ApiError, t: Strings): string {
  const code = e.problem?.code;
  const byCode: Partial<Record<string, string>> = {
    SESSION_EXPIRED: t.p_sessionEnded,
    UNAUTHENTICATED: t.p_sessionEnded,
    INVALID_CREDENTIALS: t.loginInvalid,
    CSRF_FAILED: t.loginOrigin,
    ORIGIN_REJECTED: t.loginOrigin,
    NOT_FOUND: t.p_notFound,
    PRECONDITION_FAILED: t.staleTitle,
    PRECONDITION_REQUIRED: t.staleTitle,
    RATE_LIMITED: t.loginRate,
    PERSONAL_DATA_DETECTED: t.personalData,
    PLAN_PERIOD_OVERLAP: t.p_planOverlap,
    PLAN_CONFLICT: t.p_planConflict,
    PERIOD_DATES_REQUIRED: t.p_periodDates,
    STATE_TRANSITION_INVALID: t.p_transition,
    REFERENCE_VERSION_NOT_EDITABLE: t.p_notEditable,
    VALIDATION_FAILED: t.p_validation,
  };
  if (code && byCode[code]) return byCode[code]!;
  switch (e.status) {
    case 0: return t.errorNetwork;
    case 401: return t.p_sessionEnded;
    case 403: return t.p_forbidden;
    case 404: return t.p_notFound;
    case 429: return t.loginRate;
    default: return e.problem?.detail ?? e.problem?.title ?? t.errorTitle;
  }
}
