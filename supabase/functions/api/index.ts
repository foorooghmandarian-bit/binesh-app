// Binesh API — one Supabase Edge Function for the whole app.
// Secrets it reads: ANTHROPIC_API_KEY, ELEVENLABS_API_KEY, ADMIN_KEY (and SUPABASE_URL /
// SUPABASE_SERVICE_ROLE_KEY, which Supabase provides). Optional: CLAUDE_MODEL,
// DAILY_AI_PER_DEVICE, DAILY_AI_TOTAL, DAILY_VOICE_PER_DEVICE.
import { createClient } from "npm:@supabase/supabase-js@2";

const env = (k: string, d = "") => Deno.env.get(k) ?? d;
const SB = createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"), { auth: { persistSession: false } });
const MODEL = env("CLAUDE_MODEL", "claude-sonnet-5-5");
const LIM_AI = +env("DAILY_AI_PER_DEVICE", "15");
const LIM_AI_ALL = +env("DAILY_AI_TOTAL", "500");
const LIM_VOICE = +env("DAILY_VOICE_PER_DEVICE", "25");
const LIM_VOICE_ALL = +env("DAILY_VOICE_TOTAL", "300");

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const out = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { ...CORS, "content-type": "application/json; charset=utf-8" } });
const fail = (code: string, status = 400) => out({ error: code }, status);
class Fail extends Error { constructor(public code: string, public status = 400) { super(code); } }

// ---------- helpers ----------
const str = (v: unknown, n: number) => String(v ?? "").trim().slice(0, n);
const arr = (v: unknown) => (Array.isArray(v) ? v : []);
async function sha(s: string) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return Array.from(new Uint8Array(b), (x) => x.toString(16).padStart(2, "0")).join("");
}
async function deviceOf(token: unknown) {
  if (typeof token !== "string" || token.length < 32 || token.length > 200) throw new Fail("token", 401);
  return (await sha("binesh:" + token)).slice(0, 40);
}
async function bump(key: string): Promise<number> {
  const { data, error } = await SB.rpc("bump", { k: key });
  if (error) throw error;
  return Number(data);
}
async function limitAI(dev: string) {
  if (!env("ANTHROPIC_API_KEY")) throw new Fail("not_ready", 503);
  if ((await bump("ai:" + dev)) > LIM_AI) throw new Fail("limit", 429);
  if ((await bump("ai:all")) > LIM_AI_ALL) throw new Fail("busy", 429);
}
function sameKey(a: string, b: string) {
  if (!a || !b || a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}
const newId = () => Date.now().toString(36) + crypto.randomUUID().replace(/-/g, "").slice(0, 8);
const ALPHA = "23456789ABCDEFGHJKMNPQRSTUVWXYZ";
const genCode = () => "BN-" + Array.from(crypto.getRandomValues(new Uint8Array(6)), (b) => ALPHA[b % ALPHA.length]).join("");
function normCode(raw: unknown) {
  let s = String(raw ?? "")
    .replace(/[۰-۹]/g, (d) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(d)))
    .replace(/[٠-٩]/g, (d) => String("٠١٢٣٤٥٦٧٨٩".indexOf(d)))
    .toUpperCase().replace(/[^A-Z0-9]/g, "");
  if (s.startsWith("BN")) s = s.slice(2);
  return s.length === 6 && [...s].every((c) => ALPHA.includes(c)) ? "BN-" + s : null;
}
// what the device may see of a case: never the partner's own words
// deno-lint-ignore no-explicit-any
const strip = (c: any) => { const { partnerSide: _p, ...rest } = c; return rest; };
// deno-lint-ignore no-explicit-any
const sideOf = (c: any) => ({ story: c.story, qa: c.qa || [], topic: c.topic || "", area: c.area || "self" });

