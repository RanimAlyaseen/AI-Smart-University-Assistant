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

type RV = S['ReferenceVersion'];
type Lifecycle = '/admin/reference-versions/{versionId}/return-to-draft' | '/admin/reference-versions/{versionId}/publish' | '/admin/reference-versions/{versionId}/archive';

/** Academic periods (FR-15, TC-30). Wireframe fidelity. */
function PeriodsSection() {
  const { t } = useT();
  const tc = useCopy(copy);
  const r = useResource(() => call(api.GET('/academic-periods')));
  const blank: S['AcademicPeriodWrite'] = { academic_year: '', term: 'fall', start_date: null, end_date: null, dates_are_synthetic: true };
  const [w, setW] = useState<S['AcademicPeriodWrite'] | null>(null);
  const [edit, setEdit] = useState<S['AcademicPeriod'] | null>(null);
  const [err, setErr] = useState<ApiError | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault(); if (!w) return; setErr(null);
    try {
      const res = edit
        ? await r.mutate(() => call(api.PATCH('/admin/academic-periods/{periodId}', { params: { path: { periodId: edit.id }, header: { 'If-Match': ifMatch(null, edit.row_version) } }, body: w })))
        : await call(api.POST('/admin/academic-periods', { body: w }));
      if (res === STALE) return;
      setW(null); setEdit(null); void r.reload();
    } catch (x) { setErr(x as ApiError); }
  };
  return (
    <Card title={tc.periods} className="mb-2" actions={<Button variant="secondary" onClick={() => { setEdit(null); setW(blank); }}>+ {tc.newPeriod}</Button>}>
      {w && (
        <AsyncForm error={err} onSubmit={submit} className="mb-2 flex flex-wrap items-end gap-1 rounded-btn bg-bg p-1">
          <Field label={tc.yearLabel} name="academic_year"><Input required placeholder="2026-2027" pattern={'\\d{4}-\\d{4}'} value={w.academic_year} onChange={e => setW({ ...w, academic_year: e.target.value })} /></Field>
          <Field label={tc.termLabel} name="term"><Select value={w.term} onChange={e => setW({ ...w, term: e.target.value as 'fall' })}>{['fall', 'spring', 'summer'].map(x => <option key={x}>{x}</option>)}</Select></Field>
          <Field label={t.startDate} name="start_date"><Input type="date" value={w.start_date ?? ''} onChange={e => setW({ ...w, start_date: e.target.value || null })} /></Field>
          <Field label={t.endDate} name="end_date"><Input type="date" value={w.end_date ?? ''} onChange={e => setW({ ...w, end_date: e.target.value || null })} /></Field>
          <label className="flex items-center gap-1 text-sm"><input type="checkbox" checked={!!w.dates_are_synthetic} onChange={e => setW({ ...w, dates_are_synthetic: e.target.checked })} />SYNTHETIC</label>
          <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => { setW(null); setEdit(null); }}>{t.cancel}</Button>
        </AsyncForm>)}
      <ActionError error={err} />
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{list => list.length === 0 ? <Empty message={t.noPeriods} cta={<Button onClick={() => setW(blank)}>{tc.newPeriod}</Button>} /> : (
        <Table head={[tc.yearLabel, tc.termLabel, t.startDate, t.endDate, '']}>{list.map(p => (
          <tr key={p.id}><Td>{p.academic_year}</Td><Td>{p.term}</Td><Td>{p.start_date ?? '—'}</Td><Td>{p.end_date ?? '—'}{p.dates_are_synthetic && <> <StatusBadge tone="warning">SYNTHETIC</StatusBadge></>}</Td>
            <Td><Button variant="ghost" onClick={() => { setEdit(p); setW({ academic_year: p.academic_year, term: p.term, start_date: p.start_date, end_date: p.end_date, dates_are_synthetic: p.dates_are_synthetic }); }}>{t.edit}</Button></Td></tr>))}</Table>)}
      </Screen>
    </Card>
  );
}

