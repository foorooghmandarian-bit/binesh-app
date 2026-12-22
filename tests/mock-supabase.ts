// In-memory stand-in for the parts of supabase-js the Binesh API uses.
type Row = Record<string, any>;
export const DB: Record<string, Row[]> = { cases: [], requests: [], pairs: [], usage: [] };
export const FILES = new Map<string, { bytes: Uint8Array; type: string }>();
let clock = Date.now();
const now = () => new Date(++clock).toISOString();
const KEYS: Record<string, string> = { cases: "id", requests: "id", pairs: "code", usage: "k" };
function defaults(t: string, r: Row): Row {
  if (t === "requests") return { id: crypto.randomUUID(), status: "new", therapist: "", context: "", risk: "none", problem: "", times: "", voices: [], case_id: null, created_at: now(), ...r };
  if (t === "pairs") return { b_device: null, b_side: null, result: null, created_at: now(), ...r };
  if (t === "cases") return { created_at: now(), updated_at: now(), ...r };
  return { ...r };
}
class Q {
  op = "select"; cols = "*"; filters: ((r: Row) => boolean)[] = []; ord: [string, boolean] | null = null; lim = 0; single = false; payload: any = null;
  constructor(public t: string) {}
  select(c = "*") { this.cols = c; return this; }
  insert(p: any) { this.op = "insert"; this.payload = p; return this; }
  upsert(p: any) { this.op = "upsert"; this.payload = p; return this; }
  update(p: any) { this.op = "update"; this.payload = p; return this; }
  delete() { this.op = "delete"; return this; }
  eq(c: string, v: any) { this.filters.push((r) => r[c] === v); return this; }
  in(c: string, vs: any[]) { this.filters.push((r) => vs.includes(r[c])); return this; }
  not(c: string, _op: string, v: any) { this.filters.push((r) => r[c] !== v && r[c] !== undefined); return this; }
  order(c: string, o: { ascending?: boolean } = {}) { this.ord = [c, o.ascending !== false]; return this; }
  limit(n: number) { this.lim = n; return this; }
  maybeSingle() { this.single = true; return this; }
  run(): { data: any; error: any } {
    const T = DB[this.t]; const key = KEYS[this.t];
    if (this.op === "insert") {
      const rows = (Array.isArray(this.payload) ? this.payload : [this.payload]).map((r: Row) => defaults(this.t, r));
      for (const r of rows) if (T.some((x) => x[key] === r[key])) return { data: null, error: { code: "23505", message: "duplicate key" } };
      T.push(...rows.map((r: Row) => structuredClone(r))); return { data: null, error: null };
    }
    if (this.op === "upsert") {
      const r = this.payload; const i = T.findIndex((x) => x[key] === r[key]);
      if (i < 0) T.push(structuredClone(defaults(this.t, r))); else T[i] = { ...T[i], ...structuredClone(r) };
      return { data: null, error: null };
    }
    let rows = T.filter((r) => this.filters.every((f) => f(r)));
    if (this.op === "update") { for (const r of rows) Object.assign(r, structuredClone(this.payload)); return { data: null, error: null }; }
    if (this.op === "delete") { DB[this.t] = T.filter((r) => !rows.includes(r)); return { data: null, error: null }; }
    if (this.ord) { const [c, asc] = this.ord; rows = rows.slice().sort((a, b) => (a[c] < b[c] ? -1 : a[c] > b[c] ? 1 : 0) * (asc ? 1 : -1)); }
    if (this.lim) rows = rows.slice(0, this.lim);
    const pick = (r: Row) => this.cols === "*" ? structuredClone(r) : Object.fromEntries(this.cols.split(",").map((c) => [c.trim(), structuredClone(r[c.trim()])]));
    if (this.single) { if (rows.length > 1) return { data: null, error: { message: "multiple rows" } }; return { data: rows[0] ? pick(rows[0]) : null, error: null }; }
    return { data: rows.map(pick), error: null };
  }
  then(res: any, rej: any) { try { return Promise.resolve(this.run()).then(res, rej); } catch (e) { return Promise.reject(e).then(res, rej); } }
}
function b64(u: Uint8Array) { let s = ""; for (const x of u) s += String.fromCharCode(x); return btoa(s); }
const storage = {
  from(bucket: string) {
    if (bucket !== "voices") throw new Error("unknown bucket " + bucket);
    return {
      async upload(path: string, bytes: Uint8Array, o: { contentType?: string } = {}) {
        if (FILES.has(path)) return { data: null, error: { message: "exists" } };
        if (!(o.contentType || "").startsWith("audio/")) return { data: null, error: { message: "mime not allowed: " + o.contentType } };
        FILES.set(path, { bytes, type: o.contentType || "" }); return { data: { path }, error: null };
      },
      async list(prefix: string) { return { data: [...FILES.keys()].filter((k) => k.startsWith(prefix + "/")).map((k) => ({ name: k.slice(prefix.length + 1) })), error: null }; },
      async remove(paths: string[]) { for (const p of paths) FILES.delete(p); return { data: null, error: null }; },
      async download(p: string) { const f = FILES.get(p); return f ? { data: new Blob([f.bytes], { type: f.type }), error: null } : { data: null, error: { message: "not found" } }; },
      async createSignedUrl(p: string) { const f = FILES.get(p); return f ? { data: { signedUrl: "data:" + f.type + ";base64," + b64(f.bytes) }, error: null } : { data: null, error: { message: "not found" } }; },
    };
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
