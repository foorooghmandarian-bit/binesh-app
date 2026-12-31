# Server tests: the real function against a fake database, fake Claude and fake speech-to-text.
# Run tests/serve.sh first (in "bg" or "inline" mode), then: python3 tests/api_test.py bg|inline
import json, os, re, subprocess, sys, time, uuid, urllib.request, urllib.parse, secrets, email, email.policy
if not os.path.exists('/tmp/t.webm'):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=2', '-c:a', 'libopus', '-b:a', '32k', '/tmp/t.webm'], check=True)
API, HOOK = 'http://localhost:8000', 'http://localhost:8001/'
HEARD = 'دیشب دوباره سرِ دیر اومدن دعوامون شد'
checks = []
def ok(cond, label):
    checks.append(('PASS ' if cond else 'FAIL ') + label)
    if not cond: print('FAIL', label, file=sys.stderr)
def hook(q=''):
    return json.loads(urllib.request.urlopen(HOOK + q).read())
def call(action, tok, ip='203.0.113.7', **body):
    req = urllib.request.Request(API, data=json.dumps({'action': action, 'token': tok, **body}).encode(), headers={'content-type': 'application/json', 'x-forwarded-for': ip})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {'http': e.code, **json.loads(e.read() or b'{}')}
def upload(tok, size=0): return uploaded(tok, size)['path']
def uploaded(tok, size=0): # size: filled up to so many bytes
    b = '----x' + uuid.uuid4().hex; voice = open('/tmp/t.webm', 'rb').read(); voice += b'\0' * max(0, size - len(voice))
    data = (f'--{b}\r\nContent-Disposition: form-data; name="token"\r\n\r\n{tok}\r\n--{b}\r\nContent-Disposition: form-data; name="file"; filename="v.webm"\r\nContent-Type: audio/webm\r\n\r\n').encode() + voice + f'\r\n--{b}--\r\n'.encode()
    req = urllib.request.Request(API, data=data, headers={'content-type': 'multipart/form-data; boundary=' + b})
    try: return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e: return {'http': e.code, **json.loads(e.read() or b'{}')}
def new_id(): return 't' + secrets.token_hex(6)
def tok(): return secrets.token_hex(24)
def wait(t, cid, secs=25):
    end = time.time() + secs
    while time.time() < end:
        c = call('status', t, caseId=cid).get('case')
        if c and c.get('job', {}).get('state') != 'run': return c
        time.sleep(0.25)
    return c
LIBRARY = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'model', 'library.json'), encoding='utf-8'))
STORY = 'دیشب دوباره سرِ دیر اومدن دعوامون شد. من نگران میشم و وقتی میاد با گله شروع می‌کنم، اونم ساکت میشه و میره تو اتاق.'
mode = sys.argv[1] if len(sys.argv) > 1 else 'bg'
hook('?reset=1&slow=500')

# 1. voice only, three parts at once
A = tok(); path = upload(A); cid = new_id()
t0 = time.time()
r = call('start', A, case={'id': cid, 'createdAt': 1, 'story': '', 'voices': [path]}, parts=['analysis', 'plan', 'consult'])
dt = time.time() - t0
c = r.get('case') or {}
if mode == 'bg':
    ok(dt < 1.0 and c.get('job', {}).get('state') == 'run' and c['job']['step'] == 'hear', f'start answers at once and the job runs in the background ({dt:.2f}s)')
    seen = set()
    end = time.time() + 20
    while time.time() < end:
        c = call('status', A, caseId=cid)['case']; seen.add(c['job'].get('step'))
        if c['job']['state'] != 'run': break
        time.sleep(0.1)
    ok({'think', 'write'} <= seen, 'status shows the steps moving: ' + ','.join(sorted(x for x in seen if x)))
else:
    ok(c.get('job', {}).get('state') == 'done', f'without background support, start returns the finished case ({dt:.1f}s)')
ok(c['job']['state'] == 'done' and not c['job'].get('failed') and all(c.get(p) for p in ['analysis', 'plan', 'consult']), 'three parts written side by side, none lost')
ok('k' not in c['job'] and 'heard' not in c and 'fx' not in c and HEARD not in json.dumps(c, ensure_ascii=False), 'phone never gets the voice text, the formulation or the job key')
ok(c['title'].startswith('دعواهایی') and c['level'] == 'guided' and c['area'] == 'rel', 'title, level and area come from the one formulation')
ok(c['dest'] == 'حرف زدن بدونِ دعوا', 'the phone gets where they want to get to, to show in the place of a title')
rs = c['analysis']['research']
ok([x['id'] for x in rs] == ['startup', 'demand'] and rs[0]['name'] == 'Carrère & Gottman' and rs[0]['year'] == '1999' and rs[0]['term'] == 'Harsh start-up' and rs[1]['name'] == 'Christensen & Heavey', 'analysis citations filled from the library; unknown id dropped')
ex = c['plan']['exercises']
ok(ex[0]['src'] == {'id': 'startup', 'name': 'Carrère & Gottman', 'year': '1999', 'term': 'Harsh start-up'} and ex[0]['ifthen'].startswith('اگه'), 'exercise carries its research source and an if-then line')
ok(all('watch' not in e for e in ex), 'the sentence «write a line afterwards» is gone from the plan: the page itself asks (his wish)')
ok(ex[1]['title'] == 'بیست دقیقه آتش‌بس' and ex[1]['src']['name'] == 'Levenson & Gottman' and ex[1]['caution'], 'missing title/source fall back to the technique card')
ok([e['tech'] for e in ex] == ['soft_startup', 'time_out', 'name_it', 'if_then'], 'every exercise is one of the library: the one the model made up is thrown away')
EV = {x['id']: x.get('ev') for x in LIBRARY['exercises']}
ok(all(e['ev'] == EV[e['tech']] for e in ex) and ex[0]['ev']['w'] == 67 and ex[0]['ev']['b'] == 50 and ex[0]['ev']['who'] == 'Hawkins et al.' and ex[0]['ev']['doi'] == '10.1037/a0012584', 'each exercise carries the success rate and study of the library')
ok(ex[3]['ev']['w'] == [61, 75] and not any(x in json.dumps(c, ensure_ascii=False) for x in ['۹۹٪', '۹۸٪', 'عددِ ساختگی']), 'a success rate written by the model never gets through')
ok(ex[2]['title'] == 'اسمِ این حس چیه؟', 'an exercise keeps the name it has in the library')
ok(c['analysis']['sections'][0]['body'] == 'یکی دیر میاد، و خبر نمیده.\n\nاون یکی نگران میشه و با گله شروع می‌کنه.' and ex[0]['steps'][1] == 'بگو: «نگرانت شدم».' and c['consult']['question'].endswith('؟'), 'marks that slipped are repaired: spaces, Latin marks, straight quotes, the end of a sentence')
hook('?oldname=1'); older = next(x for x in call('cases', A)['cases'] if x['id'] == c['id']); ok([e['title'] for e in older['plan']['exercises']] == [e['title'] for e in ex], 'an older plan shows the names of today')
ok(c['analysis']['loop'] == ['اون دیر میاد و خبر نمیده', 'تو نگران و دلخور میشی', 'با گله شروع می‌کنی', 'اون ساکت میشه'], 'the loop comes in short stops, to be drawn')
hook('?noloop=1'); older = next(x for x in call('cases', A)['cases'] if x['id'] == c['id']); ok(older['analysis']['loop'] == ['اون دیر میاد و خبر نمیده', 'تو نگران میشی و فکر می‌کنی برات مهم نیست', 'با گله شروع می‌کنی', 'اون گارد می‌گیره و ساکت میشه'], 'an analysis from before: the loop of its formulation is drawn')
ok('none' in ex[2]['ev'] and 'w' not in ex[2]['ev'], 'an exercise without a study says so instead of showing a number')
ok(c['analysis']['first'] == {'id': 'soft_startup', 'name': 'سه دقیقه‌ی اولِ بحث', 'ev': EV['soft_startup']} and c['consult']['first']['ev'] == EV['worry_time'], 'the first step of the analysis and the small step of the possibilities carry theirs too')
co = c['consult']
ok(co['options'][2]['ev']['w'] == 70 and co['options'][2]['ev']['who'] == 'Lebow et al.' and 'from' not in co['options'][2] and co['options'][0]['ev'] == EV['soft_startup'] and co['options'][0]['from'] == 'سه دقیقه‌ی اولِ بحث' and 'none' in co['options'][1]['ev'], 'a path is rated by its own research card, or by the exercise it consists of, or not at all')
ok(co['options'][0]['src']['name'] == 'Rusbult' and co['options'][1]['src'] is None and co['research'][0]['name'] == 'Samuelson & Zeckhauser', 'possibilities cite the library; made-up id becomes no citation')
ok(co['options'][1]['name'] == '«نه»ی کوتاه و «فعلاً»', 'a label keeps the quotation marks that belong to a word in it')
L = hook()['LOG']
kinds = [p['kind'] for p in L['prompts']]
ok(len(L['stt']) == 1 and kinds[:2] == ['books', 'fx'] and sorted(kinds[2:]) == ['analysis', 'consult', 'plan'], 'voice heard once, then the books, understood once, then three writes')
bkp, fxp = L['prompts'][0], L['prompts'][1]
ok(bkp['model'] == 'claude-haiku-5-5' and bkp['effort'] == 'medium' and HEARD in bkp['user'] and len(LIBRARY['books']) >= 380 and all(b['title'] in bkp['system'] for b in LIBRARY['books']) and bkp['system'].count('\n') > LIBRARY['notes'] + len(LIBRARY['books']), 'the books step has the story and every note of every book in front of it')
ok(len(re.findall(r'^[a-z][a-z0-9]*\.\d+ \| [^|]+ \| [^|]+ \| [^|]+$', bkp['system'], re.M)) == LIBRARY['notes'], 'every note is there with when, idea and what helps')
desk = fxp['user'].split('<books>')[1].split('</books>')[0]
ok(re.findall(r'^\[([a-z0-9.]+)\]', desk, re.M) == ['attached.3', 'fightright.1', 'holdme.2', 'danceanger.1'] and '(a) Attached. Fits when: ' in desk and 'What helps: ' in desk, 'the formulation gets the chosen notes in full; ids that do not exist are dropped')
ok(fxp['model'] == 'claude-sonnet-5-6' and fxp['effort'] == 'medium' and fxp['version'] == '2026-10-21' and 'clinical reasoning step' in fxp['system'], 'understand step: model, effort and version as designed')
ok('<research_index>' in fxp['user'] and 'startup | Harsh start-up (Carrère & Gottman, 1999) | fits when:' in fxp['user'] and '\nask |' not in fxp['user'] and HEARD in fxp['user'], 'understand step sees the voice text and the research index')
wp = {p['kind']: p for p in L['prompts'][2:]}
ok('"loop"' in wp['analysis']['user'] and '"loop"' not in wp['plan']['user'], 'only the analysis is asked for the stops of the loop')
ok(all(p['effort'] == 'low' and 'You write for' in p['system'] for p in wp.values()), 'write steps use the writing rules')
ok(all(x in wp['plan']['user'] for x in ['<formulation>', '[startup] Harsh start-up', '[flooding]', '[demand]', '[soft_startup] «سه دقیقه‌ی اولِ بحث»', '[time_out]', '[cycle_map]', '[if_then]', '[track]', 'Fits here because: opens with complaints']) and '[bogus]' not in wp['plan']['user'], 'plan prompt: formulation + chosen research + their techniques')
tcards = ''.join(p['user'].split('<technique_cards>')[1].split('</technique_cards>')[0] for p in wp.values())
ok('evidence: tested itself' in tcards and 'evidence: tested as part of a programme' in tcards and 'evidence: no outcome figure yet' in tcards and not any(x in tcards for x in ['٪', 'Hawkins', 'doi', '19,951', '۵۰']), 'the model learns how strong the evidence is, never the number')
ok('[forecast]' in wp['consult']['user'] and '[regret_lens]' in wp['consult']['user'] and '[statusquo]' in wp['consult']['user'], 'possibilities prompt adds the decision research')
bn = [p['user'].split('<book_notes>')[1].split('</book_notes>')[0] for p in wp.values()]
ok(all(re.findall(r'^\[([a-z0-9.]+)\]', x, re.M) == ['attached.3', 'fightright.1', 'danceanger.1'] and "Here: her need wakes his distance" in x and 'What helps: Name the trap together' in x for x in bn), 'the writers get the notes the formulation stands on; one that was not on the desk is dropped')
ok(not any(b['title'] in p['user'].split('<book_notes>')[1] for p in wp.values() for b in LIBRARY['books'] if len(b['title']) > 14) and not re.search(r'Levine|Lerner|Gottman, J', ''.join(bn)), 'the writers do not get the title or the author of a book')
heads = [l for l in wp['plan']['user'].split('<technique_cards>')[1].split('\n') if l.startswith('[')]
ok([l.split(']')[0][1:] for l in heads][:4] == ['cycle_map', 'soft_startup', 'i_position', 'step_back'] and all(('the book notes lead here' in l) == (i < 4) for i, l in enumerate(heads)), 'the exercises the books lead to stand first and are marked')
ok(not re.search(r'attached|fightright|danceanger|"notes"|distance', json.dumps(call('cases', A), ensure_ascii=False)), 'the phone never hears which notes it was')
ok(not any(x in wp['analysis']['user'].split('<formulation>')[1].split('</formulation>')[0] for x in ('"at"', '"desk"', '"notes"', '"mech"')) and '"cycle"' in wp['analysis']['user'], 'formulation passed on without internals')

# 2. asking again costs nothing; a later part reuses the formulation
n = len(L['prompts'])
r = call('start', A, case={'id': cid}, parts=['analysis'])
ok(r['case']['job']['state'] == 'done' and len(hook()['LOG']['prompts']) == n, 'asking for a ready part starts nothing')
cid2 = new_id()
call('start', A, case={'id': cid2, 'story': STORY}, parts=['analysis']); c2 = wait(A, cid2)
n = len(hook()['LOG']['prompts'])
call('start', A, case={'id': cid2}, parts=['plan']); c2 = wait(A, cid2)
L = hook()['LOG']
ok(c2.get('plan') and c2.get('analysis') and [p['kind'] for p in L['prompts'][n:]] == ['plan'] and len(L['stt']) == 1, 'a part asked for later reuses the saved formulation')
ok('What they wrote:' in L['prompts'][-1]['user'] and 'voice notes' not in L['prompts'][-1]['user'], 'typed story goes in as typed')
lg = call('logAdd', A, caseId=cid2, exId='e0', text='این بار گفتم نگران شدم')
ok(len(lg['case']['logs']['e0']) == 1 and lg['case'].get('plan'), 'exercise note saved without touching the parts')
lg = call('logAdd', A, caseId=cid2, exId='e0'); l2 = call('logAdd', A, caseId=cid2, exId='e0', text='')
ok([l['text'] for l in lg['case']['logs']['e0']] == ['این بار گفتم نگران شدم', ''] and len(l2['case']['logs']['e0']) == 2, '«انجامش دادم» counts without a word, and the same tap twice counts once')

# 3. too thin to formulate; listing hides the empty case
hook('?thin=1'); cid3 = new_id()
call('start', A, case={'id': cid3, 'story': 'سلام این یه تسته فقط'}, parts=['analysis']); c3 = wait(A, cid3)
ok(c3['job']['state'] == 'fail' and c3['job']['code'] == 'thin' and not c3.get('analysis'), 'thin material: no analysis is invented')
hook('?thin=')
ids = [x['id'] for x in call('cases', A)['cases']]
ok(cid in ids and cid2 in ids and cid3 not in ids, 'list shows only cases with something in them')

