import { readFileSync } from 'node:fs';
import { parse } from 'yaml';
import { describe, expect, it } from 'vitest';
import examples from '../test/fixtures/contract-examples.json';

/** The component-test fixtures must equal the contract's named examples (run `npm run gen:fixtures` after a contract change). */
describe('contract fixtures', () => {
  it('match docs/architecture/openapi/openapi.yaml', () => {
    const spec = parse(readFileSync(new URL('../../../docs/architecture/openapi/openapi.yaml', import.meta.url), 'utf8'));
    const ex = (path: string, method = 'get') =>
      Object.fromEntries(Object.entries(spec.paths[path][method].responses['200'].content['application/json'].examples as Record<string, { value: unknown }>).map(([k, v]) => [k, v.value]));
    expect(examples).toEqual({ assistant: ex('/assistant/questions', 'post'), gpa: ex('/me/gpa'), graduation: ex('/me/graduation-assessment'), dashboard: ex('/me/dashboard') });
  });
});
