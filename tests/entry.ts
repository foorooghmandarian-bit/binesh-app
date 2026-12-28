// Test entry: fakes Claude, ElevenLabs, two payment gateways and a mail server (:8465), exposes test hooks on :8001, then runs the real Binesh API on :8000.
// BG=1 gives the function a fake EdgeRuntime.waitUntil so the background-job path is exercised.
import { BREAK, DB, FILES } from "./mock-supabase.ts";
export const FLAGS: Record<string, string> = { stt: "ok", thin: "", model404: "", effort400: "", claude: "ok", risk: "none", flags: "", slow: "600", mail: "ok", talk: "", books: "ok", picks: "", stands: "", says: "", gate: "ok", care: "", other: "" };
export const LOG: { prompts: { kind: string; system: string; user: string; model: string; effort: string; version: string }[]; stt: { model: string; lang: string; size: number; type: string }[]; gate: any[] } = { prompts: [], stt: [], gate: [] };
if (Deno.env.get("BG") === "1") (globalThis as any).EdgeRuntime = { waitUntil(_p: Promise<unknown>) {} };
const realFetch = globalThis.fetch;
const HEARD = "دیشب دوباره سرِ دیر اومدن دعوامون شد و من خیلی ناراحت شدم.";
const FX = () => ({ enough: !FLAGS.thin, risk: FLAGS.risk, flags: FLAGS.flags ? FLAGS.flags.split(",") : FLAGS.risk === "high" ? ["self_harm"] : [], level: "guided", area: "rel", ...(FLAGS.other === "old" ? {} : { other: FLAGS.other === "none" ? "" : FLAGS.other || "partner" }), topic: "دعوا تو رابطه", title: "دعواهایی که سرِ دیر اومدن و خبر ندادن شروع میشن", dest: "حرف زدن بدونِ دعوا",
  gist: "دیر اومدن و خبر ندادن بینتون تبدیل شده به جرقه‌ی دعوا. تو نگران و دلخور میشی و بحث زود بالا می‌گیره.", cycle: ["اون دیر میاد و خبر نمیده", "تو نگران میشی و فکر می‌کنی برات مهم نیست", "با گله شروع می‌کنی", "اون گارد می‌گیره و ساکت میشه"],
  under: "شاید زیرِ عصبانیت، ترس از مهم نبودن باشه.", strengths: "هنوز برات مهمه که درستش کنی.", want: "می‌خوای دعواها کمتر بشه.", decision: "بمونم و روش کار کنم یا فاصله بگیرم؟",
  notes: FLAGS.stands ? FLAGS.stands.split(",").map((id) => ({ id, why: "why " + id })) : [{ id: "attached.3", why: "her need wakes his distance" }, { id: "nagoski.1", why: "was not on the desk" }, { id: "fightright.1", why: "opens with a complaint" }, { id: "attached.3", why: "twice" }, { id: "danceanger.1", why: "anger as a signal" }],
  mech: [{ id: "startup", why: "opens with complaints" }, { id: "flooding", why: "escalates fast" }, { id: "demand", why: "she pursues, he withdraws" }, { id: "bogus", why: "x" }], unknown: ["نگفتی اون چی میگه"] });
const AN = { risk: "none", summary: "دیر اومدن براتون فقط دیر اومدن نیست. هر بار حسِ مهم نبودن رو بیدار می‌کنه.", sections: [{ h: "چی داره اتفاق می‌افته", body: "یکی دیر میاد , و خبر نمیده .\n\n\nاون یکی نگران میشه و با گله شروع می‌کنه" }, { h: "چرا این‌جوری میشه", body: "شروعِ تند معمولاً جوابِ دفاعی می‌گیره." }, { h: "چیزی که شاید نمی‌بینی", body: "شاید زیرِ عصبانیت، ترس از اهمیت نداشتن باشه." }, { h: "از کجا شروع کنی", body: "این هفته یه شروعِ نرم رو امتحان کن." }],
  loop: ["اون دیر میاد و خبر نمیده.", "تو نگران و دلخور میشی", "با گله شروع می‌کنی،", "اون ساکت میشه"],
  research: [{ id: "startup", idea: "اینکه بحث رو چطور شروع می‌کنی، آخرش رو تعیین می‌کنه." }, { id: "nope", idea: "این نباید دیده بشه." }, { id: "demand", idea: "هرچی بیشتر پیگیر میشی، اون بیشتر عقب می‌کشه." }], seek: "اگه دعواها به تهدید یا تحقیر رسید، با درمانگر حرف بزن.", first: "soft_startup" };
