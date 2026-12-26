# CLAUDE.md: working on «بینش» (Binesh)

This repo is all of Binesh: a Persian self-help site, its server, and the analysis model behind it. The owner is the psychologist Arian Foorooghmand («فروغمند»). More than one Claude account works here, so this file is what the accounts share. Read it first and keep it true.

- Site: https://foorooghmandarian-bit.github.io/binesh-app/
- The model explained, in Persian: [MODEL.md](MODEL.md)
- Files and secrets, in Persian: [README.md](README.md)

**Status, 23 Dec 2026:** live, and both keys work: real AI output and hearing Persian were tested with invented stories and one synthetic voice, not yet with real people's voices. The ElevenLabs key is saved under the name `Key elevnlabs`, which the server finds as well (see `secret` in `src/api.ts`). `ADMIN_KEY` has been set by the owner, so `#admin` opens with his key. Nothing tells him when a new form arrives; he has to look there. Update this line when something changes.

## Access

- **Read:** the repo is public.
- **Edit:** write access to `foorooghmandarian-bit/binesh-app` on GitHub, signed in as the owner.
- **Put server changes live:** the Supabase project `binesh` (ref `chocsglmwlflwtumrcdd`).

If one of these is not connected, bring up its connection so the owner only has to approve it. Never ask for a key, token or password in chat, and never type one.

## When someone else helps

They need no access to anything: the repo is public. They copy it (Fork), work in the copy with their own Claude, and send a pull request.

- **You are the helper's Claude:** stay in the copy. Leave the server part and `config.js` alone, run the tests, and say in the pull request what changed and why.
- **You work for the owner:** read the whole change before it goes in, above all anything that touches `config.js`, the recorder or a network request, because that is where a story or a voice could be sent somewhere else. Merge only after the owner has said yes.
- Server changes, keys and `#admin` stay with the owner.

## Working side by side

1. Pull, or read the latest commits, before anything else. Another account may have changed something an hour ago.
2. Small commits on `main`, with a message that says what changed and why. Never force-push.
3. If a change touches the server, deploy it right after the push, from that commit. `main` should always be what is live.
4. The site itself (`index.html`, `model/library.json`) goes live by itself a minute or two after a push (GitHub Pages).

## Using the model in a conversation

When the owner tells a story and wants the Binesh analysis, no code is needed:

1. Read `SYS_UNDERSTAND`, `SYS_WRITE` and `TASK` in `src/api.ts`, and `model/library.mjs`.
2. Make the formulation first, the way `SYS_UNDERSTAND` describes it: the loop that keeps the problem going, what may lie underneath, strengths, level of care, risk and flags, and 2 to 4 research cards whose "when" matches details of this story. The owner may see the formulation; a visitor of the site never does.
3. Write what was asked for (analysis, solution, possibilities) by `SYS_WRITE` and `TASK`, using only the chosen cards and their exercises. Names and years of research come from the cards, never from memory.
4. Say how well each exercise works, from `exercises[].ev` in `model/library.json`: the number with and without it, whose study it is, and whether it was this very exercise, a similar one, or a whole programme. No number there means you say there is none; never estimate one. With high risk or violence at home, leave the numbers out.
5. The safety rules and `BLOCK` apply here too.

Stories of real people stay out of this repo: not in commits, tests or examples.

## Changing the model

| To change | Edit |
|---|---|
| what it knows: research, exercises, books | `model/library.mjs` |
| how well each exercise works: success rates and their studies | `model/evidence.mjs` |
| how it understands a story | `SYS_UNDERSTAND` in `src/api.ts` |
| how it writes: tone, structure | `SYS_WRITE` and `TASK` in `src/api.ts` |
| what it must never offer | `BLOCK`, `SAFE_HOME`, `SETTLE` and `cardsFor` in `src/api.ts` |
| AI model, effort, daily limits | optional secrets, listed at the end of MODEL.md |

`supabase/functions/api/index.ts` and `model/library.json` are built. Never edit them by hand.

- **A research card** is `R(id, group, who, year, term, fa, when, [exercises], title)`. Read the abstract first; the Persian finding must not say more than the paper does. Then run the citation check.
- **An exercise** is `T(id, fa, src, how, caution, [books])`, named in at least one research card. From a book take the method, in your own words, and credit it in `BOOKS`. Never its text.
- **A success rate** goes into `model/evidence.mjs`. Read the abstract, then copy the effect size or rate, the number of studies and people, and the DOI; put the figures as they stand there into `proof`. Link it to the exercise with an honest `fit`. No usable study: put the exercise into `NONE`. Every exercise must be in exactly one of `LINK` and `NONE`, or the build stops. Percentages are worked out in `tools/odds.mjs` and nowhere else.
- When counts or rules change, update MODEL.md too.

```
node tools/build.mjs                        # after every change in src/ or model/*.mjs
node tools/verify-citations.mjs <card id>   # checks a card against Crossref
node tools/verify-evidence.mjs <study id>   # finds a success rate again in the paper's abstract
npm install -g deno                         # once, if missing; e2e.py also needs playwright for Python
tests/serve.sh bg && python3 tests/api_test.py bg && python3 tests/e2e.py
```

If you cannot push from a shell: clone the repo there, build and test, then commit the changed files, the built ones included, through the GitHub connector.

## The look

Everything visual is in `index.html`: one style block, then the markup, then the script.

