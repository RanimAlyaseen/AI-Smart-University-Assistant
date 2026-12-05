import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

const problem = (status: number, code: string, title = code) => ({ status, json: { type: 'about:blank', title, status, code } });

/** Fail any test that logs a console error. */
test.beforeEach(async ({ page }) => {
  page.on('console', m => { if (m.type() === 'error' && !/status of (401|412|500)/.test(m.text())) throw new Error(`console error: ${m.text()}`); });
  await page.addInitScript(() => { try { localStorage.setItem('sua_lang', 'en'); } catch { /* ignore */ } });
});

/** Select a named mock example (Blueprint §8.2) for API calls only — never for third-party requests. */
async function selectExample(page: Page, example: string) {
  await page.route('**/api/v1/**', r => r.continue({ headers: { ...r.request().headers(), prefer: `example=${example}` } }));
}

async function ask(page: Page, example: string) {
  await selectExample(page, example);
  await page.goto('/assistant');
  await page.getByRole('textbox').fill('How are repeated courses counted?');
  await page.getByRole('button', { name: 'Ask' }).click();
}

test.describe('authentication', () => {
  test('signs in against the mock and lands on the dashboard', async ({ page }) => {
    let anon = true;
    await page.route('**/api/v1/auth/session', r => (anon ? r.fulfill(problem(401, 'UNAUTHENTICATED')) : r.continue()));
    await page.goto('/');
    await page.getByLabel('University e-mail').fill('student@synthetic.test');
    await page.getByLabel('Password').fill('correct-horse-1');
    anon = false;
    await page.getByRole('button', { name: 'Sign in' }).click();
    await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
  });
  test('invalid credentials show one generic message', async ({ page }) => {
    await page.route('**/api/v1/auth/session', r => r.fulfill(problem(401, 'UNAUTHENTICATED')));
    await page.route('**/api/v1/auth/login', r => r.fulfill(problem(401, 'INVALID_CREDENTIALS')));
    await page.goto('/');
    await page.getByLabel('University e-mail').fill('a@b.test');
    await page.getByLabel('Password').fill('wrong-password');
    await page.getByRole('button', { name: 'Sign in' }).click();
    await expect(page.getByRole('alert')).toHaveText(/E-mail or password is incorrect/);
  });
});

test.describe('every screen renders', () => {
  for (const [path, heading] of [
    ['/', 'Dashboard'], ['/records', 'Courses & grades'], ['/timetable', 'Weekly timetable'], ['/gpa', 'GPA'],
    ['/graduation', 'Graduation assessment'], ['/assistant', 'Regulation assistant'], ['/plans', 'Study plans'],
    ['/profile', 'Profile'], ['/admin', 'Academic references'],
  ] as const) {
    test(`${path} → ${heading}`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole('heading', { level: 1, name: heading })).toBeVisible();
      await expect(page.getByRole('status').filter({ hasText: 'Loading' })).toHaveCount(0); // not stuck in Loading
    });
  }
});

