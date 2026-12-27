// Turns model/evidence.mjs into what the app shows: the number with and without the exercise, one plain sentence, and the source.
// Used by build.mjs and verify-evidence.mjs. All arithmetic on study results happens here and nowhere else.
import { EVIDENCE, LINK, NONE, PATHS } from '../model/evidence.mjs';

export const fa = (v) => String(v).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d]);
const big = (n) => fa(String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '٬'));
const list = (v) => (Array.isArray(v) ? v : [v, v]);
const pack = ([a, b]) => (a === b ? a : [a, b]);

// standard normal distribution function, by Simpson's rule on the density (error far below one in a million here)
export function phi(z) {
  const n = 2000, h = z / n, f = (x) => Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
  let s = f(0) + f(z);
  for (let i = 1; i < n; i++) s += f(i * h) * (i % 2 ? 4 : 2);
  return 0.5 + s * h / 3;
}
export const rToD = (r) => 2 * r / Math.sqrt(1 - r * r);
export const u3 = (d) => Math.round(100 * phi(d));

const range = (v) => { const [a, b] = list(v); return a === b ? fa(a) : fa(a) + ' تا ' + fa(b); };
const some = (v, unit) => (list(v)[1] === 0 ? 'هیچ‌کدوم' : range(v) + ' ' + unit);

function study(id) {
  const e = EVIDENCE[id];
  if (!e) throw new Error('no such study: ' + id);
  const [u0, u1] = e.unit || ['نفری', 'نفر'];
  const size = [e.one ? 'یه مطالعه' : e.k ? 'مرورِ ' + big(e.k) + ' ' + (e.ku || 'مطالعه') : '', e.n ? (e.over ? 'بیش از ' : '') + big(e.n) + ' ' + (u1 === 'زوج' || u1 === 'بچه' ? u1 : 'نفر') : ''].filter(Boolean).join(' · ');
  const out = { who: e.who, year: e.year, doi: e.doi, ...(size ? { size } : {}), ...(e.note ? { note: e.note } : {}), ...(e.tag ? { tag: e.tag } : {}) };
  if (e.more) return { kind: 'more', w: pack(e.more), big: range(e.more) + '٪ ' + e.label, line: e.say, ...out };
  if (e.rate !== undefined) {
    const w = pack(list(e.rate).map(Math.round)), b = e.base === undefined ? null : pack(list(e.base).map(Math.round));
    const line = 'از هر ۱۰۰ ' + u0 + ' که ' + e.did + '، ' + some(w, u1) + ' ' + e.got + (b === null ? '.' : '؛ بینِ ' + e.vs + '، ' + some(b, u1) + '.');
    return { kind: 'rate', w, b, big: range(w) + '٪', line, ...out };
  }
  const w = pack(list(e.r !== undefined ? rToD(e.r) : e.d).map(u3));
  const line = 'از هر ۱۰۰ ' + u0 + ' که ' + e.did + '، ' + some(w, u1) + '، ' + e.of + '، از حدِ وسطِ ' + (e.vs || 'بقیه') + (e.vs ? '،' : '') + ' بهتر بودن (۵۰ یعنی بی‌اثر).';
  return { kind: 'u3', w, b: 50, big: range(w) + '٪', line, ...out };
}

const withTherapist = (id) => { const { w, big, line, who, year, doi, size } = study(id); return { lab: 'با درمانگر', w, big, line, who, year, doi, size }; };
const MAY = '؛ تنهایی ممکنه کمتر اثر داشته باشه.';
const FIT = {
  self: ['با این تمرین', 'همین تمرین آزمایش شده.', 'همین روش آزمایش شده، ولی با درمانگر' + MAY],
  near: ['با تمرینِ مشابه', 'تمرین‌هایی از همین جنس آزمایش شدن، نه دقیقاً همین یکی.', 'روشی از همین جنس آزمایش شده، اون هم با درمانگر یا مربی' + MAY],
  part: ['با کلِ برنامه', 'این عدد مالِ کلِ برنامه‌ست و این تمرین یه تیکه‌شه' + MAY, 'این عدد مالِ کلِ درمان با درمانگره و این تمرین یه تیکه‌شه' + MAY],
  piece: ['با همین تیکه', 'فقط یه تیکه از این تمرین آزمایش شده، نه همه‌ش.', ''],
};
export const NO_NUMBER = 'پژوهشی پیدا نکردیم که این تمرین رو جدا سنجیده باشه؛ برای همین عددی نمیدیم.';