const PL = { risk: "none", exercises: [
  { tech: "soft_startup", src: "startup", group: "برای رابطه", title: "شروعِ نرم", short: "وقتی می‌خوای گله کنی، نرم شروع کنی.", freq: "یه بار تو همین هفته", why: "چون دعواهاتون با گله شروع میشه.", steps: ["قبل از حرف زدن نفس بکش.", "بگو:\"نگرانت شدم\""], ifthen: "اگه دیر کرد و دلخور شدم، اون‌وقت اول میگم نگران شدم.", watch: "ببین جوابش چه فرقی کرد.", caution: "" },
  { tech: "time_out", src: "", group: "برای رابطه", title: "", short: "وقتی بحث داغ شد وقفه بدین.", freq: "هر وقت لازم شد", why: "چون بحث زود بالا می‌گیره.", steps: ["علامتِ وقفه رو قرار بذارین.", "بیست دقیقه بعد برگردین."], ifthen: "اگه صدام رفت بالا، اون‌وقت میگم بیست دقیقه وقفه.", watch: "یه خط بنویس.", caution: "حتماً بگو کِی برمی‌گردی." },
  { tech: "name_it", src: "label", group: "برای خودت", title: "سه خط بعد از دلخوری", short: "وقتی دلخوری داغه بنویسی.", freq: "هر شب، پنج دقیقه", why: "کمک می‌کنه آروم‌تر برگردی.", steps: ["چی شد؟", "چی حس کردم؟", "چی لازم داشتم؟"], ifthen: "اگه شب دلخور بودم، اون‌وقت سه خط می‌نویسم.", watch: "یه خط بنویس.", caution: "" },
  // two things the server must not let through: an exercise of the model's own, and a success rate written by the model
  { tech: "", src: "ifthen", group: "برای خودت", title: "تمرینِ من‌درآوردی", short: "نباید دیده بشه.", freq: "هر شب", why: "ندارد.", steps: ["یک", "دو"], ifthen: "", watch: "", caution: "" },
  { tech: "if_then", src: "ifthen", group: "برای خودت", title: "اگه… اون‌وقت…", short: "وقتی تصمیمت عملی نمیشه.", freq: "یه بار", why: "چون قبلاً تصمیم گرفتی و نشده.", steps: ["موقعیت رو بنویس.", "کار رو بنویس."], ifthen: "", watch: "", caution: "", ev: { kind: "u3", w: 99, b: 50, big: "۹۹٪", line: "عددِ ساختگی" } }] };
// when the usual exercises are not on offer, answer with the offered ones plus one that was not offered (it must be dropped)
const plan = (user: string) => {
  const cards = user.split("<technique_cards>")[1] || "";
  if (cards.includes("[soft_startup]")) return PL;
  const ids = [...cards.matchAll(/^\[([a-z0-9_]+)\]/gm)].map((m) => m[1]).slice(0, 3);
  const one = (tech: string, title: string) => ({ tech, src: "", group: "برای خودت", title, short: "وقتی سخت شد.", freq: "هر وقت لازم شد", why: "چون الان آروم شدن مهم‌تره.", steps: ["قدمِ اول.", "قدمِ دوم."], ifthen: "", watch: "", caution: "" });
  return { risk: "none", exercises: [one("soft_startup", "نباید دیده بشه"), one("", "ساخته‌ی خودش"), ...ids.map((id) => one(id, ""))] };
};
const CO = { risk: "none", question: "بمونم و روش کار کنم یا فاصله بگیرم؟", options: [
  { name: "موندن و حرف زدن", what: "یه گفت‌وگوی آروم.", likely: "احتمالاً اولش سخته.", src: "invest", tech: "soft_startup", gain: "نزدیکی", cost: "انرژی", fits: "اگه هنوز علاقه هست." },
  { name: "«نه»ی کوتاه و «فعلاً»", what: "یه مدت فاصله.", likely: "ممکنه آروم‌تر بشی.", src: "zzz", tech: "beside_them", gain: "آرامش", cost: "دوری", fits: "اگه خسته‌ای.", ev: { big: "۹۸٪" } },
  { name: "زوج‌درمانی", what: "با هم پیشِ یه زوج‌درمانگر.", likely: "بیشترِ زوج‌ها ازش نتیجه می‌گیرن.", src: "couplerx", gain: "کمکِ حرفه‌ای", cost: "وقت و پول", fits: "اگه هر دو می‌خواین بمونین." }],
  ask: ["چی واقعاً می‌خوام؟", "از چی می‌ترسم؟", "یه سال دیگه کجام؟"], step: "این هفته یه بار حرف بزن.", first: "worry_time", counselor: "درمانگر کمکت می‌کنه با جزئیات بسنجی.", research: [{ id: "statusquo", idea: "موندن هم یه انتخابه با هزینه‌ی خودش." }] };
