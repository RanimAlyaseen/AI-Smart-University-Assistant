// Regenerates src/test/fixtures/contract-examples.json from the named examples in openapi.yaml,
// so component tests render exactly what the contract (and the mock) returns.
import { readFileSync, writeFileSync } from 'node:fs';
import { parse } from 'yaml';

const spec = parse(readFileSync(new URL('../../docs/architecture/openapi/openapi.yaml', import.meta.url), 'utf8'));
const ex = (path, method = 'get') =>
  Object.fromEntries(Object.entries(spec.paths[path][method].responses['200'].content['application/json'].examples).map(([k, v]) => [k, v.value]));
const out = { assistant: ex('/assistant/questions', 'post'), gpa: ex('/me/gpa'), graduation: ex('/me/graduation-assessment'), dashboard: ex('/me/dashboard') };
writeFileSync(new URL('../src/test/fixtures/contract-examples.json', import.meta.url), JSON.stringify(out, null, 1) + '\n');
console.log('fixtures:', Object.fromEntries(Object.entries(out).map(([k, v]) => [k, Object.keys(v)])));
