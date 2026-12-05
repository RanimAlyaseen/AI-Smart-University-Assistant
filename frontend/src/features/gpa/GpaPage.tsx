import { useState } from 'react';
import { api, call, type S } from '../../api/client';
import { useResource } from '../../api/useResource';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { GpaFigure } from '../../components/GpaFigure';
import { Card, Field, PageHeader, Select, Table, Td } from '../../components/ui';
import { Screen } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';
import { AdvisoryNotice, RefStamp } from '../../components/Notices';


function ExcludedTable({ rows }: { rows: S['ExcludedAttempt'][] }) {
  const { t } = useT();
  const tc = useCopy(copy);
  if (rows.length === 0) return <p className="text-sm text-muted">{tc.noExcluded}</p>;
  return <Table head={[t.courseCode, t.letterGrade, t.reason]}>{rows.map(x => (
    <tr key={x.attempt_id}><Td>{x.course_code}</Td><Td>{x.letter_grade ?? '—'}</Td><Td><code>{x.reason}</code></Td></tr>))}</Table>;
}

export default function Gpa() {
  const { t } = useT();
  const tc = useCopy(copy);
  const [scope, setScope] = useState<'cumulative' | 'semester'>('cumulative');
  const [periodId, setPeriodId] = useState('');
  const periods = useResource(() => call(api.GET('/academic-periods')));
  const r = useResource(() => call(api.GET('/me/gpa', { params: { query: scope === 'semester' && periodId ? { scope, periodId } : { scope: 'cumulative' } } })), [scope, periodId]);
  return (
    <>
      <PageHeader title={tc.gpaTitle} />
      <div className="mb-2 flex flex-wrap gap-2">
        <Field label={tc.scope}><Select value={scope} onChange={e => setScope(e.target.value as 'cumulative')}><option value="cumulative">{tc.scopeCumulative}</option><option value="semester">{tc.scopeSemester}</option></Select></Field>
        {scope === 'semester' && periods.state.kind === 'ready' && (
          <Field label={t.period}><Select value={periodId} onChange={e => setPeriodId(e.target.value)}>
            <option value="">—</option>{periods.state.data.map(p => <option key={p.id} value={p.id}>{p.academic_year} {p.term}</option>)}
          </Select></Field>)}
      </div>
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{g => (
        <div className="grid gap-2 md:grid-cols-2">
          <Card title={g.scope === 'cumulative' ? t.cumulativeGpa : tc.scopeSemester} className="md:col-span-2">
            <GpaFigure g={g} />
            {g.gpa && <p className="mt-1 text-sm text-muted">{tc.weightedPoints}: {g.gpa.weighted_points} · {tc.gpaEcts}: {g.gpa.gpa_ects}</p>}
            <div className="mt-1"><RefStamp label={t.gradingScheme} stamp={g.grading_scheme} /></div>
          </Card>
          {g.partial_estimate && (
            <Card title={tc.partialPanel} className="border-warning/40 bg-warningBg md:col-span-2">
              <p className="text-sm text-warning">{g.partial_estimate.warning}</p>
              <p className="my-1 text-sm">{tc.weightedPoints}: {g.partial_estimate.estimate.weighted_points} · {tc.gpaEcts}: {g.partial_estimate.estimate.gpa_ects}</p>
              <h3 className="text-sm">{tc.excluded}</h3>
              <ExcludedTable rows={g.partial_estimate.excluded_attempts} />
              <h3 className="mt-2 text-sm">{tc.provisionalFacts}</h3>
              {g.partial_estimate.provisional_facts_used.length === 0 ? <p className="text-sm text-muted">—</p>
                : <div className="flex flex-wrap gap-1">{g.partial_estimate.provisional_facts_used.map((f, i) => <StatusBadge key={i} tone="warning">{f}</StatusBadge>)}</div>}
            </Card>
          )}
          <Card title={tc.excluded}><ExcludedTable rows={g.excluded_attempts} /></Card>
          <Card title={tc.provisional}>
            {g.provisional_policies.length === 0 ? <p className="text-sm text-muted">—</p>
              : <div className="flex flex-wrap gap-1">{g.provisional_policies.map(p => <StatusBadge key={p} tone="warning">{p}</StatusBadge>)}</div>}
          </Card>
          <div className="md:col-span-2"><AdvisoryNotice advisory={g.advisory} /></div>
        </div>
      )}</Screen>
    </>
  );
}