# 3a. «up to a day or two»: they close the page and come back. Nothing that was sent for an answer is ever deleted, and what broke off is made without asking them (31 Dec 2026)
DAY = str(26 * 3600 * 1000); inDB = lambda i: next((x['data'] for x in hook()['DB']['cases'] if x['id'] == i), None); H = tok(); ch = new_id(); hook('?claude=fail')
call('start', H, case={'id': ch, 'createdAt': int(time.time() * 1000), 'story': STORY}, parts=['analysis', 'plan']); c = wait(H, ch, 40); n0 = c['job']['n'] if 'n' in c['job'] else inDB(ch)['job']['n']
ok(c['job']['state'] == 'fail' and n0 == 1 and call('cases', H)['cases'] == [] and inDB(ch)['job']['state'] == 'fail', 'the model was down: whoever is still looking presses again, nothing starts by itself')
hook('?age=' + DAY + '&caseage=' + DAY)
if mode == 'bg':
    call('status', H, caseId=ch); c = wait(H, ch, 40); ok(c['job']['state'] == 'fail' and inDB(ch)['job']['n'] == 2, 'back after a day: it is tried again without a tap')
    hook('?claude=ok&age=' + DAY); j = call('cases', H); ok(j['cases'][0]['job']['state'] == 'run' and inDB(ch)['story'] == STORY and all(wait(H, ch).get(p) for p in ('analysis', 'plan')), 'the archive is opened after a day: the story is still there, and its answer is made')
    hook('?claude=fail'); cl = new_id(); call('start', H, case={'id': cl, 'createdAt': int(time.time() * 1000), 'story': STORY}, parts=['analysis']); wait(H, cl, 40)
    for _ in range(5): hook('?age=' + DAY + '&caseage=' + DAY); call('cases', H); time.sleep(.6)
    k = len(hook()['LOG']['prompts']); hook('?claude=ok&age=' + DAY); r = call('cases', H); ok(inDB(cl)['job']['n'] == 4 and inDB(cl)['story'] == STORY and len(r['cases']) == 1 and len(hook()['LOG']['prompts']) == k, 'four times and no more; the story stays all the same')
    call('start', H, case={'id': cl}, parts=['analysis']); ok(wait(H, cl).get('analysis'), 'and a tap still makes it')
    cd = new_id(); hook('?slow=0'); call('start', H, case={'id': cd, 'story': STORY}, parts=['analysis']); wait(H, cd); hook('?dead=' + cd + '&age=' + DAY); call('status', H, caseId=cd); ok(wait(H, cd).get('analysis') and inDB(cd)['job']['n'] == 2, 'the run died on its way: it is made again as well')
    call('wipe', H); ok(inDB(ch) is None and inDB(cl) is None and inDB(cd) is None, 'only the person themselves erases')
hook('?thin=1&claude=ok'); ct0 = new_id(); call('start', H, case={'id': ct0, 'createdAt': int(time.time() * 1000), 'story': 'سلام این یه تسته فقط'}, parts=['analysis']); wait(H, ct0); hook('?thin=&age=' + DAY + '&caseage=' + DAY); k = len(hook()['LOG']['prompts']); r = call('cases', H)
ok(ct0 not in [x['id'] for x in r['cases']] and inDB(ct0)['job']['code'] == 'thin' and len(hook()['LOG']['prompts']) == k, 'where a few words more are needed it is not tried in vain, and the story is not deleted')

# 3b. the voice cannot be heard: with typed words the result says it is from those alone; with a voice only, nothing is invented
hook('?stt=fail'); G = tok(); cg = new_id(); pv = upload(G)
call('start', G, case={'id': cg, 'story': STORY, 'voices': [pv]}, parts=['analysis']); c = wait(G, cg)
ok(c.get('analysis') and c.get('deaf') is True, 'typed and spoken, voice not heard: the result says it comes from the typed words')
cg = new_id(); call('start', G, case={'id': cg, 'story': '', 'voices': [upload(G)]}, parts=['analysis']); c = wait(G, cg)
ok(c['job']['code'] == 'voice_off' and not c.get('analysis'), 'voice only, key refused: nothing is invented, and the page asks for a few written lines')
hook('?stt=busy'); cg = new_id(); call('start', G, case={'id': cg, 'story': '', 'voices': [upload(G)]}, parts=['analysis']); c = wait(G, cg)
ok(c['job']['code'] == 'unheard' and not c.get('analysis'), 'voice only, speech service down: try again later')
hook('?stt=old'); n = len(hook()['LOG']['stt']); cg = new_id(); call('start', G, case={'id': cg, 'story': '', 'voices': [upload(G)]}, parts=['analysis']); c = wait(G, cg)
ok(c.get('analysis') and [x['model'] for x in hook()['LOG']['stt'][n:]] == ['scribe_v3', 'scribe_v3', 'scribe_v2'], 'the newest speech model first, the older one if the account does not know it')
hook('?voicekey='); cg = new_id(); call('start', G, case={'id': cg, 'story': '', 'voices': [upload(G)]}, parts=['analysis']); c = wait(G, cg)
ok(c['job']['code'] == 'voice_off' and not c.get('analysis'), 'no voice key yet: asks for a few written lines instead of "try again later"')
hook('?oddkey=test-eleven&stt=ok'); cg = new_id(); call('start', G, case={'id': cg, 'story': '', 'voices': [upload(G)]}, parts=['analysis']); c = wait(G, cg)
ok(c.get('analysis') and not c.get('deaf'), 'a voice key saved under a nearly right name is found')
hook('?oddkey=&voicekey=test-eleven')

# 4. urgent material: settle only, therapy level
hook('?risk=high'); B = tok(); cid4 = new_id()
call('start', B, case={'id': cid4, 'story': STORY}, parts=['plan']); c4 = wait(B, cid4)
pp = hook()['LOG']['prompts'][-1]['user']
tc = pp.split('<technique_cards>')[1].split('</technique_cards>')[0]
ok(c4['risk'] == 'high' and c4['level'] == 'therapy' and '[slow_breath]' in tc and '[grounding]' in tc and '[ask_support]' in tc and '[soft_startup]' not in tc and '[if_then]' not in tc, 'high risk: therapy level, only settling techniques offered')
ok(c4['dest'] == '', 'high risk: no destination is named')
ok('<book_notes>' not in pp, 'high risk: notes that are not about support stay out')
ok([e['title'] for e in c4['plan']['exercises']] == ['یه نفسِ بلند و آروم', 'برگرد به همین‌جا', '«میشه فقط گوش بدی؟»'], 'high risk: exercises that were not offered are dropped even if the model writes them')

ok(all('ev' not in e for e in c4['plan']['exercises']), 'high risk: settling steps are not rated')

# 4b. fear or violence at home: quiet safety instead of couple work, and no partner code
hook('?risk=watch&flags=violence'); V = tok(); cv = new_id()
call('start', V, case={'id': cv, 'story': STORY}, parts=['analysis', 'plan', 'consult']); c = wait(V, cv)
P = {p['kind']: p['user'] for p in hook()['LOG']['prompts'][-4:]}
tc = P['plan'].split('<technique_cards>')[1]; rc = P['plan'].split('<research_cards>')[1].split('</research_cards>')[0]
ok('[quiet_safety]' in tc and not any(x in tc for x in ['[soft_startup]', '[cycle_map]', '[after_fight]', '[if_then]', '[time_out]']), 'violence: only safety and settling techniques are offered')
ok('[safety]' in rc and '[startup]' not in rc and '[demand]' not in rc and '[levitt]' not in P['consult'].split('<research_cards>')[1], 'violence: not explained as a dance between two people, no push to decide')
ok([e['title'] for e in c['plan']['exercises']][0] == 'نقشه‌ی امنیتِ بی‌سروصدا' and all(e['title'] not in ('نباید دیده بشه', 'ساخته‌ی خودش') for e in c['plan']['exercises']), 'violence: anything else is dropped from the plan')
ok(all('<book_notes>' not in p for p in (P['plan'], P['analysis'], P['consult'])), 'violence: notes about couples do not get to the writers')
ok('"ev"' not in json.dumps(c) and 'first' not in c['analysis'] and 'first' not in c['consult'], 'violence: nothing is rated')
ok(c['analysis']['loop'] == [], 'violence: no loop is drawn')
ok(c.get('quiet') is True and c['level'] == 'therapy' and 'fx' not in c and 'flags' not in json.dumps(c), 'violence: the phone is told to be quiet, not why')
ok(call('pairCreate', V, caseId=cv).get('error') == 'case', 'violence: no code for the partner')
hook('?risk=none&flags=eating'); W = tok(); cw = new_id()
call('start', W, case={'id': cw, 'story': STORY}, parts=['plan']); wait(W, cw)
tc = hook()['LOG']['prompts'][-1]['user'].split('<technique_cards>')[1]
ok('[if_then]' in tc and '[track]' not in tc and '[soft_startup]' in tc, 'a flag removes the techniques that could harm (no daily tracking with eating problems)')
hook('?flags=')

# 4c. the books and safety: which notes may speak is a rule of the server
def notes_of(flags, risk, stands, parts=('analysis',)):
    hook('?risk=%s&flags=%s&picks=%s&stands=%s' % (risk, flags, stands, stands)); X = tok(); cx = new_id()
    call('start', X, case={'id': cx, 'story': STORY}, parts=list(parts)); wait(X, cx); u = hook()['LOG']['prompts'][-1]['user']; hook('?risk=none&flags=&picks=&stands=')
    return u.split('<book_notes>')[1].split('</book_notes>')[0] if '<book_notes>' in u else ''
got = lambda x: re.findall(r'^\[([a-z0-9.]+)\]', x, re.M)
x = notes_of('violence', 'watch', 'whydoeshe.2,holdme.1,blackmail.1,supportive.1'); ok(got(x) == ['whydoeshe.2', 'supportive.1'] and 'What helps' not in x, 'violence: only notes about control and support speak, and what to do is left to the safety cards')
x = notes_of('self_harm', 'high', 'darkest.1,cocreating.2,supportive.1,whydoeshe.1'); ok(got(x) == ['darkest.1', 'supportive.1'] and 'What helps' not in x, 'high risk: only notes about support')
ok(got(notes_of('trauma', 'none', 'bodyscore.1,cocreating.1,dbt.1')) == ['bodyscore.1', 'dbt.1'], 'trauma: nothing that digs')
ok(got(notes_of('minor', 'none', 'attached.1,teenagers.1,nagoski.1,lovelife.1')) == ['teenagers.1'], 'under 18: nothing about partners or sex')
ok(got(notes_of('medical', 'none', 'chronicpain.1,hidden.1,mscburnout.1')) == ['mscburnout.1'] and got(notes_of('substance', 'none', 'dopamine.1,dbt.1')) == ['dbt.1'], 'a doctor first: nothing that explains the body away; no self-treatment of an addiction')
ok(got(notes_of('psychosis_mania', 'none', 'supportive.1,dbt.1,whysleep.1')) == ['supportive.1', 'whysleep.1'], 'loss of contact with reality: only support, sleep and family')

# 4d. going through the books fails: the formulation gets the list of all notes and chooses itself. Older stories: the books are opened before something new is written
hook('?books=fail&stands=seven.1,dbt.1'); Y = tok(); cy = new_id(); n = len(hook()['LOG']['prompts'])
call('start', Y, case={'id': cy, 'story': STORY}, parts=['analysis']); c = wait(Y, cy, 40); pr = hook()['LOG']['prompts'][n:]
fx = [p for p in pr if p['kind'] == 'fx'][0]['user'].split('<books>')[1].split('</books>')[0]
ok(c.get('analysis') and len(re.findall(r'^[a-z][a-z0-9]*\.\d+ \| ', fx, re.M)) == LIBRARY['notes'] and got(pr[-1]['user'].split('<book_notes>')[1]) [:2] == ['seven.1', 'dbt.1'], 'the books step fails: the formulation sees all notes in short and chooses; the answer still stands on books')
hook('?books=ok&stands=&nobooks=1'); n = len(hook()['LOG']['prompts']); call('start', Y, case={'id': cy}, parts=['plan']); c = wait(Y, cy); pr = hook()['LOG']['prompts'][n:]
ok(c.get('plan') and [p['kind'] for p in pr] == ['books', 'plan'] and got(pr[-1]['user'].split('<book_notes>')[1])[:4] == ['attached.3', 'fightright.1', 'holdme.2', 'danceanger.1'], 'a story from before: the books are opened, and the saved formulation stays')
n = len(hook()['LOG']['prompts']); call('start', Y, case={'id': cy}, parts=['consult']); wait(Y, cy); ok([p['kind'] for p in hook()['LOG']['prompts'][n:]] == ['consult'], 'and only once')

# 5. therapy form linked to a case; what the admin sees
u = call('voiceUrls', A, paths=[path, 'someone/else.webm']); u2 = call('voiceUrls', tok(), paths=[path])
ok(list(u['urls']) == [path] and u['urls'][path].startswith('data:audio/webm') and u2['urls'] == {}, 'a person can hear their own recordings again, and nobody else can')
rq = call('request', A, form={'type': 'درمان', 'name': 'تست', 'contact': '@t', 'problem': '', 'times': 'عصر', 'want': 'آرین فروغمند' + 'x' * 100, 'voices': [], 'caseId': cid})
ad = call('adminList', None, key='test-admin')['requests']
ok(rq.get('ok') and len(ad) == 1 and len(ad[0]['audio']) == 1 and ad[0]['level'] == 'guided' and 'دیر اومدن' in ad[0]['context'] and HEARD in ad[0]['heard'] and ad[0]['risk'] == 'none' and ad[0]['want'].startswith('آرین فروغمند') and len(ad[0]['want']) == 80 and ad[0]['therapist'] == '', 'admin sees the case gist, level, the voice and its text, and whom they chose')
call('request', B, form={'type': 'درمان', 'name': 'ب', 'contact': '@b', 'problem': STORY, 'caseId': cid4})
ad = call('adminList', None, key='test-admin')['requests']
ok(ad[0]['risk'] == 'high' and ad[0]['flags'] == ['self_harm'] and ad[0]['want'] == '', 'urgent forms are flagged for the admin; nobody has to choose a therapist')
ok(call('adminList', None, key='nope').get('error') == 'admin', 'admin needs the key')