// ---------- Claude ----------
const BASE = `You are the writing engine of «بینش», a Persian self-help app by the therapist Arian Foorooghmand (brand «فروغمند»). A real person told the app about a problem in their own words, often by voice, so the text may be a rough transcript: read it for meaning. You write directly to them.

Voice: natural spoken Tehrani Persian (محاوره‌ای), like the app itself: «مشکلت چیه؟»، «تمرینای من»، «می‌خوای». Correct Persian spelling with zero-width non-joiners (می‌خوای، تمرین‌ها). Warm, direct, concrete. No slogans, no motivational clichés, no emoji, and no English words except in fields that ask for them. Keep one connected line of thought: each sentence follows from the one before and is tied to what this person actually said; never a list of generic tips.

Care: don't diagnose disorders or label anyone (no «خودشیفته»، «سمی» and the like). Don't take sides. Build on well-established psychological research and evidence-based methods, but never invent studies, numbers, years or quotes; if you are unsure of a detail, leave it out. You don't replace therapy and you don't pretend to be the therapist.

Safety: if anything suggests risk to life or safety (thoughts of suicide or self-harm, a plan, wanting to hurt someone, violence, threats or abuse at home, a child in danger), set "risk" to "high", keep everything else short and gentle, and make the first thing they read say plainly that this needs a real person right now, not an exercise. For milder hopelessness or exhaustion set "risk" to "watch". Otherwise "none".`;
const COUPLE = `This is a couple. Both partners told their own side of the same problem separately, and neither has read the other's words: never quote either one verbatim, and don't expose private details one of them gave. Write to both of them together with plural «شما» / «هر دوتون». When you need to tell them apart, describe each by what they do in the story (for example «اونی که دیر میاد»), never as «نفر اول» or «نفر دوم». Show how each one's move pulls the other into theirs (the cycle between them) and what each feels underneath, without siding with either.`;
const TITLE_RULE = '"title": a short phrase of 4 to 9 words naming the pattern of the problem as they live it, written to read naturally after «برنامه‌ی تو برای», for example «دعواهایی که سرِ دیر اومدن و خبر ندادن شروع میشن».';
// deno-lint-ignore no-explicit-any
function sideText(d: any, tag: string) {
  const qa = arr(d.qa).filter((x: { a?: string }) => x && x.a && String(x.a).trim())
    .map((x: { q: string; a: string }) => "- Q: " + str(x.q, 300) + "\n  A: " + str(x.a, 2000)).join("\n");
  return tag + '\nTheir problem, in their own words:\n"""' + str(d.story, 8000) + '"""' + (qa ? "\nFollow-up answers:\n" + qa : "");
}
// deno-lint-ignore no-explicit-any
const people = (c: any, partner: any) => partner ? COUPLE + "\n\n" + sideText(c, "The partner reading now:") + "\n\n" + sideText(partner, "The other partner:") : sideText(c, "What the person told the app:");

