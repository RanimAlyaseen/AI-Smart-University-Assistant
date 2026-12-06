import { useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, ApiError, call, ifMatch, type S } from '../../api/client';
import { STALE, useResource } from '../../api/useResource';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { AsyncForm } from '../../components/AsyncForm';
import { Banner } from '../../components/Banner';
import { useConfirm } from '../../components/ConfirmDialog';
import { Button, Card, Field, Input, PageHeader, Select, Table, Td } from '../../components/ui';
import { ActionError, Empty, Screen } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';
import { toneFor } from '../../components/tone';
import { AdvisoryNotice } from '../../components/Notices';

function CreatePlan({ onCancel }: { onCancel: () => void }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const nav = useNavigate();
  const periods = useResource(() => call(api.GET('/academic-periods')));
  const dashboard = useResource(() => call(api.GET('/me/dashboard')));
  const currentPeriodId = dashboard.state.kind === 'ready'
    ? dashboard.state.data.current_period?.id
    : undefined;
  const records = useResource(() => call(api.GET('/me/course-records')));
  const [w, setW] = useState<S['StudyPlanCreate']>({ academic_period_id: '', title: '', start_date: '', end_date: '',
    parameters: { availability: [{ day_of_week: 1, start_time: '18:00', end_time: '21:00' }], priorities: [], session_minutes: 60, break_minutes: 15, max_minutes_per_day: 180, excluded_dates: [] } });
  const [err, setErr] = useState<ApiError | null>(null);
  const P = w.parameters;
  const setP = (p: Partial<S['PlanParameters']>) => setW({ ...w, parameters: { ...P, ...p } });
  const plist = periods.state.kind === 'ready' ? periods.state.data : [];
  const defaultPeriodId = plist.find(p => p.id === currentPeriodId)?.id
    ?? plist[0]?.id ?? '';
  const recs = records.state.kind === 'ready' ? records.state.data : [];
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(null);
    try { const r = await call(api.POST('/me/study-plans', { body: { ...w, academic_period_id: w.academic_period_id || defaultPeriodId } })); nav(`/plans/${r.data.id}`); }
    catch (x) { setErr(x as ApiError); }
  };
  return (
    <Card title={tc.newPlan} className="mb-2">
      <AsyncForm error={err} onSubmit={submit} className="flex flex-col gap-2">
        <div className="flex flex-wrap items-end gap-1">
          <Field label={tc.title} name="title"><Input required maxLength={120} value={w.title} onChange={e => setW({ ...w, title: e.target.value })} /></Field>
          <Field label={t.period} name="academic_period_id"><Select value={w.academic_period_id || defaultPeriodId} onChange={e => setW({ ...w, academic_period_id: e.target.value })}>{plist.map(p => <option key={p.id} value={p.id}>{p.academic_year} {p.term}</option>)}</Select></Field>
          <Field label={t.startDate} name="start_date"><Input type="date" required value={w.start_date} onChange={e => setW({ ...w, start_date: e.target.value })} /></Field>
          <Field label={t.endDate} name="end_date"><Input type="date" required value={w.end_date} onChange={e => setW({ ...w, end_date: e.target.value })} /></Field>
        </div>
        <div className="flex flex-wrap items-end gap-1">
          <Field label={tc.sessionMinutes} name="session_minutes"><Input type="number" min={15} max={240} value={P.session_minutes} onChange={e => setP({ session_minutes: Number(e.target.value) })} /></Field>
          <Field label={tc.breakMinutes} name="break_minutes"><Input type="number" min={0} max={120} value={P.break_minutes} onChange={e => setP({ break_minutes: Number(e.target.value) })} /></Field>
          <Field label={tc.maxPerDay} name="max_minutes_per_day"><Input type="number" min={15} max={720} value={P.max_minutes_per_day} onChange={e => setP({ max_minutes_per_day: Number(e.target.value) })} /></Field>
        </div>
        <fieldset className="rounded-btn border border-line p-1">
          <legend className="px-1 text-sm font-semibold">{tc.availability}</legend>
          {P.availability.map((a, i) => (
            <div key={i} className="mb-1 flex flex-wrap items-end gap-1">
              <Select aria-label={t.day} value={a.day_of_week} onChange={e => setP({ availability: P.availability.map((x, j) => j === i ? { ...x, day_of_week: Number(e.target.value) } : x) })}>{[1, 2, 3, 4, 5, 6, 7].map(d => <option key={d} value={d}>{t.days[d]}</option>)}</Select>
              <Input aria-label={t.start} type="time" value={a.start_time} onChange={e => setP({ availability: P.availability.map((x, j) => j === i ? { ...x, start_time: e.target.value } : x) })} />
              <Input aria-label={t.end} type="time" value={a.end_time} onChange={e => setP({ availability: P.availability.map((x, j) => j === i ? { ...x, end_time: e.target.value } : x) })} />
              <Button type="button" variant="ghost" className="text-error" onClick={() => setP({ availability: P.availability.filter((_, j) => j !== i) })}>×</Button>
            </div>))}
          <Button type="button" variant="secondary" onClick={() => setP({ availability: [...P.availability, { day_of_week: 2, start_time: '18:00', end_time: '20:00' }] })}>+ {tc.addWindow}</Button>
        </fieldset>
        <fieldset className="rounded-btn border border-line p-1">
          <legend className="px-1 text-sm font-semibold">{tc.priorities}</legend>
          {recs.map(c => {
            const pr = P.priorities.find(p => p.course_record_id === c.id);
            return (
              <label key={c.id} className="mb-1 flex items-center gap-1 text-sm">
                <input type="checkbox" checked={!!pr} onChange={e => setP({ priorities: e.target.checked ? [...P.priorities, { course_record_id: c.id, weight: 1, target_minutes_per_week: null }] : P.priorities.filter(p => p.course_record_id !== c.id) })} />
                {c.course_code}
                {pr && <>{tc.weight}<Input type="number" min={1} max={10} value={pr.weight} onChange={e => setP({ priorities: P.priorities.map(p => p.course_record_id === c.id ? { ...p, weight: Number(e.target.value) } : p) })} /></>}
              </label>);
          })}
        </fieldset>
        <ActionError error={err} />
        <div className="flex gap-1"><Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={onCancel}>{t.cancel}</Button></div>
      </AsyncForm>
    </Card>
  );
}

