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
hook('?reset=1&risk=none&flags=&slow=300'); P1, P2, P3 = tok(), tok(), tok()
ok(call('me', P1) == {'mail': True, 'on': False, 'phones': 0, 'pay': None}, 'e-mail: a phone starts outside, and hears that codes can be sent')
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
ok(r == {'ok': True, 'fresh': True} and call('me', P1) == {'mail': True, 'on': True, 'phones': 1, 'pay': None} and call('mailOpen', P1, mail='ali123@example.com', code=cd2)['error'] == 'on', 'e-mail: the right code opens it (Persian digits too)')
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
ok(r == {'ok': True, 'fresh': False} and [c['id'] for c in call('cases', P2)['cases']] == [m2, m1] == [c['id'] for c in call('cases', P1)['cases']] and call('me', P1)['phones'] == 2 and len(call('cases', P2)['forms']) == 1, 'e-mail: a second phone opens the same archive, and what it had joins it')
m3 = new_id(); call('start', P2, case={'id': m3, 'createdAt': 30, 'story': '', 'voices': [u2]}, parts=['analysis']); c3 = wait(P2, m3)
ok(c3.get('analysis') and c3['voices'] == [own + '/' + u2.split('/')[1]] and not c3.get('deaf'), 'e-mail: a recording made before signing in is still heard afterwards')
ok(call('pairJoin', P2, code=pc3)['error'] == 'self', 'e-mail: one person on two phones is not a couple')
ok(call('mailCode', P2, mail='x@example.com')['error'] == 'on', 'e-mail: a phone is in one archive at a time')
# leaving
call('mailOut', P2); ok(call('cases', P2) == {'cases': [], 'forms': [], 'receipts': [], 'mail': True, 'on': False, 'phones': 0, 'pay': None} and len(call('cases', P1)['cases']) == 3 and call('voiceUrls', P2, paths=c3['voices'])['urls'] == {}, 'e-mail: a phone leaves; the archive stays, but not on that phone')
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
hook('?codeage=60000'); r = call('mailOpen', P2, mail='ali123@example.com', code=ask(P2, 'ali123@example.com')); ok(r == {'ok': True, 'fresh': True} and call('cases', P2)['cases'] == [], 'e-mail: the old address opens nothing of it any more'); call('wipe', P2)
r = call('mailOpen', P1, mail='new@example.com', code=ask(P1, 'new@example.com')); own = hook()['DB']['accounts'][0]['owner']; ok(r == {'ok': True, 'fresh': True} and [c['id'] for c in call('cases', P1)['cases']] == before, 'e-mail: it can be tied to another address')
# words that could put someone in danger do not come back to a phone
call('request', P1, form={'name': 'سارا', 'contact': '@sara', 'problem': 'ازش می‌ترسم.', 'want': 'آرین فروغمند', 'hush': True}); hook('?flags=violence&risk=watch'); m4 = new_id()
call('start', P1, case={'id': m4, 'createdAt': 40, 'story': STORY}, parts=['analysis']); wait(P1, m4); call('request', P1, form={'name': 'سارا', 'contact': '@sara', 'problem': 'همین ماجرا', 'caseId': m4}); hook('?flags=&risk=none')
F = call('cases', P1)['forms']; ok([set(f) for f in F[:2]] == [{'id', 'at', 'caseId', 'hush'}] * 2 and F[0]['caseId'] == m4 and 'name' in F[2] and hook()['DB']['requests'][-1]['hush'] is True, 'a form that speaks of fear at home comes back without its words')
# erasing, on every phone
hook('?newday=1')
cd = ask(P2, 'NEW@example.com'); call('mailOpen', P2, mail='new@example.com', code=cd); other = tok(); vo = upload(other); call('request', other, form={'name': 'رضا', 'contact': '@reza', 'problem': 'یه نفرِ دیگه', 'voices': [vo]})
ok(call('wipe', P2) == {'ok': True}, 'e-mail: erasing answers'); st = hook()
ok(rows(st, 'accounts', 'logins', 'codes', 'pairs') == 0 and [c['id'] for c in st['DB']['cases']] == [m6] and [x['name'] for x in st['DB']['requests']] == ['رضا'] and len(st['files']) == 3 and vo in st['files'] and call('me', P1)['on'] is False and call('cases', P1)['cases'] == [], 'e-mail: erased for every phone, and nothing of anyone else')
cd = ask(P1, 'new@example.com'); ok(call('mailOpen', P1, mail='new@example.com', code=cd) == {'ok': True, 'fresh': True} and call('cases', P1)['cases'] == [], 'e-mail: the same address can start again, from nothing')
# spellings, limits, and a mailbox that fails
G1, G2 = tok(), tok(); call('mailOpen', G1, mail='sara.k@gmail.com', code=ask(G1, 'sara.k@gmail.com')); r = call('mailOpen', G2, mail='sarak@gmail.com', code=ask(G2, 'Sara.K+az@googlemail.com')); ok(r == {'ok': True, 'fresh': False}, 'e-mail: the spellings of one Gmail box are one address')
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

