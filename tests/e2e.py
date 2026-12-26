# Browser tests: the real page (served from the repo) with a fake microphone, against tests/serve.sh.
# Run tests/serve.sh bg first, then: python3 tests/e2e.py    (SHOTS=/some/dir keeps screenshots)
import json, os, re, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = 'http://localhost:8080/'
SH = os.environ.get('SHOTS', '')
TEST_CONFIG = "window.BINESH = { api: 'http://localhost:8000', key: 'sb_publishable_test' };"
HEARD = 'دیشب دوباره سرِ دیر اومدن دعوامون شد'
STORY_B = 'سرِ کار جلسه طول کشید و گوشیم شارژ نداشت. وقتی رسیدم قبل از سلام شروع کرد به داد زدن. حس کردم هرچی بگم فایده نداره، پس رفتم تو اتاق.'
STORY_C = 'چند ماهه شب‌ها خوابم نمی‌بره و صبح‌ها با دلشوره بیدار میشم. دیگه حوصله‌ی کار هم ندارم.'
errors, checks = [], []

def hook(q=''):
    return json.loads(urllib.request.urlopen('http://localhost:8001/' + q).read())
def ok(cond, label):
    checks.append(('PASS' if cond else 'FAIL') + ' ' + label)
    if not cond: print('FAIL', label, file=sys.stderr)
def new_page(browser, tag):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='fa-IR')
    ctx.grant_permissions(['microphone'], origin='http://localhost:8080')
    ctx.route('**/config.js', lambda route: route.fulfill(content_type='application/javascript', body=TEST_CONFIG))
    page = ctx.new_page()
    page.on('console', lambda m: m.type == 'error' and not re.search(r'status of (401|404|422|429|503)', m.text) and errors.append(tag + ': ' + m.text))
    page.on('pageerror', lambda e: errors.append(tag + ' uncaught: ' + str(e)))
    page.goto(BASE); page.wait_for_load_state('networkidle')
    return ctx, page
def shot(page, name, full=False):
    if SH: page.wait_for_timeout(250); page.screenshot(path=f'{SH}/{name}.png', full_page=full)
def record(page, mic_sel, ms):
    page.click(mic_sel)
    page.wait_for_selector('#recBar:not([hidden]):not(.up)', timeout=8000)
    page.wait_for_timeout(ms); page.click('#recDone')
def body_text(page): return page.evaluate('document.body.innerText')

