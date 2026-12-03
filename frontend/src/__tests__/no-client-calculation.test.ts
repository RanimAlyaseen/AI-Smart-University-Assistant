import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

/** Implementation rule: no client-side academic calculations (GPA/ECTS come strictly from the API). */
const featuresDir = join(import.meta.dirname, '..', 'features');
const files = readdirSync(featuresDir).flatMap(d => readdirSync(join(featuresDir, d)).filter(f => f.endsWith('.tsx')).map(f => join(d, f)));

describe('no client-side academic calculation', () => {
  it.each(files)('%s does not aggregate grades or credits', f => {
    const src = readFileSync(join(featuresDir, f), 'utf8');
    // summing/averaging GPA, points or ECTS on the client is forbidden
    expect(src).not.toMatch(/\.reduce\s*\(/);
    expect(src).not.toMatch(/(gpa|ects|points)\w*\s*[*/+-]=?\s*\w/i);
  });
});