const P = {
  questions: (story: string) => BASE + "\n\n" + sideText({ story }, "What the person told the app:") + `

Task: ask exactly 3 short follow-up questions that would make the exercises and the analysis fit this person better. Narrative-therapy style: concrete and about their own story (the last time it happened, how long it has been going on, what they felt or told themselves, what they did, what they wish were different, what is missing from the story). Don't ask what they already said. Each question is one sentence in casual Persian, no numbering.
Also write ${TITLE_RULE}
Also write "area": "rel" if the problem is mainly about a romantic partner or relationship, "fam" if mainly about family, otherwise "self"; and "topic": 2 to 4 casual Persian words naming the area of the problem, like «دعوا تو رابطه» or «اضطرابِ کار».

Reply with only this JSON:
{"risk":"none","area":"self","topic":"...","title":"...","questions":["...","...","..."]}`,
  // deno-lint-ignore no-explicit-any
  analysis: (c: any, partner: any) => BASE + "\n\n" + people(c, partner) + `

Task: write a full analysis of what is going on, for them to read and understand. Fields:
- ${TITLE_RULE}
- "summary": two sentences with the heart of it, in plain words.
- "sections": exactly 4 items {"h","body"}; each body is one or two short paragraphs separated by a blank line:
  1. h «چی داره اتفاق می‌افته»: the cycle as it shows in their story, step by step, with their own details.
  2. h «چرا این‌جوری میشه»: the psychological mechanism underneath, grounded in research and explained simply.
  3. h «چیزی که شاید نمی‌بینی»: a blind spot or another angle, said with care and without blame.
  4. h «از کجا شروع کنی»: the first concrete thing to do this week.
- "research": 1 to 3 items the explanation rests on: {"name": the researcher or team in English, "year": the year of the key work, or "" if you are not sure, "term": the concept in English, "idea": one Persian sentence on what it found and how it applies here}. Only real, well-known work.
- "seek": one sentence on when seeing a therapist about this would be wise, or "" if it isn't needed.

Reply with only this JSON:
{"risk":"none","title":"...","summary":"...","sections":[{"h":"...","body":"..."}],"research":[{"name":"...","year":"...","term":"...","idea":"..."}],"seek":"..."}`,
  // deno-lint-ignore no-explicit-any
  plan: (c: any, partner: any) => BASE + "\n\n" + people(c, partner) + `

Task: build a personal exercise plan for exactly this situation: 3 to 5 exercises. Choose each from an evidence-based method that fits the story (for example soft start-up, repair attempts and 20-minute time-outs from Gottman's research for couple fights; talking about the need under the anger from emotionally focused therapy; CBT thought records; behavioral activation; scheduled worry time; graded exposure; self-compassion breaks; values work from ACT; DBT skills such as TIPP or opposite action), but write it as practical steps, not jargon. For each exercise:
- "group": ${partner ? "«برای دوتاتون» (done together) or «برای هر کدومتون» (each one alone)" : "one of «برای رابطه» (done with the partner), «برای خانواده» (done with family) or «برای خودت» (done alone), using only those that fit the story"}.
- "title": 2 to 4 words, like «شروعِ نرم» or «تایم‌اوتِ بیست‌دقیقه‌ای».
- "short": one sentence on what it is for, starting with the moment it is used, like «وقتی می‌خوای گله کنی، جوری شروع کنی که طرفت از همون اول گارد نگیره.»
- "freq": when to do it, in a few words, like «یه بار تو همین هفته», «هر وقت لازم شد», «هر شب، پنج دقیقه».
- "why": 2 to 3 sentences tying it to specific things in their story: why it helps them in particular.
- "steps": 3 to 6 concrete steps, one sentence each, doable today; add an example sentence they could actually say where it helps.
- "watch": one sentence on what to notice afterwards and write down in one line.
Order them from the easiest to start with. Also write ${TITLE_RULE}

Reply with only this JSON:
{"risk":"none","title":"...","exercises":[{"group":"...","title":"...","short":"...","freq":"...","why":"...","steps":["..."],"watch":"..."}]}`,
  // deno-lint-ignore no-explicit-any
  consult: (c: any, partner: any) => BASE + "\n\n" + people(c, partner) + `

Task: help them weigh the paths in front of them, the way a good counselor would: not deciding for them, but laying out the real options and what each is likely to lead to. Fields:
- ${TITLE_RULE}
- "question": the core decision or question they face, in one sentence, the way they would put it.
- "options": 2 to 4 realistic paths (including staying as things are, where that is a real option). Each {"name": 2 to 5 words, "what": what taking this path concretely means for them, "likely": what is likely to happen if they take it, said with care as a likelihood, never as a certainty and never as a percentage, grounded in research or common patterns, "gain": what they gain, "cost": what it costs them or risks, "fits": when this path is the better fit}.
- "ask": 3 questions to ask themselves that would help them choose.
- "step": one small, low-risk step this week that would show them more about which path is right.
- "counselor": one sentence on what a session with a counselor would add here.

Reply with only this JSON:
{"risk":"none","title":"...","question":"...","options":[{"name":"...","what":"...","likely":"...","gain":"...","cost":"...","fits":"..."}],"ask":["...","...","..."],"step":"...","counselor":"..."}`,
};