/** Import a reference version from the documented JSON import format (docs/architecture/database/import-formats). */
function ImportCard({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const [text, setText] = useState('');
  const [err, setErr] = useState<ApiError | null>(null);
  const [parseErr, setParseErr] = useState<string | null>(null);
  const loadFile = async (f: File | undefined) => { if (f) setText(await f.text()); };
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(null); setParseErr(null);
    let doc: S['ReferenceImport'];
    try { doc = JSON.parse(text); } catch (x) { setParseErr(`${tc.invalidJson}: ${(x as Error).message}`); return; }
    try { await call(api.POST('/admin/reference-versions/import', { body: doc })); onDone(); } catch (x) { setErr(x as ApiError); }
  };
  return (
    <Card title={tc.importJson} className="mb-2">
      <AsyncForm error={err} onSubmit={submit} className="flex flex-col gap-1">
        <input type="file" accept="application/json,.json" aria-label={tc.chooseJsonFile} onChange={e => void loadFile(e.target.files?.[0])} className="text-sm" />
        <textarea aria-label={tc.jsonDocument} className="min-h-[160px] rounded-btn border border-line p-1 font-mono text-xs" value={text} onChange={e => setText(e.target.value)} placeholder='{ "metadata": { ... }, "content": { ... } }' />
        {parseErr && <p role="alert" className="rounded-btn bg-errorBg p-1 text-sm text-error">! {parseErr}</p>}
        <ActionError error={err} />
        <div className="flex gap-1"><Button type="submit" disabled={!text.trim()}>{tc.importJson}</Button><Button type="button" variant="ghost" onClick={onCancel}>{t.cancel}</Button></div>
      </AsyncForm>
    </Card>
  );
}

/** View a version's content (export format); drafts can be edited (PUT, If-Match) and metadata updated (PATCH). */
function ContentCard({ v, onClose, onChanged, onStale }: { v: RV; onClose: () => void; onChanged: () => void; onStale: () => void }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const r = useResource(() => call(api.GET('/admin/reference-versions/{versionId}/content', { params: { path: { versionId: v.id } } })), [v.id]);
  const isDraft = v.status === 'draft';
  const [text, setText] = useState<string | null>(null);
  const [meta, setMeta] = useState({ version_label: v.version_label, source_citation: v.source_citation ?? '' });
  const [report, setReport] = useState<S['ContentValidationReport'] | null>(null);
  const [err, setErr] = useState<ApiError | null>(null);
  const [parseErr, setParseErr] = useState<string | null>(null);
  const saveContent = async (current: string) => {
    setErr(null); setParseErr(null); setReport(null);
    let doc: S['ReferenceContent'];
    try { doc = JSON.parse(current); } catch (x) { setParseErr(`${tc.invalidJson}: ${(x as Error).message}`); return; }
    try {
      const res = await call(api.PUT('/admin/reference-versions/{versionId}/content', { params: { path: { versionId: v.id }, header: { 'If-Match': ifMatch(null, v.row_version) } }, body: doc }));
      setReport(res.data); onChanged();
    } catch (x) { const e2 = x as ApiError; if (e2.isStale) onStale(); else setErr(e2); }
  };
  const saveMeta = async () => {
    setErr(null);
    try {
      await call(api.PATCH('/admin/reference-versions/{versionId}', { params: { path: { versionId: v.id }, header: { 'If-Match': ifMatch(null, v.row_version) } }, body: { version_label: meta.version_label, source_citation: meta.source_citation || null } }));
      onChanged();
    } catch (x) { const e2 = x as ApiError; if (e2.isStale) onStale(); else setErr(e2); }
  };
  return (
    <Card title={`${tc.content}: ${v.reference_key} · ${v.version_label}`} className="mb-2" actions={<Button variant="ghost" onClick={onClose}>{tc.close}</Button>}>
      {isDraft && (
        <div className="mb-2 flex flex-wrap items-end gap-1">
          <Field label={t.version} name="version_label"><Input value={meta.version_label} onChange={e => setMeta({ ...meta, version_label: e.target.value })} /></Field>
          <Field label="Citation" name="source_citation"><Input value={meta.source_citation} onChange={e => setMeta({ ...meta, source_citation: e.target.value })} /></Field>
          <Button variant="secondary" onClick={() => void saveMeta()}>{t.save}</Button>
        </div>)}
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{doc => {
        const current = text ?? JSON.stringify(doc, null, 2);
        return (
          <div className="flex flex-col gap-1">
            <textarea aria-label={tc.content} readOnly={!isDraft} className="min-h-[240px] rounded-btn border border-line p-1 font-mono text-xs" value={current} onChange={e => setText(e.target.value)} />
            {isDraft && <div><Button onClick={() => void saveContent(current)}>{tc.saveContent}</Button></div>}
          </div>
        );
      }}</Screen>
      {parseErr && <p role="alert" className="mt-1 rounded-btn bg-errorBg p-1 text-sm text-error">! {parseErr}</p>}
      <div className="mt-1"><ActionError error={err} /></div>
      {report && (
        <div className={`mt-1 rounded-btn p-1 text-sm ${report.valid ? 'bg-infoBg text-info' : 'bg-errorBg text-error'}`}>
          <StatusBadge tone={report.valid ? 'success' : 'error'}>{report.valid ? t.b_valid : t.b_error}</StatusBadge>
          {' '}<span className="text-unresolved">{report.unresolved_items} ?</span> · <span className="text-warning">{report.provisional_items} ~</span>
          {[...report.errors, ...report.warnings].length > 0 && <ul className="list-disc ps-3">{[...report.errors, ...report.warnings].map((f, i) => <li key={i}>{f.field}: {f.message}</li>)}</ul>}
        </div>)}
    </Card>
  );
}