test.describe('screen states (spec §3)', () => {
  test('Loading shows a spinner with a status label', async ({ page }) => {
    await page.route('**/api/v1/me/gpa*', async r => { await new Promise(res => setTimeout(res, 1500)); await r.continue().catch(() => {}); });
    await page.goto('/gpa');
    await expect(page.getByRole('status')).toHaveText(/Loading/);
  });
  test('Empty shows a message and a primary CTA', async ({ page }) => {
    await page.goto('/plans');
    await expect(page.getByText('You have no study plans yet.')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Create a study plan' })).toBeVisible();
  });
  test('Error shows the problem detail and a Retry button that reloads', async ({ page }) => {
    let fail = true;
    await page.route('**/api/v1/me/graduation-assessment', r => (fail ? r.fulfill({ status: 500, json: { type: 'x', title: 'Internal error', status: 500, detail: 'Try later.', code: 'INTERNAL_ERROR' } }) : r.continue()));
    await page.goto('/graduation');
    await expect(page.getByRole('alert')).toContainText('Try later.');
    fail = false;
    await page.getByRole('button', { name: 'Retry' }).click();
    await expect(page.getByText('Credit progress')).toBeVisible();
  });
  test('Stale Tab: a 412 shows the reload banner', async ({ page }) => {
    await page.route('**/api/v1/me/profile', r => (r.request().method() === 'PATCH' ? r.fulfill(problem(412, 'PRECONDITION_FAILED')) : r.continue()));
    await page.goto('/profile');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('This item changed in another tab.')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Reload' })).toBeVisible();
  });
  test('Stale Tab: a write in another tab flags this tab', async ({ page, context }) => {
    await page.goto('/gpa');
    await expect(page.getByText('Cumulative GPA')).toBeVisible();
    const other = await context.newPage();
    await other.goto('/records');
    await other.getByRole('button', { name: '+ Add record' }).click();
    await other.getByLabel('Requirement code').fill('INTERNSHIP-1');
    await other.getByRole('button', { name: 'Save' }).first().click();
    await expect(page.getByText('This item changed in another tab.')).toBeVisible();
  });
});

test.describe('security headers on writes', () => {
  test('unsafe requests carry X-CSRF-Token and If-Match', async ({ page }) => {
    await page.goto('/profile');
    const req = page.waitForRequest(r => r.method() === 'PATCH' && r.url().includes('/me/profile'));
    await page.getByRole('button', { name: 'Save' }).click();
    const h = (await req).headers();
    expect(h['x-csrf-token']).toBeTruthy();
    expect(h['if-match']).toMatch(/^"\d+"$/);
  });
});

test.describe('academic results come from the API', () => {
  test('GPA unavailable: no GPA number, separate partial-estimate panel', async ({ page }) => {
    await selectExample(page, 'complete_gpa_unavailable_partial_estimate_shown');
    await page.goto('/gpa');
    await expect(page.getByText('Complete GPA unavailable')).toBeVisible();
    await expect(page.getByText('Partial estimate (separate — not a GPA)')).toBeVisible();
  });
  test('graduation shows Unresolved and unresolved ECTS separately', async ({ page }) => {
    await page.goto('/graduation');
    await expect(page.locator('main').getByText(/^\?Unresolved$/).first()).toBeVisible();
    await expect(page.getByText('Unresolved ECTS (shown separately)')).toBeVisible();
  });
  test('stale saved plan offers Regenerate', async ({ page }) => {
    await page.goto('/plans/6b6b0000-0000-4000-8000-000000000001');
    await expect(page.getByText('This saved plan now conflicts with your current timetable.', { exact: false })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Regenerate' })).toBeVisible();
  });
});

test.describe('assistant states (spec §3)', () => {
  test('grounded answer shows citations', async ({ page }) => {
    await ask(page, 'answered');
    await expect(page.getByText('Grounded with citations')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Citations', exact: true })).toBeVisible();
  });
  for (const [example, label] of [
    ['insufficient_evidence_before_generation', 'Insufficient evidence'],
    ['conflicting_evidence', 'Conflicting sources'],
    ['degraded_provider_timeout', 'Degraded mode (saved answers only)'],
  ] as const) {
    test(`${label}: explicit state and no generated answer text`, async ({ page }) => {
      await ask(page, example);
      await expect(page.getByText(label).first()).toBeVisible();
      // no generated answer: the card carries only the fixed notice / passages, never answer_text
      await expect(page.getByText(/do not answer this question|AI service is unavailable|sources conflict on this point/).first()).toBeVisible();
      await expect(page.getByText('[C1]')).toHaveCount(0);
    });
  }
});

test.describe('language and layout', () => {
  test('Arabic switches to RTL', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('button', { name: 'العربية' }).click();
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
    await expect(page.getByRole('heading', { level: 1, name: 'لوحة التحكم' })).toBeVisible();
  });
  test('mobile: no horizontal page overflow', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 });
    for (const path of ['/', '/graduation', '/gpa']) {
      await page.goto(path);
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    }
  });
});