# 11. payment: two regions, two gateways, a price for each part, less for all three (his wish, 28 Dec 2026)
ALL3 = ['analysis', 'consult', 'plan']; hook('?slow=300&newday=1'); T = tok(); ct = new_id(); body = {'id': ct, 'createdAt': 5, 'story': STORY, 'risk': 'none'}
r = call('order', T, parts=ALL3, region='ir', case=body, seen=1)
ok(call('me', T)['pay'] is None and r.get('error') is None and r['case']['id'] == ct and not hook()['DB']['orders'], 'no prices yet: everything is free, and nothing of payment is said'); wait(T, ct)
hook('?prices=one'); ok(call('me', T)['pay'] is None, 'one gateway is not enough: still free')
hook('?prices=on'); T = tok(); ct = new_id(); body['id'] = ct; pay = call('me', T)['pay']
ok(pay['ir'] == {'analysis': 111000, 'consult': 222000, 'plan': 333000, 'all': 555000} and pay['world']['plan'] == 3350, 'with prices and both keys the page hears the prices')
n = len(hook()['LOG']['prompts']); r = call('start', T, parts=ALL3, case=body)
ok(r == {'http': 402, 'error': 'unpaid'} and not any(c['id'] == ct for c in hook()['DB']['cases']) and len(hook()['LOG']['prompts']) == n, 'nothing is made before it is paid')
bad = [call('order', T, parts=ALL3, region=g, case=body, seen=s).get('error') for g, s in (('', 555000), ('mars', 555000), ('ir', 666000), ('ir', None), ('world', 555000))]
ok(bad == ['region', 'region', 'price', 'price', 'price'] and call('order', T, parts=[], region='ir', case=body, seen=1)['error'] == 'part' and call('order', T, parts=ALL3, region='ir', case={'id': ct, 'story': 'کوتاه'}, seen=555000)['error'] == 'short' and not hook()['DB']['orders'], 'no order without a region, a story and the price that is valid now')
r = call('order', T, parts=ALL3, region='ir', case=body, seen=555000); h = hook(); o = h['DB']['orders'][-1]; g = h['LOG']['gate'][-1]
ok(r['url'] == 'https://payment.zarinpal.com/pg/StartPay/' + o['ref'] and r['order'] == o['id'] and o['status'] == 'new' and o['amount'] == 555000 and o['region'] == 'ir', 'all three together: the lower price, and off to Zarinpal')
ok(g['what'] == 'request' and g['amount'] == 5550000 and g['callback_url'] == 'http://localhost:8080/?pay=' + o['id'] and re.fullmatch(r'AZNO [0-9A-F]{8}', g['description']) and g['metadata'] == {'auto_verify': False} and set(g) == {'to', 'what', 'merchant_id', 'amount', 'callback_url', 'description', 'metadata'}, 'the gateway hears an amount in rial, a number and where to come back to; nothing of the story')
ok(set(o) == {'id', 'device', 'case_id', 'parts', 'region', 'amount', 'gate', 'ref', 'status', 'receipt', 'created_at', 'paid_at'} and next(c for c in h['DB']['cases'] if c['id'] == ct)['data']['job'] is None and call('cases', T)['cases'] == [] and len(h['LOG']['prompts']) == n, 'the story waits; nothing is made yet, and the archive does not show it')
hook('?caseage=9000000'); call('cases', T); ok(any(c['id'] == ct for c in hook()['DB']['cases']), 'a story that waits for its payment is not tidied away')
r = call('paid', T, order=o['id']); ok(r['state'] == 'open' and not r['case'].get('job') and [x['what'] for x in hook()['LOG']['gate'][-1:]] == ['inquiry'], 'not paid yet: the gateway says so; asking leaves the payment alone')
ok([call('paid', T, order=x).get('error') for x in ('', 'nope', str(uuid.uuid4()))] == ['order'] * 3, 'an order nobody knows')
hook('?pay=' + o['ref']); r = call('paid', T, order=o['id']); c = wait(T, ct); r2 = call('paid', T, order=o['id']); h = hook(); o = next(x for x in h['DB']['orders'] if x['id'] == o['id']); L = h['LOG']['gate'][-1]
ok(r['state'] == 'paid' and r['parts'] == ALL3 and r['case']['job']['state'] in ('run', 'done') and all(c.get(p) for p in ALL3), 'paid: the work starts, and all three are made')
ok(o['status'] == 'paid' and o['receipt'].startswith('2010000') and o['paid_at'] and h['TILL'][o['ref']]['status'] == 'VERIFIED' and h['TILL'][o['ref']]['verified'] == 1 and L['what'] == 'verify' and L['amount'] == 5550000 and '5995' not in json.dumps(h['DB']), 'confirmed once with the amount of the order; the receipt number is kept, the card is not')
ok(r2['state'] == 'paid' and [p['kind'] for p in h['LOG']['prompts'][n:]].count('analysis') == 1, 'asking again makes nothing twice')
j = call('cases', T); ok([(x['cid'], x['amount'], x['region'], x['receipt']) for x in j['receipts']] == [(ct, 555000, 'ir', o['receipt'])] and 'due' not in j['cases'][0] and call('start', T, parts=ALL3, case={'id': ct})['case']['id'] == ct, 'the archive has the receipt')
S2 = tok(); ok([call(a, S2, parts=ALL3, region='ir', seen=555000, case={'id': ct, 'story': STORY + ' نه'}).get('error') for a in ('order', 'start', 'care')] == ['case'] * 3 and next(c for c in hook()['DB']['cases'] if c['id'] == ct)['data']['story'] == STORY, 'nobody can write over a story that is not theirs')
# one part after the other: the price of the part, and only what is not there yet
U = tok(); cu = new_id(); ub = {'id': cu, 'story': STORY}
r = call('order', U, parts=['analysis'], region='world', case=ub, seen=1100); h = hook(); g = h['LOG']['gate'][-1]; o = h['DB']['orders'][-1]
ok(r['url'] == 'https://www.mollie.com/checkout/select-method/' + o['ref'] and g['to'] == 'mollie' and g['amount'] == {'currency': 'EUR', 'value': '11.00'} and g['metadata'] == {'order': o['id']} and g['redirectUrl'].endswith('/?pay=' + o['id']) and 'webhookUrl' not in g, 'outside Iran: Mollie, in euro')
def mollie_calls(ref):
    q = urllib.request.Request(API, data=('id=' + ref).encode(), headers={'content-type': 'application/x-www-form-urlencoded'}); return urllib.request.urlopen(q, timeout=60).status
