// @vitest-environment jsdom
import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { ReactNode } from 'react';
import type { S } from '../api/client';
import examples from '../test/fixtures/contract-examples.json';
import { StatusBadge } from '../components/StatusBadge';
import { Banner } from '../components/Banner';
import { GpaFigure } from '../components/GpaFigure';
import { AnswerView } from '../features/assistant/AssistantPage';
import { I18nProvider } from '../i18n/I18n';

afterEach(cleanup);
const wrap = (ui: ReactNode) => render(<I18nProvider>{ui}</I18nProvider>);
const assistant = examples.assistant as unknown as Record<string, S['AssistantAnswer']>;
const gpa = examples.gpa as unknown as Record<string, S['GpaResult']>;

describe('StatusBadge and Banner (one status vocabulary)', () => {
  it('always carries a text label (never colour alone)', () => {
    render(<StatusBadge tone="unresolved">Unresolved</StatusBadge>);
    expect(screen.getByText('Unresolved')).toBeTruthy();
  });
  it('Banner announces its title and exposes its action', () => {
    render(<Banner tone="info" role="alert" title="Changed in another tab" action={<button>Reload</button>}>Reload first</Banner>);
    const b = screen.getByRole('alert');
    expect(within(b).getByText('Changed in another tab')).toBeTruthy();
    expect(within(b).getByRole('button', { name: 'Reload' })).toBeTruthy();
  });
});

describe('assistant answer renderer — every state from the contract examples', () => {
  const clarification: S['AssistantAnswer'] = {
    ...assistant.insufficient_evidence_before_generation,
    answer_status: 'clarification_needed',
    clarification_question: 'Do you mean the undergraduate or the associate-degree regulation?',
    uncertainty_notice: null,
  };
  const cases: [string, S['AssistantAnswer'], string][] = [
    ['answered', assistant.answered, 'Grounded with citations'],
    ['insufficient (before generation)', assistant.insufficient_evidence_before_generation, 'Insufficient evidence'],
    ['insufficient (model declined)', assistant.insufficient_evidence_model_declined, 'Insufficient evidence'],
    ['conflicting', assistant.conflicting_evidence, 'Conflicting sources'],
    ['clarification', clarification, 'Clarification needed'],
    ['degraded', assistant.degraded_provider_timeout, 'Degraded mode (saved answers only)'],
  ];
  it.each(cases)('%s → explicit status label', (_n, a, label) => {
    wrap(<AnswerView a={a} />);
    expect(screen.getAllByText(label).length).toBeGreaterThan(0);
  });
  it.each(cases.filter(([, a]) => a.answer_status !== 'answered'))('%s → shows no answer_text (no free-form AI text)', (_n, a) => {
    const { container } = wrap(<AnswerView a={{ ...a, answer_text: 'MODEL PROSE THAT MUST NOT APPEAR' }} />);
    expect(container.textContent).not.toContain('MODEL PROSE THAT MUST NOT APPEAR');
  });
  it('answered → answer text is rendered as plain text, never as HTML', () => {
    const { container } = wrap(<AnswerView a={{ ...assistant.answered, answer_text: '<img src=x onerror=alert(1)> plain' }} />);
    expect(container.querySelector('img')).toBeNull();
    expect(container.textContent).toContain('<img src=x onerror=alert(1)> plain');
  });
  it('degraded → verbatim passages are shown', () => {
    const a = assistant.degraded_provider_timeout;
    const { container } = wrap(<AnswerView a={a} />);
    expect(container.textContent).toContain(a.retrieved_passages[0].excerpt);
  });
  it('conflicting → both conflicting citations are shown', () => {
    const a = assistant.conflicting_evidence;
    wrap(<AnswerView a={a} />);
    for (const id of a.conflict!.citation_ids) expect(screen.getAllByText(id).length).toBeGreaterThan(0);
  });
});

describe('GPA panel — both states from the contract examples', () => {
  it('available → shows the API display value', () => {
    const g = gpa.complete_gpa_available;
    wrap(<GpaFigure g={g} />);
    expect(screen.getByText(g.gpa!.display)).toBeTruthy();
    expect(screen.queryByText('Partial estimate')).toBeNull();
  });
  it('unavailable → no GPA number; partial estimate in its own labelled panel', () => {
    const g = gpa.complete_gpa_unavailable_partial_estimate_shown;
    const { container } = wrap(<GpaFigure g={g} />);
    expect(screen.getByText('Complete GPA unavailable')).toBeTruthy();
    expect(screen.getByText('Partial estimate')).toBeTruthy();
    expect(container.textContent).toContain(g.partial_estimate!.estimate.display);
    for (const r of g.unavailable_reasons) expect(container.textContent).toContain(r);
  });
});