# 6. couple
pc = call('pairCreate', A, caseId=cid2)['case']['pair']['code']
C = tok(); cid5 = new_id()
ok(call('pairJoin', C, code=pc.lower().replace('-', ' '))['code'] == pc, 'partner code accepted when typed loosely')
call('start', C, case={'id': cid5, 'story': 'سرِ کار جلسه طول کشید و گوشیم شارژ نداشت. وقتی رسیدم داد زد.'}, parts=['analysis', 'consult'], pairCode=pc); c5 = wait(C, cid5)
L = hook()['LOG']; cp = [p for p in L['prompts'] if 'This is a couple' in p['user']]
ok(c5['couple'] and c5.get('analysis') and c5.get('consult') and len(cp) == 4 and all('گوشیم شارژ نداشت' in p['user'] and 'با گله شروع می‌کنم' in p['user'] for p in cp), "joint formulation and writes read both partners' words")
ready = call('pairCheck', A)['ready']
imp = call('pairImport', A, caseId=cid2)
ok(ready == [cid2] and imp['case']['couple'] and imp['case'].get('analysis') and imp['case'].get('consult') and 'fx' not in imp['case'] and imp['base']['pair']['done'], 'first partner receives the joint result')
again = call('pairImport', A, caseId=cid2); ok(again['case']['id'] == imp['case']['id'] and sum(1 for x in hook()['DB']['cases'] if x['data'].get('couple') and (x['data'].get('pair') or {}).get('role') == 'a') == 1, 'asked for a second time, the joint result is the same one and not a copy')
ok(len(imp['case']['analysis']['loop']) == 4, 'joint result: the loop between the two is drawn'); hook('?noloop=1'); ok(all(x['analysis']['loop'] == [] for x in call('cases', A)['cases'] if x['couple']), 'a joint result from before stays without a drawing: its formulation knows what only one of them told')
hook('?twin=1'); both = [x for x in call('cases', A)['cases'] if x['couple']]; ok(len([x for x in hook()['DB']['cases'] if x['data'].get('couple') and x['data']['pair']['role'] == 'a']) == 2 and [x['id'] for x in both] == [imp['case']['id']], 'of two copies from before only one is shown')
jp = [p for p in cp if p['kind'] in ('analysis', 'consult')]; ok(len(jp) == 2 and all('never «تو»' in p['user'] for p in jp) and 'هر کدومتون شاید چی حس می‌کنین؟' in [p for p in jp if p['kind'] == 'analysis'][0]['user'] and 'چیزی که شاید نمی‌بینی' not in [p for p in jp if p['kind'] == 'analysis'][0]['user'], 'a joint analysis is asked for both: what lies between them, and what each of the two may feel')
jid = imp['case']['id']; n = len(L['prompts'])
call('start', A, case={'id': jid}, parts=['plan']); cj = wait(A, jid)
last = hook()['LOG']['prompts'][n:]
ok(cj.get('plan') and [p['kind'] for p in last] == ['plan'] and 'This is a couple' in last[0]['user'] and 'گوشیم شارژ نداشت' in last[0]['user'] and '«برای دوتاتون»' in last[0]['user'], 'joint plan later: same formulation, both sides, couple groups')
ok(call('pairJoin', tok(), code=pc).get('error') == 'used', 'a used code cannot be joined again')

# 6b. a joint result is refused, without a reason, when one of the two may not be safe
D = tok(); cd = new_id(); call('start', D, case={'id': cd, 'story': STORY}, parts=['analysis']); wait(D, cd)
pc2 = call('pairCreate', D, caseId=cd)['case']['pair']['code']
hook('?flags=violence&risk=watch'); E2 = tok(); ce = new_id()
call('start', E2, case={'id': ce, 'story': 'هر بار دیر میام خونه بهم گیر میده و من هم داد می‌زنم.'}, parts=['analysis'], pairCode=pc2); c = wait(E2, ce)
ok(c['job']['state'] == 'fail' and c['job']['code'] == 'solo' and not c.get('analysis') and c['risk'] == 'none' and not c.get('quiet') and call('pairCheck', D)['ready'] == [], 'couple: no joint result and no hint when there may be violence')
hook('?flags=&risk=none')

# 6bb. not only couples (his wish, 28 Dec 2026): a relative, a friend, a colleague; nobody where there is nobody to send a link to, and nobody under 18
ADULT = ['sensate', 'brakes', 'responsive', 'sex_talk', 'mindful_touch', 'stay_go', 'affair_stages', 'rebuild_trust', 'beside_them']
for who, says in (('family', 'two members of one family'), ('friend', 'two friends'), ('work', 'two people who work together')):
    hook('?other=' + who); F1 = tok(); f1 = new_id(); call('start', F1, case={'id': f1, 'story': STORY}, parts=['analysis']); w = wait(F1, f1); fc = call('pairCreate', F1, caseId=f1)['case']['pair']['code']
    F2 = tok(); f2 = new_id(); n = len(hook()['LOG']['prompts']); hook('?other='); call('start', F2, case={'id': f2, 'story': 'هر بار دیر میام خونه بهم گیر میده.'}, parts=['analysis', 'plan', 'consult'], pairCode=fc); j = wait(F2, f2); ps = hook()['LOG']['prompts'][n:]
    r = call('pairImport', F1, caseId=f1)['case']
    ok(w['other'] == who and j['couple'] and j['with'] == who and r['with'] == who and not j['other'] and j.get('analysis') and len(ps) == 5 and all(says in p['user'] and 'They are not a couple' in p['user'] and 'This is a couple' not in p['user'] for p in ps) and not any('[%s]' % t in p['user'].split('<technique_cards>')[-1] for p in ps if '<technique_cards>' in p['user'] for t in ADULT), 'two sides of one story: ' + says + ', and nothing in it that is meant for a couple')
    call('wipe', F1); call('wipe', F2)
for q, why in (('other=none', 'a story with nobody in it'), ('flags=minor', 'somebody under 18'), ('flags=child_risk&risk=watch', 'a child in danger')):
    hook('?' + q); F1 = tok(); f1 = new_id(); call('start', F1, case={'id': f1, 'story': STORY}, parts=['analysis']); w = wait(F1, f1); ok(w.get('analysis') and w['other'] == '' and call('pairCreate', F1, caseId=f1).get('error') == 'case', why + ': no link'); call('wipe', F1); hook('?other=&flags=&risk=none')
hook('?other=old'); F1 = tok(); f1 = new_id(); call('start', F1, case={'id': f1, 'story': STORY}, parts=['analysis']); w = wait(F1, f1); fc = call('pairCreate', F1, caseId=f1).get('case', {}).get('pair', {}).get('code'); ok(w['other'] == 'partner' and fc, 'a story about a relationship from before that day keeps its link')
hook('?other=&flags=minor'); F2 = tok(); f2 = new_id(); call('start', F2, case={'id': f2, 'story': 'هر بار دیر میام خونه بهم گیر میده.'}, parts=['analysis'], pairCode=fc); j = wait(F2, f2); ok(j['job']['state'] == 'fail' and j['job']['code'] == 'solo' and not j.get('analysis'), 'the other one turns out to be under 18: no joint result'); hook('?flags='); call('wipe', F1); call('wipe', F2)

# 6c. two taps at the same moment
from concurrent.futures import ThreadPoolExecutor
D3 = tok(); cd3 = new_id(); call('start', D3, case={'id': cd3, 'story': STORY}, parts=['analysis']); wait(D3, cd3); pc3 = call('pairCreate', D3, caseId=cd3)['case']['pair']['code']
E3 = tok(); ce3 = new_id(); call('start', E3, case={'id': ce3, 'story': 'هر بار دیر میام خونه بهم گیر میده.'}, parts=['analysis'], pairCode=pc3); wait(E3, ce3)
with ThreadPoolExecutor(4) as ex_: two = list(ex_.map(lambda _: call('pairImport', D3, caseId=cd3)['case']['id'], range(4)))
ok(len(set(two)) == 1 and len([x for x in call('cases', D3)['cases'] if x['couple']]) == 1, 'four taps at the same moment: one joint result'); call('wipe', E3); call('wipe', D3)

# 7. wipe by the second partner removes their words everywhere
call('wipe', C); st = hook()
ok(not any('گوشیم' in json.dumps(x, ensure_ascii=False) for x in st['DB']['pairs'] if x.get('b_side')) and all(p['b_side'] is None for p in st['DB']['pairs']), "wipe removes the partner's side from the pair")

# 8. failures are recorded, not silent
hook('?claude=fail'); cid6 = new_id(); D = tok()
call('start', D, case={'id': cid6, 'story': STORY}, parts=['analysis']); c6 = wait(D, cid6, 30)
ok(c6['job']['state'] == 'fail' and c6['job']['code'] == 'busy', 'AI overloaded: the job says so')
hook('?claude=ok')
call('start', D, case={'id': cid6, 'story': STORY}, parts=['analysis']); c6 = wait(D, cid6)
ok(c6['job']['state'] == 'done' and c6.get('analysis'), 'retrying the same case works')
if mode == 'bg':
    hook('?slow=4000'); cid7 = new_id()
    call('start', D, case={'id': cid7, 'story': STORY}, parts=['analysis']); hook('?age=400000')
    c7 = call('status', D, caseId=cid7)['case']
    ok(c7['job']['state'] == 'fail' and c7['job']['code'] == 'timeout', 'a job that stopped moving is reported as timed out')
    hook('?slow=500'); time.sleep(5)

# 8b. an archive that opens by e-mail: a code, a second phone, leaving, erasing
def ask(t, mail, **k):
    r = call('mailCode', t, mail=mail, **k)
    return (r.get('error') or re.search(r'\d{6}', hook()['MAILS'][-1]['subject']).group())
def rows(st, *tables): return sum(len(st['DB'][k]) for k in tables)
def net(r): return {k: v for k, v in r.items() if k not in ('from', 'to')} # without the two ids the page needs for a recording that was not sent yet
OUT = {'on': False, 'named': False, 'phones': 0, 'link': False, 'pay': None}
hook('?reset=1&risk=none&flags=&slow=300'); P1, P2, P3 = tok(), tok(), tok()
ok(call('me', P1) == {'mail': True, **OUT}, 'e-mail: a phone starts outside, and hears that codes can be sent')
odd = ['', 'ali', 'ali@home', 'a b@example.com', 'ali@example..com', 'علی@example.com', '<ali@example.com>', 'ali@example.com\r\nBcc: other@example.com', 'a@b.de, c@d.de', 'x' * 65 + '@example.com', '@example.com', 'ali@-example.com']
ok([call('mailCode', tok(), mail=m).get('error') for m in odd] == ['mail'] * len(odd) and not hook()['MAILS'] and not rows(hook(), 'usage'), 'e-mail: what is no address is refused, and nothing is sent')
v1, v2 = upload(P1), upload(P1); m1 = new_id()
call('start', P1, case={'id': m1, 'createdAt': 10, 'story': STORY, 'voices': [v1]}, parts=['analysis']); wait(P1, m1)
f1 = call('request', P1, form={'name': 'سارا', 'contact': '@sara', 'problem': 'می‌خوام با درمانگر حرف بزنم.', 'times': 'عصرها', 'want': 'آرین فروغمند', 'voices': [v2], 'caseId': m1, 'risk': 'none'})
pc3 = call('pairCreate', P1, caseId=m1)['case']['pair']['code']; raw1 = v1.split('/')[0]
cd = ask(P1, ' \u200fAli۱۲۳@Example.COM '); M = hook()['MAILS'][-1]; msg = email.message_from_string(M['raw'], policy=email.policy.default)
kinds = {p.get_content_type(): p.get_content() for p in msg.walk() if not p.is_multipart()}
ok(M['to'] == '<ali123@example.com>' and M['from'] == '<codes@azno.test>' and cd in msg['subject'] and msg['from'].addresses[0].display_name == 'از نو | AZNO' and set(kinds) == {'text/plain', 'text/html'} and all(cd in x for x in kinds.values()) and not msg.defects,
   'e-mail: the address is tidied up; the message is well formed and holds the code')
ok(max(len(l) for l in M['raw'].split('\r\n')) <= 200 and M['raw'].isascii() and not re.search('روان|درمان|مشکل|تحلیل', msg['subject'] + ''.join(kinds.values())), 'e-mail: and says nothing about what the site is for')
wrong = '%06d' % ((int(cd) + 1) % 1000000)
ok(call('mailOpen', P1, mail='ali123@example.com', code=wrong)['error'] == 'code_bad' and call('mailOpen', P1, mail='ali123@example.com', code='12')['error'] == 'code_bad' and call('mailOpen', P2, mail='ali123@example.com', code=cd)['error'] == 'code_old' and call('mailOpen', P1, mail='ali124@example.com', code=cd)['error'] == 'code_old', 'e-mail: a wrong code, another phone, another address: no')
ok(call('mailCode', P1, mail='ali123@example.com')['error'] == 'soon', 'e-mail: not two codes in the same minute')
hook('?codeage=60000'); cd2 = ask(P1, 'ali123@example.com')
ok(cd2 != cd and call('mailOpen', P1, mail='ali123@example.com', code=cd)['error'] == 'code_bad', 'e-mail: a new code takes the place of the old one')
r = call('mailOpen', P1, mail='ali123@example.com', code=' ' + ''.join('۰۱۲۳۴۵۶۷۸۹'[int(d)] for d in cd2[:3]) + '-' + cd2[3:]); st = hook()
own = st['DB']['accounts'][0]['owner']
ok(net(r) == {'ok': True, 'fresh': True} and r['from'] == raw1 and r['to'] == own and call('me', P1) == {'mail': True, **OUT, 'on': True, 'named': True, 'phones': 1} and call('mailOpen', P1, mail='ali123@example.com', code=cd2)['error'] == 'on', 'e-mail: the right code opens it (Persian digits too)')
ok(own != raw1 and all(x['device'] == own for k in ('cases', 'requests') for x in st['DB'][k]) and st['DB']['pairs'][0]['a_device'] == own and all(f.startswith(own + '/') for f in st['files']) and len(st['files']) == 2, 'e-mail: rows and recordings now belong to the archive, not to the phone')
ok('ali123' not in json.dumps(st['DB']) and 'example' not in json.dumps(st['DB']), 'e-mail: the address itself is in no table')
g = call('cases', P1); c1 = g['cases'][0]
ok(g['on'] and c1['id'] == m1 and c1['voices'] == [own + '/' + v1.split('/')[1]] and len(call('voiceUrls', P1, paths=c1['voices'])['urls']) == 1 and len(call('voiceUrls', P1, paths=[v1])['urls']) == 1 and call('voiceUrls', P2, paths=c1['voices'] + [v1])['urls'] == {}, 'e-mail: everything is still there, recordings play, also by their old path, and only here')
F1 = g['forms']
ok(len(F1) == 1 and F1[0]['id'] == f1['id'] and F1[0]['name'] == 'سارا' and F1[0]['want'] == 'آرین فروغمند' and F1[0]['caseId'] == m1 and len(F1[0]['voices']) == 2 and F1[0]['at'] > 1e12, 'the forms a person sent come back with the archive')
call('start', P1, case={'id': m1}, parts=['plan']); c1 = wait(P1, m1); v3 = upload(P1)
ok(c1.get('plan') and call('logAdd', P1, caseId=m1, exId='e0', text='انجام شد')['case']['logs']['e0'] and v3.startswith(own + '/'), 'e-mail: work goes on in the archive')
# a second phone that already has something of its own, and a recording that was not sent yet
u1, u2 = upload(P2), upload(P2); m2 = new_id(); hook('?slow=1500' if mode == 'bg' else '')
call('start', P2, case={'id': m2, 'createdAt': 20, 'story': STORY + ' دو', 'voices': [u1]}, parts=['analysis']); cd = ask(P2, 'ali123@example.com')
if mode == 'bg': ok(call('mailOpen', P2, mail='ali123@example.com', code=cd)['error'] == 'wait', 'e-mail: not while an answer is being made')
wait(P2, m2); hook('?slow=300'); r = call('mailOpen', P2, mail='ali123@example.com', code=cd)
ok(net(r) == {'ok': True, 'fresh': False} and [c['id'] for c in call('cases', P2)['cases']] == [m2, m1] == [c['id'] for c in call('cases', P1)['cases']] and call('me', P1)['phones'] == 2 and len(call('cases', P2)['forms']) == 1, 'e-mail: a second phone opens the same archive, and what it had joins it')
m3 = new_id(); call('start', P2, case={'id': m3, 'createdAt': 30, 'story': '', 'voices': [u2]}, parts=['analysis']); c3 = wait(P2, m3)
ok(c3.get('analysis') and c3['voices'] == [own + '/' + u2.split('/')[1]] and not c3.get('deaf'), 'e-mail: a recording made before signing in is still heard afterwards')
ok(call('pairJoin', P2, code=pc3)['error'] == 'self', 'e-mail: one person on two phones is not a couple')
ok(call('mailCode', P2, mail='x@example.com')['error'] == 'on', 'e-mail: a phone is in one archive at a time')
# leaving
call('mailOut', P2); ok(call('cases', P2) == {'cases': [], 'forms': [], 'receipts': [], 'bills': [], 'mail': True, **OUT} and len(call('cases', P1)['cases']) == 3 and call('voiceUrls', P2, paths=c3['voices'])['urls'] == {}, 'e-mail: a phone leaves; the archive stays, but not on that phone')
cd = ask(P2, 'ali123@example.com'); hook('?codeage=900001'); ok(call('mailOpen', P2, mail='ali123@example.com', code=cd)['error'] == 'code_old', 'e-mail: a code is good for a quarter of an hour')
cd = ask(P2, 'ali123@example.com'); wrong = '%06d' % ((int(cd) + 7) % 1000000)
tries = [call('mailOpen', P2, mail='ali123@example.com', code=wrong)['error'] for _ in range(5)] + [call('mailOpen', P2, mail='ali123@example.com', code=cd)['error']]
ok(tries == ['code_bad'] * 5 + ['code_old'], 'e-mail: five wrong tries, and the code is worth nothing')
hook('?codeage=60000'); call('mailOpen', P2, mail='ali123@example.com', code=ask(P2, 'ali123@example.com')); call('mailOpen', P3, mail='ali123@example.com', code=ask(P3, 'ali123@example.com')); n = call('me', P1)['phones']
call('mailOut', P1, others=True); ok(n == 3 and [call('me', p)['on'] for p in (P1, P2, P3)] == [True, False, False] and call('cases', P3)['cases'] == [], 'e-mail: one phone can put all the others out')
# when something breaks half-way, everything is where it was
hook('?newday=1')
raw3 = upload(P3); m6 = new_id(); upload(P3); call('start', P3, case={'id': m6, 'createdAt': 50, 'story': STORY, 'voices': [raw3]}, parts=['analysis']); wait(P3, m6)
for how in ('breakrpc=archive_join', 'breakmove=2'):
    cd = ask(P3, 'ali123@example.com'); hook('?' + how); r = call('mailOpen', P3, mail='ali123@example.com', code=cd); hook('?breakrpc=&breakmove=0'); st = hook()
    ok(r.get('error') == 'server' and call('me', P3)['on'] is False and sum(f.startswith(raw3.split('/')[0] + '/') for f in st['files']) == 2 and len(call('voiceUrls', P3, paths=[raw3])['urls']) == 1 and [c['id'] for c in call('cases', P3)['cases']] == [m6], 'e-mail: if joining breaks (' + how.split('=')[0] + '), the phone keeps what it had, recordings too')
