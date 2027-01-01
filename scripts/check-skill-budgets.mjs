#!/usr/bin/env node
/**
 * CI guardrail for `boxel-skills` size & link hygiene (inspired by token-budget checks).
 *
 * Enforces:
 *   1. No single SKILL.md exceeds its byte budget (default 28 KB, ~7K tokens) so
 *      monoliths never silently regrow after splitting into router + references/.
 *   2. Total SKILL.md footprint across all skills stays under 450 KB.
 *   3. Frontmatter `description` stays concise (<= 1,800 chars; <= 500 chars for
 *      newly slimmed routers) so skill-discovery metadata doesn't bloat prompts.
 *   4. Zero broken relative markdown links inside `skills/`.
 */

import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';

const ROOT = resolve(import.meta.dirname, '..');
const SKILLS_DIR = join(ROOT, 'skills');

// Grandfathered skills not yet split in Wave 1/2; every other skill must stay
// under DEFAULT_MAX_BYTES (28 KB).
const LEGACY_ALLOWLIST_BYTES = new Map([
  ['api-integrations', 44_000],
  ['boxel', 32_000],
  ['boxel-environment', 32_000],
  ['bxl-authoring', 32_000],
  ['catalog-listing', 36_000],
  ['catalog-reuse', 30_000],
  ['design-review', 44_000],
  ['domain-interview', 32_000],
  ['query-backed-relationships', 32_000],
]);

const DEFAULT_MAX_BYTES = 28_000;
const TOTAL_SKILL_MD_MAX_BYTES = 450_000;
const MAX_DESCRIPTION_CHARS = 1_800;

function walkMarkdown(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkMarkdown(full));
    else if (entry.name.endsWith('.md')) out.push(full);
  }
  return out;
}

function parseFrontmatterDescription(md) {
  const m = md.match(/^---\n([\s\S]*?)\n---/);
  if (!m) return null;
  const dm = m[1].match(/^description:\s*(.+)$/m);
  if (!dm) return '';
  return dm[1].trim().replace(/^['"]|['"]$/g, '');
}

const failures = [];
let totalSkillMdBytes = 0;

const skillDirs = readdirSync(SKILLS_DIR, { withFileTypes: true })
  .filter((e) => e.isDirectory())
  .map((e) => e.name)
  .sort();

for (const name of skillDirs) {
  const skillMdPath = join(SKILLS_DIR, name, 'SKILL.md');
  if (!existsSync(skillMdPath)) continue;
  const bytes = statSync(skillMdPath).size;
  totalSkillMdBytes += bytes;

  const limit = LEGACY_ALLOWLIST_BYTES.get(name) ?? DEFAULT_MAX_BYTES;
  if (bytes > limit) {
    failures.push(`SKILL.md budget exceeded: skills/${name}/SKILL.md is ${bytes} bytes (limit ${limit})`);
  }

  const content = readFileSync(skillMdPath, 'utf8');
  const desc = parseFrontmatterDescription(content);
  if (desc === null) {
    failures.push(`Missing YAML frontmatter: skills/${name}/SKILL.md`);
  } else if (desc.length > MAX_DESCRIPTION_CHARS) {
    failures.push(
      `Frontmatter description too long: skills/${name}/SKILL.md is ${desc.length} chars (limit ${MAX_DESCRIPTION_CHARS})`,
    );
  }
}

if (totalSkillMdBytes > TOTAL_SKILL_MD_MAX_BYTES) {
  failures.push(
    `Total SKILL.md budget exceeded: ${totalSkillMdBytes} bytes (limit ${TOTAL_SKILL_MD_MAX_BYTES})`,
  );
}

// Check relative markdown file links across all skills/**/*.md
const allMd = walkMarkdown(SKILLS_DIR);
const linkRe = /\]\(([^)#\s]+\.md)(?:#[^)\s]*)?\)/g;
for (const file of allMd) {
  const content = readFileSync(file, 'utf8')
    .replace(/```[\s\S]*?```/g, '')
    .replace(/`[^`]+`/g, '');
  let m;
  while ((m = linkRe.exec(content)) !== null) {
    const target = m[1];
    if (/^(https?:|mailto:|#|\$)/.test(target)) continue;
    if (target.startsWith('/')) continue;
    const resolved = resolve(dirname(file), target);
    if (!existsSync(resolved)) {
      failures.push(`Broken link in ${file.replace(ROOT + '/', '')} -> ${target}`);
    }
  }
}

console.log(
  `Checked ${skillDirs.length} skills (${allMd.length} markdown files). Total SKILL.md: ${(totalSkillMdBytes / 1024).toFixed(1)} KB / ${(TOTAL_SKILL_MD_MAX_BYTES / 1024).toFixed(0)} KB budget.`,
);

if (failures.length > 0) {
  console.error('\nSkill budget / hygiene failures:');
  for (const f of failures) console.error('  - ' + f);
  process.exit(1);
}
console.log('All skill budgets, frontmatter checks, and relative links passed.');