// what stands behind one exercise; null for the safety plan, which is not something to rate
export function forTech(id) {
  if (NONE[id]) {
    if (id === 'quiet_safety') return null;
    const [text, src] = NONE[id];
    return { none: text || NO_NUMBER, ...(src ? { who: src.who, year: src.year, ...(src.doi ? { doi: src.doi } : {}), ...(src.book ? { book: src.book } : {}) } : {}) };
  }
  const [e, fit, alt] = LINK[id], ther = EVIDENCE[e].by === 'ther';
  const out = { ...study(e), lab: EVIDENCE[e].lab || (ther ? 'با درمانگر' : FIT[fit][0]), fit: EVIDENCE[e].fits || FIT[fit][ther ? 2 : 1] };
  if (alt) out.alt = withTherapist(alt);
  return out;
}
// what stands behind a path (a research card used in «احتمالات»)
export function forPath(card) {
  if (!PATHS[card]) return null;
  const [e, alt] = [PATHS[card]].flat();
  return { ...study(e), lab: EVIDENCE[e].by === 'ther' ? 'با درمانگر' : 'با این راه', ...(alt ? { alt: withTherapist(alt) } : {}) };
}

export function check(techIds, cardIds) {
  const bad = [];
  for (const id of techIds) if (!LINK[id] === !NONE[id]) bad.push(id + ' must be in exactly one of LINK and NONE');
  for (const id of [...Object.keys(LINK), ...Object.keys(NONE)]) if (!techIds.includes(id)) bad.push('evidence for an unknown exercise: ' + id);
  for (const id of Object.keys(PATHS)) if (!cardIds.includes(id)) bad.push('evidence for an unknown research card: ' + id);
  const pairs = [...Object.entries(LINK).map(([t, [e, , alt]]) => [t, e, alt]), ...Object.entries(PATHS).map(([c, v]) => [c, ...[v].flat()])];
  for (const [t, [, fit]] of Object.entries(LINK)) if (!FIT[fit]) bad.push(t + ' has an unknown fit ' + fit);
  for (const [t, e, alt] of pairs) {
    if (!EVIDENCE[e]) bad.push(t + ' points to a missing study ' + e);
    if (alt && EVIDENCE[alt]?.by !== 'ther') bad.push(t + ': the second study must be one with a therapist');
    if (alt && (EVIDENCE[alt]?.d === undefined || EVIDENCE[e]?.d === undefined)) bad.push(t + ': two studies can only stand side by side when both are differences between groups');
  }
  for (const [id, e] of Object.entries(EVIDENCE)) {
    for (const k of ['who', 'year', 'doi', 'title']) if (!e[k]) bad.push(id + ' has no ' + k);
    if (!/^10\.\d{4,}\//.test(e.doi)) bad.push(id + ' has a malformed DOI');
    if (!(e.proof || []).length) bad.push(id + ' has no figures to look up again');
    if (['d', 'r', 'rate', 'more'].filter((k) => e[k] !== undefined).length !== 1) bad.push(id + ' needs exactly one of d, r, rate, more');
    if (e.more ? !e.say : !e.did || !(e.rate !== undefined ? e.got : e.of)) bad.push(id + ' has no sentence');
    if (e.base !== undefined && !e.vs) bad.push(id + ' compares with nobody');
  }
  return bad;
}