# leaving the address: the archive is on this phone only, and can be tied to another address
call('mailOpen', P2, mail='ali123@example.com', code=ask(P2, 'ali123@example.com')); before = [c['id'] for c in call('cases', P1)['cases']]; v9 = upload(P1)
if mode == 'bg':
    hook('?slow=1500'); m7 = new_id(); call('start', P2, case={'id': m7, 'createdAt': 5, 'story': STORY}, parts=['analysis']); ok(call('mailPart', P1)['error'] == 'wait', 'e-mail: an archive does not leave its address while an answer is being made'); wait(P2, m7); hook('?slow=300'); before.insert(0, m7) # the newest comes first
r = call('mailPart', P1); st = hook(); g = call('cases', P1)
ok(r['ok'] and r['from'] == own and r['to'] == raw1 and v9.replace(r['from'], r['to']) in st['files'] and not any(f.startswith(own) for f in st['files']) and not st['DB']['accounts'] and [c['id'] for c in g['cases']] == before and g['on'] is False and len(call('voiceUrls', P1, paths=g['cases'][-1]['voices'] or g['cases'][-2]['voices'])['urls']) == 1, 'e-mail: an archive leaves its address and stays on this phone, whole')
ok(call('me', P2)['on'] is False and call('cases', P2)['cases'] == [], 'e-mail: and on no other')
hook('?codeage=60000'); r = call('mailOpen', P2, mail='ali123@example.com', code=ask(P2, 'ali123@example.com')); ok(net(r) == {'ok': True, 'fresh': True} and call('cases', P2)['cases'] == [], 'e-mail: the old address opens nothing of it any more'); call('wipe', P2)
r = call('mailOpen', P1, mail='new@example.com', code=ask(P1, 'new@example.com')); own = hook()['DB']['accounts'][0]['owner']; ok(net(r) == {'ok': True, 'fresh': True} and [c['id'] for c in call('cases', P1)['cases']] == before, 'e-mail: it can be tied to another address')
# words that could put someone in danger do not come back to a phone
call('request', P1, form={'name': 'سارا', 'contact': '@sara', 'problem': 'ازش می‌ترسم.', 'want': 'آرین فروغمند', 'hush': True}); hook('?flags=violence&risk=watch'); m4 = new_id()
call('start', P1, case={'id': m4, 'createdAt': 40, 'story': STORY}, parts=['analysis']); wait(P1, m4); call('request', P1, form={'name': 'سارا', 'contact': '@sara', 'problem': 'همین ماجرا', 'caseId': m4}); hook('?flags=&risk=none')
F = call('cases', P1)['forms']; ok([set(f) for f in F[:2]] == [{'id', 'at', 'caseId', 'hush'}] * 2 and F[0]['caseId'] == m4 and 'name' in F[2] and hook()['DB']['requests'][-1]['hush'] is True, 'a form that speaks of fear at home comes back without its words')
# erasing, on every phone
hook('?newday=1')
cd = ask(P2, 'NEW@example.com'); call('mailOpen', P2, mail='new@example.com', code=cd); other = tok(); vo = upload(other); call('request', other, form={'name': 'رضا', 'contact': '@reza', 'problem': 'یه نفرِ دیگه', 'voices': [vo]})
ok(call('wipe', P2) == {'ok': True}, 'e-mail: erasing answers'); st = hook()
ok(rows(st, 'accounts', 'logins', 'codes', 'pairs') == 0 and [c['id'] for c in st['DB']['cases']] == [m6] and [x['name'] for x in st['DB']['requests']] == ['رضا'] and len(st['files']) == 3 and vo in st['files'] and call('me', P1)['on'] is False and call('cases', P1)['cases'] == [], 'e-mail: erased for every phone, and nothing of anyone else')
cd = ask(P1, 'new@example.com'); ok(net(call('mailOpen', P1, mail='new@example.com', code=cd)) == {'ok': True, 'fresh': True} and call('cases', P1)['cases'] == [], 'e-mail: the same address can start again, from nothing')
# spellings, limits, and a mailbox that fails
G1, G2 = tok(), tok(); call('mailOpen', G1, mail='sara.k@gmail.com', code=ask(G1, 'sara.k@gmail.com')); r = call('mailOpen', G2, mail='sarak@gmail.com', code=ask(G2, 'Sara.K+az@googlemail.com')); ok(net(r) == {'ok': True, 'fresh': False}, 'e-mail: the spellings of one Gmail box are one address')
L = tok(); res = []
for i in range(9): res.append(call('mailCode', L, mail=f'l{i}@example.com', ip='198.51.100.1').get('error')); hook('?codeage=60000')
ok(res == [None] * 8 + ['codes'], 'e-mail: eight codes a day for one phone')
res = [call('mailCode', tok(), mail='target@example.com', ip=f'198.51.100.{i + 10}').get('error') for i in range(11)]; ok(res == [None] * 10 + ['codes'], 'e-mail: ten codes a day to one address, whoever asks')
res = [call('mailCode', tok(), mail=f'm{i}@example.com', ip='198.51.100.99').get('error') for i in range(41)]; ok(res == [None] * 40 + ['codes'], 'e-mail: forty codes a day from one connection')
X = tok(); n = len(hook()['MAILS']); bad = []
for flag in ('login', 'refuse', 'later'): hook('?mail=' + flag); bad.append(call('mailCode', X, mail='x1@example.com', ip='198.51.100.2')['error'])
if mode == 'bg': hook('?mail=mute'); t0 = time.time(); bad.append(call('mailCode', X, mail='x1@example.com', ip='198.51.100.2')['error']); ok(18 < time.time() - t0 < 24, 'e-mail: a mail server that does not answer is given up after 20 seconds')
hook('?mail=ok'); ok(bad == ['mail_off', 'mail', 'mail_failed', 'mail_failed'][:len(bad)] and len(hook()['MAILS']) == n and call('mailCode', X, mail='x1@example.com', ip='198.51.100.2') == {'ok': True, 'to': 'x1@example.com'}, 'e-mail: when sending fails the page hears why, and can try again at once')
hook('?maillogin='); ok(call('me', X)['mail'] is False and call('mailCode', tok(), mail='x2@example.com')['error'] == 'mail_off', 'e-mail: without a mailbox the page does not offer it')
q = urllib.parse.quote; hook('?mailodd=' + q('Gmail app password') + '&value=' + q('abcd efgh ijkl mnop')); hook('?mailodd=' + q('my gmail') + '&value=' + q('codes@azno.test'))
ok(call('me', X)['mail'] and call('mailCode', tok(), mail='x3@example.com', ip='198.51.100.3').get('ok'), 'e-mail: a mailbox saved in two secrets with names of their own is found')
hook('?mailodd=' + q('my gmail')); hook('?mailodd=' + q('Gmail app password')); hook('?mailodd=' + q('codes@azno.test') + '&value=abcdefghijklmnop'); r = [call('me', X)['mail']]; hook('?mailodd=' + q('codes@azno.test')); hook('?maillogin=' + q('codes@azno.test : abcd efgh ijkl mnop')); r.append(call('mailCode', tok(), mail='x4@example.com', ip='198.51.100.3').get('ok')); ok(r == [True, True], 'e-mail: so is one whose name is the address, and one with a colon between the two')
# the mailbox is connected on the owner's page: tried at once, kept only when it works, and its password never comes back
hook('?maillogin='); BOX = lambda key='test-admin', **k: call('adminMail', None, key=key, **k); post = lambda: call('adminList', None, key='test-admin')['mail']; n = len(hook()['MAILS']); K16 = 'abcd efgh\u00a0ijkl mnop'
ok(BOX(key='nope', mail='codes@azno.test', **{'pass': K16}).get('error') == 'admin' and post() == {'user': '', 'bad': 0} and call('me', X)['mail'] is False, 'mailbox: only the owner connects one, and at first there is none')
ok([BOX(mail='codes@azno', **{'pass': K16}).get('error'), BOX(mail='codes@azno.test').get('wrong'), BOX(mail='azno.test@gmail.com', **{'pass': 'my-own-password1'}).get('wrong'), BOX(mail='azno.test@gmail.com', **{'pass': 'abcd efgh ijkl mno'}).get('wrong')] == ['mail', 'pass', 'pass', 'pass'] and not hook()['VAULT'], 'mailbox: no address, no password, or the password of a Google account itself: nothing is even tried')
r = [BOX(mail='codes@azno.test', **{'pass': 'wrong'}).get('wrong'), BOX(mail='azno.test@gmail.com', **{'pass': K16}).get('wrong')]; hook('?mail=later'); r.append(BOX(mail='codes@azno.test', **{'pass': K16}).get('wrong')); hook('?mail=ok')
ok(r == ['login', 'login', 'line'] and not hook()['VAULT'] and post() == {'user': '', 'bad': 0} and len(hook()['MAILS']) == n and call('mailCode', X, mail='x5@example.com')['error'] == 'mail_off', 'mailbox: what does not work is not kept')
r = BOX(mail=' Codes@AZNO.test ', **{'pass': K16}); st = hook(); m = st['MAILS'][-1]
ok(r == {'mail': {'user': 'codes@azno.test', 'bad': 0}} and post() == r['mail'] and len(st['MAILS']) == n + 1 and m['to'] == '<codes@azno.test>' and 'وصل شد' in m['subject'] and json.loads(st['VAULT']['mailbox']) == {'user': 'codes@azno.test', 'pass': 'abcdefghijklmnop'}, 'mailbox: the right one sends itself a message, and is kept')
ok('abcdefghijklmnop' not in json.dumps(st['DB']) and 'codes@azno' not in json.dumps(st['DB']) and 'abcdefghijklmnop' not in json.dumps([r, call('adminList', None, key='test-admin'), call('me', X)]), 'mailbox: its password is in no table and in no answer')
ok(call('me', X)['mail'] is True and call('mailCode', tok(), mail='x6@example.com', ip='198.51.100.4').get('ok'), 'mailbox: from then on people can open their archive by e-mail')
hook('?mail=login'); e1 = call('mailCode', tok(), mail='x7@example.com', ip='198.51.100.4')['error']; b1 = post()['bad']; call('mailCode', tok(), mail='x8@example.com', ip='198.51.100.4'); b2 = post()['bad']; hook('?mail=refuse'); call('mailCode', tok(), mail='x9@example.com', ip='198.51.100.4'); b3 = post()['bad']; hook('?mail=ok')
ok(e1 == 'mail_off' and b1 and b1 == b2 == b3 and call('mailCode', tok(), mail='x10@example.com', ip='198.51.100.4').get('ok') and post()['bad'] == 0, 'mailbox: when its password dies, his page says since when; and no longer once it works again')
r = BOX(mail='codes@azno.test', **{'pass': 'wrong'}); ok(r == {'wrong': 'login'} and post()['user'] == 'codes@azno.test' and post()['bad'] == 0, 'mailbox: a wrong try leaves the one that works')
r = BOX(off=True); ok(r == {'mail': {'user': '', 'bad': 0}} and not hook()['VAULT'] and call('me', X)['mail'] is False, 'mailbox: he can take it away again')
hook('?maillogin=' + q('codes@azno.test abcd efgh ijkl mnop')); ok(post()['user'] == 'codes@azno.test' and call('me', X)['mail'], 'mailbox: one that is saved as a secret still works')
hook('?reset=1&slow=500')

# 8c. how much one can tell: 1500 words, 15 minutes. What the page promises has to arrive whole
L = tok(); long = ' '.join(['ماجراش'] * 1499 + ['تهِ‌نوشته‌ام']); cl = new_id()
call('start', L, case={'id': cl, 'story': long}, parts=['analysis']); cw = wait(L, cl); pr = [x['user'] for x in hook()['LOG']['prompts']]
ok(len(long.split()) == 1500 and cw['story'] == long and len(pr) == 3 and all('تهِ‌نوشته‌ام' in x for x in pr), '1500 words arrive whole, to the last one')
hook('?talk=2400'); vl = upload(L, 6 * 1024 * 1024); cl = new_id(); n = len(hook()['LOG']['prompts']); seen = []
call('start', L, case={'id': cl, 'story': '', 'voices': [vl]}, parts=['analysis']); end = time.time() + 20
while time.time() < end:
    c = call('status', L, caseId=cl)['case']; s = c['job'].get('step'); seen += [s] if not seen or seen[-1] != s else []
    if c['job']['state'] != 'run': break
    time.sleep(.1)