hook('?pay=' + o['ref'] + '&cheat=' + o['ref']); mollie_calls(o['ref']); ok(hook()['DB']['orders'][-1]['status'] == 'new', 'paid, but another amount than the order: not taken')
U = tok(); cu = new_id(); ub['id'] = cu; r = call('order', U, parts=['analysis'], region='world', case=ub, seen=1100); o = hook()['DB']['orders'][-1]
ok(mollie_calls('tr_nobodyknows') == 200 and mollie_calls(o['ref']) == 200 and hook()['DB']['orders'][-1]['status'] == 'new', 'a call from Mollie is only a hint: it is asked, and says open')
n = len(hook()['LOG']['prompts']); hook('?pay=' + o['ref']); mollie_calls(o['ref']); c = wait(U, cu); o = hook()['DB']['orders'][-1]
ok(c.get('analysis') and o['status'] == 'paid' and o['receipt'] == o['id'].replace('-', '')[:8].upper(), 'they paid and never came back: Mollie says so, and the result is there')
ok(call('start', U, parts=['plan'], case={'id': cu}).get('error') == 'unpaid', 'the next part costs its own price')
r = call('order', U, parts=['analysis', 'plan'], region='world', case={'id': cu}, seen=3350); o = hook()['DB']['orders'][-1]
ok(o['parts'] == ['plan'] and o['amount'] == 3350, 'only what is not there yet is paid for')
hook('?nopay=' + o['ref']); r = call('paid', U, order=o['id']); k = len(hook()['LOG']['gate']); r2 = call('paid', U, order=o['id'])
ok(r['state'] == r2['state'] == 'dead' and len(hook()['LOG']['gate']) == k and not call('cases', U)['cases'][0].get('due'), 'given up at the gateway: nothing is owed, nothing is started')
J2 = tok(); cj = new_id(); call('order', J2, parts=['analysis'], region='ir', case={'id': cj, 'story': STORY}, seen=111000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref'] + '&thin=1'); call('paid', J2, order=o['id']); wait(J2, cj); hook('?thin=&nojob=' + cj)
r = call('paid', J2, order=o['id']); ok(r['state'] == 'paid' and r['case'].get('job') and wait(J2, cj).get('analysis'), 'it was heard elsewhere, and the work never began: it is seen to')
# paid, but we never heard of it; and another browser
r = call('order', U, parts=['plan'], region='ir', case={'id': cu}, seen=333000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref']); X2 = tok(); r = call('paid', X2, order=o['id'])
ok(r == {'state': 'paid', 'other': True} and wait(U, cu).get('plan'), 'back in another browser: it only says that it is paid, and the result is made where they told it')
r = call('order', U, parts=['consult'], region='ir', case={'id': cu}, seen=222000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref']); k = len(hook()['DB']['orders'])
r = call('order', U, parts=['consult'], region='ir', case={'id': cu}, seen=222000); ok('url' not in r and len(hook()['DB']['orders']) == k and wait(U, cu).get('consult'), 'they pay, the line breaks, they press again: nobody pays twice')
if mode == 'bg':
    V = tok(); cv = new_id(); call('order', V, parts=['analysis'], region='ir', case={'id': cv, 'story': STORY}, seen=111000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref']); call('cases', V); time.sleep(.6)
    ok(wait(V, cv).get('analysis'), 'opening the site later is enough to find out')
# paid, but the story was too short: more words, no second payment
hook('?thin=1'); W = tok(); cw = new_id(); call('order', W, parts=ALL3, region='ir', case={'id': cw, 'story': 'سلام این یه تسته فقط'}, seen=555000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref']); call('paid', W, order=o['id']); c = wait(W, cw); j = call('cases', W)
ok(c['job']['code'] == 'thin' and sorted(j['cases'][0]['due']) == ALL3, 'paid and nothing made: the archive keeps it as owed')
hook('?thin='); r = call('start', W, parts=ALL3, case={'id': cw, 'story': STORY}); c = wait(W, cw); ok(all(c.get(p) for p in ALL3) and c['story'] == STORY and not call('cases', W)['cases'][0].get('due') and len([x for x in hook()['DB']['orders'] if x['case_id'] == cw]) == 1, 'with a few words more it goes on, without paying again')
ok(call('start', W, parts=ALL3, case={'id': cw, 'story': STORY + ' و باز هم'})['case']['story'] == STORY, 'a story that has led to something stays as it was told')
# danger: nobody is asked for money
def danger(t): d = tok(); i = new_id(); r = call('start', d, parts=['analysis'], case={'id': i, 'story': t}); return r.get('error') or ('ok' if wait(d, i).get('analysis') else 'no')
ok([danger(x) for x in ('دیگه نمی‌کشم، گاهی به خودکشی فکر می‌کنم.', 'از واکنشش می‌ترسم، دیشب هم دست بلند کرد.', 'با خواهر بزرگم سرِ ارث دعوام شده و قهریم.')] == ['ok', 'ok', 'unpaid'], 'words of danger: free, at once; «خواهر بزرگم» is none')
Y = tok(); cy = new_id(); vy = upload(Y); s = len(hook()['LOG']['stt']); yb = {'id': cy, 'story': '', 'voices': [vy]}
n = len(hook()['LOG']['prompts']); r1, r2 = call('care', Y, case=yb), call('care', Y, case=yb); L = hook()['LOG']; cp = L['prompts'][n:]
ok(r1 == r2 == {'care': False} and len(L['stt']) == s + 1 and [p['kind'] for p in cp] == ['care'] and HEARD in cp[0]['user'] and cp[0]['model'] == 'claude-haiku-5-5' and 'care' not in json.dumps(call('order', Y, parts=['analysis'], region='ir', case=yb, seen=1)), 'a voice is heard and read before anybody pays, once; the phone hears nothing of its text')
call('order', Y, parts=['analysis'], region='ir', case=yb, seen=111000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref']); call('paid', Y, order=o['id']); c = wait(Y, cy); ok(c.get('analysis') and len(hook()['LOG']['stt']) == s + 1, 'and not a second time afterwards')
hook('?says=' + urllib.parse.quote('دیگه نمی‌خوام زنده باشم')); Y = tok(); cy = new_id(); yb = {'id': cy, 'story': '', 'voices': [upload(Y)]}; k = len(hook()['DB']['orders']); r = call('care', Y, case=yb); r2 = call('order', Y, parts=['analysis'], region='ir', case=yb, seen=111000)
ok(r == {'care': True} and 'url' not in r2 and len(hook()['DB']['orders']) == k and wait(Y, cy).get('analysis'), 'somebody says it aloud: the page is told, and asks for no money'); hook('?says=')
def reads(flag, text): d = tok(); i = new_id(); hook('?care=' + flag); b = {'id': i, 'story': text}; r = call('care', d, case=b); o = call('order', d, parts=['analysis'], region='ir', case=b, seen=111000); return r.get('care'), 'url' in o
ok([reads('1', 'این روزها همش فکر می‌کنم کاش صبح دیگه چشمام باز نشه.'), reads('', STORY), reads('fail', STORY)] == [(True, False), (False, True), (False, True)], 'said in other words: the quick model reads it, and there is no bill; if it cannot answer, the known words decide')
import threading
D3 = tok(); b3 = {'id': new_id(), 'story': 'این روزها همش فکر می‌کنم کاش صبح دیگه چشمام باز نشه.'}; hook('?care=slow'); th = threading.Thread(target=lambda: call('care', D3, case=b3)); th.start(); time.sleep(.4); r = call('order', D3, parts=['analysis'], region='ir', case=b3, seen=111000); th.join(); hook('?care=')
ok('url' not in r and r['case']['id'] == b3['id'], 'whoever presses at once waits the moment until it has been read')
# a full day, a gateway that is down, and too many orders
hook('?fullday=1'); Z = tok(); cz = new_id(); zb = {'id': cz, 'story': STORY}; call('order', Z, parts=['analysis'], region='ir', case=zb, seen=111000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref']); call('paid', Z, order=o['id'])
ok(wait(Z, cz).get('analysis') and danger('گاهی به خودکشی فکر می‌کنم.') == 'full', 'what has been paid for is made on a full day too'); hook('?newday=1')
k = len(hook()['DB']['orders']); res = []
for g in ('down', 'refuse'): hook('?gate=' + g); res += [call('order', Z, parts=['plan'], region=w, case={'id': cz}, seen=v).get('error') for w, v in (('ir', 333000), ('world', 3350))]
hook('?gate=ok'); ok(res == ['gate'] * 4 and len(hook()['DB']['orders']) == k, 'a gateway that does not answer or says no: no order, and the page says so')
r = [call('order', Z, parts=['plan'], region='ir', case={'id': cz}, seen=333000).get('error') for _ in range(30)]; ok(r.count(None) == 26 and r[-1] == 'limit', 'thirty orders a day for a phone')
# partners
A2, B2 = tok(), tok(); ca = new_id(); call('order', A2, parts=['analysis'], region='ir', case={'id': ca, 'story': STORY}, seen=111000); o = hook()['DB']['orders'][-1]; hook('?pay=' + o['ref']); call('paid', A2, order=o['id']); wait(A2, ca)
pc = call('pairCreate', A2, caseId=ca)['case']['pair']['code']; cb = new_id(); r = call('order', B2, parts=['analysis'], region='world', case={'id': cb, 'story': STORY}, pairCode=pc, seen=1100); o = hook()['DB']['orders'][-1]
ok(next(c for c in hook()['DB']['cases'] if c['id'] == cb)['data']['pair'] == {'code': pc, 'role': 'b'} and call('pairCheck', A2)['ready'] == [], 'a partner pays for what they choose')
hook('?pay=' + o['ref']); call('paid', B2, order=o['id']); c = wait(B2, cb); time.sleep(.3); ok(c['couple'] and call('pairCheck', A2)['ready'] == [ca] and call('pairImport', A2, caseId=ca)['case'].get('analysis'), 'and the first partner gets the joint result without paying')
# erased; the page of the owner
k = [x for x in hook()['DB']['orders'] if x['case_id'] == cz]; hook('?pay=' + k[-1]['ref']); call('wipe', Z); left = [x for x in hook()['DB']['orders'] if x['id'] in [y['id'] for y in k]]
ok(len(left) == len(k) and all(x['device'] == '' and x['case_id'] is None for x in left) and STORY not in json.dumps(left, ensure_ascii=False), 'erasing takes the person and the story out of a payment')
r = call('paid', Z, order=k[-1]['id']); ok(r == {'state': 'paid', 'other': True}, 'paid in the same moment: it is seen, and nothing breaks')
L = call('adminList', '', key='test-admin')['orders']; st = {x['tag']: x['state'] for x in L}
ok(L and all(set(x) == {'tag', 'at', 'parts', 'region', 'amount', 'gate', 'receipt', 'state'} for x in L) and st[k[-1]['id'].replace('-', '')[:8].upper()] == 'gone' and 'done' in st.values() and call('adminList', '', key='wrong').get('error') == 'admin', 'the owner sees the payments and whether the results are there')
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); two = [[l for l in open(os.path.join(root, f), encoding='utf-8').read().split('\n') if re.match(r'const (RISKY|WORRY) = ', l)] for f in ('index.html', 'src/api.ts')]
ok(len(two[0]) == 2 and two[0] == two[1], 'the words of danger are the same on the page and on the server')
hook('?prices=&newday=1'); ok(call('me', tok())['pay'] is None, 'taking the prices away makes it free again')

# 10. model and parameter fallbacks (last: they change what this server instance remembers)
time.sleep(4); hook('?model404=1'); F = tok(); cid8 = new_id()
call('start', F, case={'id': cid8, 'story': STORY}, parts=['analysis']); c8 = wait(F, cid8)
ok(c8.get('analysis') and hook()['LOG']['prompts'][-1]['model'] == 'claude-sonnet-5-5', 'falls back to the previous model if the new one is not found')
hook('?effort400=1'); cid9 = new_id()
call('start', F, case={'id': cid9, 'story': STORY}, parts=['analysis']); c9 = wait(F, cid9)
ok(c9.get('analysis') and hook()['LOG']['prompts'][-1]['effort'] == '', 'drops the effort setting if the API rejects it')

print('\n'.join(x for x in checks if not x.endswith(' -')))
print('FAILED' if any(x.startswith('FAIL') for x in checks) else 'ALL PASS')
