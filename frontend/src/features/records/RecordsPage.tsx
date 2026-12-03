import { useState, type FormEvent } from 'react';
import { api, ApiError, call, ifMatch, type S } from '../../api/client';
import { STALE, useResource } from '../../api/useResource';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { AsyncForm } from '../../components/AsyncForm';
import { useConfirm } from '../../components/ConfirmDialog';
import { Button, Card, Field, Input, PageHeader, Select, Table, Td } from '../../components/ui';
import { ActionError, Empty, Screen } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';
import { toneFor } from '../../components/tone';

type Period = S['AcademicPeriod'];

function AttemptForm({ periods, initial, onSubmit, onCancel }: { periods: Period[]; initial?: Partial<S['CourseAttemptWrite']>; onSubmit: (w: S['CourseAttemptWrite']) => Promise<void>; onCancel: () => void }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const [w, setW] = useState<S['CourseAttemptWrite']>({ academic_period_id: initial?.academic_period_id ?? periods[0]?.id ?? '', ects: initial?.ects ?? 5, grade_state: initial?.grade_state ?? 'pending', letter_grade: initial?.letter_grade ?? null });
  const [err, setErr] = useState<ApiError | null>(null);
  const submit = async (e: FormEvent) => { e.preventDefault(); setErr(null); try { await onSubmit({ ...w, letter_grade: w.grade_state === 'graded' ? w.letter_grade : null }); } catch (x) { setErr(x as ApiError); } };
  return (
    <AsyncForm error={err} onSubmit={submit} className="mt-1 flex flex-wrap items-end gap-1 rounded-btn bg-bg p-1">
      <Field label={t.period} name="academic_period_id"><Select required value={w.academic_period_id} onChange={e => setW({ ...w, academic_period_id: e.target.value })}>
        {periods.map(p => <option key={p.id} value={p.id}>{p.academic_year} {p.term}</option>)}</Select></Field>
      <Field label={tc.ects} name="ects"><Input type="number" min={1} max={60} required value={w.ects} onChange={e => setW({ ...w, ects: Number(e.target.value) })} /></Field>
      <Field label={tc.gradeState} name="grade_state"><Select value={w.grade_state} onChange={e => setW({ ...w, grade_state: e.target.value as 'pending' })}>
        <option value="pending">{t.b_pending}</option><option value="graded">{t.b_graded}</option></Select></Field>
      {w.grade_state === 'graded' && <Field label={t.letterGrade} name="letter_grade"><Input required maxLength={4} value={w.letter_grade ?? ''} onChange={e => setW({ ...w, letter_grade: e.target.value.toUpperCase() })} /></Field>}
      <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={onCancel}>{t.cancel}</Button>
      <div className="w-full"><ActionError error={err} /></div>
    </AsyncForm>
  );
}

