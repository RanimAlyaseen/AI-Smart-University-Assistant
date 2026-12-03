import { api, call } from '../../api/client';
import { useResource } from '../../api/useResource';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { Card, PageHeader, Table, Td } from '../../components/ui';
import { Empty, Screen } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';
import { toneFor } from '../../components/tone';
import { AdvisoryNotice, RefStamp } from '../../components/Notices';
import { Link } from 'react-router-dom';

export default function Graduation() {
  const { t } = useT();
  const tc = useCopy(copy);
  const r = useResource(() => call(api.GET('/me/graduation-assessment')));
  const label = (s: string) => (t as unknown as Record<string, string>)[`b_${s}`] ?? s;
  return (
    <>
      <PageHeader title={tc.gradTitle} />
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{g => g.status === 'unavailable' ? (
        <Empty message={`${tc.gradUnavailable}: ${g.unavailable_reason ?? ''}`} cta={<Link className="rounded-btn bg-primary px-2 py-1 text-sm font-semibold text-white" to="/profile">{t.nav_profile}</Link>} />
      ) : (
        <div className="grid gap-2">
          <Card>
            <div className="flex flex-wrap items-center gap-1">
              <StatusBadge tone={toneFor(g.status)}>{label(g.status)}</StatusBadge>
              <span className="text-sm text-muted">{g.outstanding_count} {t.outstandingN} · {g.unresolved_count} {t.unresolvedN}</span>
              <span className="text-sm text-muted">· {t.cumulativeGpa}: <StatusBadge tone={toneFor(g.cumulative_gpa_status)}>{label(g.cumulative_gpa_status)}</StatusBadge></span>
            </div>
            <div className="mt-1 flex flex-col gap-1"><RefStamp label={t.curriculum} stamp={g.curriculum} /><RefStamp label={t.gradingScheme} stamp={g.grading_scheme} /></div>
          </Card>
          {g.credit_progress && (
            <Card title={tc.creditProgress}>
              <div className="h-2 w-full overflow-hidden rounded-full bg-soft" role="progressbar" aria-label={tc.creditProgress} aria-valuenow={g.credit_progress.percent} aria-valuemin={0} aria-valuemax={100}>
                <div className="h-full bg-primary" style={{ width: `${Math.min(100, g.credit_progress.percent)}%` }} />
              </div>
              <dl className="mt-2 grid grid-cols-2 gap-1 text-sm md:grid-cols-4">
                <div><dt className="text-muted">{tc.eligibleEcts}</dt><dd className="text-xl font-bold">{g.credit_progress.eligible_completed_ects}</dd></div>
                <div className="rounded-btn bg-hatch p-1"><dt className="text-unresolved">{tc.unresolvedEcts}</dt><dd className="text-xl font-bold text-unresolved">{g.credit_progress.unresolved_ects}</dd></div>
                <div><dt className="text-muted">{tc.outstandingEcts}</dt><dd className="text-xl font-bold">{g.credit_progress.outstanding_ects}</dd></div>
                <div><dt className="text-muted">{tc.requiredEcts}</dt><dd className="text-xl font-bold">{g.credit_progress.required_ects} <span className="text-sm text-muted">({g.credit_progress.percent}%)</span></dd></div>
              </dl>
            </Card>
          )}
          <Card title={tc.requirements}>
            {g.requirements.length === 0 ? <p className="text-sm text-muted">—</p> : (
              <Table head={[t.requirementCode, t.status, tc.required, tc.achieved, t.reason, tc.allocated]}>
                {g.requirements.map(q => (
                  <tr key={q.requirement_code} className={q.status === 'unresolved' ? 'bg-hatch' : ''}>
                    <Td><strong>{q.requirement_code}</strong><br /><span className="text-xs text-muted">{q.description}</span></Td>
                    <Td><StatusBadge tone={toneFor(q.status)}>{label(q.status)}</StatusBadge></Td>
                    <Td>{q.required ?? '—'}</Td><Td>{q.achieved ?? '—'}</Td>
                    <Td>{q.reason === 'alternative_allocations_possible' ? <span className="text-xs text-warning">{tc.altAlloc}</span> : q.reason ? <code className="text-xs">{q.reason}</code> : '—'}</Td>
                    <Td>{q.allocated_course_codes?.join(', ') || '—'}</Td>
                  </tr>))}
              </Table>)}
          </Card>
          {g.ignored_completion_records.length > 0 && (
            <Card title={tc.ignoredRecords}>
              <ul className="text-sm">{g.ignored_completion_records.map(x => <li key={x.completion_record_id}><StatusBadge tone="warning">{x.requirement_code}</StatusBadge> <code>{x.reason}</code></li>)}</ul>
            </Card>)}
          <AdvisoryNotice advisory={g.advisory} />
        </div>
      )}</Screen>
    </>
  );
}
