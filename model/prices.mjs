// What a result costs (his wish, 28 Dec 2026): each of the three has a price of its own, all three together cost less, and people inside and outside Iran pay
// different prices at different gateways, by purchasing power. These numbers are his: never fill one in that he has not given.
//   ir: toman, whole numbers.   world: euro, cents allowed (9 or 9.5).   all: the three together; it has to be less than their sum.
// As long as one number is missing (null), or the key of one of the two gateways (see README.md), everything is free and the site shows nothing of payment.
export const PRICES = {
  ir: { analysis: null, consult: null, plan: null, all: null },
  world: { analysis: null, consult: null, plan: null, all: null },
};

const PARTS = ['analysis', 'consult', 'plan'], LEAST = { ir: 1000, world: 1 }; // less than this a gateway does not take
// The numbers in whole units (toman, euro cents), the way the server and the gateways count. list: null = not decided yet; wrong: what has to be put right first
export function priceList(p = PRICES) {
  const all = ['ir', 'world'].flatMap((r) => [...PARTS, 'all'].map((k) => p[r]?.[k] ?? null)), wrong = [];
  if (all.some((n) => n === null)) return { list: null, wrong };
  const list = {};
  for (const r of ['ir', 'world']) {
    list[r] = {};
    for (const k of [...PARTS, 'all']) {
      const n = p[r][k], unit = r === 'ir' ? n : Math.round(n * 100);
      if (typeof n !== 'number' || !(n >= LEAST[r]) || Math.abs(unit - (r === 'ir' ? n : n * 100)) > 1e-6 || unit !== Math.round(unit)) wrong.push(`${r}.${k} is not a price: ${n}`);
      list[r][k] = unit;
    }
    const sum = PARTS.reduce((s, k) => s + list[r][k], 0);
    if (!(list[r].all < sum)) wrong.push(`${r}.all has to be less than the three one by one (${sum})`);
    if (PARTS.some((k) => list[r].all <= list[r][k])) wrong.push(`${r}.all is not more than one of the three alone`);
  }
  return { list, wrong };
}