function parseJSON(text: string) {
  const t = text.trim();
  try { return JSON.parse(t); } catch { /* fall through */ }
  const fence = t.match(/```(?:json)?\s*([\s\S]*?)```/);
  if (fence) { try { return JSON.parse(fence[1]); } catch { /* fall through */ } }
  const a = t.indexOf("{"), b = t.lastIndexOf("}");
  if (a >= 0 && b > a) return JSON.parse(t.slice(a, b + 1));
  throw new Fail("bad_answer", 502);
}
async function claude(prompt: string, maxTokens: number) {
  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "x-api-key": env("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01", "content-type": "application/json" },
    body: JSON.stringify({ model: MODEL, max_tokens: maxTokens, messages: [{ role: "user", content: prompt }] }),
  });
  if (!r.ok) { console.error("claude", r.status, (await r.text()).slice(0, 500)); throw new Fail(r.status === 429 || r.status === 529 ? "busy" : "ai_failed", 502); }
  const j = await r.json();
  const text = arr(j.content).map((c: { text?: string }) => c.text || "").join("");
  return parseJSON(text);
}
const RISKS = ["none", "watch", "high"];
// deno-lint-ignore no-explicit-any
const riskOf = (r: any) => (RISKS.includes(r?.risk) ? r.risk : "none");
const maxRisk = (a: string, b: string) => RISKS[Math.max(RISKS.indexOf(a), RISKS.indexOf(b), 0)];
const CLEAN = {
  // deno-lint-ignore no-explicit-any
  plan(r: any) {
    const ex = arr(r?.exercises).slice(0, 6).map((x: any, i: number) => ({
      id: "e" + i, group: str(x.group, 40) || "برای خودت", title: str(x.title, 60), short: str(x.short, 300), freq: str(x.freq, 60),
      why: str(x.why, 900), steps: arr(x.steps).map((s: unknown) => str(s, 400)).filter(Boolean).slice(0, 8), watch: str(x.watch, 300),
    })).filter((x: { title: string; steps: string[] }) => x.title && x.steps.length);
    if (!ex.length) throw new Fail("bad_answer", 502);
    return { title: str(r.title, 140), exercises: ex, at: Date.now() };
  },
  // deno-lint-ignore no-explicit-any
  analysis(r: any) {
    const sec = arr(r?.sections).slice(0, 6).map((s: any) => ({ h: str(s.h, 80), body: str(s.body, 2500) })).filter((s: { body: string }) => s.body);
    if (!sec.length) throw new Fail("bad_answer", 502);
    const research = arr(r.research).slice(0, 3).map((x: any) => ({ name: str(x.name, 80), year: str(x.year, 10), term: str(x.term, 80), idea: str(x.idea, 400) })).filter((x: { idea: string }) => x.idea);
    return { title: str(r.title, 140), summary: str(r.summary, 700), sections: sec, research, seek: str(r.seek, 400), at: Date.now() };
  },
  // deno-lint-ignore no-explicit-any
  consult(r: any) {
    const options = arr(r?.options).slice(0, 4).map((o: any) => ({ name: str(o.name, 60), what: str(o.what, 500), likely: str(o.likely, 500), gain: str(o.gain, 400), cost: str(o.cost, 400), fits: str(o.fits, 400) })).filter((o: { name: string }) => o.name);
    if (options.length < 2) throw new Fail("bad_answer", 502);
    return { title: str(r.title, 140), question: str(r.question, 300), options, ask: arr(r.ask).map((q: unknown) => str(q, 300)).filter(Boolean).slice(0, 4), step: str(r.step, 400), counselor: str(r.counselor, 300), at: Date.now() };
  },
};

// ---------- data ----------
async function getCase(dev: string, id: string) {
  const { data, error } = await SB.from("cases").select("data").eq("id", id).eq("device", dev).maybeSingle();
  if (error) throw error;
  return data ? data.data : null;
}
// deno-lint-ignore no-explicit-any
async function putCase(dev: string, c: any) {
  const { error } = await SB.from("cases").upsert({ id: c.id, device: dev, data: c, updated_at: new Date().toISOString() });
  if (error) throw error;
}
async function getPair(code: string) {
  const { data, error } = await SB.from("pairs").select("*").eq("code", code).maybeSingle();
  if (error) throw error;
  return data;
}