pr = [x['user'] for x in hook()['LOG']['prompts']][n:]; hook('?talk=')
ok(c.get('analysis') and len(pr) == 3 and all('و این آخرِ حرفمه' in x for x in pr) and hook()['LOG']['stt'][-1]['size'] > 6e6, 'a quarter of an hour of speech is heard to its end')
if mode == 'bg': ok(seen[-3:] == ['hear', 'think', 'write'], f'hearing, understanding and writing follow each other, each in a run of its own {seen}')
ok('path' in uploaded(L, 16 * 1024 * 1024) and uploaded(L, 21 * 1024 * 1024).get('error') == 'too_big', 'a recording may have 20 MB, enough for 15 minutes in any browser')
ok(call('_think', L, dev='x', id=cl, k='wrong').get('http') == 403 and call('_write', L, dev='x', id=cl, k='wrong').get('http') == 403, 'nobody but the server itself can move a job on')
rq = call('request', L, form={'name': 'تست', 'contact': '@t', 'problem': long, 'caseId': cl}); adm = call('adminList', L, key='test-admin')['requests'][0]
ok(rq.get('ok') and adm['problem'] == long and adm['heard'].endswith('و این آخرِ حرفمه'), 'the form, and what was said, reach #admin whole')
hook('?reset=1&slow=500')

# 9. limits
E = tok(); res = []
for i in range(7):
    res.append(call('start', E, case={'id': new_id(), 'story': STORY}, parts=['analysis', 'plan', 'consult']))
    time.sleep(0.05)
ok([('error' in x) for x in res] == [False] * 6 + [True] and res[6]['error'] == 'limit', 'per-device daily limit holds (18 parts)')

# 9b. where they want to get to: a story from before has no name for it yet
time.sleep(3); N = tok(); cidn = new_id(); call('start', N, case={'id': cidn, 'story': STORY}, parts=['analysis']); wait(N, cidn); hook('?nodest=1'); n = len(hook()['LOG']['prompts'])
first = call('cases', N)['cases'][0]['dest']; time.sleep(2.2); again = call('cases', N)['cases'][0]['dest']; time.sleep(1); more = [p['kind'] for p in hook()['LOG']['prompts'][n:]]
ok((first, again, more) == (('', 'شب‌های آروم‌تر', ['dest']) if mode == 'bg' else ('', '', [])), 'a story from before gets it once, in the background, from the formulation; the phone does not wait for it')

# 11. payment: they send the money themselves (a card number in Iran, PayPal elsewhere) and upload the receipt; the owner's yes starts the work (his wish, 28 Dec 2026)
import base64, threading
ALL3 = ['analysis', 'consult', 'plan']; hook('?slow=300&newday=1'); T = tok(); ct = new_id(); body = {'id': ct, 'createdAt': 5, 'story': STORY, 'risk': 'none'}
KEY = 'test-admin'; own = lambda a, **k: call(a, '', key=KEY, **k); orders = lambda: hook()['DB']['orders']; order_of = lambda i: next(x for x in orders() if x['id'] == i); tag = lambda i: i.replace('-', '')[:8].upper()
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==') + b'\0' * 400
def receipt(tok, oid, data=PNG, contact=None, ip='203.0.113.7'): # what the page sends: the order, the picture, and where to send the answer
    b = '----p' + uuid.uuid4().hex; part = lambda n, v: f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
    d = part('token', tok) + part('order', oid) + (part('contact', contact) if contact is not None else b'') + f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="x"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + data + f'\r\n--{b}--\r\n'.encode()
    q = urllib.request.Request(API, data=d, headers={'content-type': 'multipart/form-data; boundary=' + b, 'x-forwarded-for': ip})
    try: return json.loads(urllib.request.urlopen(q, timeout=60).read())
    except urllib.error.HTTPError as e: return {'http': e.code, **json.loads(e.read() or b'{}')}
def pay(tok, cid, parts, region='ir', seen=111000, contact=None, case=None, **k): # orders, sends the receipt, and the owner says yes
    o = call('order', tok, parts=parts, region=region, case=case or {'id': cid, 'story': STORY}, seen=seen, **k)['bill']; receipt(tok, o['id'], contact=contact); own('adminPay', id=o['id'], ok=True); return o
# what he fills in on his page
r = call('order', T, parts=ALL3, region='ir', case=body, seen=1)
ok(call('me', T)['pay'] is None and r.get('error') is None and r['case']['id'] == ct and not orders(), 'nothing filled in yet: everything is free, and nothing of payment is said'); wait(T, ct)
FORM = {'card': '۱۲۳۴ ۵۶۷۸-1234 5670', 'name': 'آزمایشِ آزمایشی', 'link': 'www.paypal.com/paypalme/aznotest/20', 'eta': 'چند ساعت', 'ir': {'analysis': '۱۱۱٬۰۰۰', 'consult': '222,000 تومان', 'plan': '333000', 'all': '555000'}, 'world': {'analysis': '۱۱', 'consult': '22', 'plan': '۳۳٫۵', 'all': '55,00 €'}}
ok([call(a, T, key='wrong', id=ct, pay=FORM).get('error') for a in ('adminSet', 'adminPay', 'adminSend', 'adminSent', 'adminAgain')] == ['admin'] * 5 and not hook()['DB']['settings'], 'only the owner changes where the money goes')
bad = [own('adminSet', pay={**FORM, 'on': True, **x}).get('wrong') for x in ({'card': '1234567812345671'}, {'card': '1234'}, {'card': '0' * 16}, {'link': 'https://paypal.example/aznotest'}, {'link': 'javascript:alert(1)'}, {'ir': {**FORM['ir'], 'all': '666000'}}, {'ir': {**FORM['ir'], 'plan': '12.5'}}, {'world': {**FORM['world'], 'all': '30'}}, {'world': {**FORM['world'], 'plan': '۰'}})]
ok(bad == [['card']] * 3 + [['link']] * 2 + [['ir.all'], ['ir.plan'], ['world.all'], ['world.plan']] and not hook()['DB']['settings'], 'a card number with a wrong digit, another site, prices that make no sense: nothing is saved, and it says what is wrong')
r = own('adminSet', pay={**FORM, 'on': True, 'link': '', 'world': {}}); ok(r['open'] == ['link', 'world.analysis', 'world.plan', 'world.consult', 'world.all'] and r['pay']['on'] is False and r['pay']['ir']['all'] == 555000 and call('me', T)['pay'] is None, 'half filled in: it is kept, but not switched on')
r = own('adminSet', pay=FORM); ok(r['open'] == [] and r['pay']['on'] is False and call('me', T)['pay'] is None, 'complete, but he has not switched it on: still free')
r = own('adminSet', pay={**FORM, 'on': True}); T = tok(); ct = new_id(); body['id'] = ct; p = call('me', T)['pay']; L = own('adminList')
ok(r['pay'] == {'on': True, 'card': '1234567812345670', 'name': 'آزمایشِ آزمایشی', 'link': 'https://paypal.me/aznotest', 'eta': 'چند ساعت', 'ir': {'analysis': 111000, 'plan': 333000, 'consult': 222000, 'all': 555000}, 'world': {'analysis': 1100, 'plan': 3350, 'consult': 2200, 'all': 5500}} and L['pay'] == r['pay'] and L['short'] is False and L['checks'] == [], 'switched on; Persian digits, spaces and signs are understood')
ok(p == {'ir': r['pay']['ir'], 'world': r['pay']['world'], 'eta': 'چند ساعت'}, 'every page hears the prices and how long it takes, nobody the card number')
# the order
n = len(hook()['LOG']['prompts']); r = call('start', T, parts=ALL3, case=body)
ok(r == {'http': 402, 'error': 'unpaid'} and not any(c['id'] == ct for c in hook()['DB']['cases']) and len(hook()['LOG']['prompts']) == n, 'nothing is made before it is paid')
bad = [call('order', T, parts=ALL3, region=g, case=body, seen=x).get('error') for g, x in (('', 555000), ('mars', 555000), ('ir', 666000), ('ir', None), ('world', 555000))]
ok(bad == ['region', 'region', 'price', 'price', 'price'] and call('order', T, parts=[], region='ir', case=body, seen=1)['error'] == 'part' and call('order', T, parts=ALL3, region='ir', case={'id': ct, 'story': 'کوتاه'}, seen=555000)['error'] == 'short' and not orders(), 'no order without a region, a story and the price that is valid now')
r = call('order', T, parts=ALL3, region='ir', case=body, seen=555000); o = orders()[-1]; bl = r['bill']
ok(list(r) == ['bill'] and bl == {'id': o['id'], 'cid': ct, 'state': 'new', 'parts': ALL3 if bl['parts'] == ALL3 else bl['parts'], 'region': 'ir', 'amount': 555000, 'tag': tag(o['id']), 'at': bl['at'], 'note': '', 'told': False, 'to': {'card': '1234567812345670', 'name': 'آزمایشِ آزمایشی'}} and sorted(bl['parts']) == sorted(ALL3), 'all three together: the lower price, the card number and the name on it')
ok(o['status'] == 'new' and o['gate'] == 'card' and o['ref'] == o['id'] and STORY not in json.dumps(o, ensure_ascii=False) and next(c for c in hook()['DB']['cases'] if c['id'] == ct)['data']['job'] is None and len(hook()['LOG']['prompts']) == n, 'the order holds nothing of the story; the story waits, and nothing is made yet')
again = call('order', T, parts=ALL3, region='ir', case=body, seen=555000)['bill']; ok(again == bl and len(orders()) == 1, 'the same once more: the same order')
other = call('order', T, parts=ALL3, region='world', case=body, seen=5500)['bill']; ok(other['to'] == {'link': 'https://paypal.me/aznotest/55EUR', 'filled': True} and other['id'] != bl['id'] and orders()[-1]['gate'] == 'paypal', 'outside Iran: PayPal, with the amount in the link')
j = call('cases', T); ok([(x['id'], x['state']) for x in j['bills']] == [(other['id'], 'new')] and 'to' not in j['bills'][0] and [c['id'] for c in j['cases']] == [ct] and '1234567812345670' not in json.dumps(j), 'the archive knows that a receipt is still to come (of the last order); where the money goes does not stand there')
hook('?caseage=9000000'); call('cases', T); ok(any(c['id'] == ct for c in hook()['DB']['cases']), 'a story that waits for its payment is not tidied away')
ok([call(a, T, order=x).get('error') for a in ('bill', 'tell') for x in ('', 'nope', str(uuid.uuid4()))] == ['order'] * 6 and call('bill', tok(), order=bl['id']).get('error') == 'order' and receipt(tok(), bl['id']).get('error') == 'order', 'an order nobody knows, or one of somebody else')
# the receipt
ok([receipt(T, bl['id'], x).get('error') for x in (b'', b'<svg onload=alert(1)>' + b' ' * 400, b'MZ' + b'\0' * 500, b'GIF89a' + b'\0' * 400, PNG + b'\0' * (8 * 1024 * 1024))] == ['picture'] * 4 + ['picture_big'] and order_of(bl['id'])['status'] == 'new' and not hook()['proofs'], 'only a picture or a PDF, whatever it calls itself, and not too large')
m = len(hook()['MAILS']); r = receipt(T, bl['id'], contact='0912 000 0000'); h = hook(); o = order_of(bl['id']); time.sleep(.5)
ok(r['bill']['state'] == 'sent' and r['bill']['told'] and 'to' not in r['bill'] and o['proof'].startswith(o['id'] + '/') and o['proof'].endswith('.png') and h['proofs'] == {o['proof']: ['image/png', len(PNG)]} and o['contact'] == '0912 000 0000' and order_of(other['id'])['status'] == 'dead', 'the receipt is here, with the place to send the answer to; the order they only looked at is closed')
mm = hook()['MAILS'][m:]; ok(len(mm) == 1 and 'codes@azno.test' in mm[0]['to'] and '۵۵۵٬۰۰۰ تومان' in mm[0]['subject'] and '#admin' in mm[0]['text'] and '0912' not in mm[0]['raw'] + mm[0]['text'] and STORY not in mm[0]['text'], 'the owner gets a message: the amount and a number, nothing of a person')
ok(call('order', T, parts=['analysis'], region='ir', case={'id': ct}, seen=111000)['bill']['id'] == bl['id'] and len(orders()) == 2 and call('start', T, parts=ALL3, case=body).get('error') == 'unpaid', 'while it waits nobody pays twice, and nothing starts by itself')
first = o['proof']; r = receipt(T, bl['id'], b'\xff\xd8\xff\xe0' + b'\0' * 900); o = order_of(bl['id']); ok(r['bill']['state'] == 'sent' and o['proof'].endswith('.jpg') and first not in hook()['proofs'] and o['contact'] == '0912 000 0000' and len(hook()['MAILS']) == m + 1, 'a better picture takes the place of the first one, quietly')
L = own('adminList'); c = L['checks'][0]
ok(len(L['checks']) == 1 and set(c) == {'id', 'tag', 'parts', 'region', 'amount', 'at', 'url', 'pdf', 'twin', 'gone'} and c['url'].startswith('data:image/jpeg') and not c['pdf'] and not c['gone'] and c['twin'] == '' and STORY not in json.dumps(L['checks'], ensure_ascii=False), 'the owner sees the receipt and the amount')
ok(own('adminPay', id=bl['id'], ok=False).get('error') == 'note' and own('adminPay', id=bl['id'], ok=False, note='مبلغ کامل نیست')['ok'] and own('adminPay', id=bl['id'], ok=True).get('error') == 'late', 'his no needs a reason, and is said once')
r = call('bill', T, order=bl['id']); ok(r['bill']['state'] == 'back' and r['bill']['note'] == 'مبلغ کامل نیست' and r['bill']['to']['card'] == '1234567812345670' and r['case']['id'] == ct and own('adminList')['checks'] == [], 'they hear the reason, and see the card again')
r = receipt(T, bl['id'], b'%PDF-1.7' + b'\0' * 700); c = own('adminList')['checks'][0]; ok(r['bill']['state'] == 'sent' and r['bill']['note'] == '' and c['pdf'], 'they send another one, a PDF this time')
n = len(hook()['LOG']['prompts']); res = []; th = [threading.Thread(target=lambda: res.append(own('adminPay', id=bl['id'], ok=True))) for _ in range(3)]; [x.start() for x in th]; [x.join() for x in th]
c = wait(T, ct); h = hook(); o = order_of(bl['id'])
ok(sorted(x.get('error', 'ok') for x in res) == ['late', 'late', 'ok'] and all(c.get(p) for p in ALL3) and [p['kind'] for p in h['LOG']['prompts'][n:]].count('fx') == 1, 'his yes starts the work, once, however often he taps; all three are made')
ok(o['status'] == 'paid' and o['paid_at'] and o['receipt'] == tag(o['id']) and o['proof'] == '' and h['proofs'] == {}, 'and the picture of the receipt is gone')
j = call('cases', T); ok([(x['cid'], x['amount'], x['region'], x['receipt']) for x in j['receipts']] == [(ct, 555000, 'ir', tag(o['id']))] and j['bills'] == [] and 'due' not in j['cases'][0] and call('start', T, parts=ALL3, case={'id': ct})['case']['id'] == ct and receipt(T, bl['id'])['bill']['state'] == 'paid' and hook()['proofs'] == {}, 'the archive has the payment; a receipt that comes late is not kept')
S2 = tok(); ok([call(a, S2, parts=ALL3, region='ir', seen=555000, case={'id': ct, 'story': STORY + ' نه'}).get('error') for a in ('order', 'start', 'care')] == ['case'] * 3 and next(c for c in hook()['DB']['cases'] if c['id'] == ct)['data']['story'] == STORY, 'nobody can write over a story that is not theirs')
# the answer is sent as a link
L = own('adminList')['orders'][0]; ok(set(L) == {'id', 'tag', 'parts', 'region', 'amount', 'at', 'contact', 'still', 'state'} and (L['contact'], L['state'], L['still']) == ('0912 000 0000', 'done', False), 'the owner sees that the answer is there, and where they want it')
a1, a2 = own('adminSend', id=bl['id'])['link'], own('adminSend', id=bl['id'])['link']; key = a1.split('#AZ-')[-1]
ok(a1 == a2 and re.fullmatch(r'http://localhost:8080/#AZ-[2-9A-HJ-NP-Z]{16}', a1) and key not in json.dumps(hook()['DB']), 'the link is the same each time, and its key stands nowhere')
N1 = tok(); r = call('open', N1, key=key); r2 = call('open', N1, key=key.lower()); mine = call('open', T, key=key)
ok(r['case']['id'] == r2['case']['id'] != ct and all(r['case'].get(p) for p in ALL3) and r['case']['story'] == STORY and not r['case']['voices'] and mine['case']['id'] == ct and len(call('cases', N1)['cases']) == 1 and call('cases', N1)['receipts'] == [], 'in another browser it opens a copy, one, however often; where it was told, the story itself')
ok([call('open', N1, key=x).get('error') for x in ('', 'ABC', 'A' * 16)] == ['link'] * 3 and call('logAdd', N1, caseId=r['case']['id'], exId='e0', text='x').get('case') and call('open', N1, key=key)['case']['logs']['e0'], 'a wrong key opens nothing; what somebody notes in their copy stays')
own('adminSent', id=bl['id']); ok(order_of(bl['id'])['contact'] == '', 'once it is sent, the number goes'); ok(call('tell', T, order=bl['id'], contact=' @me ')['bill']['told'] and order_of(bl['id'])['contact'] == '@me' and not call('tell', T, order=bl['id'], contact='')['bill']['told'], 'they can still give another one, or take it back')
hook('?openage=' + str(31 * 86400 * 1000)); ok(call('open', tok(), key=key).get('error') == 'link', 'after thirty days the link is dead')
m = len(hook()['MAILS']); E = tok(); ce = new_id(); o = pay(E, ce, ['analysis'], contact='sara@example.org'); wait(E, ce); time.sleep(1.2); mm = hook()['MAILS'][m:]
ok([x['to'] for x in mm] == ['<codes@azno.test>', '<sara@example.org>'] and '#AZ-' in mm[1]['text'] and 'روان' not in mm[1]['raw'] and order_of(o['id'])['contact'] == '' and call('open', tok(), key=re.search(r'#AZ-(\w{16})', mm[1]['text'])[1])['case'].get('analysis'), 'an e-mail address: the answer goes out by itself the moment it is there')
hook('?flags=violence'); E = tok(); ce = new_id(); o = pay(E, ce, ['analysis'], contact='sara@example.org'); wait(E, ce); time.sleep(.8); hook('?flags='); L = next(x for x in own('adminList')['orders'] if x['id'] == o['id'])
ok(len(hook()['MAILS']) == m + 3 and L['still'] and own('adminSend', id=o['id']).get('error') == 'order' and call('cases', E)['receipts'] == [] and call('cases', E)['bills'] == [], 'fear at home: nothing goes out to a phone somebody else may read')
# one part after the other: the price of the part, and only what is not there yet
U = tok(); cu = new_id(); o = pay(U, cu, ['analysis'], 'world', 1100); c = wait(U, cu); ok(c.get('analysis') and order_of(o['id'])['receipt'] == tag(o['id']) and call('start', U, parts=['plan'], case={'id': cu}).get('error') == 'unpaid', 'outside Iran the same way; the next part costs its own price')
o = call('order', U, parts=['analysis', 'plan'], region='world', case={'id': cu}, seen=3350)['bill']; ok(o['parts'] == ['plan'] and o['amount'] == 3350 and o['to']['link'].endswith('/33.50EUR'), 'only what is not there yet is paid for')
receipt(U, o['id']); q = call('order', U, parts=['consult', 'plan'], region='world', case={'id': cu}, seen=2200)['bill']; ok(q['parts'] == ['consult'] and q['id'] != o['id'], 'while one receipt waits, another part can be ordered, for its own price')
twin = own('adminList')['checks'][-1]; ok(twin['twin'] != '' and twin['twin'] != twin['tag'], 'the same file as in an earlier order: the owner is told')
own('adminPay', id=o['id'], ok=True); wait(U, cu); hook('?orderage=' + str(8 * 86400 * 1000)); ok(call('cases', U)['bills'] == [] and len(call('cases', U)['cases']) == 1, 'an order without a receipt is forgotten after a week')
# accepted, and the work did not begin, or broke off
J2 = tok(); cj = new_id(); hook('?claude=fail'); o = pay(J2, cj, ['analysis']); wait(J2, cj, 40); st = next(x for x in own('adminList')['orders'] if x['id'] == o['id'])['state']; hook('?claude=ok')
if mode == 'bg':
    j = call('cases', J2); ok(st == 'due' and j['cases'][0]['job']['state'] == 'run' and wait(J2, cj).get('analysis'), 'the model was down: the owner sees that it is owed, and it is made as soon as they look again')