export function PlansList() {
  const { t } = useT();
  const tc = useCopy(copy);
  const [creating, setCreating] = useState(false);
  const r = useResource(() => call(api.GET('/me/study-plans')));
  return (
    <>
      <PageHeader title={tc.plansTitle} actions={!creating && <Button onClick={() => setCreating(true)}>+ {tc.newPlan}</Button>} />
      {creating && <CreatePlan onCancel={() => setCreating(false)} />}
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{list => list.length === 0
        ? <Empty message={tc.noPlans} cta={<Button onClick={() => setCreating(true)}>{t.createPlan}</Button>} />
        : <div className="grid gap-2 md:grid-cols-2">{list.map(p => (
            <Link key={p.id} to={`/plans/${p.id}`} className="rounded-card border border-line bg-white p-2 hover:border-primary">
              <p className="font-semibold text-text">{p.title}</p>
              <p className="text-sm text-muted">{p.start_date} → {p.end_date} · {p.session_count} {tc.sessions}</p>
              <div className="mt-1 flex gap-1">
                <StatusBadge tone={p.status === 'saved' ? 'success' : 'warning'}>{t[`b_${p.status}`]}</StatusBadge>
                {p.revalidation_status === 'conflicts_with_current_timetable' && <StatusBadge tone="error">{t.b_stale}</StatusBadge>}
              </div>
            </Link>))}</div>}
      </Screen>
    </>
  );
}