/** Wireframe fidelity (spec §3). Actions shown are exactly the server's `allowed_actions` (SM-01). */
export default function Admin() {
  const { t } = useT();
  const tc = useCopy(copy);
  const [kind, setKind] = useState<'' | RV['kind']>('');
  const r = useResource(() => call(api.GET('/admin/reference-versions', { params: { query: kind ? { kind } : {} } })), [kind]);
  const [err, setErr] = useState<ApiError | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [nw, setNw] = useState<S['ReferenceVersionCreate']>({ kind: 'grading_scheme', reference_key: '', version_label: '', is_synthetic: true });
  const [verifyFor, setVerifyFor] = useState<RV | null>(null);
  const [importing, setImporting] = useState(false);
  const [contentFor, setContentFor] = useState<RV | null>(null);
  const [confirm, confirmDialog] = useConfirm();
  const [vr, setVr] = useState({ verified_by_name: '', verification_evidence: '', source_citation: '' });

  const run = async (fn: () => Promise<unknown>) => { setErr(null); setInfo(null); try { if ((await r.mutate(fn)) !== STALE) void r.reload(); } catch (x) { setErr(x as ApiError); } };
  const lifecycle = (v: RV, p: Lifecycle) => run(() => call(api.POST(p, { params: { path: { versionId: v.id }, header: { 'If-Match': ifMatch(null, v.row_version) } } })));
  const validate = async (v: RV) => {
    setErr(null);
    try { const rep = await call(api.POST('/admin/reference-versions/{versionId}/validate', { params: { path: { versionId: v.id } } })); setInfo(JSON.stringify(rep.data)); }
    catch (x) { setErr(x as ApiError); }
  };
  const create = (e: FormEvent) => { e.preventDefault(); void run(() => call(api.POST('/admin/reference-versions', { body: nw }))).then(() => setCreating(false)); };
  const verify = (e: FormEvent) => {
    e.preventDefault(); if (!verifyFor) return;
    void run(() => call(api.POST('/admin/reference-versions/{versionId}/verify', { params: { path: { versionId: verifyFor.id }, header: { 'If-Match': ifMatch(null, verifyFor.row_version) } }, body: { ...vr, confirm_content_matches_source: true } }))).then(() => setVerifyFor(null));
  };

  return (
    <>
      <PageHeader title={tc.adminTitle} actions={<><StatusBadge tone="neutral">{t.wireframe}</StatusBadge><Button variant="secondary" onClick={() => setImporting(true)}>{tc.importJson}</Button><Button onClick={() => setCreating(true)}>+ {tc.newReference}</Button></>} />
      {confirmDialog}
      <PeriodsSection />
      {importing && <ImportCard onCancel={() => setImporting(false)} onDone={() => { setImporting(false); r.reload(); }} />}
      {contentFor && <ContentCard key={contentFor.id} v={contentFor} onClose={() => setContentFor(null)} onChanged={r.reload} onStale={() => r.setStale(true)} />}
      {creating && (
        <Card title={tc.newReference} className="mb-2">
          <AsyncForm error={err} onSubmit={create} className="flex flex-wrap items-end gap-1">
            <Field label={tc.kind} name="kind"><Select value={nw.kind} onChange={e => setNw({ ...nw, kind: e.target.value as RV['kind'] })}>{['grading_scheme', 'curriculum', 'regulation'].map(k => <option key={k}>{k}</option>)}</Select></Field>
            <Field label={tc.key} name="reference_key"><Input required value={nw.reference_key} onChange={e => setNw({ ...nw, reference_key: e.target.value })} /></Field>
            <Field label={t.version} name="version_label"><Input required value={nw.version_label} onChange={e => setNw({ ...nw, version_label: e.target.value })} /></Field>
            <label className="flex items-center gap-1 text-sm"><input type="checkbox" checked={nw.is_synthetic} onChange={e => setNw({ ...nw, is_synthetic: e.target.checked })} />SYNTHETIC</label>
            <Button type="submit">{t.save}</Button><Button type="button" variant="ghost" onClick={() => setCreating(false)}>{t.cancel}</Button>
          </AsyncForm>
        </Card>)}
      {verifyFor && (
        <Card title={`${tc.verify}: ${verifyFor.reference_key} ${verifyFor.version_label}`} className="mb-2">
          <AsyncForm error={err} onSubmit={verify} className="flex flex-wrap items-end gap-1">
            <Field label="Verifier" name="verified_by_name"><Input required value={vr.verified_by_name} onChange={e => setVr({ ...vr, verified_by_name: e.target.value })} /></Field>
            <Field label="Evidence" name="verification_evidence"><Input required value={vr.verification_evidence} onChange={e => setVr({ ...vr, verification_evidence: e.target.value })} /></Field>
            <Field label="Citation" name="source_citation"><Input required value={vr.source_citation} onChange={e => setVr({ ...vr, source_citation: e.target.value })} /></Field>
            <Button type="submit">{tc.verify}</Button><Button type="button" variant="ghost" onClick={() => setVerifyFor(null)}>{t.cancel}</Button>
          </AsyncForm>
        </Card>)}
      <div className="mb-2"><Field label={tc.kind} name="kind"><Select value={kind} onChange={e => setKind(e.target.value as RV['kind'])}><option value="">—</option>{['grading_scheme', 'curriculum', 'regulation'].map(k => <option key={k}>{k}</option>)}</Select></Field></div>
      <ActionError error={err} />
      {info && <pre className="mb-2 overflow-x-auto rounded-btn bg-infoBg p-1 text-xs text-info">{info}</pre>}
      <Screen res={r.state} stale={r.stale} reload={r.reload}>{list => list.length === 0 ? <Empty message={tc.noReferences} cta={<Button onClick={() => setCreating(true)}>{tc.newReference}</Button>} /> : (
        <Card>
          <Table head={[tc.kind, tc.key, t.version, t.status, tc.items, tc.actions]}>{list.map(v => (
            <tr key={v.id}>
              <Td>{v.kind}</Td><Td><code>{v.reference_key}</code>{v.is_synthetic && <> <StatusBadge tone="warning">SYNTHETIC</StatusBadge></>}</Td><Td>{v.version_label}</Td>
              <Td><StatusBadge tone={toneFor(v.status)}>{t[`b_${v.status}`]}</StatusBadge></Td>
              <Td className="text-xs">{v.content_summary.item_count} · <span className="text-unresolved">{v.content_summary.unresolved_items} ?</span> · <span className="text-warning">{v.content_summary.provisional_items} ~</span></Td>
              <Td><div className="flex flex-wrap gap-1">
                <Button variant="ghost" onClick={() => setContentFor(v)}>{tc.content}</Button>
                {v.status === 'draft' && <Button variant="ghost" onClick={() => void validate(v)}>{tc.validate}</Button>}
                {v.allowed_actions.includes('verify') && <Button variant="secondary" onClick={() => setVerifyFor(v)}>{tc.verify}</Button>}
                {v.allowed_actions.includes('return_to_draft') && <Button variant="ghost" onClick={() => void lifecycle(v, '/admin/reference-versions/{versionId}/return-to-draft')}>{tc.returnToDraft}</Button>}
                {v.allowed_actions.includes('publish') && <Button onClick={() => void lifecycle(v, '/admin/reference-versions/{versionId}/publish')}>{tc.publish}</Button>}
                {v.allowed_actions.includes('archive') && <Button variant="ghost" onClick={() => void lifecycle(v, '/admin/reference-versions/{versionId}/archive')}>{tc.archive}</Button>}
                {v.allowed_actions.includes('delete') && <Button variant="danger" onClick={async () => { if (await confirm(`${v.reference_key} · ${v.version_label}`)) void run(() => call(api.DELETE('/admin/reference-versions/{versionId}', { params: { path: { versionId: v.id }, header: { 'If-Match': ifMatch(null, v.row_version) } } }))); }}>{t.delete}</Button>}
              </div></Td>
            </tr>))}</Table>
        </Card>)}
      </Screen>
    </>
  );
}
