# CLAUDE.md: working on «از نو | AZNO»

This repo is all of «از نو»: a Persian self-help site, its server, and the analysis model behind it. The owner is the psychologist Arian Foorooghmand («فروغمند»). More than one Claude account works here, so this file is what the accounts share. Read it first and keep it true.

Until 26 Dec 2026 the site was called «بینش» (Binesh). The repo, the address, the Supabase project, the partner codes (`BN-`) and the names in the phone's storage keep the old word; changing them would break links or lose people's data.

- Site: https://foorooghmandarian-bit.github.io/binesh-app/
- The model explained, in Persian: [MODEL.md](MODEL.md)
- Files and secrets, in Persian: [README.md](README.md)

**Status, 23 Dec 2026:** live, and both keys work: real AI output and hearing Persian were tested with invented stories and one synthetic voice, not yet with real people's voices. The ElevenLabs key is saved under the name `Key elevnlabs`, which the server finds as well (see `secret` in `src/api.ts`). `ADMIN_KEY` has been set by the owner, so `#admin` opens with his key. Nothing tells him when a new form arrives; he has to look there. Opening the archive by e-mail (26 Dec) is live too, but the site does not show it before he has saved a mailbox for the codes (`MAIL_LOGIN`, see «An archive that opens on every phone»). Update this line when something changes.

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

When the owner tells a story and wants the site's analysis, no code is needed:

1. Read `SYS_UNDERSTAND`, `SYS_WRITE` and `TASK` in `src/api.ts`, and `model/library.mjs`.
2. Make the formulation first, the way `SYS_UNDERSTAND` describes it: the loop that keeps the problem going, what may lie underneath, strengths, level of care, risk and flags, and 2 to 4 research cards whose "when" matches details of this story. The owner may see the formulation; a visitor of the site never does.
3. Write what was asked for (analysis, solution, possibilities) by `SYS_WRITE` and `TASK`, using only the chosen cards and their exercises. Names and years of research come from the cards, never from memory.
4. Say how well the first step works the way the site does it: the number and one honest sentence on whose number it is, from `exercises[].ev` in `model/library.json`. The comparison, the study and how well it fits are there too, if he asks. No number there means you say there is none; never estimate one. With high risk or violence at home, leave the numbers out.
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
deno run -A tests/sql.mjs                   # the SQL in supabase/migrations, on a real Postgres of its own
```

If you cannot push from a shell: clone the repo there, build and test, then commit the changed files, the built ones included, through the GitHub connector.

## The look

Everything visual is in `index.html`: one style block, then the markup, then the script. The therapists page and the contact page are written from `info.js`; a new therapist or another way to reach us goes in there and nowhere else.

- **The brand is his (26 Dec 2026).** Name «از نو | AZNO»; slogan «نزدیک به خود، نزدیک‌تر به هم.»; headings Estedad, text Vazirmatn, English Manrope; and his final palette below. It should feel trustworthy, curious and warm at once: modern, optimistic, professional.
- **Colour, his final palette.** Ocean blue `#244B63` (`--deep`): brand, main headings, navigation, the pupil, the dark foot. Lemon `#F5D95B` (`--lemon`): the signature accent, for the one important button of a page, the dot of the «ن», the active tab, small details; about 5% of what is seen, always with dark blue text on it, never as a large background, never mustard or gold, no gradients. Ivory `#F7F5F0` (`--paper`): the background, about half. Muted blue `#6F9EAA` (`--main`): lines, underlines, tinted fields. Sage `#A4B9AC` (`--sage`, `--calm`): exercises, their cards and progress. Blue charcoal `#293A46` (`--text`): body text. Muted blue, sage and lemon are too light for text on ivory. `.dark` turns the names round for the deep blue.
- **Each section has its colour:** analysis blue, solution and exercises sage, possibilities a lemon disc, therapist the deep blue with a lemon disc rising from its edge (`data-tone="night"`). The four tiles of the page «چی می‌خوای؟» say so, and the same colours are the small dots in the archive. The mark of a chosen tile is the pupil of the tile's own lines.
- **Two paths.** The two halves of the slogan are two paths, closer to yourself and closer to each other: a lemon stroke under the half that is lit, and two lemon dots on two of the lines (`turnPaths`, `IR.path`). They take turns; a tap picks one; with reduced motion they stand still. The first page shows the stroke under the words; the dots are on «روایتِ من», where the pupil is the microphone (`twoPaths`).
- **Type.** Main heading Estedad 700, section headings Estedad 600 (`--fh`); text and forms Vazirmatn 400, buttons, tabs and links Vazirmatn 500 (`--f`); the signature «فروغمند» at the top Estedad 600 (a little bolder, his wish of 27 Dec 2026); English Manrope 400 to 600 (`--fe`; inside a Persian line it comes by itself). The files in `fonts/` hold only these weights and the characters the site needs. For another weight or character cut them again with fontTools; the full Estedad is in commit `d6d76e6`, the others are `vazirmatn` 33.0.3 and `@fontsource-variable/manrope` 6.0.0 on npm.
- **The logo** is a drawing, not a font: `#wm` (the name) and `#wmx` (the name with AZNO) at the top of the markup. Estedad's own letters at weight 650, with round dots, a round eye in the «و», and the alef cut at the slant of its neighbours. The dot of the «ن» is lemon (`--near`) and stands exactly over its tooth. He chose this one on 26 Dec 2026 over ten others (thin, calligraphic, drawn in lines). In sentences the name stands in quotes, «از نو», because the words also mean "again".
- **The people** (his wish, 27 Dec 2026). On five pages a line drawing stands where the pupil used to be: two people sitting side by side on the first page, a woman on her way («مسیرِ من»), two people talking («انتخابِ درمانگر», which nothing leads to at the moment), a man writing a message («ارتباط با ما»), a woman with a cup on the waiting page. He chose them out of two models, after four earlier rounds that he found frightening, childish, limp or sad. So this is what they are: natural people with right anatomy, wavy hair, plain clothes with a few folds, a light smile; few details; one pale soft shape behind them and one lemon disc. A new drawing belongs in the same hand. They are `art/*.svg`, written by `python3 tools/people.py` from the strokes in `tools/people.json`; never edit the SVG by hand. On a phone they stand under the words, at the foot of the cover (`.drawn`, `.folk`; `--h` = height for a width of 1), from 1000 px on beside them. They carry no words and are hidden from screen readers. On the waiting page the disc is not part of the drawing: it rises like a sun while the answer is being made (`--up` on `#busy`, set by `paintBusy`).
- **The people move a little** (his wish, 27 Dec 2026: «motion مینیمال»). The disc comes up when a page opens; then a breath, hair in the air, the hand of the one who tells something and the nod of the one who listens, three dots while someone writes, steam over the cup. Keep it that quiet: small, slow, never two things loud at once, and nobody's face changes. `FOLK` in the script paints the file on a canvas and shifts its points by soft fields (`RIG`), so that the lines stay whole and the file stays as it is. `RIG` names strokes by their number in `tools/people.json`; whoever adds or moves a stroke there has to look at the numbers here. With motion switched off on the phone they stand still, and nothing is painted while nobody can see it.
- **On «مسیرِ من» she walks** (his wish, 27 Dec 2026: «تو مسیر من دختره اروم قدم بزنه»), slowly, for as long as somebody looks. She stays in the middle and the path goes by under her, with small rises and a little grass; the grass stands where she does not step. `WALK` in the script works out each moment: the foot that carries her stays exactly where it stands on the path (heel, sole, ball), the other one swings forward, the knees follow from hip and ankle, the skirt from the knees, the arm swings against the leg. Both legs are one drawn leg, bent; it and the papers of body and arm are `art/step.svg` (`step` in `tools/people.json`). `T` and `S` at the top of `WALK` are the time and the length of a round (two steps). With motion switched off, or without that file, the drawing stands as he chose it (`art/way.svg`).
- **The lines around the pupil** (his choice out of five, 26 Dec 2026, in place of a sun-like iris) stand wherever there are no people: «روایتِ من», the page of choices, the results and the forms, small in the lists. They, the people and the cards of the exercises are the only bold things; keep the rest quiet: hairlines instead of boxes, no icons, no shadows. Fine lines nested around a dark centre, like a fingerprint, on one canvas (`IR` in the script) that glides to whichever visible element carries `data-iris`; that element is the pupil. Where none does, the lines are away and nothing is drawn (`gone`). While someone speaks, their voice bends the lines; typed words shape them too (`lineAt`). They get faint where words stand over them (`--sky`, `--over`, `--cut`, `--fall` on `#irisFade`). The shape is a list of numbers in `binesh-shapes` on the phone. It is never sent to the server.
- **The top of a result page** (his wish, 27 Dec 2026): the kind of page is the big, bold heading («برنامه‌ی تو», «تحلیلِ روایتِ تو», «احتمالات و راه‌های پیشِ روت»); the problem of the person stands small under it, with a lemon dot (`about` in `spread`). He found the problem far too large when it was the other way round.
- **Exercises are cards** (his wish, 27 Dec 2026: the list and its titles were tiring to read). Three colours take turns, sage, pale blue and deep blue; each card has a small line drawing, how often, and how many steps wait behind a tap. The groups («برای رابطه») are real headings, and a line with a lemon dot above them says that a tap opens an exercise step by step (his wish). On the page of an exercise its drawing stands large where the pupil would be; the steps are stops on a dotted way, the first one lemon; the promise to oneself stands on deep blue. The 22 drawings are `art/small.js`, written by `python3 tools/small.py` (add a file name to get a page with all of them); they belong to the same hand as the people, and each has one lemon thing. `OF` in that tool says which exercise has which.
- **Names of exercises** (his wish, the same evening) are short, lively and spoken, often a question or something one could say: «دعوامون از کجا راه میفته؟», «بیست دقیقه آتش‌بس». They stand in `T(…)` in `model/library.mjs`; plans made earlier show the names of today (`strip` in `src/api.ts`). What is offered in a crisis keeps a calm name, and `quiet_safety` a plain one.
- **How well the first step works** is one number (`.pct`: Estedad 600, 46 px) and its sentence in the size of the text; nothing around it. The hundred dots it used to be drawn with are in commit `94aeb2e`.
- **The bottom of the phone screen** holds the four pages, in his order (27 Dec 2026): خانه، روایتِ من، مسیرِ من، ارتباط با ما; from 1000 px on they stand at the top. The recorder takes their place while someone speaks. On «روایتِ من» «ادامه» stands above them, so they stay in reach; on the page of choices it stands alone. For a few hours it held six: that needs two short lines for each name (commit `890c414`).
- **The first page** is the slogan, the introduction (`.intro`: one sentence, then three stops on a line with the same lemon dots as the lines around the pupil) and the lemon button to «روایتِ من», which says «ادامه‌ی روایتت» while something told there is waiting. The sentence and the names of the stops are large (20 px, his wish of 27 Dec 2026), what stands beside a name is small; the space between the slogan and the sentence is wider than the others (his wish, the same day). Under the button sit the two people (`art/home.svg`); the cover fills the first screen, so on a tall phone they sit just above the bar, on a small one they begin where the screen ends. After that comes the foot and nothing else: he had the two tiles («انتخابِ درمانگر», «ارتباط با ما») taken out on 27 Dec 2026. All of the introduction and the button have to be on the first screen of a phone (`tests/e2e.py` measures five of them).
- **«روایتِ من»** (`v-tell`): title, his sentence, the microphone and the line to write on, on one screen of a phone. Once there is a recording (`.said`) the sentence goes and the pupil draws back, so that the recording, the line and «ادامه» fit on one screen as well. The note for a partner who came by a link, or an answer on its way, takes the place of the sentence (`.full`).
- **Words on «روایتِ من» have a shape of their own** (`.wrote`; on 27 Dec 2026 he found the page disorderly as soon as something was written). On a phone: title and a small pupil on the tinted field, the words on paper between two fine lines, «ادامه» under them. The page stays one screen however long the text is; the text moves inside its frame (`.words`), and nothing ever lies over it. While the phone's keyboard is open (`.typing`, `fit`) there is only paper, from the head of the page down to the keyboard, and the line being written stays in sight (`inSight`). On a laptop the field grows with the text, but never so far that the page leaves the screen (`grow`). A text runs one way from its first line to its last (`flow`): with `dir="auto"` a browser turns single paragraphs round, and the invisible marks that come along when a text is copied from another app do the same, so they are taken out (`plain`, `tidy`). Nothing that is measured may stay on the page: a hidden box that is too wide makes a turned phone zoom out.
- **How much one can tell** (his wish, 27 Dec 2026: 15 minutes, and both limits written on the page). «تا ۱۵ دقیقه» stands under the microphone and means all recordings of a story together (`MAXREC`); «تا ۱۵۰۰ کلمه» stands over the line to write on (`MAXWORDS`). Near the end the page says how much is left, and a text that is too long is not cut but sent back to its writer. The server keeps a little more than the page promises (`MAX_TYPED`, `MAX_HEARD` and 20 MB for a recording in `src/api.ts`); change them together. Because a quarter of an hour is a lot to lose, the screen stays on while someone speaks, a call that takes the microphone away does not lose what was said, a long recording needs two taps to be thrown away, and a long upload shows how far it is. Hearing has a run of the function of its own (`_think`), because a run may last 150 seconds.
- A result page is `spread({ eye, title, lead, body })`: title on the tinted field, text on plain paper.
- Test on 360 and 390 px and on a wide screen. `tests/e2e.py` with `SHOTS=<folder>` saves pictures of every page. Safari's engine is worth a look too (`python3 -m playwright install webkit`); it has no phone keyboard, and its Linux version leaves out some dots of Estedad that an iPhone does show.

