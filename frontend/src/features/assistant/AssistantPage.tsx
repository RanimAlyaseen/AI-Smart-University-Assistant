import { useState, type FormEvent } from 'react';
import { api, ApiError, call, type S } from '../../api/client';
import { useCopy, useT } from '../../i18n/useT';
import { copy } from './copy';
import { Banner } from '../../components/Banner';
import { useResource } from '../../api/useResource';
import { Button, Card, PageHeader } from '../../components/ui';
import { ActionError, Empty, Loading } from '../../components/States';
import { StatusBadge } from '../../components/StatusBadge';
import { toneFor } from '../../components/tone';
import { AdvisoryNotice, RefStamp } from '../../components/Notices';

function CitationList({ items }: { items: S['Citation'][] }) {
  const { t } = useT();
  return (
    <ol className="flex flex-col gap-1">{items.map(c => (
      <li key={c.citation_id} id={`cite-${c.citation_id}`} className="rounded-btn border border-line p-1 text-sm">
        <p><StatusBadge tone="info">{c.citation_id}</StatusBadge> <strong>{c.document_title}</strong>{c.article_no && ` · Art. ${c.article_no}`}{c.heading && ` · ${c.heading}`}</p>
        <blockquote className="my-1 border-s-4 border-primary ps-1 italic text-text">“{c.quote}”</blockquote>
        <RefStamp label={t.version} stamp={c.document} />
        {c.source_url && <a className="ms-1 text-xs text-info underline" href={c.source_url} target="_blank" rel="noreferrer">source</a>}
      </li>))}
    </ol>
  );
}

/** Renders strictly from structured fields. answer_text is shown only for `answered` (server-built from validated claims), as plain text. */
export function AnswerView({ a }: { a: S['AssistantAnswer'] }) {
  const { t } = useT();
  const tc = useCopy(copy);
  const titles: Record<S['AssistantAnswer']['answer_status'], string> = {
    answered: t.st_answered, insufficient_evidence: t.st_insufficient, conflicting_evidence: t.st_conflicting,
    clarification_needed: t.st_clarification, degraded_cited_passages: t.st_degraded,
  };
  const containerTone = { answered: 'border-success/40', insufficient_evidence: 'border-warning/40 bg-warningBg', conflicting_evidence: 'border-error/40 bg-errorBg',
    clarification_needed: 'border-info/40 bg-infoBg', degraded_cited_passages: 'border-unresolved/40' }[a.answer_status];
  return (
    <Card className={containerTone} title={<span className="flex flex-wrap items-center gap-1"><StatusBadge tone={toneFor(a.answer_status)}>{titles[a.answer_status]}</StatusBadge><code className="text-xs text-muted">{a.generation_mode}</code></span>}>
      {a.answer_status === 'answered' && a.answer_text && <p className="whitespace-pre-wrap text-base text-text">{a.answer_text}</p>}
      {a.answer_status === 'clarification_needed' && a.clarification_question && <p className="text-base font-semibold text-info">{a.clarification_question}</p>}
      {(a.answer_status === 'insufficient_evidence' || a.answer_status === 'degraded_cited_passages' || a.answer_status === 'conflicting_evidence') && !a.uncertainty_notice && (
        <p className="text-sm font-semibold text-muted">{tc.noAnswerText}</p>
      )}
      {a.uncertainty_notice && <p className={`mt-1 text-sm font-semibold ${a.answer_status === 'conflicting_evidence' ? 'text-error' : a.answer_status === 'degraded_cited_passages' ? 'text-unresolved' : 'text-warning'}`}>{a.uncertainty_notice}</p>}
      {a.degradation_reason && <p className="mt-1 text-xs text-unresolved">{tc.degradedReason}: <code>{a.degradation_reason}</code></p>}
      {a.conflict ? (
        <>
          <h3 className="mb-1 mt-2 text-sm text-error">! {t.st_conflicting}: {a.conflict.citation_ids.join(' ↔ ')}</h3>
          <div className="grid gap-1 md:grid-cols-2">{a.conflict.citation_ids.map(id => <CitationList key={id} items={a.citations.filter(c => c.citation_id === id)} />)}</div>
        </>
      ) : a.citations.length > 0 && <><h3 className="mb-1 mt-2 text-sm">{tc.citations}</h3><CitationList items={a.citations} /></>}

      {a.retrieved_passages.length > 0 && (
        <>
          <h3 className="mb-1 mt-2 flex items-center gap-1 text-sm">{tc.passages} <StatusBadge tone="unresolved">{t.b_degraded}</StatusBadge></h3>
          <ol className="flex flex-col gap-1">{a.retrieved_passages.map(p => (
            <li key={p.passage_id} className="rounded-btn border border-line bg-white p-1 text-sm">
              <p><strong>{p.document_title}</strong>{p.article_no && ` · Art. ${p.article_no}`}{p.heading && ` · ${p.heading}`}</p>
              <p className="my-1 whitespace-pre-wrap">{p.excerpt}</p>
              <RefStamp label={t.version} stamp={p.document} />
            </li>))}
          </ol>
        </>
      )}

      <details className="mt-2 text-xs">
        <summary className="cursor-pointer font-semibold text-muted">{tc.checks}</summary>
        <div className="mt-1 flex flex-wrap gap-1">{Object.entries(a.checks).map(([k, v]) => <StatusBadge key={k} tone={toneFor(v)}>{k}: {v}</StatusBadge>)}</div>
      </details>
      <AdvisoryNotice advisory={a.advisory} />
    </Card>
  );
}

export default function Assistant() {
  const { lang } = useT();
  const tc = useCopy(copy);
  const [q, setQ] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<ApiError | null>(null);
  // Guidelines §5: /health llm_provider not ok → degraded banner before the student asks.
  const health = useResource(() => call(api.GET('/health')));
  const [answer, setAnswer] = useState<{ q: string; a: S['AssistantAnswer'] } | null>(null);

  const ask = async (e: FormEvent) => {
    e.preventDefault();
    if (!q.trim()) return;
    setBusy(true); setErr(null);
    try {
      const r = await call(api.POST('/assistant/questions', { body: { question: q.trim(), language: 'en' } }));
      setAnswer({ q: q.trim(), a: r.data });
    } catch (x) {
      setErr(x as ApiError);
    } finally { setBusy(false); }
  };

  return (
    <>
      <PageHeader title={tc.assistantTitle} />
      <form onSubmit={ask} className="mb-2 flex flex-col gap-1 md:flex-row">
        <textarea className="min-h-[80px] flex-1 rounded-btn border border-line bg-white p-1 text-sm" maxLength={1000} value={q}
          onChange={e => setQ(e.target.value)} placeholder={tc.askPlaceholder} aria-label={tc.askPlaceholder} />
        <Button type="submit" disabled={busy || !q.trim()}>{tc.ask}</Button>
      </form>
      {health.state.kind === 'ready' && health.state.data.llm_provider !== 'ok' && <Banner tone="unresolved" title={tc.llmDown} />}
      {lang === 'ar' && <Banner tone="info" title={tc.assistantEnOnly} />}
      <ActionError error={err} />
      <div aria-live="polite">{busy ? <Loading label={tc.assistantLongWait} /> : answer ? (
        <div className="flex flex-col gap-1"><p className="text-sm text-muted">Q: {answer.q}</p><AnswerView a={answer.a} /></div>
      ) : !err && <Empty message={tc.assistantEmpty} />}</div>
    </>
  );
}