// a mail server of our own, spoken to over real TLS: it checks the login and keeps what it was given
export const MAILS: { from: string; to: string; subject: string; name: string; text: string; html: string; raw: string }[] = [];
const un64 = (s: string) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g, "")), (c) => c.charCodeAt(0)));
const unword = (s: string) => un64s(s.replace(/\r\n /g, ""));
const un64s = (s: string) => { const parts = [...s.matchAll(/=\?UTF-8\?B\?([^?]*)\?=/g)].map((m) => m[1]); return parts.length ? parts.map(un64).join("") : s; };
async function mailman(c: Deno.TlsConn) {
  const enc = new TextEncoder(), dec = new TextDecoder(), buf = new Uint8Array(65536); let left = "", from = "", to = "", ok = false;
  const say = (s: string) => c.write(enc.encode(s + "\r\n"));
  const until = async (end: string) => { for (;;) { const i = left.indexOf(end); if (i >= 0) { const r = left.slice(0, i); left = left.slice(i + end.length); return r; } const n = await c.read(buf); if (n === null) return null; left += dec.decode(buf.subarray(0, n)); } };
  try {
    if (FLAGS.mail === "mute") { await sleep(60_000); return; }
    await say("220 mail.test ESMTP");
    for (;;) {
      const l = await until("\r\n"); if (l === null) return;
      if (l.startsWith("EHLO")) { await say("250-mail.test at your service"); await say("250-SIZE 35882577"); await say("250-AUTH LOGIN PLAIN"); await say("250 SMTPUTF8"); }
      else if (l.startsWith("AUTH PLAIN ")) { ok = atob(l.slice(11)) === "\0codes@azno.test\0abcdefghijklmnop" && FLAGS.mail !== "login"; await say(ok ? "235 2.7.0 Accepted" : "535-5.7.8 Username and Password not accepted.\r\n535 5.7.8 see help"); }
      else if (!ok) await say("530 login first");
      else if (l.startsWith("MAIL FROM:")) { from = l.slice(10); await say("250 ok"); }
      else if (l.startsWith("RCPT TO:")) { to = l.slice(8); await say(FLAGS.mail === "refuse" ? "550 5.1.1 no such user" : FLAGS.mail === "later" ? "451 4.7.1 try later" : "250 ok"); }
      else if (l === "DATA") {
        await say("354 go ahead"); const raw = await until("\r\n.\r\n"); if (raw === null) return;
        const [head, ...rest] = raw.split("\r\n\r\n"), body = rest.join("\r\n\r\n"), h = (n: string) => (head.match(new RegExp("^" + n + ": ((?:.*)(?:\\r\\n .*)*)", "m")) || [])[1] || "";
        const parts = body.split(/--azno-[0-9a-f-]+/).map((p) => p.split("\r\n\r\n")[1] || "").filter(Boolean).map(un64);
        MAILS.push({ from, to, subject: unword(h("Subject")), name: unword(h("From")), text: parts[0] || "", html: parts[1] || "", raw }); await say("250 2.0.0 OK");
      } else await say("502 what?");
    }
  } catch { /* the other side hung up */ } finally { try { c.close(); } catch { /* closed */ } }
}
if (Deno.env.get("TEST_CERT")) {
  const l = Deno.listenTls({ port: 8465, cert: Deno.readTextFileSync(Deno.env.get("TEST_CERT")!), key: Deno.readTextFileSync(Deno.env.get("TEST_CERT")!.replace(/crt$/, "key")) });
  Deno.env.set("MAIL_CA", Deno.readTextFileSync(Deno.env.get("TEST_CERT")!));
  (async () => { for (;;) try { mailman(await l.accept()); } catch { /* not a mail client */ } })();
}
// The two gateways, the way their documentation describes them. Nobody can pay here with a card: a test says ?pay=<ref> (paid), ?nopay=<ref> (given up)
export const TILL = new Map<string, any>();
const MERCHANT = "11111111-2222-4333-8444-555555555555", MOLLIE = "test_" + "k".repeat(30);
const answer = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
const code = (n: number, abc = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789") => Array.from(crypto.getRandomValues(new Uint8Array(n)), (x) => abc[x % abc.length]).join("");
function zarinpal(what: string, b: any) {
  const no = (c: number, message: string) => answer({ data: [], errors: { code: c, message, validations: [] } }, 422), p = TILL.get(b.authority);
  if (b.merchant_id !== MERCHANT) return no(-10, "Terminal is not valid, please check merchant_id or ip address.");
  if (what === "request") {
    if (FLAGS.gate === "refuse" || !(b.amount >= 10_000) || !b.description || !b.callback_url) return no(-9, "The input params invalid, validation error.");
    const a = "A" + "0".repeat(27) + code(8); TILL.set(a, { gate: "zarinpal", amount: b.amount, back: b.callback_url, status: "IN_BANK" });
    return answer({ data: { authority: a, fee: 5000, fee_type: "Merchant", code: 100, message: "Success" }, errors: [] });
  }
  if (!p) return no(-54, "Invalid authority.");
  if (what === "inquiry") return answer({ data: { status: p.status, code: 100, message: "Success" }, errors: [] });
  if (!["PAID", "VERIFIED"].includes(p.status)) return no(-51, "Session is not valid, session is not active paid try.");
  if (b.amount !== p.amount) return no(-50, "Session is not valid, amounts values is not the same.");
  const first = p.status === "PAID"; p.status = "VERIFIED"; p.verified = (p.verified || 0) + 1;
  return answer({ data: { code: first ? 100 : 101, message: first ? "Paid" : "Verified", card_hash: "x", card_pan: "502229******5995", ref_id: 201_000_000 + [...TILL.keys()].indexOf(b.authority), fee_type: "Merchant", fee: 5000 }, errors: [] });
}
function mollie(ref: string, b: any, auth: string) {
  if (auth !== "Bearer " + MOLLIE) return answer({ status: 401, title: "Unauthorized Request", detail: "Missing authentication, or failed to authenticate" }, 401);
  if (!b) { const p = TILL.get(ref); return p ? answer(p) : answer({ status: 404, title: "Not Found", detail: "No payment exists with token " + ref + "." }, 404); }
  if (FLAGS.gate === "refuse" || b.amount?.currency !== "EUR" || !/^\d+\.\d\d$/.test(b.amount?.value) || !b.description || !b.redirectUrl) return answer({ status: 422, title: "Unprocessable Entity", detail: "The amount is not valid" }, 422);
  const id = "tr_" + code(10); TILL.set(id, { gate: "mollie", resource: "payment", id, mode: "test", status: "open", amount: b.amount, description: b.description, metadata: b.metadata, redirectUrl: b.redirectUrl, back: b.redirectUrl, _links: { checkout: { href: "https://www.mollie.com/checkout/select-method/" + id, type: "text/html" } } });
  return answer(TILL.get(id), 201);
}
const sleep = (ms: number) => new Promise((ok) => setTimeout(ok, ms));
const err = (status: number, type: string, message: string) => new Response(JSON.stringify({ type: "error", error: { type, message } }), { status, headers: { "content-type": "application/json" } });
globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
  const url = String(input instanceof Request ? input.url : input);
  if (url.startsWith("https://api.anthropic.com/")) {
    const h = init?.headers as Record<string, string>;
    const body = JSON.parse(String(init?.body));
    if (h["x-api-key"] !== "test-anthropic") return err(401, "authentication_error", "invalid x-api-key");
    for (const k of ["temperature", "top_p", "top_k", "thinking"]) if (k in body) return err(400, "invalid_request_error", k + " is not supported");
    if (FLAGS.model404 && body.model === "claude-sonnet-5-6") return err(404, "not_found_error", "model: claude-sonnet-5-6");
    if (FLAGS.effort400 && body.output_config) return err(400, "invalid_request_error", "output_config.effort: Extra inputs are not permitted");
    if (FLAGS.claude === "fail") return err(529, "overloaded_error", "Overloaded");
    const user = body.messages[0].content as string;
    const kind = user.includes("Task: choose the notes") ? "books" : user.includes("Task: formulate.") ? "fx" : user.includes("Task: write the analysis") ? "analysis" : user.includes("Task: build their plan") ? "plan" : user.includes("Task: lay out the possibilities") ? "consult" : user.includes("Task: name the way") ? "dest" : user.includes("Task: is somebody in danger?") ? "care" : "?";
    LOG.prompts.push({ kind, system: body.system, user, model: body.model, effort: body.output_config?.effort || "", version: h["anthropic-version"] });
    if (kind === "care") { if (FLAGS.care === "fail") return err(529, "overloaded_error", "Overloaded"); if (FLAGS.care === "slow") await sleep(2500); }
    if (kind === "books" && FLAGS.books === "fail") return err(529, "overloaded_error", "Overloaded");
    const r = kind === "books" ? { notes: FLAGS.picks ? FLAGS.picks.split(",") : ["attached.3", "fightright.1 | the first sentence", { id: "holdme.2" }, "danceanger.1", "bogus.9", "attached.99", "attached.3"] } : kind === "fx" ? FX() : kind === "analysis" ? AN : kind === "plan" ? plan(user) : kind === "consult" ? CO : kind === "dest" ? { dest: "«شب‌های آروم‌تر»" } : kind === "care" ? { care: !!FLAGS.care } : null;
    await sleep(+FLAGS.slow + (kind === "plan" ? 250 : 0));
    return new Response(JSON.stringify({ stop_reason: "end_turn", content: [{ type: "thinking", thinking: "", signature: "sig" }, { type: "text", text: "```json\n" + JSON.stringify(r) + "\n```" }] }), { headers: { "content-type": "application/json" } });
  }
  if (url.startsWith("https://api.elevenlabs.io/")) {
    const fd = init?.body as FormData; const f = fd.get("file") as File;
    LOG.stt.push({ model: String(fd.get("model_id")), lang: String(fd.get("language_code")), size: f.size, type: f.type });
    if ((init?.headers as Record<string, string>)["xi-api-key"] !== "test-eleven" || FLAGS.stt === "fail") return new Response('{"detail":{"status":"missing_permissions"}}', { status: 401 });
    if (FLAGS.stt === "busy") return new Response('{"detail":"try later"}', { status: 503 });
    if (FLAGS.stt === "old" && fd.get("model_id") !== "scribe_v2") return new Response('{"detail":{"status":"invalid_model_id"}}', { status: 400 });
    await sleep(300);
    return new Response(JSON.stringify({ language_code: "fa", text: FLAGS.says ? FLAGS.says : FLAGS.talk ? HEARD + " حرف".repeat(+FLAGS.talk) + " و این آخرِ حرفمه" : HEARD }), { headers: { "content-type": "application/json" } });
  }
  if (url.startsWith("https://payment.zarinpal.com/") || url.startsWith("https://api.mollie.com/")) {
    const b = init?.body ? JSON.parse(String(init.body)) : null, what = url.replace(/.*\//, "").replace(".json", "");
    LOG.gate.push({ to: url.includes("mollie") ? "mollie" : "zarinpal", what: url.includes("mollie") ? (b ? "create" : "get") : what, ...(b || { ref: what }) });
    if (FLAGS.gate === "down") throw new TypeError("connection reset");
    if (FLAGS.gate === "slow") await sleep(700);
    return url.includes("mollie") ? mollie(what, b, (init?.headers as Record<string, string>).authorization || "") : zarinpal(what, b);
  }
  return realFetch(input, init);
};
// test hooks
Deno.serve({ port: 8001 }, (req) => {
  const u = new URL(req.url);
  for (const [k, v] of u.searchParams) if (k in FLAGS) FLAGS[k] = v;
  if (u.searchParams.has("voicekey")) Deno.env.set("ELEVENLABS_API_KEY", u.searchParams.get("voicekey")!); // "" = the key is not set yet
  if (u.searchParams.has("oddkey")) Deno.env.set("Key elevnlabs", u.searchParams.get("oddkey")!); // set by hand under a name that is only nearly right
  if (u.searchParams.has("breakrpc")) BREAK.rpc = u.searchParams.get("breakrpc")!;
  if (u.searchParams.has("breakmove")) BREAK.move = +u.searchParams.get("breakmove")!;
  if (u.searchParams.has("maillogin")) Deno.env.set("MAIL_LOGIN", u.searchParams.get("maillogin")!); // "" = the site has no mailbox yet
  if (u.searchParams.has("mailodd")) { const [k, v] = [u.searchParams.get("mailodd")!, u.searchParams.get("value") || ""]; if (v) Deno.env.set(k, v); else Deno.env.delete(k); }
  if (u.searchParams.get("nodest")) for (const c of DB.cases) if (c.data.fx) delete c.data.fx.dest; // stories from the time when they had none
  if (u.searchParams.get("nobooks")) for (const c of DB.cases) if (c.data.fx) delete c.data.fx.notes; // stories understood before the books were asked
  if (u.searchParams.get("twin")) for (const c of DB.cases.filter((c) => c.data.couple && c.data.pair?.role === "a")) { const id = "twin" + c.id; DB.cases.push({ ...c, id, created_at: new Date(Date.parse(c.created_at || new Date().toISOString()) + 1000).toISOString(), data: { ...structuredClone(c.data), id, createdAt: c.data.createdAt + 1000 } }); } // a second copy, from the time when a second tap made one
  if (u.searchParams.get("noloop")) for (const c of DB.cases) if (c.data.analysis) delete c.data.analysis.loop; // an analysis from before the loop was drawn
  if (u.searchParams.get("oldname")) for (const c of DB.cases) for (const x of c.data.plan?.exercises || []) x.title = "اسمِ قدیمی"; // a plan from the time when the exercises had other names
  if (u.searchParams.get("newday")) DB.usage.length = 0; // the day's counts start again
  if (u.searchParams.get("codeage")) for (const c of DB.codes) c.expires -= +u.searchParams.get("codeage")!; // time goes by for the codes
  if (u.searchParams.get("age")) for (const c of DB.cases) if (c.data.job) c.data.job.t -= +u.searchParams.get("age")!;
  if (u.searchParams.has("prices")) { // on: both gateways and every price are there, so that people have to pay. "one" = the key of one gateway is missing
    const on = u.searchParams.get("prices")!, put = (k: string, v: string) => v ? Deno.env.set(k, v) : Deno.env.delete(k);
    put("PRICES", on ? JSON.stringify({ ir: { analysis: on === "dear" ? 121_000 : 111_000, consult: 222_000, plan: 333_000, all: 555_000 }, world: { analysis: 1100, consult: 2200, plan: 3350, all: 5500 } }) : "");
    put("ZARINPAL_MERCHANT", on ? MERCHANT : ""); put("MOLLIE_KEY", on && on !== "one" ? MOLLIE : "");
  }
  for (const [k, z, m] of [["pay", "PAID", "paid"], ["nopay", "FAILED", "canceled"]]) { const p = TILL.get(u.searchParams.get(k) || ""); if (p) p.status = p.gate === "mollie" ? m : z; }
  if (u.searchParams.get("cheat")) TILL.get(u.searchParams.get("cheat")!).amount = { currency: "EUR", value: "0.01" }; // paid, but not what was asked for
  if (u.searchParams.get("orderage")) for (const o of DB.orders) o.created_at = new Date(Date.parse(o.created_at) - +u.searchParams.get("orderage")!).toISOString();
  if (u.searchParams.get("nojob")) for (const c of DB.cases) if (c.id === u.searchParams.get("nojob")) c.data.job = null; // paid, but whoever heard it first broke off before the work began
  if (u.searchParams.get("caseage")) for (const c of DB.cases) c.data.createdAt -= +u.searchParams.get("caseage")!;
  if (u.searchParams.get("fullday")) { DB.usage = DB.usage.filter((x) => x.k !== "ai:all"); DB.usage.push({ k: "ai:all", day: new Date().toISOString().slice(0, 10), n: 100_000 }); }
  if (u.searchParams.get("reset")) { for (const k of Object.keys(DB)) DB[k].length = 0; FILES.clear(); LOG.prompts.length = 0; LOG.stt.length = 0; LOG.gate.length = 0; TILL.clear(); MAILS.length = 0; }
  return new Response(JSON.stringify({ DB, files: [...FILES.keys()], LOG, FLAGS, MAILS, TILL: Object.fromEntries(TILL) }), { headers: { "content-type": "application/json" } });
});
await import(new URL("../supabase/functions/api/index.ts", import.meta.url).href);
