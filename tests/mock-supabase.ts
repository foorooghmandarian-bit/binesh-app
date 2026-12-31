// In-memory stand-in for the parts of supabase-js the Binesh API uses.
type Row = Record<string, any>;
export const DB: Record<string, Row[]> = { cases: [], requests: [], pairs: [], usage: [], accounts: [], logins: [], codes: [], orders: [], settings: [], links: [] };
export const FILES = new Map<string, { bytes: Uint8Array; type: string }>(), PROOFS = new Map<string, { bytes: Uint8Array; type: string }>(); // the two buckets: recordings, receipts
let clock = Date.now();
const now = () => new Date(++clock).toISOString();
const KEYS: Record<string, string> = { cases: "id", requests: "id", pairs: "code", usage: "k", accounts: "mail", logins: "device", codes: "", orders: "id", settings: "id", links: "link" }; // codes: mail and device together
function defaults(t: string, r: Row): Row {
  if (t === "requests") return { id: crypto.randomUUID(), status: "new", therapist: "", context: "", risk: "none", problem: "", times: "", want: "", voices: [], case_id: null, hush: false, created_at: now(), ...r };
  if (t === "pairs") return { b_device: null, b_side: null, result: null, created_at: now(), ...r };
  if (t === "cases") return { created_at: now(), updated_at: now(), ...r };
  if (t === "orders") return { status: "new", receipt: "", paid_at: null, proof: "", proof_sum: "", proof_at: null, note: "", contact: "", open_sum: "", open_at: null, created_at: now(), ...r };
  return { ...r };
}
class Q {
  op = "select"; cols = "*"; back = false; filters: ((r: Row) => boolean)[] = []; ord: [string, boolean] | null = null; lim = 0; single = false; payload: any = null;
  constructor(public t: string) {}
  select(c = "*") { this.cols = c; this.back = true; return this; }
  insert(p: any) { this.op = "insert"; this.payload = p; return this; }
  upsert(p: any) { this.op = "upsert"; this.payload = p; return this; }
  update(p: any) { this.op = "update"; this.payload = p; return this; }
  delete() { this.op = "delete"; return this; }
  eq(c: string, v: any) { this.filters.push((r) => r[c] === v); return this; }
  neq(c: string, v: any) { this.filters.push((r) => r[c] !== v); return this; }
  in(c: string, vs: any[]) { this.filters.push((r) => vs.includes(r[c])); return this; }
  not(c: string, _op: string, v: any) { this.filters.push((r) => r[c] !== v && r[c] !== undefined); return this; }
  order(c: string, o: { ascending?: boolean } = {}) { this.ord = [c, o.ascending !== false]; return this; }
  limit(n: number) { this.lim = n; return this; }
  maybeSingle() { this.single = true; return this; }
  run(): { data: any; error: any } {
    const T = DB[this.t]; const key = KEYS[this.t];
    if (this.op === "insert") {
      const rows = (Array.isArray(this.payload) ? this.payload : [this.payload]).map((r: Row) => defaults(this.t, r));
      for (const r of rows) if (T.some((x) => x[key] === r[key] || (this.t === "orders" && x.ref === r.ref))) return { data: null, error: { code: "23505", message: "duplicate key" } };
      T.push(...rows.map((r: Row) => structuredClone(r))); return { data: null, error: null };
    }
    if (this.op === "upsert") {
      const r = this.payload; const i = T.findIndex((x) => x[key] === r[key]);
      if (i < 0) T.push(structuredClone(defaults(this.t, r))); else T[i] = { ...T[i], ...structuredClone(r) };
      return { data: null, error: null };
    }
    let rows = T.filter((r) => this.filters.every((f) => f(r)));
    if (this.op === "update") { for (const r of rows) Object.assign(r, structuredClone(this.payload)); return { data: this.back ? rows.map((r) => structuredClone(r)) : null, error: null }; }
    if (this.op === "delete") { DB[this.t] = T.filter((r) => !rows.includes(r)); return { data: null, error: null }; }
    if (this.ord) { const [c, asc] = this.ord; rows = rows.slice().sort((a, b) => (a[c] < b[c] ? -1 : a[c] > b[c] ? 1 : 0) * (asc ? 1 : -1)); }
    if (this.lim) rows = rows.slice(0, this.lim);
    const pick = (r: Row) => this.cols === "*" ? structuredClone(r) : Object.fromEntries(this.cols.split(",").map((c) => [c.trim(), structuredClone(r[c.trim()])]));
    if (this.single) { if (rows.length > 1) return { data: null, error: { message: "multiple rows" } }; return { data: rows[0] ? pick(rows[0]) : null, error: null }; }
    return { data: rows.map(pick), error: null };
  }
  then(res: any, rej: any) { try { return Promise.resolve(this.run()).then(res, rej); } catch (e) { return Promise.reject(e).then(res, rej); } }
}
const RECORDINGS = FILES;
function b64(u: Uint8Array) { let s = ""; for (const x of u) s += String.fromCharCode(x); return btoa(s); }
const storage = {
  from(bucket: string) {
    if (bucket !== "voices" && bucket !== "proofs") throw new Error("unknown bucket " + bucket);
    const FILES = bucket === "voices" ? RECORDINGS : PROOFS, good = bucket === "voices" ? /^audio\// : /^(image\/(jpeg|png|webp)|application\/pdf)$/;
    return {
      async upload(path: string, bytes: Uint8Array, o: { contentType?: string } = {}) {
        if (FILES.has(path)) return { data: null, error: { message: "exists" } };
        if (!good.test(o.contentType || "")) return { data: null, error: { message: "mime not allowed: " + o.contentType } };
        FILES.set(path, { bytes, type: o.contentType || "" }); return { data: { path }, error: null };
      },
      async list(prefix: string) { return { data: [...FILES.keys()].filter((k) => k.startsWith(prefix + "/")).map((k) => ({ name: k.slice(prefix.length + 1) })), error: null }; },
      async move(a: string, b: string) { if (BREAK.move && !--BREAK.move) return { data: null, error: { message: "broken on purpose: move" } }; const f = FILES.get(a); if (!f || FILES.has(b)) return { data: null, error: { message: f ? "exists" : "not found" } }; FILES.set(b, f); FILES.delete(a); return { data: { message: "ok" }, error: null }; },
      async remove(paths: string[]) { for (const p of paths) FILES.delete(p); return { data: null, error: null }; },
      async download(p: string) { const f = FILES.get(p); return f ? { data: new Blob([f.bytes], { type: f.type }), error: null } : { data: null, error: { message: "not found" } }; },
      async createSignedUrl(p: string) { const f = FILES.get(p); return f ? { data: { signedUrl: "data:" + f.type + ";base64," + b64(f.bytes) }, error: null } : { data: null, error: { message: "not found" } }; },
    };
  },
};
export const BREAK = { rpc: "", move: 0 }; // what a test wants to go wrong: a database function, or the n-th move of a recording from now
export const VAULT: Record<string, string> = {}; // what is kept encrypted: the mailbox of 008_mailbox.sql
// the functions of 003_mail.sql, 005_orders.sql, 006_transfer.sql, 008_mailbox.sql, 009_gate.sql and 010_link.sql, in short; the real ones are tested on a real Postgres (tests/sql.mjs)
const moved = (v: any, a: string, b: string) => (Array.isArray(v) ? v.map((p: string) => (p.startsWith(a + "/") ? b + p.slice(a.length) : p)) : v);
const MAIL: Record<string, (a: any) => any> = {
  held_cases() { // 009_gate.sql
    const at = (c: any) => Math.min(...["analysis", "consult", "plan"].filter((p) => typeof c["hold_" + p] === "number" && c[p]).map((p) => c["hold_" + p]));
    return DB.cases.filter((r) => Number.isFinite(at(r.data))).sort((a, b) => at(a.data) - at(b.data)).map((r) => structuredClone({ id: r.id, device: r.device, data: r.data }));
  },
  mailbox_put(a) { VAULT.mailbox = a.p_box; },
  mailbox_get: () => VAULT.mailbox ?? null,
  mailbox_drop() { delete VAULT.mailbox; },
  mail_print: (a) => "print:" + btoa(a.p_mail),
  code_put(a) {
    DB.codes = DB.codes.filter((c) => c.expires > Date.now());
    const old = DB.codes.find((c) => c.mail === a.p_mail && c.device === a.p_device);
    if (old && old.expires > Date.now() + 855_000) return "soon";
    DB.codes = DB.codes.filter((c) => c !== old).concat([{ mail: a.p_mail, device: a.p_device, code: a.p_code, tries: 0, expires: Date.now() + 900_000 }]);
    return "ok";
  },
  code_check(a) {
    const c = DB.codes.find((x) => x.mail === a.p_mail && x.device === a.p_device);
    if (!c || c.expires < Date.now() || c.tries >= 5) return "old";
    if (c.code !== a.p_code) { c.tries++; return "wrong"; }
    DB.codes = DB.codes.filter((x) => x !== c); return "ok";
  },
  archive_of(a) { if (!DB.accounts.some((x) => x.mail === a.p_mail)) DB.accounts.push({ mail: a.p_mail, owner: a.p_new }); return DB.accounts.find((x) => x.mail === a.p_mail)!.owner; },
  archive_move({ p_from: a, p_to: b }) {
    for (const c of DB.cases) if (c.device === a) { c.device = b; c.data = { ...c.data, voices: moved(c.data.voices, a, b) }; }
    for (const r of DB.requests) if (r.device === a) { r.device = b; r.voices = moved(r.voices, a, b); }
    for (const p of DB.pairs) { if (p.a_device === a) p.a_device = b; if (p.b_device === a) p.b_device = b; }
    for (const o of DB.orders) if (o.device === a) o.device = b;
    for (const l of DB.links) if (l.owner === a) l.owner = b;
  },
  archive_state(a) {
    const x = DB.accounts.find((x) => x.owner === a.p_owner);
    return { named: !!x && !x.mail.startsWith("link:"), home: !!x?.home, phones: DB.logins.filter((l) => l.owner === a.p_owner).length, link: DB.links.some((l) => l.owner === a.p_owner) };
  },
  link_put(a) { DB.links.push({ link: a.p_link, owner: a.p_owner }); const mine = DB.links.filter((l) => l.owner === a.p_owner); if (mine.length > 10) DB.links = DB.links.filter((l) => !mine.slice(0, -10).includes(l)); },
  link_join(a) {
    if (!DB.accounts.some((x) => x.owner === a.p_owner)) DB.accounts.push({ mail: "link:" + a.p_owner, owner: a.p_owner, home: true });
    MAIL.archive_join(a);
  },
  archive_join(a) {
    if (!DB.accounts.some((x) => x.owner === a.p_owner)) throw new Error("foreign key");
    const own = DB.accounts.find((x) => x.owner === a.p_device);
    if (own) { for (const l of DB.logins) if (l.owner === a.p_device) l.owner = a.p_owner; DB.accounts = DB.accounts.filter((x) => x !== own); }
    if (!own || own.home) DB.logins = DB.logins.filter((x) => x.device !== a.p_device).concat([{ device: a.p_device, owner: a.p_owner }]);
    MAIL.archive_move({ p_from: a.p_device, p_to: a.p_owner });
  },
  archive_part(a) {
    DB.links = DB.links.filter((x) => x.owner !== a.p_owner);
    DB.accounts = DB.accounts.filter((x) => x.owner !== a.p_owner); DB.logins = DB.logins.filter((x) => x.owner !== a.p_owner);
    MAIL.archive_move({ p_from: a.p_owner, p_to: a.p_device });
  },
  archive_wipe(a) {
    DB.links = DB.links.filter((x) => x.owner !== a.p_owner);
    DB.accounts = DB.accounts.filter((x) => x.owner !== a.p_owner); DB.logins = DB.logins.filter((x) => x.owner !== a.p_owner); DB.codes = DB.codes.filter((x) => x.device !== a.p_device);
    DB.cases = DB.cases.filter((x) => x.device !== a.p_owner); DB.requests = DB.requests.filter((x) => x.device !== a.p_owner); DB.pairs = DB.pairs.filter((x) => x.a_device !== a.p_owner);
    for (const p of DB.pairs) if (p.b_device === a.p_owner) p.b_side = null;
    for (const o of DB.orders) if (o.device === a.p_owner) Object.assign(o, { device: "", case_id: null, proof: "", note: "", contact: "", open_sum: "", open_at: null });
  },
};
export function createClient(_url: string, _key: string, _o?: unknown) {
  return {
    from: (t: string) => new Q(t),
    async rpc(fn: string, a: any) {
      if (fn === "case_patch") {
        const row = DB.cases.find((x) => x.id === a.p_id && x.device === a.p_device);
        if (!row) return { data: null, error: null };
        const ord = ["none", "watch", "high"];
        let r = row.data.risk || "none";
        if (ord.indexOf(a.p_risk) > ord.indexOf(r)) r = a.p_risk;
        row.data = { ...row.data, ...structuredClone(a.p_patch), risk: r };
        row.updated_at = now();
        return { data: structuredClone(row.data), error: null };
      }
      if (fn === BREAK.rpc) return { data: null, error: { message: "broken on purpose: " + fn } };
      if (fn in MAIL) return { data: MAIL[fn](a) ?? null, error: null };
      if (fn !== "bump") throw new Error("rpc " + fn);
      const today = new Date().toISOString().slice(0, 10);
      let r = DB.usage.find((x) => x.k === a.k);
      if (!r) { r = { k: a.k, day: today, n: 0 }; DB.usage.push(r); }
      r.n = r.day === today ? r.n + 1 : 1; r.day = today;
      return { data: r.n, error: null };
    },
    storage,
  };
}