- **Colour.** Lapis blue (`#bg`) for speaking, choosing and titles; paper (`.page.light`) for reading. The colour names (`--ink`, `--soft`, `--hair`, `--lit` ...) are set once for the blue and once in `.light`, so a component works on both. Gold is only the inner edge of the iris, the chosen dot and the small tick.
- **Type.** Estedad only, very thin when large (110 to 170), 400 for text. The name «بینش» is a drawing (`#wm`), not a font.
- **The iris** is the one bold thing; keep the rest quiet: hairlines instead of boxes, no icons, no shadows. It is one canvas (`IR` in the script) that glides to whichever visible element carries `data-iris`; that element is the pupil. While someone speaks, their voice draws it; typed words shape it too. The shape is a list of numbers in `binesh-shapes` on the phone. It is never sent to the server.
- **Success rates** use the same fibres: one for each of a hundred people (`ring` on a page, `strip` in a list), with a thin line where people without the exercise stand.
- **The bottom of the phone screen** holds one control at a time: the tabs, the recorder, or «ادامه» (`dock`).
- A result page is `spread({ eye, title, lead, body })`: title on blue, text on paper.
- Test on 360 and 390 px and on a wide screen. `tests/e2e.py` with `SHOTS=<folder>` saves pictures of every page.

## Deploying the server

1. New SQL first, if there is any (`supabase/migrations/`). Only add; never drop or rewrite existing data.
2. Deploy the function `api` from the pushed commit:
   `https://raw.githubusercontent.com/foorooghmandarian-bit/binesh-app/<full commit sha>/supabase/functions/api/index.ts`
   With Composio: `SUPABASE_DEPLOY_FUNCTION` with `ref`, `slug: "api"` and that address as `file_url`.
3. A deploy switches "verify JWT" on again. Set it back to off (`SUPABASE_UPDATE_A_FUNCTION`, `verify_jwt: false`); the function does its own checks.
4. Run `python3 tests/live.py`. It records a fake voice on the real site, checks the flow and erases what it made.

## Settled with the owner

Change these only if he asks:

- No "urgent help" section. Crisis numbers appear only on results that need them.
- The problem is one open question, answered by voice or by typing. No categories to tick.
- After a recording the page says only «ذخیره شد». That voices and words are processed by AI services is said in the consent sheet, before anyone speaks; keep that sentence. On 26 Dec 2026 he took the names of the services out of it (people would go and use those directly), and «در اروپا» too. The names belong in the Datenschutzerklärung.
- Then analysis, solution, possibilities and therapy, several at once if they like.
- The first page has two ways in (26 Dec 2026): tell it first and choose on the second step, or choose first. Chosen first, the question page says «برای تحلیل، اول بگو» and goes straight to making that part, without asking again; only with signs of danger does the second step still come, because its note has to be read first. «درمان» opens the therapist form itself. The partner's code is offered only in the tab «مشکلم».
- Every exercise shows its success rate and the study behind it; the same for a path in the possibilities and for the first step. If there is no study, the page says so.
- Therapy is a form. Foroughmand chooses the therapist himself; there is no automatic matching. The form no longer asks «درمان» or «مشاوره»: he sees them as the same (26 Dec 2026), so the site only says «درمانگر».
- The method page is a title, one sentence and three steps: it listens, finds the loop, writes. On 26 Dec 2026 he took out the step about matching with research, every pointer to sources in «می‌نویسه» (the words there are his choice), and everything under the steps: the limits, the success rates of all exercises and the library. The studies and books still stand beside each result and exercise; the warnings are in the consent sheet and under every result.
- «تمرینای من» before there is a plan is one sentence and one button, and the button has the solution chosen already: tell it once and the exercises come to that page. On 26 Dec 2026 he had the sample exercises taken out.
- The line at the foot of the first page is his wording (26 Dec 2026). It says «محرمانه» and leaves the server out, because that word can worry people; where things are kept is said in the consent sheet, before anything is recorded, and has to stay there.
- In sentences he is «آقای فروغمند». The titles and the signature at the top stay «فروغمند».
- The first two lines of the consent sheet are his wording. On the site it is «همش», not «همه‌ش».
- This app is separate from the older site in the repo `binesh`. Do not touch that one from here.
- Look: very chic and minimal, in blue. On 23 Dec 2026 he asked for this after 162 foreign sites were looked at; before that it was a red glow on black (commit `3b250be`; its `index.html`, `fonts/`, `icons/` and `manifest.webmanifest` bring it back). See "The look".

## Still open (25 Dec 2026)

- **Impressum and Datenschutzerklärung:** waiting for the name, address and e-mail the owner wants to publish. It has to name the services that receive words and voices (Anthropic, ElevenLabs, Supabase), because the consent sheet no longer does. A lawyer should read both before the site is promoted.
- **One real run:** a real phone and voice, a therapy form sent and then opened in `#admin`.
- **The server's plan:** Supabase Free pauses a project after about a week with too little use; its data stays and it can be resumed. The paid plan before the site is promoted.
- **The daily ceiling:** 300 AI answers for the whole site (`DAILY_AI_TOTAL`) is a default; the owner has not decided on it yet. When it is reached, the site says to try again shortly, although it opens again the next day. Correct that sentence with the next server change.
- **New forms:** nothing tells the owner. A message to him is possible if he wants it.

Cost as worked out in December 2026: about 7 to 13 US cents for an analysis alone, 17 to 30 with solution and possibilities, about 1 cent for three minutes of voice. A day that reaches the ceiling: about 17 to 40 dollars.

## Never

- Keys, tokens or personal data in this repo; it is public.
- Research names, years or success rates written by the language model.
- Looser rules for violence at home, self-harm, trauma, minors or the joint couple result, just to make an answer richer.
- Reading visitors' stories, voices or forms in the database, unless the owner asks for a specific one.
