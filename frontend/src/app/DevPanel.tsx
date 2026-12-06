import { useState } from 'react';
import { getMockExample, setMockExample } from '../api/client';

/** DEV ONLY: pick the mock server's named example per endpoint (Blueprint §8.2), to demo every UI state. */
const OPTIONS: Record<string, string[]> = {
  '/me/gpa': ['complete_gpa_available', 'complete_gpa_unavailable_partial_estimate_shown'],
  '/me/graduation-assessment': ['unresolved'],
  '/assistant/questions': ['answered', 'insufficient_evidence_before_generation', 'insufficient_evidence_model_declined', 'conflicting_evidence', 'degraded_provider_timeout'],
  '/me/study-plans/{planId}': ['saved_plan_stale_after_timetable_change'],
  '/me/dashboard': ['partial_gpa_and_stale_plan'],
};

export function DevPanel() {
  const [open, setOpen] = useState(false);
  const [, force] = useState(0);
  if (!import.meta.env.DEV || import.meta.env.VITE_MOCK_MODE !== 'true') return null;
  return (
    <div className="fixed bottom-2 end-2 z-50 text-xs">
      {open && (
        <div className="mb-1 w-[320px] rounded-card border border-line bg-white p-2 shadow-lg">
          <p className="mb-1 font-bold text-text">Mock scenarios (Prefer: example=…)</p>
          {Object.entries(OPTIONS).map(([path, opts]) => (
            <label key={path} className="mb-1 flex flex-col">
              <code className="text-muted">{path}</code>
              <select className="rounded-btn border border-line p-1" value={getMockExample(path) ?? ''}
                onChange={e => { setMockExample(path, e.target.value || null); force(x => x + 1); }}>
                <option value="">(first example)</option>
                {opts.map(o => <option key={o}>{o}</option>)}
              </select>
            </label>
          ))}
          <p className="text-muted">Reload the screen after changing.</p>
        </div>
      )}
      <button className="rounded-btn bg-primaryDark px-1 py-1 font-semibold text-white" onClick={() => setOpen(o => !o)}>⚙ Mock</button>
    </div>
  );
}