function RecordCard({ rec, periods, onChanged, onStale }: { rec: S['CourseRecord']; periods: Period[]; onChanged: () => void; onStale: () => void }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [titleEdit, setTitleEdit] = useState<string | null>(null);
  const [err, setErr] = useState<ApiError | null>(null);
  const [confirm, confirmDialog] = useConfirm();
  const run = async (fn: () => Promise<unknown>) => {
    setErr(null);
    try { await fn(); onChanged(); } catch (x) { const e = x as ApiError; if (e.isStale) onStale(); else setErr(e); throw e; }
  };
  const periodLabel = (id: string) => { const p = periods.find(x => x.id === id); return p ? `${p.academic_year} ${p.term}` : id.slice(0, 8); };
  return (
    <Card title={titleEdit === null ? <span>{rec.course_code} · {rec.course_title}</span> : (
      <AsyncForm error={err} className="flex flex-wrap items-center gap-1" onSubmit={e => { e.preventDefault(); void run(() => call(api.PATCH('/me/course-records/{recordId}', { params: { path: { recordId: rec.id }, header: { 'If-Match': ifMatch(null, rec.row_version) } }, body: { course_title: titleEdit } }))).then(() => setTitleEdit(null)).catch(() => {}); }}>
        <span>{rec.course_code}</span><Input aria-label={tc.courseTitle} required maxLength={200} value={titleEdit} onChange={e => setTitleEdit(e.target.value)} />
        <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => setTitleEdit(null)}>{t.cancel}</Button>
      </AsyncForm>)} actions={<>
      {titleEdit === null && <Button variant="ghost" onClick={() => setTitleEdit(rec.course_title)}>{t.editTitle}</Button>}
      {rec.matches_curriculum ? <StatusBadge tone="success">{tc.matchesCurriculum}</StatusBadge> : <StatusBadge tone="neutral">{tc.manualEntry}</StatusBadge>}
      <Button variant="danger" onClick={async () => { if (await confirm(`${rec.course_code} · ${rec.course_title}`)) void run(() => call(api.DELETE('/me/course-records/{recordId}', { params: { path: { recordId: rec.id }, header: { 'If-Match': ifMatch(null, rec.row_version) } } }))).catch(() => {}); }}>{t.delete}</Button>
    </>}>
      {confirmDialog}
      <ActionError error={err} />
      {rec.attempts.length > 0 && (
        <Table head={[tc.attemptNo, t.period, tc.ects, tc.gradeState, '']}>{rec.attempts.map(a => (
          <tr key={a.id}>
            <Td>#{a.attempt_no}</Td><Td>{periodLabel(a.academic_period_id)}</Td><Td>{a.ects}</Td>
            <Td><StatusBadge tone={toneFor(a.grade_state)}>{a.letter_grade ?? t[`b_${a.grade_state}`]}</StatusBadge>{a.data_origin === 'verified' && <> <StatusBadge tone="info">{t.b_verified}</StatusBadge></>}</Td>
            <Td>
              {editing === a.id ? <AttemptForm periods={periods} initial={a} onCancel={() => setEditing(null)} onSubmit={w => run(() => call(api.PATCH('/me/attempts/{attemptId}', { params: { path: { attemptId: a.id }, header: { 'If-Match': ifMatch(null, a.row_version) } }, body: w }))).then(() => setEditing(null))} />
                : <span className="flex gap-1"><Button variant="ghost" onClick={() => setEditing(a.id)}>{t.edit}</Button>
                    <Button variant="ghost" className="text-error" onClick={async () => { if (await confirm(`${rec.course_code} — ${tc.attemptNo} #${a.attempt_no}`)) void run(() => call(api.DELETE('/me/attempts/{attemptId}', { params: { path: { attemptId: a.id }, header: { 'If-Match': ifMatch(null, a.row_version) } } }))).catch(() => {}); }}>{t.delete}</Button></span>}
            </Td>
          </tr>))}
        </Table>)}
      {adding ? <AttemptForm periods={periods} onCancel={() => setAdding(false)}
        // A new attempt is created with the course record's ETag (Blueprint §8).
        onSubmit={w => run(() => call(api.POST('/me/course-records/{recordId}/attempts', { params: { path: { recordId: rec.id }, header: { 'If-Match': ifMatch(null, rec.row_version) } }, body: w }))).then(() => setAdding(false))} />
        : <Button variant="secondary" className="mt-1" onClick={() => setAdding(true)}>+ {tc.addAttempt}</Button>}
    </Card>
  );
}