test.describe('admin (wireframe): reference import and content', () => {
  test('imports the documented grading-scheme JSON format', async ({ page }) => {
    await page.goto('/admin');
    await page.getByRole('button', { name: 'Import JSON' }).first().click();
    await page.getByLabel('Choose JSON file').setInputFiles('../docs/architecture/database/import-formats/grading-scheme.ba-v1.1-provisional.json');
    await expect(page.getByLabel('JSON document')).toHaveValue(/"reference_key": "ISU-GRADING"/);
    const req = page.waitForRequest(r => r.method() === 'POST' && r.url().endsWith('/admin/reference-versions/import'));
    await page.getByRole('button', { name: 'Import JSON' }).last().click();
    expect((await req).postDataJSON().metadata.kind).toBe('grading_scheme');
    await expect(page.getByLabel('JSON document')).toHaveCount(0); // form closed after success
  });
  test('rejects invalid JSON before calling the API', async ({ page }) => {
    await page.goto('/admin');
    await page.getByRole('button', { name: 'Import JSON' }).first().click();
    await page.getByLabel('JSON document').fill('{ not json');
    await page.getByRole('button', { name: 'Import JSON' }).last().click();
    await expect(page.getByRole('alert')).toContainText('Invalid JSON');
  });
  test('views and saves draft content with If-Match', async ({ page }) => {
    const draft = { id: 'v1', kind: 'grading_scheme', reference_key: 'ISU-GRADING', version_label: 'draft-1', status: 'draft', is_synthetic: true,
      row_version: 4, allowed_actions: ['verify', 'delete'], content_summary: { item_count: 1, unresolved_items: 0, provisional_items: 0 } };
    await page.route('**/api/v1/admin/reference-versions', r => (r.request().method() === 'GET' ? r.fulfill({ json: [draft] }) : r.continue()));
    await page.goto('/admin');
    await page.getByRole('button', { name: 'Content', exact: true }).click();
    await expect(page.getByLabel('Content')).toBeEditable();
    const req = page.waitForRequest(r => r.method() === 'PUT' && r.url().includes('/content'));
    await page.getByRole('button', { name: 'Save content' }).click();
    expect((await req).headers()['if-match']).toBe('"4"');
  });
});

test.describe('accessibility (axe, WCAG 2.1 A/AA)', () => {
  for (const path of ['/', '/records', '/timetable', '/gpa', '/graduation', '/assistant', '/plans', '/plans/6b6b0000-0000-4000-8000-000000000001', '/profile', '/admin']) {
    test(`${path}: no serious or critical violations`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      await expect(page.getByRole('status').filter({ hasText: 'Loading' })).toHaveCount(0);
      const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
      const bad = r.violations.filter(v => v.impact === 'serious' || v.impact === 'critical');
      expect(bad.map(v => `${v.id}: ${v.nodes.map(n => n.target.join(' ')).slice(0, 3).join(' | ')}`)).toEqual([]);
    });
  }
  test('keyboard: skip link moves focus to the main content', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1, name: 'Dashboard' })).toBeVisible();
    await page.keyboard.press('Tab');
    await expect(page.getByRole('link', { name: 'Skip to content' })).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#main')).toBeFocused();
  });
  test('delete asks for confirmation naming the item; Escape cancels', async ({ page }) => {
    await page.goto('/plans/6b6b0000-0000-4000-8000-000000000001');
    let deleted = false;
    page.on('request', r => { if (r.method() === 'DELETE') deleted = true; });
    await page.getByRole('button', { name: 'Delete', exact: true }).first().click();
    const dlg = page.getByRole('dialog');
    await expect(dlg).toContainText('Week 10 revision');
    await page.keyboard.press('Escape');
    await expect(dlg).toBeHidden();
    expect(deleted).toBe(false);
  });
});
