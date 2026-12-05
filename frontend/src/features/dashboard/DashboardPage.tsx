import { Link } from 'react-router-dom';
import { api, call } from '../../api/client';
import { useResource } from '../../api/useResource';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { Card, PageHeader } from '../../components/ui';
import { Empty, Screen } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';
import { toneFor } from '../../components/tone';
import { AdvisoryNotice, SyntheticMark } from '../../components/Notices';
import { GpaFigure } from '../../components/GpaFigure';

export default function Dashboard() {
  const { t } = useT();
  const tc = useCopy(copy);
  const r = useResource(() => call(api.GET('/me/dashboard')));
  return (
    <>
      <PageHeader title={t.nav_dashboard} />
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{d => (
        <>
          <SyntheticMark flag={d.current_period?.dates_are_synthetic || d.cumulative_gpa.grading_scheme?.is_synthetic} />
          {d.current_period && (
            <p className="mb-2 text-sm text-muted">{tc.currentPeriod}: <strong className="text-text">{d.current_period.academic_year} · {d.current_period.term}</strong>
              {d.current_period.dates_are_synthetic && <> <StatusBadge tone="warning">SYNTHETIC</StatusBadge></>}</p>
          )}
          <div className="grid gap-2 md:grid-cols-2">
            <Card title={t.cumulativeGpa} actions={<Link className="text-sm font-semibold text-primary" to="/gpa">{t.nav_gpa} →</Link>}>
              <GpaFigure g={d.cumulative_gpa} compact />
            </Card>

            <Card title={tc.graduationProgress} actions={<Link className="text-sm font-semibold text-primary" to="/graduation">{t.nav_graduation} →</Link>}>
              <div className="flex flex-wrap items-center gap-1">
                <StatusBadge tone={toneFor(d.graduation.status)}>{t[`b_${d.graduation.status}` as 'b_unresolved'] ?? d.graduation.status}</StatusBadge>
                {d.graduation.credit_percent === null
                  ? <span className="text-sm text-muted">{tc.indicatorUnavailable}</span>
                  : <span className="text-sm"><strong className="text-xl">{d.graduation.credit_percent}%</strong> {tc.creditsDone}</span>}
              </div>
              {d.graduation.credit_percent !== null && (
                <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-soft" role="progressbar" aria-label={tc.graduationProgress} aria-valuenow={d.graduation.credit_percent} aria-valuemin={0} aria-valuemax={100}>
                  <div className="h-full bg-primary" style={{ width: `${Math.min(100, d.graduation.credit_percent)}%` }} />
                </div>
              )}
              <p className="mt-1 text-sm text-muted">{d.graduation.outstanding_count} {t.outstandingN} · {d.graduation.unresolved_count} {t.unresolvedN}</p>
            </Card>

            <Card title={tc.conflicts} actions={<Link className="text-sm font-semibold text-primary" to="/timetable">{tc.viewTimetable} →</Link>}>
              {d.timetable_conflict_count === null ? <p className="text-sm text-muted">{tc.indicatorUnavailable}</p>
                : d.timetable_conflict_count === 0 ? <StatusBadge tone="success">{tc.conflictsNone}</StatusBadge>
                : <p className="flex items-center gap-1"><span className="text-xl font-bold text-error">{d.timetable_conflict_count}</span><StatusBadge tone="error">{t.b_conflict}</StatusBadge></p>}
            </Card>

            <Card title={tc.currentCourses}>
              {d.current_courses.length === 0 ? <Empty message={tc.noCourses} cta={<Link className="rounded-btn bg-primary px-2 py-1 text-sm font-semibold text-white" to="/records">{tc.addCourse}</Link>} />
                : <ul className="divide-y divide-line">{d.current_courses.map(c => (
                    <li key={c.course_record_id} className="flex items-center justify-between gap-1 py-1 text-sm">
                      <span><strong>{c.course_code}</strong> {c.course_title}</span>
                      <StatusBadge tone={toneFor(c.grade_state)}>{c.letter_grade ?? t[`b_${c.grade_state}`]}</StatusBadge>
                    </li>))}</ul>}
            </Card>

            <Card title={tc.nextSessions} className="md:col-span-2" actions={<Link className="text-sm font-semibold text-primary" to="/plans">{t.nav_plans} →</Link>}>
              {d.next_study_sessions.length === 0 ? <Empty message={tc.noSessions} cta={<Link className="rounded-btn bg-primary px-2 py-1 text-sm font-semibold text-white" to="/plans">{t.createPlan}</Link>} />
                : <ul className="divide-y divide-line">{d.next_study_sessions.map(s => (
                    <li key={s.id} className="flex flex-wrap items-center justify-between gap-1 py-1 text-sm">
                      <span>{s.session_date} · {s.start_time}–{s.end_time} · {s.activity}</span>
                      {s.conflicts_with_timetable ? <StatusBadge tone="error">{t.conflictsClass}</StatusBadge> : <StatusBadge tone="success">{t.b_valid}</StatusBadge>}
                    </li>))}</ul>}
            </Card>
          </div>
          <AdvisoryNotice advisory={d.advisory} />
        </>
      )}</Screen>
    </>
  );
}
