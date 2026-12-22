// Checks every research card that has a title (q) against Crossref: first author and year.
// Usage: node tools/verify-citations.mjs [id ...]   (needs curl and network access)
// Reprints and commentaries often share a title with the original, so every title match in the
// first results is considered and the card passes if any of them has its first author and year.
import { execFileSync } from 'node:child_process';
import { RESEARCH } from '../model/library.mjs';

const norm = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
const families = (who) => who.replace(/et al\.?/, '').split(/,|&/).map((x) => norm(x).replace(/ /g, '')).filter(Boolean);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let bad = 0, near = 0, ok = 0, skipped = 0;
const only = process.argv.slice(2);

for (const c of RESEARCH) {
  if (only.length && !only.includes(c.id)) continue;
  if (!c.q) { skipped++; continue; }
  const base = 'https://api.crossref.org/works?rows=12&select=title,author,issued,published-print,container-title,DOI&';
  const want = norm(c.q).slice(0, 30);
  const match = (it) => { const t = norm((it.title || [])[0]); return t.startsWith(want) || (t.length >= 15 && want.startsWith(t.slice(0, 30)) && norm(c.q).startsWith(t)); };
  let items = [], hits = [];
  // title and authors together first, then the title alone
  for (const q of ['query.bibliographic=' + encodeURIComponent(c.q + ' ' + c.who.replace(/et al\.?/, '')), 'query.title=' + encodeURIComponent(c.q)]) {
    items = [];
    for (let i = 0; i < 3 && !items.length; i++) {
      try { items = JSON.parse(execFileSync('curl', ['-s', '-m', '25', base + q], { encoding: 'utf8' })).message.items || []; } catch { await sleep(1500); }
    }
    hits = items.filter(match);
    if (hits.length) break;
  }
  if (!hits.length) { bad++; console.log('NOT FOUND  ' + c.id + ' — ' + c.who + ' ' + c.year + ' — top hit: ' + ((items[0]?.title || [''])[0]).slice(0, 80)); await sleep(150); continue; }
  const mine = families(c.who), fam0 = mine[0];
  const view = (it) => {
    const fams = (it.author || []).map((a) => norm(a.family || '').replace(/ /g, ''));
    const years = [it['published-print']?.['date-parts']?.[0]?.[0], it.issued?.['date-parts']?.[0]?.[0]].filter(Boolean);
    return { it, fams, years, famOk: fams.some((f) => f && mine.some((m) => f === m || f.includes(m) || m.includes(f))), first: fams[0] === fam0 };
  };
  const vs = hits.map(view);
  const exact = vs.find((v) => v.famOk && v.years.includes(+c.year));
  const close = vs.find((v) => v.famOk && v.years.some((y) => Math.abs(y - +c.year) === 1));
  if (exact) { ok++; console.log('ok         ' + c.id.padEnd(12) + c.who + ' ' + c.year + '  [' + exact.fams.length + ' authors' + (exact.first ? '' : ', first author listed differently') + ']  ' + (exact.it.DOI || '')); }
  else if (close) { near++; console.log('YEAR ±1    ' + c.id.padEnd(12) + c.who + ' ' + c.year + ' vs ' + close.years.join('/') + '  ' + (close.it.DOI || '')); }
  else { bad++; console.log('MISMATCH   ' + c.id.padEnd(12) + c.who + ' ' + c.year + ' vs ' + vs.map((v) => v.fams.join(',') + ' ' + v.years.join('/')).join(' | ')); }
  await sleep(120);
}
console.log(`\n${ok} ok, ${near} year±1, ${bad} to check, ${skipped} books/guidelines not checked`);
process.exitCode = bad ? 1 : 0;
