import { useState, type FormEvent } from 'react';
import { api, ApiError, call, ifMatch, type S } from '../../api/client';
import { useResource } from '../../api/useResource';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { AsyncForm } from '../../components/AsyncForm';
import { Banner } from '../../components/Banner';
import { Button, Card, Field, Input, PageHeader, Select } from '../../components/ui';
import { ActionError, Screen } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';
import { RefStamp } from '../../components/Notices';

/** Wireframe fidelity (spec §3). */
function ProfileForm({ p, etag, onSaved, onStale }: { p: S['Profile']; etag: string | null; onSaved: (p: S['Profile'], e: string | null) => void; onStale: () => void }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const curricula = useResource(() => call(api.GET('/curricula')));
  const [w, setW] = useState<S['ProfileUpdate']>({ display_name: p.display_name, weekly_study_hours_target: p.weekly_study_hours_target, curriculum_version_id: p.curriculum?.reference.reference_version_id ?? null });
  const [err, setErr] = useState<ApiError | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(null);
    try { const r = await call(api.PATCH('/me/profile', { params: { header: { 'If-Match': ifMatch(etag, p.row_version) } }, body: w })); onSaved(r.data, r.etag); }
    catch (x) { const e2 = x as ApiError; if (e2.isStale) onStale(); else setErr(e2); }
  };
  return (
    <AsyncForm error={err} onSubmit={submit} className="flex max-w-[480px] flex-col gap-2">
      <Field label={tc.displayName} name="display_name"><Input maxLength={80} value={w.display_name ?? ''} onChange={e => setW({ ...w, display_name: e.target.value || null })} /></Field>
      <Field label={t.curriculum} name="curriculum_version_id"><Select value={w.curriculum_version_id ?? ''} onChange={e => setW({ ...w, curriculum_version_id: e.target.value || null })}>
        <option value="">—</option>
        {p.curriculum && !(curricula.state.kind === 'ready' && curricula.state.data.some(c => c.reference.reference_version_id === p.curriculum!.reference.reference_version_id)) && (
          <option value={p.curriculum.reference.reference_version_id}>{p.curriculum.program_name} · {p.curriculum.cohort_label} · {p.curriculum.reference.version_label}</option>)}
        {curricula.state.kind === 'ready' && curricula.state.data.map(c => <option key={c.reference.reference_version_id} value={c.reference.reference_version_id}>{c.program_name} · {c.cohort_label} · {c.reference.version_label}{c.reference.is_synthetic ? ' (SYNTHETIC)' : ''}</option>)}
      </Select></Field>
      <Field label={tc.weeklyTarget} name="weekly_study_hours_target"><Input type="number" min={0} max={80} value={w.weekly_study_hours_target ?? ''} onChange={e => setW({ ...w, weekly_study_hours_target: e.target.value === '' ? null : Number(e.target.value) })} /></Field>
      <ActionError error={err} />
      <Button type="submit">{t.save}</Button>
    </AsyncForm>
  );
}

export default function Profile() {
  const { t } = useT();
  const tc = useCopy(copy);
  const r = useResource(() => call(api.GET('/me/profile')));
  return (
    <>
      <PageHeader title={tc.profileTitle} actions={<StatusBadge tone="neutral">{t.wireframe}</StatusBadge>} />
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{(p, etag) => (
        <Card>
          {p.curriculum_is_superseded && <Banner tone="warning" title={tc.curriculumSuperseded} />}
          {p.curriculum && <p className="mb-2"><RefStamp label={t.curriculum} stamp={p.curriculum.reference} /></p>}
          <ProfileForm key={p.row_version} p={p} etag={etag} onSaved={r.replace} onStale={() => r.setStale(true)} />
        </Card>
      )}</Screen>
    </>
  );
}
