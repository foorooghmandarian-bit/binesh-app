# Server tests: the real function against a fake database, fake Claude and fake speech-to-text.
# Run tests/serve.sh first (in "bg" or "inline" mode), then: python3 tests/api_test.py bg|inline
import json, os, subprocess, sys, time, uuid, urllib.request, secrets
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
def call(action, tok, **body):
    req = urllib.request.Request(API, data=json.dumps({'action': action, 'token': tok, **body}).encode(), headers={'content-type': 'application/json', 'x-forwarded-for': '203.0.113.7'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {'http': e.code, **json.loads(e.read() or b'{}')}
def upload(tok):
    b = '----x' + uuid.uuid4().hex
    data = (f'--{b}\r\nContent-Disposition: form-data; name="token"\r\n\r\n{tok}\r\n--{b}\r\nContent-Disposition: form-data; name="file"; filename="v.webm"\r\nContent-Type: audio/webm\r\n\r\n').encode() + open('/tmp/t.webm', 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    req = urllib.request.Request(API, data=data, headers={'content-type': 'multipart/form-data; boundary=' + b})
    return json.loads(urllib.request.urlopen(req).read())['path']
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
rs = c['analysis']['research']
ok([x['id'] for x in rs] == ['startup', 'demand'] and rs[0]['name'] == 'Carrère & Gottman' and rs[0]['year'] == '1999' and rs[0]['term'] == 'Harsh start-up' and rs[1]['name'] == 'Christensen & Heavey', 'analysis citations filled from the library; unknown id dropped')
ex = c['plan']['exercises']
ok(ex[0]['src'] == {'id': 'startup', 'name': 'Carrère & Gottman', 'year': '1999', 'term': 'Harsh start-up'} and ex[0]['ifthen'].startswith('اگه'), 'exercise carries its research source and an if-then line')
ok(ex[1]['title'] == 'وقفه‌ی بیست‌دقیقه‌ای' and ex[1]['src']['name'] == 'Levenson & Gottman' and ex[1]['caution'], 'missing title/source fall back to the technique card')
ok([e['tech'] for e in ex] == ['soft_startup', 'time_out', 'name_it', 'if_then'], 'every exercise is one of the library: the one the model made up is thrown away')
EV = {x['id']: x.get('ev') for x in LIBRARY['exercises']}
ok(all(e['ev'] == EV[e['tech']] for e in ex) and ex[0]['ev']['w'] == 67 and ex[0]['ev']['b'] == 50 and ex[0]['ev']['who'] == 'Hawkins et al.' and ex[0]['ev']['doi'] == '10.1037/a0012584', 'each exercise carries the success rate and study of the library')
ok(ex[3]['ev']['w'] == [61, 75] and not any(x in json.dumps(c, ensure_ascii=False) for x in ['۹۹٪', '۹۸٪', 'عددِ ساختگی']), 'a success rate written by the model never gets through')
ok(ex[2]['title'] == 'اسم گذاشتن روی احساس', 'an exercise keeps the name it has in the library')
ok('none' in ex[2]['ev'] and 'w' not in ex[2]['ev'], 'an exercise without a study says so instead of showing a number')
ok(c['analysis']['first'] == {'id': 'soft_startup', 'name': 'شروعِ نرم', 'ev': EV['soft_startup']} and c['consult']['first']['ev'] == EV['worry_time'], 'the first step of the analysis and the small step of the possibilities carry theirs too')
co = c['consult']
ok(co['options'][2]['ev']['w'] == 70 and co['options'][2]['ev']['who'] == 'Lebow et al.' and 'from' not in co['options'][2] and co['options'][0]['ev'] == EV['soft_startup'] and co['options'][0]['from'] == 'شروعِ نرم' and 'none' in co['options'][1]['ev'], 'a path is rated by its own research card, or by the exercise it consists of, or not at all')
ok(co['options'][0]['src']['name'] == 'Rusbult' and co['options'][1]['src'] is None and co['research'][0]['name'] == 'Samuelson & Zeckhauser', 'possibilities cite the library; made-up id becomes no citation')
L = hook()['LOG']
kinds = [p['kind'] for p in L['prompts']]
ok(len(L['stt']) == 1 and kinds.count('fx') == 1 and sorted(kinds[1:]) == ['analysis', 'consult', 'plan'], 'voice heard once, understood once, then three writes')
fxp = L['prompts'][0]
ok(fxp['model'] == 'claude-sonnet-5-6' and fxp['effort'] == 'medium' and fxp['version'] == '2026-10-21' and 'clinical reasoning step' in fxp['system'], 'understand step: model, effort and version as designed')
ok('<library_index>' in fxp['user'] and 'startup | Harsh start-up (Carrère & Gottman, 1999) | fits when:' in fxp['user'] and '\nask |' not in fxp['user'] and HEARD in fxp['user'], 'understand step sees the voice text and the library index')
wp = {p['kind']: p for p in L['prompts'][1:]}
ok(all(p['effort'] == 'low' and 'You write for' in p['system'] for p in wp.values()), 'write steps use the writing rules')
ok(all(x in wp['plan']['user'] for x in ['<formulation>', '[startup] Harsh start-up', '[flooding]', '[demand]', '[soft_startup] «شروعِ نرم»', '[time_out]', '[cycle_map]', '[if_then]', '[track]', 'Fits here because: opens with complaints']) and '[bogus]' not in wp['plan']['user'], 'plan prompt: formulation + chosen research + their techniques')
tcards = ''.join(p['user'].split('<technique_cards>')[1].split('</technique_cards>')[0] for p in wp.values())
ok('evidence: tested itself' in tcards and 'evidence: tested as part of a programme' in tcards and 'evidence: no outcome figure yet' in tcards and not any(x in tcards for x in ['٪', 'Hawkins', 'doi', '19,951', '۵۰']), 'the model learns how strong the evidence is, never the number')
ok('[forecast]' in wp['consult']['user'] and '[regret_lens]' in wp['consult']['user'] and '[statusquo]' in wp['consult']['user'], 'possibilities prompt adds the decision research')
ok('"at"' not in wp['analysis']['user'].split('<formulation>')[1].split('</formulation>')[0] and '"cycle"' in wp['analysis']['user'], 'formulation passed on without internals')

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
ok([e['title'] for e in c4['plan']['exercises']] == ['نفسِ آروم', 'برگشتن به اینجا', 'کمک خواستنِ مشخص'], 'high risk: exercises that were not offered are dropped even if the model writes them')

ok(all('ev' not in e for e in c4['plan']['exercises']), 'high risk: settling steps are not rated')

# 4b. fear or violence at home: quiet safety instead of couple work, and no partner code
hook('?risk=watch&flags=violence'); V = tok(); cv = new_id()
call('start', V, case={'id': cv, 'story': STORY}, parts=['analysis', 'plan', 'consult']); c = wait(V, cv)
P = {p['kind']: p['user'] for p in hook()['LOG']['prompts'][-4:]}
tc = P['plan'].split('<technique_cards>')[1]; rc = P['plan'].split('<research_cards>')[1].split('</research_cards>')[0]
ok('[quiet_safety]' in tc and not any(x in tc for x in ['[soft_startup]', '[cycle_map]', '[after_fight]', '[if_then]', '[time_out]']), 'violence: only safety and settling techniques are offered')
ok('[safety]' in rc and '[startup]' not in rc and '[demand]' not in rc and '[levitt]' not in P['consult'].split('<research_cards>')[1], 'violence: not explained as a dance between two people, no push to decide')
ok([e['title'] for e in c['plan']['exercises']][0] == 'نقشه‌ی امنیتِ بی‌سروصدا' and all(e['title'] not in ('نباید دیده بشه', 'ساخته‌ی خودش') for e in c['plan']['exercises']), 'violence: anything else is dropped from the plan')
ok('"ev"' not in json.dumps(c) and 'first' not in c['analysis'] and 'first' not in c['consult'], 'violence: nothing is rated')
ok(c.get('quiet') is True and c['level'] == 'therapy' and 'fx' not in c and 'flags' not in json.dumps(c), 'violence: the phone is told to be quiet, not why')
ok(call('pairCreate', V, caseId=cv).get('error') == 'case', 'violence: no code for the partner')
hook('?risk=none&flags=eating'); W = tok(); cw = new_id()
call('start', W, case={'id': cw, 'story': STORY}, parts=['plan']); wait(W, cw)
tc = hook()['LOG']['prompts'][-1]['user'].split('<technique_cards>')[1]
ok('[if_then]' in tc and '[track]' not in tc and '[soft_startup]' in tc, 'a flag removes the techniques that could harm (no daily tracking with eating problems)')
hook('?flags=')

# 5. therapy form linked to a case; what the admin sees
u = call('voiceUrls', A, paths=[path, 'someone/else.webm']); u2 = call('voiceUrls', tok(), paths=[path])
ok(list(u['urls']) == [path] and u['urls'][path].startswith('data:audio/webm') and u2['urls'] == {}, 'a person can hear their own recordings again, and nobody else can')
rq = call('request', A, form={'type': 'درمان', 'name': 'تست', 'contact': '@t', 'problem': '', 'times': 'عصر', 'voices': [], 'caseId': cid})
ad = call('adminList', None, key='test-admin')['requests']
ok(rq.get('ok') and len(ad) == 1 and len(ad[0]['audio']) == 1 and ad[0]['level'] == 'guided' and 'دیر اومدن' in ad[0]['context'] and HEARD in ad[0]['heard'] and ad[0]['risk'] == 'none', 'admin sees the case gist, level, the voice and its text')
call('request', B, form={'type': 'درمان', 'name': 'ب', 'contact': '@b', 'problem': STORY, 'caseId': cid4})
ad = call('adminList', None, key='test-admin')['requests']
ok(ad[0]['risk'] == 'high' and ad[0]['flags'] == ['self_harm'], 'urgent forms are flagged for the admin')
ok(call('adminList', None, key='nope').get('error') == 'admin', 'admin needs the key')

# 6. couple
pc = call('pairCreate', A, caseId=cid2)['case']['pair']['code']
C = tok(); cid5 = new_id()
ok(call('pairJoin', C, code=pc.lower().replace('-', ' '))['code'] == pc, 'partner code accepted when typed loosely')
call('start', C, case={'id': cid5, 'story': 'سرِ کار جلسه طول کشید و گوشیم شارژ نداشت. وقتی رسیدم داد زد.'}, parts=['analysis', 'consult'], pairCode=pc); c5 = wait(C, cid5)
L = hook()['LOG']; cp = [p for p in L['prompts'] if 'This is a couple' in p['user']]
ok(c5['couple'] and c5.get('analysis') and c5.get('consult') and len(cp) == 3 and all('گوشیم شارژ نداشت' in p['user'] and 'با گله شروع می‌کنم' in p['user'] for p in cp), "joint formulation and writes read both partners' words")
ready = call('pairCheck', A)['ready']
imp = call('pairImport', A, caseId=cid2)
ok(ready == [cid2] and imp['case']['couple'] and imp['case'].get('analysis') and imp['case'].get('consult') and 'fx' not in imp['case'] and imp['base']['pair']['done'], 'first partner receives the joint result')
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

# 9. limits
E = tok(); res = []
for i in range(7):
    res.append(call('start', E, case={'id': new_id(), 'story': STORY}, parts=['analysis', 'plan', 'consult']))
    time.sleep(0.05)
ok([('error' in x) for x in res] == [False] * 6 + [True] and res[6]['error'] == 'limit', 'per-device daily limit holds (18 parts)')

# 10. model and parameter fallbacks (last: they change what this server instance remembers)
time.sleep(4); hook('?model404=1'); F = tok(); cid8 = new_id()
call('start', F, case={'id': cid8, 'story': STORY}, parts=['analysis']); c8 = wait(F, cid8)
ok(c8.get('analysis') and hook()['LOG']['prompts'][-1]['model'] == 'claude-sonnet-5-5', 'falls back to the previous model if the new one is not found')
hook('?effort400=1'); cid9 = new_id()
call('start', F, case={'id': cid9, 'story': STORY}, parts=['analysis']); c9 = wait(F, cid9)
ok(c9.get('analysis') and hook()['LOG']['prompts'][-1]['effort'] == '', 'drops the effort setting if the API rejects it')

print('\n'.join(x for x in checks if not x.endswith(' -')))
print('FAILED' if any(x.startswith('FAIL') for x in checks) else 'ALL PASS')
