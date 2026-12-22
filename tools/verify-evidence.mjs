// Looks up every number of model/evidence.mjs again: title, first author and year of the paper, and the figures in its abstract.
// Usage: node tools/verify-evidence.mjs [study id ...]   (needs curl and network access)
// Sources: OpenAlex first, then PubMed. Figures marked `full` stand in the full text or a table, so only the paper itself is checked for those.
import { execFileSync } from 'node:child_process';
import { EVIDENCE, NONE } from '../model/evidence.mjs';

const only = process.argv.slice(2);
const get = (u) => {
  for (let i = 0; i < 4; i++) {
    try { const t = execFileSync('curl', ['-s', '-L', '-m', '30', u], { encoding: 'utf8', maxBuffer: 1 << 26 }); if (t && !/^<!DOCTYPE|rate limit/i.test(t.slice(0, 200))) return t; } catch { /* again */ }
    execFileSync('sleep', [String(2 + 2 * i)]);
  }
  return '';
};
const json = (u) => { try { return JSON.parse(get(u)); } catch { return null; } };
const flat = (s) => String(s || '').replace(/&#x[0-9a-f]+;|&[a-z]+;/gi, ' ').replace(/<[^>]+>/g, ' ').normalize('NFKC').replace(/[\u2010-\u2015\u2212]/g, '-').replace(/·/g, '.').replace(/\s+/g, ' ').replace(/(\d\.) (\d)/g, '$1$2').toLowerCase();
const word = (s) => flat(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/æ/g, 'ae').replace(/ø/g, 'o').replace(/[^a-z0-9]+/g, ' ').trim();
const EU = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/';
const seen = new Map();
function paper(doi) {
  const key = doi.toLowerCase();
  if (seen.has(key)) return seen.get(key);
  const w = json('https://api.openalex.org/works/doi:' + encodeURI(key)) || {};
  const words = []; for (const [k, v] of Object.entries(w.abstract_inverted_index || {})) for (const i of v) words[i] = k;
  const p = { title: w.title || '', authors: (w.authorships || []).map((a) => a.author?.display_name || ''), years: [w.publication_year].filter(Boolean), abs: [words.join(' ')] };
  const id = json(EU + 'esearch.fcgi?db=pubmed&retmode=json&term=' + encodeURIComponent('"' + doi + '"[AID]'))?.esearchresult?.idlist?.[0];
  if (id) {
    const x = get(EU + 'efetch.fcgi?db=pubmed&rettype=abstract&retmode=xml&id=' + id);
    p.abs.push([...x.matchAll(/<AbstractText[^>]*>([\s\S]*?)<\/AbstractText>/g)].map((m) => m[1]).join(' '));
    p.title ||= (x.match(/<ArticleTitle[^>]*>([\s\S]*?)<\/ArticleTitle>/) || [])[1] || '';
    if (!p.authors.length) p.authors = [...x.matchAll(/<LastName>([^<]+)<\/LastName>/g)].map((m) => m[1]);
    p.years.push(...[...x.matchAll(/<(?:PubDate|ArticleDate[^>]*)>\s*<Year>(\d{4})/g)].map((m) => +m[1])); // Cochrane reviews keep one record per version here
  }
  if (!p.title) { // new papers can be missing from both
    const c = json('https://api.crossref.org/works/' + encodeURIComponent(doi))?.message;
    if (c) { p.title = (c.title || [''])[0]; p.authors = (c.author || []).map((a) => (a.given || '') + ' ' + (a.family || '')); p.years.push(c.issued?.['date-parts']?.[0]?.[0] || 0); p.abs.push(c.abstract || ''); }
  }
  seen.set(key, p);
  return p;
}

let ok = 0, full = 0, bad = 0;
const items = [...Object.entries(EVIDENCE), ...Object.entries(NONE).filter(([, v]) => v[1]?.doi).map(([k, v]) => [k, v[1]])].filter(([id]) => !only.length || only.includes(id));
for (const [id, e] of items) {
  const p = paper(e.doi), err = [];
  if (!p.title) err.push('paper not found');
  else {
    const a = word(e.title), b = word(p.title);
    if (!(a.startsWith(b.slice(0, 40)) || b.startsWith(a.slice(0, 40)))) err.push('title is «' + p.title + '»');
    const first = word(e.who.split(/,|&| et al/)[0]);
    if (!word(p.authors[0] || '').split(' ').some((x) => first.split(' ').includes(x))) err.push('first author is ' + p.authors[0]);
    if (!p.years.some((y) => Math.abs(y - e.year) <= 1)) err.push('year is ' + p.years.join('/') + ', here ' + e.year);
  }
  const texts = p.abs.map(flat).filter((t) => t.length > 80);
  const lost = (e.proof || []).filter((s) => !texts.some((t) => t.includes(flat(s))));
  if (err.length) { bad++; console.log('CHECK      ' + id.padEnd(14) + e.who + ' ' + e.year + ' — ' + err.join('; ')); continue; }
  if (!lost.length) { ok++; console.log('ok         ' + id.padEnd(14) + e.who + ' ' + e.year + '  ' + e.proof.join(' | ')); }
  else if (e.full) { full++; console.log('full text  ' + id.padEnd(14) + e.who + ' ' + e.year + '  read there: ' + lost.join(' | ')); }
  else { bad++; console.log((texts.length ? 'NOT FOUND  ' : 'NO ABSTRACT ') + id.padEnd(14) + e.who + ' ' + e.year + '  ' + lost.join(' | ')); }
}
console.log(`\n${ok} found again in the abstract, ${full} taken from the full text, ${bad} to check`);
process.exitCode = bad ? 1 : 0;
