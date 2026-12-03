import type { Tone } from './StatusBadge';

/** Map API status values to tones (keep all mapping in one place). */
export function toneFor(status: string): Tone {
  switch (status) {
    case 'satisfied': case 'estimated_satisfied': case 'completed': case 'available': case 'answered':
    case 'valid': case 'graded': case 'published': case 'verified': case 'passed': case 'none_detected':
      return 'success';
    case 'partial': case 'provisional': case 'outstanding': case 'insufficient_evidence': case 'pending':
    case 'in_progress': case 'clarification_needed': case 'draft': case 'warning': case 'not_evaluated':
      return 'warning';
    case 'conflict': case 'conflicting_evidence': case 'error': case 'failed': case 'conflict_detected':
    case 'conflicts_with_current_timetable': case 'unavailable':
      return 'error';
    case 'unresolved': case 'degraded_cited_passages':
      return 'unresolved';
    default:
      return 'neutral';
  }
}