// ---------- actions ----------
// deno-lint-ignore no-explicit-any
type Body = Record<string, any>;
const actions: Record<string, (dev: string, b: Body) => Promise<Response>> = {
  async cases(dev) {
    const { data, error } = await SB.from("cases").select("data").eq("device", dev).order("created_at", { ascending: false }).limit(100);
    if (error) throw error;
    return out({ cases: (data || []).map((r) => strip(r.data)) });
  },

  async questions(dev, b) {
    const story = str(b.story, 8000);
    if (story.length < 10) throw new Fail("short");
    await limitAI(dev);
    const r = await claude(P.questions(story), 900);
    const questions = arr(r.questions).map((q: unknown) => str(q, 300)).filter(Boolean).slice(0, 3);
    if (!questions.length) throw new Fail("bad_answer", 502);
    return out({ questions, title: str(r.title, 140), topic: str(r.topic, 40), area: ["rel", "fam", "self"].includes(r.area) ? r.area : "self", risk: riskOf(r) });
  },

  async build(dev, b) {
    const part = String(b.part) as "analysis" | "plan" | "consult";
    if (!["analysis", "plan", "consult"].includes(part)) throw new Fail("part");
    const inp = b.case || {};
    const id = str(inp.id, 40);
    if (!/^[a-z0-9]{8,40}$/.test(id)) throw new Fail("case");
    let c = await getCase(dev, id);
    let pair = null;
    if (!c) {
      const story = str(inp.story, 8000);
      if (story.length < 10) throw new Fail("short");
      c = {
        id, createdAt: Number(inp.createdAt) || Date.now(), story,
        qa: arr(inp.qa).slice(0, 5).map((x: Body) => ({ q: str(x.q, 300), a: str(x.a, 2000) })),
        title: str(inp.title, 140), topic: str(inp.topic, 40), area: ["rel", "fam", "self"].includes(inp.area) ? inp.area : "self",
        risk: RISKS.includes(inp.risk) ? inp.risk : "none",
        voices: arr(inp.voices).map((p: unknown) => str(p, 200)).filter((p: string) => p.startsWith(dev + "/")).slice(0, 10),
        analysis: null, plan: null, consult: null, logs: {}, couple: false, pair: null,
      };
      const code = normCode(b.pairCode);
      if (code) {
        pair = await getPair(code);
        if (!pair || pair.result || pair.a_device === dev) throw new Fail("pair");
        c.couple = true; c.area = "rel"; c.partnerSide = pair.a_side; c.topic = c.topic || pair.a_side?.topic || "";
        c.pair = { code, role: "b" };
      }
    }
    await limitAI(dev);
    const partner = c.couple ? c.partnerSide || null : null;
    const r = await claude(P[part](c, partner), part === "analysis" ? 3500 : 4000);
    c[part] = CLEAN[part](r);
    c.risk = maxRisk(c.risk || "none", riskOf(r));
    if (part === "analysis" && c.analysis.title) c.title = c.analysis.title;
    if (!c.title) c.title = c[part].title || c.topic || "";
    await putCase(dev, c);
    if (pair && part === "analysis") {
      const { error } = await SB.from("pairs").update({ b_device: dev, b_side: sideOf(c), result: { title: c.title, topic: c.topic, analysis: c.analysis, risk: c.risk, at: Date.now() } }).eq("code", pair.code);
      if (error) throw error;
    }
    return out({ case: strip(c) });
  },

  async logAdd(dev, b) {
    const c = await getCase(dev, str(b.caseId, 40));
    const ex = str(b.exId, 4), text = str(b.text, 600);
    if (!c || !/^e\d$/.test(ex) || !text) throw new Fail("case", 404);
    c.logs = c.logs || {};
    c.logs[ex] = arr(c.logs[ex]).concat([{ t: Date.now(), text }]).slice(-200);
    await putCase(dev, c);
    return out({ case: strip(c) });
  },

  async voiceDel(dev, b) {
    const p = str(b.path, 200);
    if (p.startsWith(dev + "/")) await SB.storage.from("voices").remove([p]);
    return out({ ok: true });
  },

  async request(dev, b) {
    const f = b.form || {};
    const name = str(f.name, 80), contact = str(f.contact, 120), problem = str(f.problem, 6000);
    let voices = arr(f.voices).map((p: unknown) => str(p, 200)).filter((p: string) => p.startsWith(dev + "/")).slice(0, 10);
    if (!name || !contact || (problem.length < 5 && !voices.length)) throw new Fail("form");
    if ((await bump("req:" + dev)) > 10) throw new Fail("limit", 429);
    // the case the person attached: its own recordings and the gist of its analysis go with the form
    const cid = str(f.caseId, 40);
    const c = cid ? await getCase(dev, cid) : null;
    let context = "";
    if (c) {
      voices = [...new Set([...voices, ...arr(c.voices).map((p: unknown) => str(p, 200)).filter((p: string) => p.startsWith(dev + "/"))])].slice(0, 12);
      context = [c.title, c.analysis?.summary].filter(Boolean).join(" — ").slice(0, 1200);
    }
    const { error } = await SB.from("requests").insert({
      device: dev, type: f.type === "مشاوره" ? "مشاوره" : "درمان", name, contact, problem, times: str(f.times, 200), voices, case_id: c ? cid : null, context,
    });
    if (error) throw error;
    return out({ ok: true });
  },

  async pairCreate(dev, b) {
    const c = await getCase(dev, str(b.caseId, 40));
    if (!c || !c.analysis || c.couple) throw new Fail("case");
    if (c.pair && c.pair.role === "a" && !c.pair.done) return out({ case: strip(c) });
    let code = "";
    for (let i = 0; i < 5 && !code; i++) {
      const k = genCode();
      const { error } = await SB.from("pairs").insert({ code: k, a_device: dev, a_case: c.id, a_side: sideOf(c) });
      if (!error) code = k;
    }
    if (!code) throw new Fail("server", 500);
    c.pair = { code, role: "a", done: false };
    await putCase(dev, c);
    return out({ case: strip(c) });
  },

  async pairJoin(dev, b) {
    const code = normCode(b.code);
    if (!code) throw new Fail("code");
    if ((await bump("join:" + dev)) > 30) throw new Fail("limit", 429);
    const p = await getPair(code);
    if (!p) throw new Fail("nocode", 404);
    if (p.result) throw new Fail("used");
    if (p.a_device === dev) throw new Fail("self");
    return out({ code, topic: p.a_side?.topic || "" });
  },

  async pairCheck(dev) {
    const { data, error } = await SB.from("pairs").select("code,a_case,result").eq("a_device", dev).not("result", "is", null).limit(50);
    if (error) throw error;
    const ready: string[] = [];
    for (const p of data || []) {
      const c = await getCase(dev, p.a_case);
      if (c && c.pair && !c.pair.done) ready.push(c.id);
    }
    return out({ ready });
  },

  async pairImport(dev, b) {
    const base = await getCase(dev, str(b.caseId, 40));
    if (!base || !base.pair || base.pair.role !== "a") throw new Fail("case");
    const p = await getPair(base.pair.code);
    if (!p || !p.result) throw new Fail("pair");
    const n = {
      id: newId(), createdAt: Date.now(), story: base.story, qa: base.qa, topic: p.result.topic || base.topic, area: "rel",
      title: p.result.title || base.title, risk: p.result.risk || "none", voices: [], analysis: p.result.analysis, plan: null, consult: null,
      logs: {}, couple: true, partnerSide: p.b_side, pair: { code: p.code, role: "a", done: true },
    };
    base.pair.done = true;
    await putCase(dev, base);
    await putCase(dev, n);
    return out({ base: strip(base), case: strip(n) });
  },

  async wipe(dev) {
    await SB.from("cases").delete().eq("device", dev);
    await SB.from("requests").delete().eq("device", dev);
    await SB.from("pairs").delete().eq("a_device", dev);
    const { data } = await SB.storage.from("voices").list(dev, { limit: 1000 });
    if (data && data.length) await SB.storage.from("voices").remove(data.map((f) => dev + "/" + f.name));
    return out({ ok: true });
  },
};