hook('?reset=1&slow=900&risk=none&thin=&stt=ok&claude=ok')
with sync_playwright() as p:
    browser = p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'])

    # ---- A: voice only; analysis + solution + therapy together
    ctxA, A = new_page(browser, 'A')
    ok(A.evaluate("fetch('manifest.webmanifest').then(r=>r.json()).then(m=>m.icons.length)") == 3 and A.evaluate("fetch('icons/og.jpg').then(r=>r.status)") == 200, 'app manifest, icons and preview image are served')
    A.wait_for_timeout(900)
    ok(A.evaluate("""(() => { const b = document.querySelector('#iris').getBoundingClientRect(), m = document.querySelector('#v-home .mic').getBoundingClientRect();
      const d = document.querySelector('#iris').getContext('2d').getImageData(0, 0, 720, 720).data; let ink = 0; for (let i = 3; i < d.length; i += 400) if (d[i]) ink++;
      return ink > 200 && Math.hypot(b.x + b.width / 2 - m.x - m.width / 2, b.y + b.height / 2 - m.y - m.height / 2) < 4 && Math.abs(b.width * .2 - m.width) < m.width * .15; })()"""), 'the iris is drawn and sits exactly around the microphone')
    A.click('#v-home .mic'); A.wait_for_selector('#consent:not([hidden])')
    consent = A.inner_text('#consent')
    ok('۱۸ سال' in consent, 'consent names the 18+ rule')
    ok('هوش مصنوعی' in consent and not re.search('ElevenLabs|Claude|اروپا', consent) and 'آقای فروغمند' in consent, 'consent says that AI processes what they say, without naming the services')
    A.click('#consentYes')
    A.wait_for_selector('#recBar:not([hidden]):not(.up)', timeout=8000); A.wait_for_timeout(2200); A.click('#recDone')
    A.wait_for_selector('[data-clips="story"] .cst:text("ذخیره شد")', timeout=15000)
    A.click('#s1next'); A.wait_for_selector('.step[data-step="2"]:not([hidden])')
    A.click('[data-pick="analysis"]'); A.click('[data-pick="plan"]'); A.click('[data-pick="therapy"]')
    A.fill('#pName', 'آرین تست'); A.fill('#pContact', '@test_user'); A.fill('#pTimes', 'عصرها')
    hook('?slow=3000')
    A.click('#s2next')
    A.wait_for_selector('#busy:not([hidden])', timeout=5000)
    A.wait_for_selector('#busySteps li[data-s="think"].on', timeout=8000)
    ok(A.is_visible('#busySteps li[data-s="hear"].done') and 'می‌تونی صفحه رو ببندی' in A.inner_text('#busy'), 'waiting screen shows real steps and says leaving is fine')
    shot(A, 'M1-working')
    A.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000)
    hook('?slow=900')
    ok(A.is_hidden('#busy'), 'overlay closes when the result is ready')
    txt = A.inner_text('#v-analysis')
    ok('Carrère & Gottman, 1999 — Harsh start-up' in txt and 'Christensen & Heavey, 1990' in txt and 'این نباید دیده بشه' not in txt, 'analysis shows library citations only')
    ok('این قدم چقدر جواب میده؟' in txt and 'از تمرینِ «شروعِ نرم» میاد' in txt and '۶۷٪' in txt and 'Hawkins et al., 2008' in txt, 'analysis: the first step shows how well it works, with its study')
    ok('چطور ساخته میشه؟' in txt and 'هوش مصنوعی' in txt, 'result says how it was made')
    rq = hook()['DB']['requests'][0]
    ok(rq['case_id'] and len(rq['voices']) == 1 and rq['type'] == 'درمان', 'therapy form went out linked to the case')
    ok('فرمت رسیده' in A.inner_text('#v-analysis [data-open="therapy"]') and 'آماده‌ست' in A.inner_text('#v-analysis [data-open="plan"]'), 'other choices: plan ready, therapy sent')
    ls = A.evaluate("localStorage.getItem('binesh-cases')")
    ok('"fx"' not in ls and 'heard' not in ls and HEARD not in ls, 'nothing private stored on the phone')
    shapes = A.evaluate("JSON.parse(localStorage.getItem('binesh-shapes') || '{}')")
    ok(list(shapes) == [rq['case_id']] and 2 < len(shapes[rq['case_id']]) <= 120 and '"lv"' not in json.dumps(hook()['DB']), "the shape of the voice is kept on the phone only")
    shot(A, 'M2-analysis', True)

    A.click('#v-analysis [data-open="plan"]'); A.wait_for_selector('#v-plan:not([hidden]) .exrow')
    rows = [r.inner_text() for r in A.locator('#v-plan .exrow').all()]
    ok(len(rows) == 4 and all('تمرینِ من‌درآوردی' not in r for r in rows) and '۶۷٪' in rows[0] and 'بدونش ۵۰٪' in rows[0] and 'اسم گذاشتن روی احساس' in rows[2] and 'هنوز درصدِ پژوهشی نداره' in rows[2] and '۶۱ تا ۷۵٪' in rows[3] and '۹۹' not in ''.join(rows), 'plan list: every exercise with its success rate, or a plain word that there is none')
    ok('۵۰ یعنی بی‌اثر' in A.inner_text('#v-plan') and 'قول' in A.inner_text('#v-plan'), 'plan list says what the number means')
    shot(A, 'M3a-plan', True)
    A.click('#v-plan .exrow >> nth=1'); A.wait_for_selector('#v-exercise:not([hidden]) .steps li')
    ex = A.inner_text('#v-exercise')
    ok('Levenson & Gottman, 1985 — Physiological flooding' in ex and 'قرارت با خودت' in ex and 'حواست باشه' in ex and 'وقفه‌ی بیست‌دقیقه‌ای' in ex and 'Fight Right — Julie Schwartz Gottman, John Gottman' in ex, 'exercise page: research source, book, if-then and caution')
    ok('چقدر جواب میده؟' in ex and '۶۷٪' in ex and '۷۲٪' in ex and '۵۰٪' in ex and 'از هر ۱۰۰ زوجی که' in ex and 'Shadish & Baldwin, 2005' in ex and A.get_attribute('#v-exercise .osrc a >> nth=0', 'href') == 'https://doi.org/10.1037/a0012584', 'exercise page: with, with a therapist, without; a plain sentence; both studies linked')
    lit = A.get_attribute('#v-exercise .oring path[opacity="1"]', 'd')
    ok(lit.count('M') == 67 and sum(p.get_attribute('d').count('M') for p in A.locator('#v-exercise .oring path[opacity]').all()) == 100, 'the ring has one fibre for each of a hundred people, 67 of them lit')
    shot(A, 'M3-exercise', True)
    A.go_back(); A.wait_for_selector('#v-plan:not([hidden])'); A.go_back(); A.wait_for_selector('#v-analysis:not([hidden])')

    # possibilities asked later: overlay starts at the writing step
    n = len(hook()['LOG']['prompts'])
    A.click('#v-analysis [data-open="consult"]')
    A.wait_for_selector('#busySteps li[data-s="write"].on', timeout=8000)
    ok(A.is_hidden('#busySteps li[data-s="hear"]'), 'later part skips hearing and understanding')
    A.wait_for_selector('#v-consult:not([hidden]) .optc', timeout=30000)
    co = A.inner_text('#v-consult')
    ok('پژوهش · Rusbult, 1983' in co and 'Samuelson & Zeckhauser, 1988 — Status quo bias' in co, 'possibilities show their research')
    ok('این راه چقدر جواب داده؟' in co and '۷۰٪' in co and 'از هر ۱۰۰ زوجی که زوج‌درمانی رفتن' in co and 'Lebow et al., 2012' in co and 'تو کتابخونه‌مون نیست' in co and 'از تمرینِ «شروعِ نرم» میاد' in co and 'Dippel, Brosschot & Verkuil, 2023' in co, 'possibilities: measured results of a path, and of the small step')
    ok([x['kind'] for x in hook()['LOG']['prompts'][n:]] == ['consult'], 'only the new part was written')
    shot(A, 'M4-possibilities', True)

    # method page: the three steps and nothing under them
    ok(A.locator('#v-plan [data-go="method"]').count() == A.locator('#v-analysis [data-go="method"]').count() == 1, 'only «چطور ساخته میشه؟» leads to the method page')
    A.click('#v-consult [data-go="method"]'); A.wait_for_selector('#v-method:not([hidden]) .msteps li', timeout=8000)
    ok(A.locator('#v-method .msteps li b').all_inner_texts() == ['گوش میده', 'چرخه رو پیدا می‌کنه', 'می‌نویسه'] and A.locator('#v-method .page .in > *').count() == 1, 'method page: three steps, nothing under them')
    shot(A, 'M5-method', True)
    A.go_back(); A.wait_for_selector('#v-consult:not([hidden])')
    A.click('[data-tab=home]')
    ok('آخرین ماجرات' in A.inner_text('#homeExtra') and A.is_visible('#v-home [data-go="method"]'), 'home shows the latest result and the method row')
    shot(A, 'M6-home', True)

    # partner code
    A.click('#homeExtra [data-to]'); A.wait_for_selector('#v-analysis:not([hidden]) [data-pair]')
    A.click('#v-analysis [data-pair]'); A.wait_for_selector('#v-analysis .codebox')
    code = A.inner_text('#v-analysis .codebox').strip()

    # ---- S: someone who has not said anything yet: one sentence and one button
    ctxS, S1 = new_page(browser, 'S')
    S1.click('[data-tab=plan]'); S1.wait_for_selector('#v-plan .btn', timeout=8000)
    ok('مشکلت رو بگو؛ تمرین‌های مخصوصِ خودت' in S1.inner_text('#v-plan .lead') and S1.locator('#v-plan .page .in > *').count() == 1 and S1.locator('#v-plan .exrow').count() == 0, 'exercises page before there is a plan: one sentence, one button, no sample')
    shot(S1, 'M10-no-plan', True)
    S1.click('#v-plan .btn'); S1.wait_for_selector('#v-problem:not([hidden]) .step[data-step="1"]:not([hidden])')
    ok(S1.inner_text('#stepOne') == 'برای راه‌حل، اول بگو', 'its button has the solution chosen already')
    S1.fill('#story', STORY_C); S1.click('#s1next'); S1.wait_for_selector('#consent:not([hidden])'); S1.click('#consentYes')
    S1.wait_for_selector('#v-plan:not([hidden]) .exrow', timeout=30000)
    ok(S1.locator('#v-plan .exrow').count() == 4 and S1.get_attribute('.tab.on', 'data-tab') == 'plan', 'told once, the exercises come to the same page')

    # ---- B: joins by code; leaves the waiting screen; gets told when ready
    ctxB, B = new_page(browser, 'B')
    B.click('[data-tab=problem]'); B.click('#pairToggle'); B.fill('#codeIn', 'bn ' + code[3:].lower()); B.click('#codeForm button[type=submit]')
    B.wait_for_selector('#pairNote .note'); B.fill('#story', STORY_B); B.click('#s1next')
    B.wait_for_selector('#consent:not([hidden])'); B.click('#consentYes')
    B.click('[data-pick="analysis"]'); B.click('[data-pick="consult"]'); B.click('#s2next')
    B.wait_for_selector('#busy:not([hidden])'); B.click('#busyStop')
    B.wait_for_selector('#v-home:not([hidden])')
    ok('داره آماده میشه' in B.inner_text('#homeExtra'), 'not waiting: home says it is being prepared')
    B.wait_for_selector('#toast:has-text("آماده شد")', timeout=30000)
    ok('آخرین ماجرات' in B.inner_text('#homeExtra') and 'داره آماده میشه' not in B.inner_text('#homeExtra'), 'told when ready; result listed on home')
    B.click('#homeExtra [data-to]'); B.wait_for_selector('#v-analysis:not([hidden]) .sec')
    ok('شما' in B.inner_text('#v-analysis .eyebrow'), 'joint analysis opens')
    B.click('[data-tab=problem]'); B.wait_for_selector('.step[data-step="1"]:not([hidden])')
    ok(B.input_value('#story') == '' and B.is_hidden('#pairNote .note'), 'draft cleared after the result arrived')

    # ---- A imports the joint result
    A.click('[data-tab=home]'); A.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    A.wait_for_selector('#homeExtra [data-import]', timeout=8000); A.click('#homeExtra [data-import]')
    A.wait_for_selector('#v-analysis:not([hidden]) .sec')
    ok('شما' in A.inner_text('#v-analysis .eyebrow') and 'آماده‌ست' in A.inner_text('#v-analysis [data-open="consult"]'), 'first partner opens the joint result')

    # ---- C: reload in the middle of a job; it resumes and finishes
    hook('?slow=2500')
    ctxC, C = new_page(browser, 'C')
    C.click('[data-write]'); C.fill('#story', STORY_C); C.click('#s1next'); C.wait_for_selector('#consent:not([hidden])'); C.click('#consentYes')
    C.click('[data-pick="plan"]'); C.click('#s2next'); C.wait_for_selector('#busy:not([hidden])')
    C.wait_for_timeout(600); C.reload(); C.wait_for_load_state('networkidle')
    ok(C.is_visible('#busy'), 'after a reload the waiting screen comes back')
    C.wait_for_selector('#v-plan:not([hidden]) .exrow', timeout=40000)
    ok(C.locator('#v-plan .exrow').count() == 4 and C.input_value('#story') == '', 'job finished across the reload')
    hook('?slow=900')

    # ---- D: «درمان» on the first page is the therapist form itself
    ctxD, D = new_page(browser, 'D')
    D.click('#v-home [data-want="therapy"]'); D.wait_for_selector('#v-session:not([hidden])')
    n = len(hook()['LOG']['prompts']); had = len(hook()['DB']['requests'])
    D.fill('#fName', 'سارا'); D.fill('#fContact', '+49 170 0000000'); D.fill('#fProblem', STORY_C)
    ok(D.locator('#fRisk .note').count() == 0, 'therapist form: no crisis note without a reason')
    D.click('#sessGo'); D.wait_for_selector('#consent:not([hidden])'); D.click('#consentYes'); D.wait_for_selector('#sessDone:not([hidden])', timeout=10000)
    ok(len(hook()['LOG']['prompts']) == n and len(hook()['DB']['requests']) == had + 1, '«درمان» on the first page: the form went out, no AI used')
    D.go_back(); D.wait_for_selector('#v-home:not([hidden])'); D.click('#v-home [data-want="therapy"]')
    D.fill('#fProblem', 'دیگه نمی‌کشم، گاهی به خودکشی فکر می‌کنم.')
    ok('۱۴۸۰' in D.inner_text('#fRisk'), 'therapist form: signs of danger bring the crisis note at once')

    # ---- F: a choice on the first page: the question page says what for, and asks nothing twice
    ctxF, F = new_page(browser, 'F')
    F.click('#v-home [data-want="analysis"]'); F.wait_for_selector('.step[data-step="1"]:not([hidden])')
    ok(F.inner_text('#stepOne') == 'برای تحلیل، اول بگو' and F.is_hidden('#pairBox') and F.is_visible('#backBtn'), 'chosen first: the page says what for, no partner code, a way back')
    shot(F, 'M11-chosen-first')
    F.click('#backBtn'); F.wait_for_selector('#v-home:not([hidden])'); F.click('#v-home [data-want="plan"]')
    ok(F.inner_text('#stepOne') == 'برای راه‌حل، اول بگو', 'another choice replaces the first')
    hook('?thin=1'); F.fill('#story', 'سلام این فقط یه تسته همین'); F.click('#s1next'); F.wait_for_selector('#consent:not([hidden])'); F.click('#consentYes')
    F.wait_for_selector('#s1Msg:has-text("چیزِ زیادی دستگیرم نشد")', timeout=20000)
    ok(F.is_visible('.step[data-step="1"]') and F.is_enabled('#s1next'), 'chosen first, too little to go on: asks for more right there')
    hook('?thin='); n = len(hook()['LOG']['prompts']); F.fill('#story', STORY_C)
    ok(F.inner_text('#s1Msg') == '' and F.inner_text('#s1next') == 'راه‌حلش رو بگیر', 'chosen first: the button says what comes next')
    F.click('#s1next'); F.wait_for_selector('#v-plan:not([hidden]) .exrow', timeout=30000)
    ok([x['kind'] for x in hook()['LOG']['prompts'][n:]] == ['fx', 'plan'], 'chosen first: only that part is made')
    F.click('[data-tab=home]'); F.click('#v-home [data-want="consult"]'); F.fill('#story', 'حالم خوب نیست و گاهی به خودکشی فکر می‌کنم.'); F.click('#s1next')
    F.wait_for_selector('.step[data-step="2"]:not([hidden])')
    ok('۱۴۸۰' in F.inner_text('#riskBox') and F.get_attribute('[data-pick="consult"]', 'aria-checked') == 'true', 'chosen first, signs of danger: the crisis note comes before anything else')

    # ---- E: failures speak plainly; urgent material is handled as urgent
    hook('?thin=1')
    ctxE, E = new_page(browser, 'E')
    E.click('[data-write]'); E.fill('#story', 'سلام این فقط یه تسته همین'); E.click('#s1next'); E.wait_for_selector('#consent:not([hidden])'); E.click('#consentYes')
    E.click('[data-pick="analysis"]'); E.click('#s2next')
    E.wait_for_selector('#genMsg:has-text("چیزِ زیادی دستگیرم نشد")', timeout=20000)
    ok(E.is_visible('.step[data-step="2"]') and E.is_hidden('#busy') and E.is_enabled('#s2next'), 'too little to go on: asks for more, invents nothing')
    hook('?thin=&risk=high')
    E.go_back(); E.wait_for_selector('.step[data-step="1"]:not([hidden])')
    E.fill('#story', 'دیگه نمی‌کشم. هر شب دعوا داریم و حس می‌کنم هیچ راهی نمونده و خسته شدم از همه چی.'); E.click('#s1next')
    E.click('#s2next'); E.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000)
    an = A.inner_text('#v-analysis'); ae = E.inner_text('#v-analysis')
    ok('لازم نیست اینو تنهایی تحمل کنی' in ae and '۱۴۸۰' in ae, 'high risk: crisis note on top')
    rows = E.locator('#v-analysis [data-open]')
    ok(rows.nth(0).get_attribute('data-open') == 'therapy' and 'قدمِ بعدیِ درست' in rows.nth(0).inner_text() and E.locator('#v-analysis [data-pair]').count() == 0, 'high risk: therapy offered first, no partner invite')
    E.click('#v-analysis [data-open="therapy"]'); E.wait_for_selector('#v-session:not([hidden])')
    E.fill('#fName', 'مهسا'); E.fill('#fContact', '@m'); E.click('#sessGo'); E.wait_for_selector('#sessDone:not([hidden])', timeout=10000)
    hook('?risk=none')
    shot(E, 'M7-sent')

    # ---- Q: someone they fear may look at the phone
    hook('?flags=violence&risk=watch')
    ctxQ, Q = new_page(browser, 'Q')
    Q.click('[data-write]'); Q.fill('#story', 'از واکنشش می‌ترسم. گوشیم رو چک می‌کنه و نمی‌ذاره دوستام رو ببینم.'); Q.click('#s1next'); Q.wait_for_selector('#consent:not([hidden])'); Q.click('#consentYes')
    Q.click('[data-pick="plan"]'); Q.click('#s2next'); Q.wait_for_selector('#v-plan:not([hidden]) .exrow', timeout=30000)
    qp = Q.inner_text('#v-plan')
    ok(Q.locator('#v-plan .oline').count() == 0 and 'بی‌اثر' not in qp, 'fear at home: no success rates')
    ok('حواست به امنیتت باشه' in qp and '116 016' in qp and 'نقشه‌ی امنیتِ بی‌سروصدا' in qp and Q.locator('#v-plan [data-pair]').count() == 0, 'fear at home: safety note and quiet plan, no partner code')
    shot(Q, 'M9-quiet', True)
    Q.click('#v-plan .exrow >> nth=0'); Q.wait_for_selector('#v-exercise:not([hidden]) .steps li')
    ok('Why Does He Do That? — Lundy Bancroft' in Q.inner_text('#v-exercise') and 'همین حالا پاکش کن' in Q.inner_text('#v-exercise'), 'quiet exercise shows its book and the erase button')
    Q.click('[data-tab=home]')
    ok('یه ماجرای قبلی' in Q.inner_text('#homeExtra') and 'دیر اومدن' not in Q.inner_text('#v-home'), 'fear at home: the title is not shown on the first page')
    hook('?flags=&risk=none')

    # ---- admin: sees urgency, level, voice and its text
    A.goto(BASE + '#admin'); A.wait_for_selector('#adminForm:not([hidden])')
    A.fill('#adminKey', 'test-admin'); A.click('#adminForm button[type=submit]')
    A.wait_for_selector('#reqList .req', timeout=8000)
    first = A.inner_text('#reqList .req >> nth=0')
    ok(A.locator('#reqList .req').count() == 3 and 'فوری' in first and 'نیاز به درمان' in first and 'فکرِ آسیب به خود' in first, 'admin: urgent form flagged on top')
    ok(A.locator('#reqList audio').count() == 1 and A.locator('#reqList details.heard').count() == 1, 'admin: voice and its automatic text on the linked form')
    shot(A, 'M8-admin', True)

    # ---- wipe
    B.click('[data-tab=home]'); B.click('[data-wipe]'); B.click('#wipeYes')
    B.wait_for_selector('#toast:has-text("پاک شد")', timeout=8000)
    ok(B.evaluate("localStorage.getItem('binesh-cases') === null && localStorage.getItem('binesh-shapes') === null"), 'wipe clears everything')
    browser.close()

print('\n'.join(checks))
print('ERRORS:', json.dumps(errors, ensure_ascii=False))
sys.exit(1 if errors or any(c.startswith('FAIL') for c in checks) else 0)