function NewCourse({ periods, onDone, openSignal }: { periods: Period[]; onDone: () => void; openSignal: number }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const [open, setOpen] = useState(false);
  const [seen, setSeen] = useState(openSignal);
  if (openSignal !== seen) { setSeen(openSignal); setOpen(true); }
  const catalogue = useResource(async () => {
    const prof = await call(api.GET('/me/profile'));
    const vid = prof.data.curriculum?.reference.reference_version_id;
    if (!vid) return { data: [] as S['CurriculumCourse'][], etag: null };
    return call(api.GET('/curricula/{versionId}/courses', { params: { path: { versionId: vid } } }));
  });
  const courses = catalogue.state.kind === 'ready' ? catalogue.state.data : [];
  const [code, setCode] = useState(''); const [title, setTitle] = useState('');
  const [err, setErr] = useState<ApiError | null>(null);
  const [first, setFirst] = useState<S['CourseAttemptWrite']>({ academic_period_id: periods[0]?.id ?? '', ects: 5, grade_state: 'pending', letter_grade: null });
  if (!open) return <Button onClick={() => setOpen(true)}>+ {tc.newCourse}</Button>;
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(null);
    try {
      const inCatalogue = courses.some(c => c.course_code === code.trim().toUpperCase());
      await call(api.POST('/me/course-records', { body: { course_code: code.trim().toUpperCase(), course_title: title.trim(), entry_source: inCatalogue ? 'catalogue' : 'manual', first_attempt: first.academic_period_id ? first : undefined } }));
      setOpen(false); setCode(''); setTitle(''); onDone();
    } catch (x) { setErr(x as ApiError); }
  };
  return (
    <Card title={tc.newCourse} className="mb-2">
      <AsyncForm error={err} onSubmit={submit} className="flex flex-wrap items-end gap-1">
        <Field label={t.courseCode} name="course_code"><Input required maxLength={16} list="sua-catalogue" placeholder={tc.catalogueHint} value={code} onChange={e => {
          const v = e.target.value; setCode(v);
          const hit = courses.find(c => c.course_code === v.trim().toUpperCase());
          if (hit) { setTitle(hit.title); setFirst(f => ({ ...f, ects: hit.ects })); }
        }} /></Field>
        <datalist id="sua-catalogue">{courses.map(c => <option key={c.course_code} value={c.course_code}>{c.title}</option>)}</datalist>
        {courses.some(c => c.course_code === code.trim().toUpperCase()) && <StatusBadge tone="info">{tc.fromCatalogue}</StatusBadge>}
        <Field label={tc.courseTitle} name="course_title"><Input required maxLength={200} value={title} onChange={e => setTitle(e.target.value)} /></Field>
        <Field label={t.period} name="academic_period_id"><Select value={first.academic_period_id} onChange={e => setFirst({ ...first, academic_period_id: e.target.value })}><option value="">—</option>{periods.map(p => <option key={p.id} value={p.id}>{p.academic_year} {p.term}</option>)}</Select></Field>
        <Field label={tc.ects} name="ects"><Input type="number" min={1} max={60} value={first.ects} onChange={e => setFirst({ ...first, ects: Number(e.target.value) })} /></Field>
        <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => setOpen(false)}>{t.cancel}</Button>
        <div className="w-full"><ActionError error={err} /></div>
      </AsyncForm>
    </Card>
  );
}