else:
    j = call('cases', J2); ok(st == 'due' and j['cases'][0]['due'] == ['analysis'] and own('adminAgain', id=o['id'])['ok'] and wait(J2, cj).get('analysis'), 'the model was down: it stays owed, and the owner can start it again')
hook('?nojob=' + cj); ok(own('adminAgain', id=o['id'])['ok'] and call('cases', J2)['cases'][0].get('analysis'), 'starting it again makes nothing twice')
# too little to go on: that is found out before anybody pays; and if it still happens afterwards, a few words more are enough
hook('?scant=1'); W = tok(); cw = new_id(); wb = {'id': cw, 'story': 'سلام این یه تسته فقط'}; ok(call('care', W, case=wb) == {'care': False, 'thin': True} and call('order', W, parts=ALL3, region='ir', case=wb, seen=555000).get('error') == 'thin' and not any(x['case_id'] == cw for x in orders()), 'nothing to work with yet: nobody is asked to pay'); hook('?scant=')
hook('?thin=1'); cw = new_id(); o = pay(W, cw, ALL3, seen=555000, case={'id': cw, 'story': 'سلام این یه تسته فقط'}); c = wait(W, cw); j = call('cases', W); st = next(x for x in own('adminList')['orders'] if x['id'] == o['id'])['state']
ok(c['job']['code'] == 'thin' and sorted(next(x for x in j['cases'] if x['id'] == cw)['due']) == sorted(ALL3) and st == 'thin', 'paid and nothing made: the archive keeps it as owed, and does not try in vain')
hook('?thin='); r = call('start', W, parts=ALL3, case={'id': cw, 'story': STORY}); c = wait(W, cw); ok(all(c.get(p) for p in ALL3) and c['story'] == STORY and not next(x for x in call('cases', W)['cases'] if x['id'] == cw).get('due') and len([x for x in orders() if x['case_id'] == cw]) == 1, 'with a few words more it goes on, without paying again')
ok(call('start', W, parts=ALL3, case={'id': cw, 'story': STORY + ' و باز هم'})['case']['story'] == STORY, 'a story that has led to something stays as it was told')
# danger: nobody is asked for money
def danger(t): d = tok(); i = new_id(); r = call('start', d, parts=['analysis'], case={'id': i, 'story': t}); return r.get('error') or ('ok' if wait(d, i).get('analysis') else 'no')
ok([danger(x) for x in ('دیگه نمی‌کشم، گاهی به خودکشی فکر می‌کنم.', 'از واکنشش می‌ترسم، دیشب هم دست بلند کرد.', 'با خواهر بزرگم سرِ ارث دعوام شده و قهریم.')] == ['ok', 'ok', 'unpaid'], 'words of danger: free, at once; «خواهر بزرگم» is none')
Y = tok(); cy = new_id(); vy = upload(Y); k = len(hook()['LOG']['stt']); yb = {'id': cy, 'story': '', 'voices': [vy]}
n = len(hook()['LOG']['prompts']); r1, r2 = call('care', Y, case=yb), call('care', Y, case=yb); L = hook()['LOG']; cp = L['prompts'][n:]
ok(r1 == r2 == {'care': False} and len(L['stt']) == k + 1 and [p['kind'] for p in cp] == ['care'] and HEARD in cp[0]['user'] and cp[0]['model'] == 'claude-haiku-5-5' and 'care' not in json.dumps(call('order', Y, parts=['analysis'], region='ir', case=yb, seen=1)), 'a voice is heard and read before anybody pays, once; the phone hears nothing of its text')
o = pay(Y, cy, ['analysis'], case=yb); c = wait(Y, cy); ok(c.get('analysis') and 'thin' not in c and len(hook()['LOG']['stt']) == k + 1, 'and not a second time afterwards')
hook('?says=' + urllib.parse.quote('دیگه نمی‌خوام زنده باشم')); Y = tok(); cy = new_id(); yb = {'id': cy, 'story': '', 'voices': [upload(Y)]}; k = len(orders()); r = call('care', Y, case=yb); r2 = call('order', Y, parts=['analysis'], region='ir', case=yb, seen=111000)
ok(r == {'care': True} and 'bill' not in r2 and len(orders()) == k and wait(Y, cy).get('analysis'), 'somebody says it aloud: the page is told, and asks for no money'); hook('?says=')
def reads(flag, text): d = tok(); i = new_id(); hook('?care=' + flag); b = {'id': i, 'story': text}; r = call('care', d, case=b); o = call('order', d, parts=['analysis'], region='ir', case=b, seen=111000); return r.get('care'), 'bill' in o
ok([reads('1', 'این روزها همش فکر می‌کنم کاش صبح دیگه چشمام باز نشه.'), reads('', STORY), reads('fail', STORY)] == [(True, False), (False, True), (False, True)], 'said in other words: the quick model reads it, and there is no bill; if it cannot answer, the known words decide')
D3 = tok(); b3 = {'id': new_id(), 'story': 'این روزها همش فکر می‌کنم کاش صبح دیگه چشمام باز نشه.'}; hook('?care=slow'); th = threading.Thread(target=lambda: call('care', D3, case=b3)); th.start(); time.sleep(.4); r = call('order', D3, parts=['analysis'], region='ir', case=b3, seen=111000); th.join(); hook('?care=')
ok('bill' not in r and r['case']['id'] == b3['id'], 'whoever presses at once waits the moment until it has been read')
# a full day, and too many of everything
hook('?fullday=1'); Z = tok(); cz = new_id(); o = pay(Z, cz, ['analysis']); ok(wait(Z, cz).get('analysis') and danger('گاهی به خودکشی فکر می‌کنم.') == 'full', 'what has been paid for is made on a full day too'); hook('?newday=1')
o = call('order', Z, parts=['plan'], region='ir', case={'id': cz}, seen=333000)['bill']; r = [receipt(Z, o['id']).get('error') for _ in range(14)]; ok(r.count(None) == 12 and r[-1] == 'limit' and len(hook()['proofs']) >= 1, 'twelve receipts a day for a phone, and only the last one is kept'); k = len(hook()['proofs'])
Q = tok(); cq = new_id(); r = []
for i in range(32): hook('?prices=' + ('dear' if i % 2 else 'on')); r.append(call('order', Q, parts=['analysis'], region='ir', case={'id': cq, 'story': STORY}, seen=121000 if i % 2 else 111000).get('error'))
hook('?prices=on'); ok(r.count(None) == 32, 'the same two orders again and again are no new orders')
# partners
A2, B2 = tok(), tok(); ca = new_id(); pay(A2, ca, ['analysis']); wait(A2, ca)
pc = call('pairCreate', A2, caseId=ca)['case']['pair']['code']; cb = new_id(); o = call('order', B2, parts=['analysis'], region='world', case={'id': cb, 'story': STORY}, pairCode=pc, seen=1100)['bill']
ok(next(c for c in hook()['DB']['cases'] if c['id'] == cb)['data']['pair'] == {'code': pc, 'role': 'b'} and call('pairCheck', A2)['ready'] == [], 'a partner pays for what they choose')
receipt(B2, o['id']); own('adminPay', id=o['id'], ok=True); c = wait(B2, cb); time.sleep(.3); ok(c['couple'] and call('pairCheck', A2)['ready'] == [ca] and call('pairImport', A2, caseId=ca)['case'].get('analysis'), 'and the first partner gets the joint result without paying')
A3, B3 = tok(), tok(); ca = new_id(); pay(A3, ca, ['analysis']); wait(A3, ca); pc = call('pairCreate', A3, caseId=ca)['case']['pair']['code']; cb = new_id(); hook('?flags=violence'); n = len(hook()['LOG']['prompts']); o = pay(B3, cb, ['analysis'], pairCode=pc); c = wait(B3, cb); hook('?flags='); L = [p for p in hook()['LOG']['prompts'][n:] if p['kind'] == 'fx']
ok(c.get('analysis') and not c['couple'] and not c.get('pair') and call('pairCheck', A3)['ready'] == [] and len(L) == 2 and len(L[1]['user']) < len(L[0]['user']) and L[0]['user'].count(STORY) == 2 and L[1]['user'].count(STORY) == 1, 'paid, and it must not become a joint result: they get their own, made anew from their words alone')
# erased; the page of the owner; and whoever tries to guess its key
own('adminPay', id=next(x for x in orders() if x['case_id'] == cz and x['status'] == 'sent')['id'], ok=False, note='خوانا نیست'); call('tell', Z, order=[x for x in orders() if x['case_id'] == cz][-1]['id'], contact='0912'); r = receipt(Z, [x for x in orders() if x['case_id'] == cz][-1]['id']); ok(r.get('error') == 'limit', 'the limit of the day holds'); hook('?newday=1'); receipt(Z, [x for x in orders() if x['case_id'] == cz][-1]['id'])
ks = [x['id'] for x in orders() if x['case_id'] == cz]; k = len(hook()['proofs']); call('wipe', Z); left = [x for x in orders() if x['id'] in ks]
ok(len(left) == len(ks) == 2 and all((x['device'], x['case_id'], x['proof'], x['contact'], x['note']) == ('', None, '', '', '') for x in left) and len(hook()['proofs']) == k - 1 and STORY not in json.dumps(left, ensure_ascii=False), 'erasing takes the person, the story, the picture and the number out of a payment')
g = next(x for x in own('adminList')['checks'] if x['id'] in ks); ok(g['gone'] and g['url'] == '' and own('adminPay', id=g['id'], ok=False, gone=True)['ok'] and order_of(g['id'])['status'] == 'dead', 'the owner sees that money may have come for nothing, and takes it off the list')
r = [call('adminList', '', key='guess' + str(i), ip='198.51.100.9').get('error') for i in range(22)]; ok(r.count('admin') == 20 and r[-1] == 'limit' and call('adminList', '', key=KEY, ip='198.51.100.9').get('error') == 'limit' and 'orders' in call('adminList', '', key=KEY, ip='198.51.100.10'), 'twenty wrong keys a day from one place, then it is closed there')
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); two = [[l for l in open(os.path.join(root, f), encoding='utf-8').read().split('\n') if re.match(r'const (RISKY|WORRY) = ', l)] for f in ('index.html', 'src/api.ts')]
ok(len(two[0]) == 2 and two[0] == two[1], 'the words of danger are the same on the page and on the server')
hook('?prices=off&newday=1'); ok(call('me', tok())['pay'] is None, 'he switches it off: it is free again'); hook('?prices=')