export function PlanDetail() {
  const { t } = useT();
  const tc = useCopy(copy);
  const { planId = '' } = useParams();
  const nav = useNavigate();
  const r = useResource(() => call(api.GET('/me/study-plans/{planId}', { params: { path: { planId } } })), [planId]);
  const [err, setErr] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const [newSession, setNewSession] = useState<S['StudySessionWrite'] | null>(null);
  const [editSessionId, setEditSessionId] = useState<string | null>(null);
  const [titleEdit, setTitleEdit] = useState<string | null>(null);
  const [confirm, confirmDialog] = useConfirm();

  /** Every plan action sends the plan's ETag and returns the updated plan (SM-02). */
  const act = async (fn: (im: string) => Promise<{ data: S['StudyPlan']; etag: string | null } | undefined | { data: unknown; etag: string | null }>) => {
    if (r.state.kind !== 'ready') return;
    const im = ifMatch(r.state.etag, r.state.data.row_version);
    setErr(null); setBusy(true);
    try {
      const res = await r.mutate(() => fn(im));
      if (res === STALE) return;
      if (res && res.data && typeof res.data === 'object' && 'sessions' in (res.data as object)) r.replace(res.data as S['StudyPlan'], res.etag);
      else if (res) void r.reload();
    } catch (x) { setErr(x as ApiError); } finally { setBusy(false); }
  };
  const path = { planId };

  return (
    <>
      <PageHeader title={tc.plansTitle} actions={<Button variant="ghost" onClick={() => nav('/plans')}>← {tc.back}</Button>} />
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{p => {
        const isDraft = p.status === 'draft';
        const stale = p.revalidation.status === 'conflicts_with_current_timetable';
        return (
          <div className="flex flex-col gap-2">
            {confirmDialog}
            {stale && (
              <Banner tone="error" role="alert" title={`${tc.staleWarning} (${p.revalidation.conflicting_session_ids.length})`} action={
                /* Regenerate = revise back to draft, then generate (SM-02). */
                <Button disabled={busy} onClick={() => void act(async im => {
                  const rv = await call(api.POST('/me/study-plans/{planId}/revise', { params: { path, header: { 'If-Match': im } } }));
                  return call(api.POST('/me/study-plans/{planId}/generate', { params: { path, header: { 'If-Match': ifMatch(rv.etag, rv.data.row_version) } } }));
                })}>{tc.regenerate}</Button>} />)}
            <Card title={titleEdit === null ? p.title : (
              <AsyncForm error={err} className="flex flex-wrap gap-1" onSubmit={e => { e.preventDefault(); void act(im => call(api.PATCH('/me/study-plans/{planId}', { params: { path, header: { 'If-Match': im } }, body: { title: titleEdit } }))).then(() => setTitleEdit(null)); }}>
                <Input aria-label={tc.title} required maxLength={120} value={titleEdit} onChange={e => setTitleEdit(e.target.value)} />
                <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => setTitleEdit(null)}>{t.cancel}</Button>
              </AsyncForm>)} actions={<>
              {isDraft && titleEdit === null && <Button variant="ghost" onClick={() => setTitleEdit(p.title)}>{t.editTitle}</Button>}
              <StatusBadge tone={isDraft ? 'warning' : 'success'}>{t[`b_${p.status}`]}</StatusBadge>
              <StatusBadge tone={toneFor(p.revalidation.status)}>{stale ? t.b_stale : t.b_valid}</StatusBadge>
            </>}>
              <p className="text-sm text-muted">{p.start_date} → {p.end_date}</p>
              <div className="mt-2 flex flex-wrap gap-1">
                {isDraft && <Button disabled={busy} onClick={() => void act(im => call(api.POST('/me/study-plans/{planId}/generate', { params: { path, header: { 'If-Match': im } } })))}>{tc.generate}</Button>}
                {isDraft && <Button disabled={busy} variant="secondary" onClick={() => void act(im => call(api.POST('/me/study-plans/{planId}/save', { params: { path, header: { 'If-Match': im } } })))}>{tc.savePlan}</Button>}
                {!isDraft && <Button disabled={busy} variant="secondary" onClick={() => void act(im => call(api.POST('/me/study-plans/{planId}/revise', { params: { path, header: { 'If-Match': im } } })))}>{tc.revise}</Button>}
                <Button disabled={busy} variant="danger" onClick={async () => { if (await confirm(p.title)) void act(async im => { await call(api.DELETE('/me/study-plans/{planId}', { params: { path, header: { 'If-Match': im } } })); nav('/plans'); return undefined; }); }}>{t.delete}</Button>
              </div>
              <div className="mt-1"><ActionError error={err} /></div>
            </Card>

            {p.issues.length > 0 && (
              <Card title={tc.issues}>
                <ul className="flex flex-col gap-1 text-sm">{p.issues.map((i, k) => (
                  <li key={k} className="flex flex-wrap items-center gap-1"><StatusBadge tone={i.severity === 'error' ? 'error' : 'warning'}>{i.code}</StatusBadge>{i.detail}</li>))}</ul>
              </Card>)}

            <Card title={tc.sessions} actions={isDraft && <Button variant="secondary" onClick={() => { setEditSessionId(null); setNewSession({ session_date: p.start_date, start_time: '18:00', end_time: '19:00', activity: '', course_record_id: null }); }}>+ {tc.addSession}</Button>}>
              {newSession && (
                <AsyncForm error={err} className="mb-2 flex flex-wrap items-end gap-1 rounded-btn bg-bg p-1" onSubmit={e => { e.preventDefault(); void act(im => editSessionId
                  ? call(api.PATCH('/me/study-plans/{planId}/sessions/{sessionId}', { params: { path: { planId, sessionId: editSessionId }, header: { 'If-Match': im } }, body: newSession }))
                  : call(api.POST('/me/study-plans/{planId}/sessions', { params: { path, header: { 'If-Match': im } }, body: newSession }))).then(() => { setNewSession(null); setEditSessionId(null); }); }}>
                  <Field label={t.startDate} name="start_date"><Input type="date" min={p.start_date} max={p.end_date} required value={newSession.session_date} onChange={e => setNewSession({ ...newSession, session_date: e.target.value })} /></Field>
                  <Field label={t.start} name="start_time"><Input type="time" required value={newSession.start_time} onChange={e => setNewSession({ ...newSession, start_time: e.target.value })} /></Field>
                  <Field label={t.end} name="end_time"><Input type="time" required value={newSession.end_time} onChange={e => setNewSession({ ...newSession, end_time: e.target.value })} /></Field>
                  <Field label={tc.activity} name="activity"><Input required maxLength={200} value={newSession.activity} onChange={e => setNewSession({ ...newSession, activity: e.target.value })} /></Field>
                  <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => { setNewSession(null); setEditSessionId(null); }}>{t.cancel}</Button>
                </AsyncForm>)}
              {p.sessions.length === 0 ? <Empty message={tc.noPlanSessions} cta={isDraft ? <Button disabled={busy} onClick={() => void act(im => call(api.POST('/me/study-plans/{planId}/generate', { params: { path, header: { 'If-Match': im } } })))}>{tc.generate}</Button> : <Button variant="secondary" onClick={() => void act(im => call(api.POST('/me/study-plans/{planId}/revise', { params: { path, header: { 'If-Match': im } } })))}>{tc.revise}</Button>} /> : (
                <Table head={[t.startDate, t.start, tc.activity, t.status, '']}>{p.sessions.map(s => (
                  <tr key={s.id} className={s.conflicts_with_timetable ? 'bg-errorBg' : ''}>
                    <Td>{s.session_date}</Td><Td>{s.start_time}–{s.end_time}</Td><Td>{s.activity}<span className="ms-1 text-xs text-muted">({s.origin})</span></Td>
                    <Td>{s.conflicts_with_timetable ? <StatusBadge tone="error">{t.conflictsClass}</StatusBadge> : <StatusBadge tone="success">{t.b_valid}</StatusBadge>}</Td>
 <Td>{isDraft && <span className="flex gap-1"><Button variant="ghost" onClick={() => { setEditSessionId(s.id); setNewSession({ session_date: s.session_date, start_time: s.start_time, end_time: s.end_time, activity: s.activity, course_record_id: s.course_record_id }); }}>{t.edit}</Button><Button variant="ghost" className="text-error" onClick={async () => { if (await confirm(`${s.session_date} ${s.start_time}–${s.end_time} · ${s.activity}`)) void act(im => call(api.DELETE('/me/study-plans/{planId}/sessions/{sessionId}', { params: { path: { planId, sessionId: s.id }, header: { 'If-Match': im } } }))); }}>{t.delete}</Button></span>}</Td>
                  </tr>))}</Table>)}
            </Card>
            <AdvisoryNotice advisory={p.advisory} />
          </div>
        );
      }}</Screen>
    </>
  );
}
