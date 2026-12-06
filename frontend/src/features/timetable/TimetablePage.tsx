import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { api, ApiError, call, ifMatch, type S } from '../../api/client';
import { STALE, useResource } from '../../api/useResource';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { AsyncForm } from '../../components/AsyncForm';
import { Banner } from '../../components/Banner';
import { useConfirm } from '../../components/ConfirmDialog';
import { Button, Card, Field, Input, PageHeader, Select } from '../../components/ui';
import { ActionError, Empty, Screen } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';

const START_H = 8, END_H = 21, ROW = 48; // px per hour (8px grid)
const toMin = (hhmm: string) => { const [h, m] = hhmm.split(':').map(Number); return h * 60 + m; }; // layout only, not academic data

function Grid({ view, onDelete, onEdit }: { view: S['TimetableView']; onDelete: (s: S['TimetableSlot']) => void; onEdit: (s: S['TimetableSlot']) => void }) {
  const { t } = useT();
  const days = [1, 2, 3, 4, 5, 6, 7].filter(d => d <= 5 || view.slots.some(s => s.day_of_week === d));
  return (
    <div className="overflow-x-auto rounded-card border border-line bg-white">
      <div className="grid min-w-[720px]" style={{ gridTemplateColumns: `56px repeat(${days.length}, 1fr)` }}>
        <div />
        {days.map(d => <div key={d} className="border-b border-s border-line p-1 text-center text-sm font-semibold">{t.days[d]}</div>)}
        <div className="relative" style={{ height: (END_H - START_H) * ROW }}>
          {Array.from({ length: END_H - START_H }, (_, i) => <div key={i} className="absolute w-full pe-1 text-end text-xs text-muted" style={{ top: i * ROW }}>{String(START_H + i).padStart(2, '0')}:00</div>)}
        </div>
        {days.map(d => (
          <div key={d} className="relative border-s border-line" style={{ height: (END_H - START_H) * ROW }}>
            {Array.from({ length: END_H - START_H }, (_, i) => <div key={i} className="absolute w-full border-t border-line" style={{ top: i * ROW }} />)}
            {view.slots.filter(s => s.day_of_week === d).map(s => {
              const top = ((toMin(s.start_time) - START_H * 60) / 60) * ROW, h = ((toMin(s.end_time) - toMin(s.start_time)) / 60) * ROW;
              const peers = view.slots.filter(o => o.day_of_week === d && o.has_conflict && s.has_conflict);
              const idx = s.has_conflict ? peers.findIndex(o => o.id === s.id) : 0, n = s.has_conflict ? Math.max(1, peers.length) : 1;
              return (
                <div key={s.id} className={`absolute overflow-hidden rounded-btn p-1 text-xs ${s.has_conflict ? 'border-2 border-error bg-errorBg text-error' : 'border border-primary bg-soft text-primaryDark'}`}
                  style={{ top, height: Math.max(h, 24), insetInlineStart: `${(idx / n) * 100}%`, width: `${100 / n}%` }}
                  title={`${s.course_code} ${s.start_time}-${s.end_time}`}>
                  <div className="flex items-start justify-between gap-1">
                    <button className="text-start font-bold underline" aria-label={`${t.edit}: ${s.course_code}, ${t.days[s.day_of_week]} ${s.start_time}–${s.end_time}${s.location ? `, ${s.location}` : ''}${s.has_conflict ? `, ${t.b_conflict}` : ''}`} onClick={() => onEdit(s)}>{s.course_code}</button>
                    <button aria-label={`${t.delete} ${s.course_code}`} className="font-bold" onClick={() => onDelete(s)}>×</button>
                  </div>
                  <div>{s.start_time}–{s.end_time}</div>
                  {s.location && <div className="opacity-80">{s.location}</div>}
                  {s.has_conflict && <StatusBadge tone="error">{t.b_conflict}</StatusBadge>}
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Timetable() {
  const { t } = useT();
  const tc = useCopy(copy);
  const periods = useResource(() => call(api.GET('/academic-periods')));
  const dashboard = useResource(() => call(api.GET('/me/dashboard')));
  const currentPeriodId = dashboard.state.kind === 'ready'
    ? dashboard.state.data.current_period?.id
    : undefined;
  const records = useResource(() => call(api.GET('/me/course-records')));
  const [chosen, setChosen] = useState('');
  const periodId = chosen || (periods.state.kind === 'ready'
    ? periods.state.data.find(p => p.id === currentPeriodId)?.id
      ?? periods.state.data[0]?.id ?? ''
    : '');
  const setPeriodId = setChosen;
  // periodId is required by the contract; wait until the period list has loaded.
  const r = useResource(() => periodId ? call(api.GET('/me/timetable', { params: { query: { periodId } } }))
    : new Promise<never>(() => {}), [periodId]);
  const [form, setForm] = useState<S['TimetableSlotWrite'] | null>(null);
  const [editing, setEditing] = useState<S['TimetableSlot'] | null>(null);
  const [err, setErr] = useState<ApiError | null>(null);
  const [affected, setAffected] = useState<string[]>([]);
  const recs = records.state.kind === 'ready' ? records.state.data : [];

  const submit = async (e: FormEvent) => {
    e.preventDefault(); if (!form) return; setErr(null);
    try {
      // Create and move both go through W1 and report the saved plans they affect.
      const res = editing
        ? await r.mutate(() => call(api.PATCH('/me/timetable/slots/{slotId}', { params: { path: { slotId: editing.id }, header: { 'If-Match': ifMatch(null, editing.row_version) } }, body: form })))
        : await call(api.POST('/me/timetable/slots', { body: form }));
      if (res === STALE) return;
      setAffected(res.data.affected_saved_plan_ids); setForm(null); setEditing(null); void r.reload();
    } catch (x) { setErr(x as ApiError); }
  };
  const [confirm, confirmDialog] = useConfirm();
  const del = async (s: S['TimetableSlot']) => (await confirm(`${s.course_code} · ${t.days[s.day_of_week]} ${s.start_time}–${s.end_time}`)) && r.mutate(() => call(api.DELETE('/me/timetable/slots/{slotId}', { params: { path: { slotId: s.id }, header: { 'If-Match': ifMatch(null, s.row_version) } } })))
    .then(res => { if (res !== STALE) void r.reload(); }).catch(x => setErr(x));

  return (
    <>
      <PageHeader title={tc.timetable} actions={<>
        {periods.state.kind === 'ready' && <Select aria-label={t.period} value={periodId} onChange={e => setPeriodId(e.target.value)}>{periods.state.data.map(p => <option key={p.id} value={p.id}>{p.academic_year} {p.term}</option>)}</Select>}
        <Button disabled={!periodId || recs.length === 0} title={recs.length === 0 ? t.noRecords : undefined} onClick={() => { setEditing(null); setForm({ course_record_id: recs[0]?.id ?? '', academic_period_id: periodId, day_of_week: 1, start_time: '09:00', end_time: '11:00', location: null }); }}>+ {tc.addSlot}</Button>
      </>} />
      {form && (
        <Card title={editing ? `${t.edit}: ${editing.course_code}` : tc.addSlot} className="mb-2">
          <AsyncForm error={err} onSubmit={submit} className="flex flex-wrap items-end gap-1">
            <Field label={tc.course} name="course_record_id"><Select required value={form.course_record_id} onChange={e => setForm({ ...form, course_record_id: e.target.value })}>{recs.map(c => <option key={c.id} value={c.id}>{c.course_code}</option>)}</Select></Field>
            <Field label={t.day} name="day_of_week"><Select value={form.day_of_week} onChange={e => setForm({ ...form, day_of_week: Number(e.target.value) })}>{[1, 2, 3, 4, 5, 6, 7].map(d => <option key={d} value={d}>{t.days[d]}</option>)}</Select></Field>
            <Field label={t.start} name="start_time"><Input type="time" required value={form.start_time} onChange={e => setForm({ ...form, start_time: e.target.value })} /></Field>
            <Field label={t.end} name="end_time"><Input type="time" required value={form.end_time} onChange={e => setForm({ ...form, end_time: e.target.value })} /></Field>
            <Field label={tc.location} name="location"><Input value={form.location ?? ''} onChange={e => setForm({ ...form, location: e.target.value || null })} /></Field>
            <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => { setForm(null); setEditing(null); }}>{t.cancel}</Button>
          </AsyncForm>
        </Card>)}
      {confirmDialog}
      <ActionError error={err} />
      {affected.length > 0 && (
        <Banner tone="warning" role="alert" title={tc.affectedPlans}>
          {affected.map(id => <Link key={id} className="me-1 underline" to={`/plans/${id}`}>{tc.openPlan} {id.slice(0, 8)}</Link>)}
        </Banner>)}
      {periods.state.kind === 'ready' && periods.state.data.length === 0 ? <Empty message={t.noPeriods} cta={<Button onClick={periods.reload}>{t.reload}</Button>} /> :
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{view => view.slots.length === 0 ? <Empty message={tc.noSlots} cta={<Button onClick={() => setForm({ course_record_id: recs[0]?.id ?? '', academic_period_id: periodId, day_of_week: 1, start_time: '09:00', end_time: '11:00', location: null })}>{tc.addSlot}</Button>} /> : (
        <>
          <Grid view={view} onDelete={s => void del(s)} onEdit={s => { setEditing(s); setForm({ course_record_id: s.course_record_id, academic_period_id: s.academic_period_id, day_of_week: s.day_of_week, start_time: s.start_time, end_time: s.end_time, location: s.location }); }} />
          {view.conflicts.length > 0 && (
            <Card title={tc.conflictListTitle} className="mt-2 border-error/30 bg-errorBg">
              <ul className="text-sm text-error">{view.conflicts.map((c, i) => {
                const a = view.slots.find(s => s.id === c.slot_a_id), b = view.slots.find(s => s.id === c.slot_b_id);
                return <li key={i}>! {t.days[c.day_of_week]} {c.overlap_start}–{c.overlap_end} {tc.overlap}: <strong>{a?.course_code ?? '?'}</strong> ↔ <strong>{b?.course_code ?? '?'}</strong></li>;
              })}</ul>
            </Card>)}
        </>
      )}</Screen>}
    </>
  );
}