function CompletionSection() {
  const { t } = useT();
  const tc = useCopy(copy);
  const r = useResource(() => call(api.GET('/me/completion-records')));
  const [open, setOpen] = useState(false);
  const [w, setW] = useState<S['CompletionRecordWrite']>({ requirement_code: '', requirement_type: 'internship', status: 'in_progress', completed_on: null, note: null });
  const [editId, setEditId] = useState<S['CompletionRecord'] | null>(null);
  const [confirm, confirmDialog] = useConfirm();
  const [err, setErr] = useState<ApiError | null>(null);
  const blank: S['CompletionRecordWrite'] = { requirement_code: '', requirement_type: 'internship', status: 'in_progress', completed_on: null, note: null };
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(null);
    try {
      if (editId) {
        const res = await r.mutate(() => call(api.PATCH('/me/completion-records/{completionId}', { params: { path: { completionId: editId.id }, header: { 'If-Match': ifMatch(null, editId.row_version) } }, body: w })));
        if (res === STALE) return;
      } else await call(api.POST('/me/completion-records', { body: w }));
      setOpen(false); setEditId(null); void r.reload();
    } catch (x) { setErr(x as ApiError); }
  };
  const startAdd = () => { setEditId(null); setW(blank); setOpen(true); };
  const del = async (c: S['CompletionRecord']) => (await confirm(c.requirement_code)) && r.mutate(() => call(api.DELETE('/me/completion-records/{completionId}', { params: { path: { completionId: c.id }, header: { 'If-Match': ifMatch(null, c.row_version) } } }))).then(res => { if (res !== STALE) void r.reload(); }).catch(e => setErr(e));
  return (
    <Card title={tc.completionRecords} className="mt-2" actions={<Button variant="secondary" onClick={startAdd}>+ {tc.addCompletion}</Button>}>
      {open && (
        <AsyncForm error={err} onSubmit={submit} className="mb-2 flex flex-wrap items-end gap-1 rounded-btn bg-bg p-1">
          <Field label={t.requirementCode} name="requirement_code"><Input required value={w.requirement_code} onChange={e => setW({ ...w, requirement_code: e.target.value })} /></Field>
          <Field label={tc.requirementType} name="requirement_type"><Select value={w.requirement_type} onChange={e => setW({ ...w, requirement_type: e.target.value as 'internship' })}>{['internship', 'capstone', 'practical', 'other'].map(x => <option key={x}>{x}</option>)}</Select></Field>
          <Field label={t.status} name="status"><Select value={w.status} onChange={e => setW({ ...w, status: e.target.value as 'completed' })}>{['incomplete', 'in_progress', 'completed', 'unresolved'].map(x => <option key={x}>{x}</option>)}</Select></Field>
          {w.status === 'completed' && <Field label={tc.completedOn} name="completed_on"><Input type="date" required value={w.completed_on ?? ''} onChange={e => setW({ ...w, completed_on: e.target.value })} /></Field>}
          <Field label={tc.note} name="note"><Input value={w.note ?? ''} onChange={e => setW({ ...w, note: e.target.value || null })} /></Field>
          <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => { setOpen(false); setEditId(null); }}>{t.cancel}</Button>
        </AsyncForm>)}
      {confirmDialog}
      <ActionError error={err} />
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{list => list.length === 0 ? <Empty message={tc.noCompletion} cta={<Button onClick={startAdd}>{tc.addCompletion}</Button>} /> : (
        <Table head={[t.requirementCode, tc.requirementType, t.status, tc.completedOn, '']}>{list.map(c => (
          <tr key={c.id}>
            <Td>{c.requirement_code}{!c.applies_to_pinned_curriculum && <p className="text-xs text-warning">{tc.notPinned}</p>}</Td><Td>{c.requirement_type}</Td>
            <Td><StatusBadge tone={toneFor(c.status)}>{c.status}</StatusBadge></Td><Td>{c.completed_on ?? '—'}</Td>
            <Td><span className="flex gap-1"><Button variant="ghost" onClick={() => { setEditId(c); setW({ requirement_code: c.requirement_code, requirement_type: c.requirement_type, status: c.status, completed_on: c.completed_on, note: c.note }); setOpen(true); }}>{t.edit}</Button>
              <Button variant="ghost" className="text-error" onClick={() => void del(c)}>{t.delete}</Button></span></Td>
          </tr>))}</Table>)}
      </Screen>
    </Card>
  );
}

export default function Records() {
  const { t } = useT();
  const tc = useCopy(copy);
  const periods = useResource(() => call(api.GET('/academic-periods')));
  const r = useResource(() => call(api.GET('/me/course-records')));
  const plist = periods.state.kind === 'ready' ? periods.state.data : [];
  const [openSignal, setOpenSignal] = useState(0);
  return (
    <>
      <PageHeader title={tc.records} actions={<NewCourse periods={plist} onDone={r.reload} openSignal={openSignal} />} />
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{recs => recs.length === 0
        ? <Empty message={t.noRecords} cta={<Button onClick={() => setOpenSignal(n => n + 1)}>{tc.newCourse}</Button>} />
        : <div className="flex flex-col gap-2">{recs.map(rec => <RecordCard key={rec.id} rec={rec} periods={plist} onChanged={r.reload} onStale={() => r.setStale(true)} />)}</div>}
      </Screen>
      <CompletionSection />
    </>
  );
}