# 12. the owner reads an answer before it goes out, while he has switched that on (31 Dec 2026)
hook('?reset=1'); hook('?prices=&slow=300&risk=none&flags=&other=&maillogin=' + urllib.parse.quote('codes@azno.test abcd efgh ijkl mnop')); own = lambda a, **k: call(a, None, key='test-admin', **k)
def held(t, cid, secs=25): # written, and waiting for him
    end = time.time() + secs; c = None
    while time.time() < end:
        c = call('status', t, caseId=cid).get('case')
        if c and (c.get('job') or {}).get('held'): return c
        time.sleep(0.25)
    return c
def raw(cid): return next(x['data'] for x in hook()['DB']['cases'] if x['id'] == cid)
def post(n, secs=6): # the messages since then; they go out a moment after the phone has got its answer
    end = time.time() + secs
    while len(hook()['MAILS']) <= n and time.time() < end: time.sleep(0.2)
    return hook()['MAILS'][n:]
T = tok(); ct = new_id(); body = {'id': ct, 'createdAt': 7, 'story': STORY}
ok('gate' not in call('me', T) and own('adminList')['gate'] is False and own('adminList')['waits'] == [] and call('adminGate', None, key='nope', on=True)['error'] == 'admin', 'approval: off until he switches it on, and only he can')
T0 = tok(); c0 = new_id(); call('start', T0, case={'id': c0, 'createdAt': 7, 'story': STORY}, parts=['analysis']); wait(T0, c0) # told before that, by somebody who knew nothing of it
ok(own('adminGate', on=True) == {'gate': True} and call('me', T)['gate'] is True and own('adminList')['gate'] is True, 'approval: on, and every phone hears of it')
r = call('start', T, case=body, parts=['analysis']); ok(r.get('error') == 'read' and r['http'] == 409 and not any(x['id'] == ct for x in hook()['DB']['cases']), 'approval: nothing is made, nor kept, before people have been told that he reads it')
v = upload(T); body['voices'] = [v]; n = len(hook()['MAILS']); r = call('start', T, case=body, parts=['analysis', 'consult', 'plan'], read=True); c = held(T, ct); d = raw(ct)
ok(c['job']['state'] == 'run' and c['job']['step'] == 'read' and c['job']['live'] and c['job']['held'] and sorted(c['job']['parts']) == ['analysis', 'consult', 'plan'] and all(d[p] for p in ('analysis', 'consult', 'plan')), 'approval: written, but for the phone it is still being made')
said = json.dumps([r, c, call('cases', T)], ensure_ascii=False); ok(not any(x in said for x in ('دیر اومدن برات', 'soft_startup', 'hold_', '"read": true', 'حرف زدن بدونِ دعوا', 'دعواهایی')) and [x['id'] for x in call('cases', T)['cases']] == [ct] and call('cases', T)['cases'][0]['job']['held'], 'approval: nothing of the answer is on the phone, not even its name; the story is in the archive')
m = post(n); ok([x['to'] for x in m] == ['<codes@azno.test>'] and 'منتظرِ تأیید' in m[0]['subject'] and '#admin' in m[0]['text'] and not re.search('دعوا|تحلیل|درمان', m[0]['text']), 'approval: his mailbox tells him, without a word of the story')
W = own('adminList')['waits']; w = W[0]; ok(len(W) == 1 and w['id'] == ct and w['parts'] == ['analysis', 'plan', 'consult'] and w['story'] == STORY and HEARD in w['heard'] and len(w['audio']) == 1 and w['answer']['analysis']['summary'] == d['analysis']['summary'] and w['gist'] and 'Attached' in w['books'] and w['one'] is None and w['at'] > 1.6e12, 'approval: he sees the story, the voice, what it stands on, and the answer')
# he changes what he wants
E = lambda part, path, **k: own('adminEdit', id=ct, part=part, path=path, **k)
ok(E('analysis', 'summary', text=' این رو خودم نوشتم ')['text'] == 'این رو خودم نوشتم' and E('analysis', 'sections.0.body', text='یک\nدو\n\n\nسه\r\n')['text'] == 'یک\n\nدو\n\nسه' and E('plan', 'exercises.1.steps.0', text='اول\nنفس بکش')['text'] == 'اول نفس بکش', 'approval: he changes a text; his words stay as he wrote them')
bad = [E('analysis', 'sections.0.h', text='x'), E('analysis', 'at', text='1'), E('analysis', 'first.ev', text='x'), E('plan', 'exercises.0.tech', text='x'), E('plan', 'exercises.0.title', text='x'), E('consult', 'options.9.name', text='x'), E('analysis', '__proto__.x', text='x'), E('consult', 'question', off=True), E('nope', 'x', text='x')]
ok([x.get('error') for x in bad] == ['form'] * 8 + ['late'] and E('consult', 'options.0.name', text='ن' * 81)['error'] == 'long' and own('adminEdit', id='nothere1', part='plan', path='x', text='x')['error'] == 'late', 'approval: only the texts of an answer can be changed, nothing else in it')
E('analysis', 'sections.1', off=True); E('analysis', 'first', off=True); E('analysis', 'loop.1', text=''); E('plan', 'exercises.0', off=True); E('plan', 'exercises.0', off=False); E('plan', 'exercises.2', off=True); E('plan', 'exercises.1.steps.1', text=''); E('consult', 'ask.0', text='')
ok('این رو خودم نوشتم' not in json.dumps(call('status', T, caseId=ct), ensure_ascii=False) and own('adminList')['waits'][0]['answer']['analysis']['sections'][1]['off'] is True, 'approval: what he changes is saved at once, and the phone still sees nothing')
# one part goes out, then the rest
r = own('adminLet', id=ct, parts=['analysis']); c = call('status', T, caseId=ct)['case']; a = c['analysis']
ok(r == {'ok': True} and a['summary'] == 'این رو خودم نوشتم' and a['sections'][0]['body'] == 'یک\n\nدو\n\nسه' and len(a['sections']) == len(d['analysis']['sections']) - 1 and a['sections'][1]['h'] == d['analysis']['sections'][2]['h'] and 'first' not in a and len(a['loop']) == 3 and 'off' not in json.dumps(a), 'approval: his yes: it goes out as it stands now, without what he took out')
ok(c['plan'] is None and c['consult'] is None and c['job']['held'] and sorted(c['job']['parts']) == ['consult', 'plan'] and c['dest'] == 'حرف زدن بدونِ دعوا' and own('adminList')['waits'][0]['parts'] == ['plan', 'consult'], 'approval: part by part; the others still wait')
for i in range(1, len(d['consult']['options'])): E('consult', f'options.{i}', off=True)
r = own('adminLet', id=ct, parts=['plan', 'consult']); ok(r.get('error') == 'bare' and call('status', T, caseId=ct)['case']['job']['held'], 'approval: one way alone is no choice: something has to be left'); E('consult', 'options.1', off=False)
r = own('adminLet', id=ct, parts=['plan', 'consult']); c = call('status', T, caseId=ct)['case']; x = c['plan']['exercises']
ok(r == {'ok': True} and c['job']['state'] == 'done' and 'held' not in c['job'] and not c['job']['live'] and [e['tech'] for e in x] == ['soft_startup', 'time_out', 'if_then'] and [e['id'] for e in x] == ['e0', 'e1', 'e3'] and x[1]['steps'][0] == 'اول نفس بکش' and len(x[1]['steps']) == len(d['plan']['exercises'][1]['steps']) - 1 and len(c['consult']['options']) == 2 and len(c['consult']['ask']) == len(d['consult']['ask']) - 1, 'approval: the rest is out, too')
ok(own('adminLet', id=ct, parts=['plan'])['error'] == 'late' and E('plan', 'exercises.0.freq', text='x')['error'] == 'late' and own('adminList')['waits'] == [] and raw(ct)['hold_plan'] is None, 'approval: what is out is out; a second tap does nothing')
ok(call('logAdd', T, caseId=ct, exId='e3', text='انجام شد')['case']['logs']['e3'] and call('pairCreate', T, caseId=ct)['case']['pair']['code'], 'approval: from then on everything works as always')
U = tok(); cu = new_id(); call('start', U, case={'id': cu, 'createdAt': 7, 'story': STORY}, parts=['analysis', 'consult'], read=True); u = held(U, cu); k = len(raw(cu)['analysis']['sections']) - 1
own('adminEdit', id=cu, part='analysis', path=f'sections.{k}.body', text=''); own('adminEdit', id=cu, part='consult', path='step', text=''); own('adminLet', id=cu, parts=['analysis', 'consult']); u = call('status', U, caseId=cu)['case']; ok('first' not in u['analysis'] and 'first' not in u['consult'] and len(u['analysis']['sections']) == k and u['consult']['step'] == '', 'approval: without the step the number about it goes, too')
# danger waits for nobody
for how, flag in (('risk', 'high'), ('flags', 'violence')):
    hook(f'?{how}={flag}'); D = tok(); cd = new_id(); call('start', D, case={'id': cd, 'createdAt': 7, 'story': STORY}, parts=['analysis'], read=True); c = wait(D, cd); hook('?risk=none&flags=')
    ok(c['analysis'] and c['job']['state'] == 'done' and own('adminList')['waits'] == [] and raw(cd)['hold_analysis'] is None, 'approval: in danger nothing waits: ' + flag)
D = tok(); cd = new_id(); r = call('start', D, case={'id': cd, 'createdAt': 7, 'story': 'دیگه نمی‌خوام زنده باشم. همه‌چیز سخت شده.'}, parts=['analysis']); ok(not r.get('error') and wait(D, cd)['analysis'], 'approval: with clear words of danger not even the question comes first')
# a story from before; and off again
r = call('start', T0, case={'id': c0}, parts=['plan']); ok(r['error'] == 'read' and call('status', T0, caseId=c0)['case']['analysis'], 'approval: a story from before that keeps its answer, and is asked about before he reads it')
call('start', T0, case={'id': c0}, parts=['plan'], read=True); c = held(T0, c0); ok(c['analysis'] and c['plan'] is None and c['job']['parts'] == ['plan'] and c['title'] and own('adminList')['waits'][0]['parts'] == ['plan'], 'approval: only the new part waits')
ok(own('adminGate', on=False) == {'gate': False} and 'gate' not in call('me', T0) and call('status', T0, caseId=c0)['case']['job']['held'] and len(own('adminList')['waits']) == 1, 'approval: switched off, what waits still waits for him')
F = tok(); cf = new_id(); call('start', F, case={'id': cf, 'createdAt': 7, 'story': STORY}, parts=['analysis'], read=True); ok(wait(F, cf)['analysis'], 'approval: and everything new goes out by itself')
own('adminLet', id=c0, parts=['plan']); ok(call('status', T0, caseId=c0)['case']['plan'], 'approval: his yes still works then')
# somebody who told it before the switch, and whose answer broke off, was never told that he reads it
if mode == 'bg':
    hook('?claude=fail'); G = tok(); cg = new_id(); call('start', G, case={'id': cg, 'createdAt': 7, 'story': STORY}, parts=['analysis']); wait(G, cg); hook('?claude=ok&gate=1&age=700000'); call('status', G, caseId=cg); c = wait(G, cg); ok(c['analysis'] and own('adminList')['waits'] == [], 'approval: an older story that is made once more goes out unread')
    # the platform stops the run after the text was written and before it could be said
    G = tok(); cg = new_id(); call('start', G, case={'id': cg, 'createdAt': 7, 'story': STORY}, parts=['analysis'], read=True); held(G, cg); hook('?cut=' + cg); hook('?age=400000'); c = call('status', G, caseId=cg)['case']; ok(c['job']['held'] and c['analysis'] is None and own('adminList')['waits'][0]['id'] == cg, 'approval: a run that was stopped in the middle: the answer waits all the same'); own('adminLet', id=cg, parts=['analysis'])
hook('?gate=1')
# by e-mail: whoever ties the story to an address while it waits hears when it is there, once, and the address goes
P = tok(); cp = new_id(); call('start', P, case={'id': cp, 'createdAt': 7, 'story': STORY}, parts=['analysis'], read=True); held(P, cp); r = call('mailOpen', P, mail='mina@example.com', code=ask(P, 'mina@example.com')); st = hook()
ok(net(r) == {'ok': True, 'fresh': True, 'told': True} and raw(cp)['tell'] == 'mina@example.com' and json.dumps(st['DB']).count('mina@example.com') == 1 and 'mina@' not in json.dumps(call('cases', P)) and call('status', P, caseId=cp)['case']['job']['held'], 'approval: the address is kept with the story that waits, and nowhere else')
n = len(st['MAILS']); own('adminLet', id=cp, parts=['analysis']); m = post(n); ok([x['to'] for x in m] == ['<mina@example.com>'] and m[0]['subject'] == 'جوابت آماده‌ست' and 'http://localhost:8080/#path' in m[0]['text'] and not re.search('روان|درمان|تحلیل', m[0]['text']) and 'mina@example.com' not in json.dumps(hook()['DB']) and call('status', P, caseId=cp)['case']['analysis'], 'approval: his yes: they hear of it, and the address is gone')
hook('?codeage=60000'); P2 = tok(); cp = new_id(); call('start', P2, case={'id': cp, 'createdAt': 7, 'story': STORY}, parts=['analysis'], read=True); held(P2, cp); call('mailOpen', P2, mail='mina@example.com', code=ask(P2, 'mina@example.com')); a = raw(cp)['tell']; call('mailPart', P2); ok(a and raw(cp)['tell'] is None, 'approval: leaving the address takes it out of the story'); own('adminLet', id=cp, parts=['analysis'])
# two people: the joint result waits too, and nobody else can use the link meanwhile
A1, B1, X1 = tok(), tok(), tok(); ca = new_id(); call('start', A1, case={'id': ca, 'createdAt': 7, 'story': STORY}, parts=['analysis'], read=True); held(A1, ca); early = call('pairCreate', A1, caseId=ca).get('error'); own('adminLet', id=ca, parts=['analysis']); code = call('pairCreate', A1, caseId=ca)['case']['pair']['code']
cb = new_id(); call('start', B1, case={'id': cb, 'createdAt': 8, 'story': STORY + ' من هم خسته بودم.'}, parts=['analysis'], pairCode=code, read=True); c = held(B1, cb); time.sleep(0.4); w = own('adminList')['waits'][0]
ok(early == 'case' and c['job']['held'] and call('pairCheck', A1)['ready'] == [] and call('pairJoin', X1, code=code)['error'] == 'used' and call('start', X1, case={'id': new_id(), 'createdAt': 9, 'story': STORY}, parts=['analysis'], pairCode=code, read=True)['error'] == 'pair' and w['couple'] and w['one']['story'] == STORY, 'approval: a joint result waits for both, he sees both sides, and the link is taken')
own('adminLet', id=cb, parts=['analysis']); r = call('pairImport', A1, caseId=ca); ok(call('status', B1, caseId=cb)['case']['analysis'] and r['case']['analysis'] and r['case']['couple'] and own('adminList')['waits'] == [], 'approval: his yes opens it for both')
A2 = tok(); ca = new_id(); hook('?gate='); call('start', A2, case={'id': ca, 'createdAt': 7, 'story': STORY}, parts=['analysis']); wait(A2, ca); code = call('pairCreate', A2, caseId=ca)['case']['pair']['code']; hook('?gate=1'); cb = new_id(); call('start', B1, case={'id': cb, 'createdAt': 8, 'story': STORY}, parts=['analysis'], pairCode=code, read=True); held(B1, cb); w = own('adminList')['waits'][0]; ok(w['one'] == {'closed': True} and STORY not in json.dumps(w['one'], ensure_ascii=False), 'approval: what the first one told before the switch is not shown to him'); own('adminLet', id=cb, parts=['analysis'])
# with payment
hook('?prices=on'); K = tok(); ck = new_id(); kb = {'id': ck, 'createdAt': 7, 'story': STORY}; e1 = call('order', K, case=kb, parts=['analysis'], region='ir', seen=111000).get('error'); bl = call('order', K, case=kb, parts=['analysis'], region='ir', seen=111000, read=True)['bill']; receipt(K, bl['id'], PNG, contact='sara@example.org'); n = len(hook()['MAILS']); own('adminPay', id=bl['id'], ok=True); held(K, ck); o = own('adminList')['orders'][0]
ok(e1 == 'read' and o['state'] == 'hold' and own('adminSend', id=bl['id'])['error'] == 'order' and not any('sara@' in x['to'] for x in hook()['MAILS']), 'approval: paid for, and still nothing goes out before his yes to the answer')
own('adminLet', id=ck, parts=['analysis']); m = [x for x in post(n + 1) if 'sara@' in x['to']]; ok(len(m) == 1 and '#AZ-' in m[0]['text'] and own('adminList')['orders'][0]['state'] == 'done', 'approval: then the link goes to them by itself')
hook('?prices=&gate='); hook('?reset=1&slow=500')