## An archive that opens on every phone

On the site the archive is called «مسیرِ من» (his name for it, 27 Dec 2026; before that «آرشیو»). In the code and in this file it is still the archive.

He said yes to this on 26 Dec 2026, when asked whether people should be able to open their archive everywhere with an e-mail address.

- **Nobody has to.** Telling comes first, as always. The offer stands at the end of the archive, as one line under a result, and in an empty archive for someone who has one already; never on the first page, and never in an archive with a `quiet` story, because whoever holds the phone could tie it to an address of their own. While there is no mailbox, none of it is shown.
- **How it goes** (`v-mail`): address, then a six-digit code by e-mail, then the archive. No password. A code lives 15 minutes, dies after five wrong tries and works only on the phone that asked for it. What the phone had before joins the archive; the page says so before the code is typed.
- **On the server** a phone is `raw`, the archive it has opened is `dev`: `ownerOf` finds it for every action, so everything else works as before. Tables `accounts`, `logins`, `codes` and their functions are in `003_mail.sql`; joining, leaving the address and erasing happen in one database step each. Erasing takes everything from every phone. A phone can leave, put all the others out, or take the archive off its address again (`mailPart`: a stranger's address, or a new one). When another phone has come in, the first one says so the next time it is opened.
- **The address** is in no table, only a fingerprint of it, made with the key `mail_key` that lives in this project's Vault. If the project is ever moved, that key has to move along, or nobody can open their archive by e-mail any more. The phone keeps a shortened form («ar…@gmail.com») for its owner to see. The mailbox that sends the codes keeps them under «Sent», with the addresses. Erasing an archive does not reach those; that folder should be emptied now and then.
- **The mailbox** is one secret, `MAIL_LOGIN`: the address, a space, the password (for Gmail an app password, 16 letters). `mailbox()` also finds it under a name that is only nearly right. It is spoken to on port 465; Supabase keeps 25 and 587 closed. The e-mail says nothing about what the site is for, because someone else may see it on a screen.
- **A day's limits:** 8 codes for a phone, 40 for a connection (people behind the same VPN share one), 10 for an address, 300 in all (`DAILY_MAIL_TOTAL`; Gmail stops at about 500).
- The tests have a mail server of their own; nothing has to be connected for them.

## Deploying the server

1. New SQL first, if there is any (`supabase/migrations/`). Only add; never drop or rewrite existing data.
2. Deploy the function `api` from the pushed commit:
   `https://raw.githubusercontent.com/foorooghmandarian-bit/binesh-app/<full commit sha>/supabase/functions/api/index.ts`
   With Composio: `SUPABASE_DEPLOY_FUNCTION` with `ref`, `slug: "api"` and that address as `file_url`.
3. A deploy switches "verify JWT" on again. Set it back to off (`SUPABASE_UPDATE_A_FUNCTION`, `verify_jwt: false`); the function does its own checks.
4. Run `python3 tests/live.py`. It records a fake voice on the real site, checks the flow and erases what it made.

## Settled with the owner

Change these only if he asks:

- **Nothing may be misread** (his wish, 27 Dec 2026: in some places, above all in the answers, a sentence was read wrongly because a mark was missing). In everything on the site: «،» after an opening phrase, after a long subject and wherever two words could be taken for one; «؛», «:» and «؟» where they belong, in headings too; what someone says in «»; the ezafe mark on words that are joined. One spelling for one meaning: «توی» is in and «روی» is on, so that «تو» is only you and «رو» only the object marker; the loop is «چرخه», not «دور»; «فرمِت» is your form. The short spoken verbs are joined: میشه، میده، میدیم (his wish, 27 Dec). For the answers the same rules are «Marks» in `SYS_WRITE`; `marks`, `line` and `text` in `src/api.ts` repair what slips. The model copies the Persian sentences of the research cards almost word for word, so they need the same care.
- No "urgent help" section. Crisis numbers appear only on results that need them.
- The problem is one open question, answered by voice or by typing. No categories to tick.
- After a recording the page says only «ذخیره شد». That voices and words are processed by AI services is said in the consent sheet, before anyone speaks; keep that sentence. On 26 Dec 2026 he took the names of the services out of it (people would go and use those directly), and «در اروپا» too. The names belong in the Datenschutzerklärung.
- Then the four choices, in his order and words: تحلیل، احتمالات، راه‌حل و تمرین (until the evening of 27 Dec 2026 «راه‌حل»)، کار با درمانگر; several at once if they like. The first three say in a few words what is done and what it is for («هدف: …»), and so does the top of each result page (`ABOUT`), but not where someone is in danger.
- The name, the line under it and the look are his (26 Dec 2026): «از نو | AZNO», «نزدیک به خود، نزدیک‌تر به هم.», the fonts with their weights and the palette in "The look".
- The sentence on «روایتِ من» is his choice (26 Dec 2026; until 27 Dec it stood under the slogan): «از هر جا که هستی، میشه از نو شروع کرد؛ بگو چی شده تا قدمِ اول رو با هم برداریم.» He wanted it warm and professional, looking ahead and not at the root of the problem; it need not say «روان‌شناسی». The link preview uses it too.
- **Telling has a page of its own, «روایتِ من» (his structure, 27 Dec 2026).** His sentence and all of speaking and writing are there, and nothing to choose. Only after that comes the page with the four choices. Telling still comes before choosing and before any e-mail address. For a night it was the first page itself; before that people chose first and told afterwards.
- **The names of the pages are his (27 Dec 2026):** «روایتِ من» (for an hour «ماجرای تو»), «مسیرِ من» in the place of «آرشیو», «انتخابِ درمانگر» in the place of «درمانگرها», «ارتباط با ما». Use them in sentences too: «از «مسیرِ من» بازش کن», «مسیرت».
- **An introduction comes first** (his wish, late on 26 Dec 2026): what the site is and how it goes, on the first page. The words were shown to him that night. He kept them, wanted them larger, and took out what stood beside «جواب می‌گیری» (research, books, AI); in its place he chose «و تو آرشیوت برات می‌مونه» out of four (27 Dec 2026), which says «و تو «مسیرِ من» برات می‌مونه» since the archive has that name. The button under it is not his wish but follows from the telling having moved away. That AI is at work is said in the consent sheet and under every result, and has to stay there.
- **«مسیرِ من»**, the archive (his wish, in the place of «مشکلم»): everything a person did here and every result of their choices stays there for them. Each story with its own words and recordings, the results, the exercises with how often they were done, and the forms they sent. All of it comes from the server; the phone keeps a copy. The text of a voice is never shown there either, and when someone at home may look at the phone (`quiet`, `FEAR`) neither the person's own words nor their voice are; a form of theirs comes back from the server as «there was one», without its words (`hush`).
- **«انتخابِ درمانگر»** introduces the therapists. The title and the sentence under it are his, word for word, in written Persian (27 Dec 2026): «برای قدم بعدی، همراه مناسب خودت را پیدا کن.» On the same night he wanted the introduction to stand where people pick «کار با درمانگر» after «روایتِ من» as well; from the form that opens from a result he had the cards («درمانگرت رو انتخاب کن») taken out again on 27 Dec. These are the same cards everywhere, written from `info.js` (`paintTeam`, `[data-team]`). Nothing leads to a page of theirs any more: on 27 Dec 2026 he had it taken out of the bottom bar, then off the first page, and in the evening he had the tile «با درمانگرهای «از نو» آشنا شو» removed from «ارتباط با ما» as well. The page is still in the code (`v-team`, with `art/talk.svg`), in case he wants it back. **«ارتباط با ما»** holds his Instagram and his WhatsApp number, for people to leave a message (his wish, 27 Dec 2026), and nothing else, no «پیام بذار» beside the number either: no other pages, no podcasts, no word about therapy or therapists. Write only what he has said or published himself; never an invented therapist, credential, number or address.
- **A partner comes by a link** (he said yes on 27 Dec 2026; before that they had to find a line on the first page and type a code there). Under a result about a relationship «لینک بساز» makes it, and one tap copies a message that carries the address with the code behind the `#` (`…/#BN-ABC234`, `linkTo`). Whoever opens it stands on «روایتِ من», tied to the partner's story (`openLink`, `joinPair`); the code leaves the address bar at once, and no web server gets to see it. The first page says nothing about codes, and there is no place to type one. «می‌خوام برای خودم بگم» in the note unties it again: what someone wants to tell for themselves must never end up in a joint result. Opened later, the link leads each of the two to their own result.
- **How well something works stands in one place only, and only as a percentage** (his wish, 27 Dec 2026): «این قدم چقدر جواب میده؟», under the first step of the analysis and under the small step of the possibilities. The number, then one sentence that goes on from it (`howWell`): no comparison, no dots, no study, no book. The sentence has to stay, and has to stay true: for most exercises the number does not say for how many people it worked but how many did better than the middle of the others (50 = no effect), and often a whole programme or a therapy was tested. Where nothing was measured the section is not there. The same day he had everything else of this kind taken away: «پژوهش‌هایی که پشتشه», the numbers, studies and books on the exercises, and the numbers and studies on the paths of the possibilities. The server still works all of it out and sends it (`ev`, `src`, `books`, `first`, `research`), and the model still chooses by it; the page only leaves it away.
- Therapy is a form. **People may choose their therapist** (27 Dec 2026) where they pick «کار با درمانگر»: a tap on a card, and the name goes along with the form (`want` in `requests`, `004_want.sql`) and stands on it in `#admin`. That follows from his sentence on «انتخابِ درمانگر» and his wish to have the introduction there; he was told how it works. Nobody has to choose: then Foroughmand finds the therapist, as before. He reads every form first in either case, and there is no automatic matching. The form does not ask «درمان» or «مشاوره»: he sees them as the same (26 Dec 2026), so the site only says «درمانگر»; the choice itself is «کار با درمانگر».
- **No method page.** He had «روشِ از نو» taken out on 27 Dec 2026, with everything that led to it; a day before he had still approved its words, which are in commit `890c414`. So the site no longer explains how an answer comes about, unless he asks for that again; the waiting page only says «جوابت رو آماده می‌کنم» (his wish as well). Studies and books are not on the pages either. That AI wrote it and that it can be wrong is said under every result, and the warnings are in the consent sheet; both have to stay. When the library grows, look for recent studies first.
- Under «بعد از انجام دادن، یه خط بنویس: چی شد؟» there is no example (his wish, 27 Dec 2026).
- «تمرینام» shows up only once there is an exercise in it (26 Dec 2026). Since the archive it is the tile on top of it, not a tab.
- The line at the foot of the first page is his wording (26 Dec 2026). It says «محرمانه» and leaves the server out, because that word can worry people; where things are kept is said in the consent sheet, before anything is recorded, and has to stay there.
- In sentences he is «آقای فروغمند». The titles and the signature at the top stay «فروغمند».
- The first two lines of the consent sheet are his wording. The first one says that only this phone or browser opens it; the line about the e-mail address below it completes that, and shows only when codes can be sent. On the site it is «همش», not «همه‌ش».
- This app is separate from the older site in the repo `binesh`. Do not touch that one from here.
- Look: very chic and minimal. The drawings of people on five pages are his choice too (27 Dec 2026); see "The people" in "The look". On 26 Dec 2026 he gave the name, the slogan, the fonts with their weights and the palette; see "The look". For an hour it was slate blue only (`c8ed84d`); before that it was lapis blue with very thin type (commit `d6d76e6`), and before 23 Dec 2026 a red glow on black (commit `3b250be`); the `index.html`, `fonts/`, `icons/` and `manifest.webmanifest` of a commit bring its look back.

## Still open (27 Dec 2026)

- **Impressum and Datenschutzerklärung:** waiting for the name, address and e-mail the owner wants to publish. It has to name the services that receive words and voices (Anthropic, ElevenLabs, Supabase), because the consent sheet no longer does, and the one that carries the e-mails with the codes (Google, if it is a Gmail address). A lawyer should read both before the site is promoted.
- **One real run:** a real phone and voice, a therapy form sent and then opened in `#admin`.
- **The server's plan:** Supabase Free pauses a project after about a week with too little use; its data stays and it can be resumed. The paid plan before the site is promoted.
- **The daily ceiling:** 300 AI answers for the whole site (`DAILY_AI_TOTAL`) is a default; the owner has not decided on it yet. When it is reached, the site says so and asks people to come back the next day.
- **The old name** is still in the address; a domain of his own would solve that.
- **New forms:** nothing tells the owner. A message to him is possible if he wants it.
- **Therapists:** the cards have only Foroughmand himself, with what stands on his own page (foorooghmandarian-bit.github.io). For him and for the others تخصص، رویکرد و تجربه are missing, and photos. They go into `info.js`.
- **The mailbox for the codes:** waiting for him. He chooses the address the codes come from (everyone who asks for a code sees it; better one that is only for the site), makes an app password for it and saves both as `MAIL_LOGIN` in Supabase himself. Then try it once with a real address, also on an iPhone, and look whether the e-mail lands in the spam folder.
- **The archive without an e-mail address** still belongs to one browser: the key to it is a random code in the browser's storage. Someone who opens the site inside Instagram and later in Safari finds it empty, and Safari deletes a site's storage after seven days of use without a visit to it. That is what the line under every result is for.
- **A lost mailbox and no phone left in the archive** means the archive is lost for its owner: there is no other way in, on purpose.

Cost as worked out in December 2026: about 7 to 13 US cents for an analysis alone, 17 to 30 with solution and possibilities, about 1 cent for three minutes of voice, 5 for the full 15. A day that reaches the ceiling: about 17 to 40 dollars.

## Never

- Keys, tokens or personal data in this repo; it is public.
- Research names, years or success rates written by the language model.
- Looser rules for violence at home, self-harm, trauma, minors or the joint couple result, just to make an answer richer.
- Reading visitors' stories, voices or forms in the database, unless the owner asks for a specific one.
