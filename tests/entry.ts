// Test entry: fakes Claude and ElevenLabs, exposes test hooks on :8001, then runs the real Binesh API on :8000.
// BG=1 gives the function a fake EdgeRuntime.waitUntil so the background-job path is exercised.
import { DB, FILES } from "./mock-supabase.ts";
export const FLAGS: Record<string, string> = { stt: "ok", thin: "", model404: "", effort400: "", claude: "ok", risk: "none", flags: "", slow: "600" };
export const LOG: { prompts: { kind: string; system: string; user: string; model: string; effort: string; version: string }[]; stt: { model: string; lang: string; size: number; type: string }[] } = { prompts: [], stt: [] };
if (Deno.env.get("BG") === "1") (globalThis as any).EdgeRuntime = { waitUntil(_p: Promise<unknown>) {} };
const realFetch = globalThis.fetch;
const HEARD = "دیشب دوباره سرِ دیر اومدن دعوامون شد و من خیلی ناراحت شدم.";
const FX = () => ({ enough: !FLAGS.thin, risk: FLAGS.risk, flags: FLAGS.flags ? FLAGS.flags.split(",") : FLAGS.risk === "high" ? ["self_harm"] : [], level: "guided", area: "rel", topic: "دعوا تو رابطه", title: "دعواهایی که سرِ دیر اومدن و خبر ندادن شروع میشن",
  gist: "دیر اومدن و خبر ندادن بینتون تبدیل شده به جرقه‌ی دعوا. تو نگران و دلخور میشی و بحث زود بالا می‌گیره.", cycle: ["اون دیر میاد و خبر نمیده", "تو نگران میشی و فکر می‌کنی برات مهم نیست", "با گله شروع می‌کنی", "اون گارد می‌گیره و ساکت میشه"],
  under: "شاید زیرِ عصبانیت، ترس از مهم نبودن باشه.", strengths: "هنوز برات مهمه که درستش کنی.", want: "می‌خوای دعواها کمتر بشه.", decision: "بمونم و روش کار کنم یا فاصله بگیرم؟",
  mech: [{ id: "startup", why: "opens with complaints" }, { id: "flooding", why: "escalates fast" }, { id: "demand", why: "she pursues, he withdraws" }, { id: "bogus", why: "x" }], unknown: ["نگفتی اون چی میگه"] });
const AN = { risk: "none", summary: "دیر اومدن براتون فقط دیر اومدن نیست. هر بار حسِ مهم نبودن رو بیدار می‌کنه.", sections: [{ h: "چی داره اتفاق می‌افته", body: "یکی دیر میاد و خبر نمیده.\n\nاون یکی نگران میشه و با گله شروع می‌کنه." }, { h: "چرا این‌جوری میشه", body: "شروعِ تند معمولاً جوابِ دفاعی می‌گیره." }, { h: "چیزی که شاید نمی‌بینی", body: "شاید زیرِ عصبانیت، ترس از اهمیت نداشتن باشه." }, { h: "از کجا شروع کنی", body: "این هفته یه شروعِ نرم رو امتحان کن." }],
  research: [{ id: "startup", idea: "اینکه بحث رو چطور شروع می‌کنی، آخرش رو تعیین می‌کنه." }, { id: "nope", idea: "این نباید دیده بشه." }, { id: "demand", idea: "هرچی بیشتر پیگیر میشی، اون بیشتر عقب می‌کشه." }], seek: "اگه دعواها به تهدید یا تحقیر رسید، با درمانگر حرف بزن.", first: "soft_startup" };
const PL = { risk: "none", exercises: [
  { tech: "soft_startup", src: "startup", group: "برای رابطه", title: "شروعِ نرم", short: "وقتی می‌خوای گله کنی، نرم شروع کنی.", freq: "یه بار تو همین هفته", why: "چون دعواهاتون با گله شروع میشه.", steps: ["قبل از حرف زدن نفس بکش.", "بگو «نگرانت شدم»."], ifthen: "اگه دیر کرد و دلخور شدم، اون‌وقت اول میگم نگران شدم.", watch: "ببین جوابش چه فرقی کرد.", caution: "" },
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
  { name: "فاصله گرفتن", what: "یه مدت فاصله.", likely: "ممکنه آروم‌تر بشی.", src: "zzz", tech: "beside_them", gain: "آرامش", cost: "دوری", fits: "اگه خسته‌ای.", ev: { big: "۹۸٪" } },
  { name: "زوج‌درمانی", what: "با هم پیشِ یه زوج‌درمانگر.", likely: "بیشترِ زوج‌ها ازش نتیجه می‌گیرن.", src: "couplerx", gain: "کمکِ حرفه‌ای", cost: "وقت و پول", fits: "اگه هر دو می‌خواین بمونین." }],
  ask: ["چی واقعاً می‌خوام؟", "از چی می‌ترسم؟", "یه سال دیگه کجام؟"], step: "این هفته یه بار حرف بزن.", first: "worry_time", counselor: "درمانگر کمکت می‌کنه با جزئیات بسنجی.", research: [{ id: "statusquo", idea: "موندن هم یه انتخابه با هزینه‌ی خودش." }] };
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
    const kind = user.includes("Task: formulate.") ? "fx" : user.includes("Task: write the analysis") ? "analysis" : user.includes("Task: build their plan") ? "plan" : user.includes("Task: lay out the possibilities") ? "consult" : "?";
    LOG.prompts.push({ kind, system: body.system, user, model: body.model, effort: body.output_config?.effort || "", version: h["anthropic-version"] });
    const r = kind === "fx" ? FX() : kind === "analysis" ? AN : kind === "plan" ? plan(user) : kind === "consult" ? CO : null;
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
    return new Response(JSON.stringify({ language_code: "fa", text: HEARD }), { headers: { "content-type": "application/json" } });
  }
  return realFetch(input, init);
};
// test hooks
Deno.serve({ port: 8001 }, (req) => {
  const u = new URL(req.url);
  for (const [k, v] of u.searchParams) if (k in FLAGS) FLAGS[k] = v;
  if (u.searchParams.has("voicekey")) Deno.env.set("ELEVENLABS_API_KEY", u.searchParams.get("voicekey")!); // "" = the key is not set yet
  if (u.searchParams.has("oddkey")) Deno.env.set("Key elevnlabs", u.searchParams.get("oddkey")!); // set by hand under a name that is only nearly right
  if (u.searchParams.get("age")) for (const c of DB.cases) if (c.data.job) c.data.job.t -= +u.searchParams.get("age")!;
  if (u.searchParams.get("reset")) { for (const k of Object.keys(DB)) DB[k].length = 0; FILES.clear(); LOG.prompts.length = 0; LOG.stt.length = 0; }
  return new Response(JSON.stringify({ DB, files: [...FILES.keys()], LOG, FLAGS }), { headers: { "content-type": "application/json" } });
});
await import(new URL("../supabase/functions/api/index.ts", import.meta.url).href);