const admin: Record<string, (b: Body) => Promise<Response>> = {
  async adminList() {
    const { data, error } = await SB.from("requests").select("*").order("created_at", { ascending: false }).limit(200);
    if (error) throw error;
    const list = [];
    for (const r of data || []) {
      const audio: string[] = [];
      for (const p of r.voices || []) {
        const { data: s } = await SB.storage.from("voices").createSignedUrl(p, 60 * 60);
        if (s?.signedUrl) audio.push(s.signedUrl);
      }
      list.push({ id: r.id, type: r.type, name: r.name, contact: r.contact, problem: r.problem, times: r.times, context: r.context || "", status: r.status, therapist: r.therapist, at: r.created_at, audio });
    }
    return out({ requests: list });
  },
  async adminMatch(b) {
    const therapist = str(b.therapist, 80);
    if (!therapist) throw new Fail("form");
    const { error } = await SB.from("requests").update({ therapist, status: "matched" }).eq("id", str(b.id, 60));
    if (error) throw error;
    return out({ ok: true });
  },
};

// ---------- voice: store the recording and turn it into text ----------
async function voice(req: Request) {
  const form = await req.formData();
  const dev = await deviceOf(form.get("token"));
  const file = form.get("file");
  if (!(file instanceof File) || file.size < 500) throw new Fail("file");
  if (file.size > 15 * 1024 * 1024) throw new Fail("too_big");
  if ((await bump("voice:" + dev)) > LIM_VOICE) throw new Fail("limit", 429);
  if ((await bump("voice:all")) > LIM_VOICE_ALL) throw new Fail("busy", 429);
  const type = (file.type || "audio/webm").split(";")[0];
  if (!type.startsWith("audio/") && type !== "video/mp4" && type !== "video/webm") throw new Fail("file");
  const ext = /mp4|m4a|aac/.test(type) ? "m4a" : /ogg/.test(type) ? "ogg" : /mpeg|mp3/.test(type) ? "mp3" : /wav/.test(type) ? "wav" : "webm";
  const path = dev + "/" + crypto.randomUUID() + "." + ext;
  const bytes = new Uint8Array(await file.arrayBuffer());
  const { error } = await SB.storage.from("voices").upload(path, bytes, { contentType: type.replace("video/", "audio/") });
  if (error) throw error;
  let text = "";
  if (env("ELEVENLABS_API_KEY")) {
    const fd = new FormData();
    fd.append("file", new Blob([bytes], { type }), "voice." + ext);
    fd.append("model_id", "scribe_v2");
    fd.append("language_code", "fa");
    fd.append("tag_audio_events", "false");
    const r = await fetch("https://api.elevenlabs.io/v1/speech-to-text", { method: "POST", headers: { "xi-api-key": env("ELEVENLABS_API_KEY") }, body: fd });
    if (r.ok) text = str((await r.json()).text, 8000);
    else console.error("stt", r.status, (await r.text()).slice(0, 400));
  }
  return out({ path, text });
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return fail("method", 405);
  try {
    if ((req.headers.get("content-type") || "").startsWith("multipart/form-data")) return await voice(req);
    const b: Body = await req.json().catch(() => ({}));
    const a = String(b.action || "");
    if (a in admin) {
      if (!sameKey(String(b.key || ""), env("ADMIN_KEY"))) return fail("admin", 401);
      return await admin[a](b);
    }
    const fn = actions[a];
    if (!fn) return fail("action");
    return await fn(await deviceOf(b.token), b);
  } catch (e) {
    if (e instanceof Fail) return fail(e.code, e.status);
    console.error(e);
    return fail("server", 500);
  }
});