# 13. a link to one's own archive (his yes, 31 Dec 2026): it opens it on any phone, without an address and without a code
hook('?prices=&gate=&slow=300&risk=none&flags=&other=&reset=1'); H, G, W3 = tok(), tok(), tok() # H = the phone where it was told
def opened(t, key, **k): return call('linkOpen', t, key=key, **k)
def ids(t): return [c['id'] for c in call('cases', t)['cases']]
ok(call('linkMake', H).get('error') == 'nolink' and rows(hook(), 'links') == 0, 'link: none for an archive with nothing in it')
hv = upload(H); homeid = hv.split('/')[0]; l1 = new_id()
hook('?slow=1500' if mode == 'bg' else ''); call('start', H, case={'id': l1, 'createdAt': 10, 'story': STORY, 'voices': [hv]}, parts=['analysis']); r = call('linkMake', H); K = r['key']; st = hook()
ok(re.fullmatch('[2-9A-HJKMNP-Z]{26}', K) and rows(st, 'links') == 1 and st['DB']['links'][0]['owner'] == homeid and K not in json.dumps(st) and not any(x in json.dumps(st) for x in (K[:9], K[-9:])), 'link: the phone gets the key, the database only its fingerprint')
ok(call('linkMake', H, key=K) == {'key': K} and rows(hook(), 'links') == 1 and call('me', H) == {'mail': True, **OUT, 'link': True}, 'link: asked again it is the same link, and this phone is still on its own')
e = [opened(G, x).get('error') for x in ('', 'ABC', K[:-1], K[:-1] + ('2' if K[-1] != '2' else '3'), K + 'A', None)] + [opened(G, 'O' * 26).get('error')]
ok(e == ['mylink'] * 7 and call('me', G)['on'] is False, 'link: anything that is not a whole, living key opens nothing')
ok(opened(G, K, look=True) == {'ok': True} and call('me', G)['on'] is False and opened(H, K, look=True)['here'] is True and rows(hook(), 'accounts', 'logins') == 0, 'link: a look changes nothing, and says when it is the same phone')
r = opened(G, ' ' + K.lower() + ' '); g = call('cases', G); st = hook()
ok(r['ok'] and r['on'] and r['phones'] == 2 and not r['named'] and [c['id'] for c in g['cases']] == [l1] and (mode != 'bg' or g['cases'][0]['job']['live']), 'link: it opens on a second phone, also while the answer is being made')
c = wait(G, l1); hook('?slow=300'); ok(c.get('analysis') and wait(H, l1).get('analysis') and st['DB']['cases'][0]['device'] == homeid and st['files'] == [hv] and st['DB']['accounts'] == [{'mail': 'link:' + homeid, 'owner': homeid, 'home': True}], 'link: nothing moves for it, and the answer comes to both')
ok(len(call('voiceUrls', G, paths=c['voices'])['urls']) == 1 and call('voiceUrls', W3, paths=c['voices'])['urls'] == {} and call('me', H) == {'mail': True, **OUT, 'on': True, 'phones': 2, 'link': True}, 'link: recordings play there too, nowhere else; and the first phone hears that there is a second')
call('start', G, case={'id': l1}, parts=['plan']); wait(G, l1); call('logAdd', G, caseId=l1, exId='e0', text='انجام شد'); gv = upload(G); l2 = new_id()
call('start', G, case={'id': l2, 'createdAt': 20, 'story': '', 'voices': [gv]}, parts=['analysis']); c = wait(G, l2); a = call('cases', H)['cases']
ok([x['id'] for x in a] == [l2, l1] and a[1]['logs']['e0'][0]['text'] == 'انجام شد' and a[1]['plan'] and gv.startswith(homeid + '/') and c['analysis'] and not c.get('deaf'), 'link: whatever is done or told on one of them is there on the other')
ok(opened(G, K).get('here') is True and call('me', G)['phones'] == 2 and rows(hook(), 'logins') == 1, 'link: opened once more it does no harm')
# a phone with something of its own
wv, w2 = upload(W3), upload(W3); l3 = new_id(); hook('?slow=1500' if mode == 'bg' else ''); call('start', W3, case={'id': l3, 'createdAt': 5, 'story': STORY + ' سه', 'voices': [wv]}, parts=['analysis'])
if mode == 'bg': ok(opened(W3, K)['error'] == 'wait' and opened(W3, K, look=True) == {'ok': True}, 'link: not while an answer of that phone itself is being made')
wait(W3, l3); hook('?slow=300'); r = opened(W3, K); st = hook(); ok(r['phones'] == 3 and r['from'] == wv.split('/')[0] and r['to'] == homeid and ids(H) == [l3, l2, l1] == ids(W3) and all(x['device'] == homeid for x in st['DB']['cases']) and all(f.startswith(homeid + '/') for f in st['files']), 'link: what a phone had joins the archive, with its recordings')
l4 = new_id(); call('start', W3, case={'id': l4, 'createdAt': 30, 'story': '', 'voices': [w2]}, parts=['analysis']); ok(not wait(W3, l4).get('deaf') and ids(G)[0] == l4, 'link: a recording from before it came in is still heard afterwards')
# another archive with a link of its own
O, O2 = tok(), tok(); lo = new_id(); call('start', O, case={'id': lo, 'createdAt': 7, 'story': STORY}, parts=['analysis']); wait(O, lo); KO = call('linkMake', O)['key']; opened(O2, KO)
ok(opened(G, KO)['error'] == 'on' and opened(G, KO, look=True)['error'] == 'on' and ids(G)[0] == l4, 'link: a phone is in one archive at a time')
# leaving, and the first phone leaving
call('mailOut', W3); ok(call('cases', W3)['cases'] == [] and call('me', W3)['on'] is False and call('me', H)['phones'] == 2 and len(ids(H)) == 4, 'link: a phone leaves, the archive stays'); opened(W3, K)
call('mailOut', H); ok(call('me', G)['phones'] == 2 and hook()['DB']['accounts'][0]['home'] is False and len(ids(G)) == 4, 'link: the phone where it began leaves, and everything is still there for the others')
ok(call('me', H)['phones'] == 3 and hook()['DB']['accounts'][0]['home'] is True, 'link: if it comes back with the same key after all, it is in again')
# putting the others out: from the first phone, and from another one
call('mailOut', H, others=True); st = hook(); ok([call('me', p)['on'] for p in (H, G, W3)] == [False] * 3 and len(ids(H)) == 4 and ids(G) == [] and opened(G, K)['error'] == 'mylink' and not [x for x in st['DB']['links'] if x['owner'] == homeid] and rows(st, 'links') == 1, 'link: the first phone puts all the others out, and the link is dead')
K2 = call('linkMake', H, key=K)['key']; ok(K2 != K, 'link: a dead one is not given again'); opened(G, K2); opened(W3, K2)
if mode == 'bg': hook('?slow=1500'); l5 = new_id(); call('start', H, case={'id': l5, 'createdAt': 1, 'story': STORY}, parts=['analysis']); ok(call('mailOut', G, others=True)['error'] == 'wait', 'link: not in the middle of an answer'); wait(H, l5); hook('?slow=300')
was = ids(H); r = call('mailOut', G, others=True); st = hook(); mine = [x for x in st['DB']['cases'] if x['id'] in was]
ok(r['ok'] and r['from'] == homeid and r['to'] != homeid and ids(G) == was and ids(H) == [] == ids(W3) and [call('me', p)['on'] for p in (H, G, W3)] == [False] * 3 and opened(H, K2)['error'] == 'mylink', 'link: another phone can do that as well: the archive is on it alone, even the first phone is out')
ok(all(x['device'] == r['to'] for x in mine) and len(st['files']) == 4 and all(f.startswith(r['to'] + '/') for f in st['files']) and len(call('voiceUrls', G, paths=[v for c in call('cases', G)['cases'] for v in c['voices']])['urls']) == 4, 'link: with all its recordings')
ok(ids(O2) == [lo] == ids(O), "link: and nobody else's archive notices")
# danger: no link is made, and one that is there does not open
KG = call('linkMake', G)['key']
for how, flag in (('risk', 'high'), ('flags', 'violence')):
    hook(f'?{how}={flag}'); D = tok(); cd = new_id(); call('start', D, case={'id': cd, 'createdAt': 7, 'story': STORY}, parts=['analysis']); wait(D, cd); hook('?risk=none&flags='); ok(call('linkMake', D)['error'] == 'nolink', 'link: none where somebody may be in danger: ' + flag)
D = tok(); cd = new_id(); call('start', D, case={'id': cd, 'createdAt': 7, 'story': STORY}, parts=['analysis']); wait(D, cd); KD = call('linkMake', D)['key']; hook('?flags=violence&risk=watch'); c2 = new_id(); call('start', D, case={'id': c2, 'createdAt': 8, 'story': STORY}, parts=['analysis']); wait(D, c2); hook('?flags=&risk=none')
ok(opened(tok(), KD)['error'] == 'mylink' and opened(tok(), KD, look=True)['error'] == 'mylink' and len(ids(D)) == 2 and opened(D, KD, look=True)['here'] and call('linkMake', D, key=KD)['error'] == 'nolink', 'link: a story of fear at home comes later: from then on the older link is dead too, except where the archive is open anyway')
D = tok(); call('request', D, form={'name': 'سارا', 'contact': '@sara', 'problem': 'ازش می‌ترسم.', 'hush': True}); D2 = tok(); call('request', D2, form={'name': 'سارا', 'contact': '@sara', 'problem': 'می‌خوام با درمانگر حرف بزنم.'})
ok(call('linkMake', D)['error'] == 'nolink' and call('linkMake', D2).get('key'), 'link: a form counts as well')
if mode == 'bg': hook('?slow=1500'); D = tok(); cd = new_id(); call('start', D, case={'id': cd, 'createdAt': 7, 'story': 'دیگه نمی‌خوام زنده باشم. همه‌چیز سخت شده.'}, parts=['analysis']); ok(call('linkMake', D)['error'] == 'nolink', 'link: nor while a story with clear words of danger is still being read'); wait(D, cd); hook('?slow=300')
# later an address comes to it: from a phone that came in by the link, and into an archive that is there already
opened(O2, KO); hook('?codeage=60000'); rv = upload(O2); r = call('mailOpen', O2, mail='nika@example.com', code=ask(O2, 'nika@example.com')); st = hook()
ok(net(r) == {'ok': True, 'fresh': True} and r['from'] == rv.split('/')[0] and rv.replace(r['from'], r['to']) in st['files'] and [call('me', p) for p in (O, O2)] == [{'mail': True, **OUT, 'on': True, 'named': True, 'phones': 2, 'link': True}] * 2 and ids(O) == [lo] == ids(O2) and call('mailCode', O, mail='nika@example.com')['error'] == 'on', 'link: it gets an address, and every phone stays in')
N = tok(); r = opened(N, KO); ok(r['named'] and r['phones'] == 3 and ids(N) == [lo], 'link: the link still opens it then')
S1, S2 = tok(), tok(); ls = new_id(); call('start', S1, case={'id': ls, 'createdAt': 9, 'story': STORY}, parts=['analysis']); wait(S1, ls); opened(S2, call('linkMake', S1)['key']); hook('?codeage=60000'); r = call('mailOpen', S1, mail='nika@example.com', code=ask(S1, 'nika@example.com'))
ok(net(r) == {'ok': True, 'fresh': False} and ids(S2) == [ls, lo] == ids(O) and call('me', S2)['phones'] == 5 and rows(hook(), 'accounts') == 1, 'link: two archives of one person become one, with every phone that was in them')
r = call('mailPart', N); ok(ids(N) == [ls, lo] and [ids(p) for p in (O, O2, S1, S2)] == [[]] * 4 and opened(O, KO)['error'] == 'mylink' and [x for x in hook()['DB']['links'] if x['owner'] in (r['from'], r['to'])] == [], 'link: when the archive leaves its address, its links go too')
# erasing, from a phone that came in by the link; and how many links there can be
KN = call('linkMake', N)['key']; E2 = tok(); opened(E2, KN); ok(call('wipe', E2) == {'ok': True} and ids(N) == [] and opened(tok(), KN)['error'] == 'mylink' and call('me', N) == {'mail': True, **OUT} and not [x for x in hook()['DB']['cases'] if x['id'] in (ls, lo)], 'link: erased from there it is gone everywhere')
hook('?newday=1'); keys = [KG] + [call('linkMake', G)['key'] for _ in range(11)]; live = [opened(G, k, look=True).get('here', False) for k in keys]; ok(live == [False] * 2 + [True] * 10, 'link: ten at the most, then the oldest one goes')
L = [call('linkMake', G).get('error') for _ in range(10)]; ok(L == [None] * 9 + ['limit'], 'link: twenty new ones a day')
hook('?reset=1&slow=500')

# 10. model and parameter fallbacks (last: they change what this server instance remembers)
time.sleep(4); hook('?model404=1'); F = tok(); cid8 = new_id()
call('start', F, case={'id': cid8, 'story': STORY}, parts=['analysis']); c8 = wait(F, cid8)
ok(c8.get('analysis') and hook()['LOG']['prompts'][-1]['model'] == 'claude-sonnet-5-5', 'falls back to the previous model if the new one is not found')
hook('?effort400=1'); cid9 = new_id()
call('start', F, case={'id': cid9, 'story': STORY}, parts=['analysis']); c9 = wait(F, cid9)
ok(c9.get('analysis') and hook()['LOG']['prompts'][-1]['effort'] == '', 'drops the effort setting if the API rejects it')

print('\n'.join(x for x in checks if not x.endswith(' -')))
print('FAILED' if any(x.startswith('FAIL') for x in checks) else 'ALL PASS')
