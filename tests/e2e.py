# Browser tests: the real page (served from the repo) with a fake microphone, against tests/serve.sh.
# Run tests/serve.sh bg first, then: python3 tests/e2e.py    (SHOTS=/some/dir keeps screenshots)
import json, os, re, sys, urllib.parse, urllib.request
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
def new_page(browser, tag, zone='Europe/Berlin'):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='fa-IR', timezone_id=zone)
    ctx.grant_permissions(['microphone'], origin='http://localhost:8080')
    ctx.route('**/config.js', lambda route: route.fulfill(content_type='application/javascript', body=TEST_CONFIG))
    page = ctx.new_page()
    page.on('console', lambda m: m.type == 'error' and not re.search(r'status of (400|401|402|404|409|422|429|502|503)', m.text) and errors.append(tag + ': ' + m.text))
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
def tell(page): page.click('.tab[data-tab=tell]'); page.wait_for_selector('#v-tell:not([hidden])') # «روایتِ من», where people say it or write it
def names(loc): return [' '.join(x.split()) for x in loc.all_inner_texts()]
def around(page, sel): # the lines are drawn, and exactly around the element that is the pupil
    return page.evaluate("""s => { const b = document.querySelector('#irisBox').getBoundingClientRect(), m = document.querySelector(s).getBoundingClientRect();
      const d = document.querySelector('#iris').getContext('2d').getImageData(0, 0, 720, 720).data; let ink = 0; for (let i = 3; i < d.length; i += 400) if (d[i]) ink++;
      return ink > 200 && Math.hypot(b.x + b.width / 2 - m.x - m.width / 2, b.y + b.height / 2 - m.y - m.height / 2) < 4 && Math.abs(b.width * .2 - m.width) < m.width * .15; }""", sel)

PIXELS = """v => { const c = document.querySelector(v + ' .folk'); if (!c || !c.classList.contains('on')) return null; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0, h = 0; for (let i = 3; i < d.length; i += 4) { if (d[i]) n++; h = (h * 31 + d[i - 3] * 7 + d[i]) | 0; } return [n / (c.width * c.height), h]; }"""
def people(page, view, name): # a drawing of people stands on this page in the place of the pupil: it is there and moves a little, nothing is cut off, it lies under the words, and the lines are away
    page.wait_for_timeout(700); one = page.evaluate(PIXELS, view); page.wait_for_timeout(400); two = page.evaluate(PIXELS, view)
    return bool(one and two) and one[0] > .1 and one[1] != two[1] and page.evaluate("""([v, n]) => { const c = document.querySelector(v + ' .folk'), r = c.getBoundingClientRect(), words = [...document.querySelectorAll(v + ' :is(.lead,#toTell)')].map(e => e.getBoundingClientRect().bottom);
      return c.dataset.art === n && r.height > 90 && r.left > -1 && r.right < innerWidth + 1 && words.every(b => b <= r.top + 1) && getComputedStyle(document.querySelector('#irisBox')).opacity === '0'; }""", [view, name])

WALKS = """async v => { const c = document.querySelector(v + ' .folk'), g = c.getContext('2d'), k = c.width / 780, at = () => [[240, 255, 220, 60], [500, 270, 260, 50]].map(b => g.getImageData(...b.map(x => x * k | 0)).data);
  const a = at(); await new Promise(r => setTimeout(r, 500)); const b = at(); return a.map((d, j) => { let n = 0; for (let i = 3; i < d.length; i += 4) if (Math.abs(d[i] - b[j][i]) > 120 || Math.abs(d[i - 1] - b[j][i - 1]) > 60) n++; return n / d.length * 400; }); }"""
def walks(page, view): # her feet move, and the path goes by (how much of the picture changes there in half a second, in percent)
    feet, path = page.evaluate(WALKS, view); return feet > 10 and path > 2

def door(page): # the therapists' own page: nothing leads to it since 27 Dec 2026, so the test makes itself a way in from «ارتباط با ما»
    page.evaluate("(() => { const b = document.createElement('button'); b.dataset.go = 'team'; document.querySelector('#v-contact .page .in').append(b); b.click(); b.remove(); })()")
def WA(page, sel): # where the button leads, and what is written in the message
    u = urllib.parse.urlsplit(page.get_attribute(sel, 'href')); return u.scheme + '://' + u.netloc + u.path, urllib.parse.parse_qs(u.query)['text'][0]
HIS = lambda page: page.evaluate("AZNO.contact.find(x => x.icon === 'bubble').url") # his number, from info.js
def free(page): # the recorder at the bottom: its words don't run into the cross
    return page.evaluate("(() => { const g = document.createRange(), x = document.querySelector('#recCancel svg').getBoundingClientRect(); g.selectNodeContents(document.querySelector('#recBar .rtext')); return [...g.getClientRects()].every(r => !r.width || r.left >= x.right + 4); })()")
WORDS = '\u200eامروز با خواهرم سرِ مهمونی بحثم شد. بهش گفتم: «تو هیچ‌وقت به حرفِ من گوش نمیدی.»\nگفت: «من از صبح دارم غذا درست می‌کنم، باز هم ایراد می‌گیری؟»\n' # invented; the mark in front is one that comes along from other apps
SHAPE = """(() => { const r = s => document.querySelector(s).getBoundingClientRect(), g = document.createRange(), s = document.querySelector('#story'), t = r('.words'), b = r('#s1next'), m = r('#bigMic'); g.selectNodeContents(document.querySelector('#v-tell h1')); const h = g.getBoundingClientRect();
  return { one: document.documentElement.scrollHeight <= innerHeight, wide: document.documentElement.scrollWidth <= innerWidth, inside: s.scrollHeight > s.clientHeight + 40, under: h.bottom <= t.top && t.bottom <= b.top, tabs: b.bottom <= r('.capn').top, apart: innerWidth < 1000 ? m.bottom <= t.top && m.right + m.width * .7 < h.left : m.right + m.width * .5 < t.left, room: t.height, dir: s.dir + ' ' + getComputedStyle(s).unicodeBidi, marks: /[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/.test(s.value) }; })()"""

hook('?reset=1&slow=900&risk=none&thin=&stt=ok&claude=ok')
with sync_playwright() as p:
    browser = p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'])

    # ---- A: voice only; analysis + solution + therapy together
    ctxA, A = new_page(browser, 'A')
    ok(A.evaluate("fetch('manifest.webmanifest').then(r=>r.json()).then(m=>m.icons.length)") == 3 and A.evaluate("fetch('icons/og.jpg').then(r=>r.status)") == 200, 'app manifest, icons and preview image are served')
    A.wait_for_timeout(900)
    ok(people(A, '#v-home', 'home'), 'two people sit on the first page, under the button; no lines there')
    ok(A.locator('#v-home .intro li').count() == 3 and 'فضای روان‌شناسی' in A.inner_text('#v-home .intro p') and A.locator('#v-home [data-mic], #v-home textarea, #v-home [data-pick]').count() == 0, 'the first page says what this is and how it goes; nothing to tell or to choose there yet')
    ok(names(A.locator('.tab:visible')) == ['خانه', 'روایتِ من', 'مسیرِ من', 'ارتباط با ما'], 'the four pages at the bottom of the screen, in his order')
    for tab, view, title in (('tell', 'tell', 'روایتِ من'), ('archive', 'archive', 'مسیرِ من'), ('contact', 'contact', 'ارتباط با ما')):
        A.click(f'.tab[data-tab={tab}]'); ok(A.is_visible(f'#v-{view}') and title in A.inner_text(f'#v-{view} h1') and A.locator('.tab.on').count() == 1 and A.get_attribute('.tab.on', 'data-tab') == tab and A.is_hidden('#backBtn'), f'bottom of the screen: {tab} opens its page')
        if tab != 'tell': ok(people(A, f'#v-{view}', {'archive': 'way', 'contact': 'hello'}[view]), f'{view}: its drawing of people is there')
        if tab == 'archive': ok(walks(A, '#v-archive'), '«مسیرِ من»: she walks, and the path goes by under her')
    A.click('.tab[data-tab=home]'); ok(A.locator('#v-home :is([data-go=team],[data-go=contact])').count() == 0 and A.evaluate("(() => { const c = document.querySelector('#v-home .cover').getBoundingClientRect(), f = document.querySelector('#v-home .folk').getBoundingClientRect(), b = document.querySelector('.capn').getBoundingClientRect(); return c.bottom >= innerHeight - 1 && f.bottom <= b.top; })()"), 'first page: no tiles; the first screen is all cover, the people sit above the bar')
    A.click('.tab[data-tab=contact]'); ok(A.locator('[data-go=team]').count() == 0, 'nothing leads to the therapists\' own page any more'); door(A); ok(people(A, '#v-team', 'talk'), 'therapists page: two people talking'); ok(A.is_visible('#v-team') and 'همراه مناسب خودت را پیدا کن' in A.inner_text('#v-team h1') and 'تخصص، رویکرد و تجربه' in A.inner_text('#v-team .lead') and A.is_visible('#backBtn') and 'on' in A.get_attribute('.tab[data-tab=contact]', 'class').split(), 'therapists page: his words')
    A.click('#v-team [data-go=session]'); A.wait_for_selector('#v-session:not([hidden])'); ok('on' in A.get_attribute('.tab[data-tab=contact]', 'class').split(), 'the form opened there still belongs to «ارتباط با ما»'); A.click('#backBtn'); A.click('#backBtn'); A.wait_for_selector('#v-contact:not([hidden])'); A.click('.tab[data-tab=home]')
    ok('آرشیو' not in A.evaluate("fetch('index.html').then(r => r.text())"), 'the archive is called «مسیرِ من» everywhere')
    A.click('.tab[data-tab=home]'); A.click('#toTell'); A.wait_for_selector('#v-tell:not([hidden])'); A.wait_for_timeout(1300)
    ok(A.is_visible('#v-tell #bigMic') and A.is_visible('#v-tell #story') and 'میشه از نو شروع کرد' in A.inner_text('#v-tell .lead') and A.inner_text('#v-tell h1') == 'روایتِ من', '«روایتِ من»: speak or write, right there')
    ok(A.locator('#v-tell [data-pick]').count() == 0 and A.is_hidden('#s1next') and around(A, '#bigMic'), 'nothing to choose before telling; the pupil is the microphone now')
    A.click('[data-tab=archive]'); ok('هنوز چیزی اینجا نیست' in A.inner_text('#v-archive'), 'the archive is empty at first')
    A.click('#v-archive .btn[data-tab=tell]'); A.wait_for_selector('#v-tell:not([hidden])'); A.wait_for_timeout(300)
    A.click('#bigMic'); A.wait_for_selector('#consent:not([hidden])')
    consent = A.inner_text('#consent')
    ok('۱۸ سال' in consent, 'consent names the 18+ rule')
    ok('سرویس‌های هوش مصنوعی پردازش میشه' in consent and 'جای درمانگر رو نمی‌گیره' in consent and A.locator('#consent li:visible').count() == 8 and 'هر کی اون لینک رو داشته باشه، می‌بیندش' in consent and A.is_hidden('#consentRead') and not re.search('ElevenLabs|Claude|اروپا', consent) and 'آقای فروغمند' in consent, 'consent says that AI processes what they say, without naming the services')
    A.click('#consentYes')
    A.wait_for_selector('#recBar:not([hidden]):not(.up)', timeout=8000); A.wait_for_timeout(2200)
    ok(A.evaluate("document.querySelector('#bigMic').getBoundingClientRect().bottom + 40 < document.querySelector('#recBar > div').getBoundingClientRect().top"), 'while someone speaks, the whole pupil is to be seen'); shot(A, 'M0-speaking'); A.click('#recDone')
    A.wait_for_selector('[data-clips="story"] .cst:text("ذخیره شد")', timeout=15000)
    ok(A.is_visible('#s1next') and A.is_visible('.tabs [data-tab=archive]') and A.is_hidden('#v-tell .lead') and A.evaluate("document.querySelector('#s1next').getBoundingClientRect().bottom < document.querySelector('.capn').getBoundingClientRect().top"), 'after telling: «ادامه» above the tabs, and the sentence has made room')
    A.wait_for_timeout(1300); ok(around(A, '#bigMic'), 'the lines are still exactly around the pupil')
    A.click('.tab[data-tab=home]'); ok(A.inner_text('#toTell') == 'ادامه‌ی روایتت', 'the first page knows that something has been told and leads back to it'); A.click('#toTell')
    A.click('#s1next'); A.wait_for_selector('#v-choose:not([hidden])'); A.wait_for_timeout(200); shot(A, 'M0-choose')
    ok(A.locator('[data-pick] b').all_inner_texts() == ['تحلیل', 'احتمالات', 'راه‌حل و تمرین', 'کار با درمانگر'] and A.locator('#v-choose .goal').count() == 3, 'then the four choices, in his order; each says what is done and what it is for')
    ok(A.is_hidden('#pickForm'), 'the form is not shown to someone who did not ask for a therapist')
    A.click('[data-pick="analysis"]'); A.click('[data-pick="plan"]'); A.click('[data-pick="therapy"]')
    intro = A.inner_text('#pickForm'); ok(A.is_hidden('#pickTeam') and 'آقای فروغمند فرمِت رو می‌خونه، و درمانگرِ مناسبِ تو رو انتخاب می‌کنه.' in intro and 'همراه مناسب' not in intro, '«کار با درمانگر»: for now nobody chooses a therapist, Foroughmand does (his wish)')
    A.wait_for_timeout(700); ok(A.evaluate("document.activeElement.tagName !== 'INPUT' && document.querySelector('[data-pick=therapy]').getBoundingClientRect().bottom > 0 && document.querySelector('#pName').getBoundingClientRect().bottom < innerHeight * .8"), 'the form comes into view, no keyboard in front of it'); shot(A, 'M0-therapist')
    A.fill('#pName', 'آرین تست'); A.fill('#pContact', '@test_user'); A.fill('#pTimes', 'عصرها')
    hook('?slow=4000')
    A.click('#s2next')
    A.wait_for_selector('#busy:not([hidden])', timeout=5000)
    A.wait_for_selector('#busySteps li[data-s="think"].on', timeout=8000)
    up = lambda pg: float(pg.evaluate("getComputedStyle(document.querySelector('#busy')).getPropertyValue('--up')")); sun = up(A); ok(people(A, '#busy', 'wait') and 0 < sun < 1, 'waiting screen: someone is waiting there too')
    ok(A.is_visible('#busySteps li[data-s="hear"].done') and 'تا یکی دو روز طول می‌کشه. می‌تونی صفحه رو ببندی' in A.inner_text('#busy'), 'waiting screen shows real steps, says how long at the most, and that leaving is fine')
    ok(A.locator('#busyWa a').count() == 0, 'no way to WhatsApp before the story has been understood: there may be danger in it'); shot(A, 'M1-working')
    A.wait_for_selector('#busyWa a', timeout=30000); to, said = WA(A, '#busyWa a'); ok(to == HIS(A) and all(x in said for x in ('آرین تست', '@test_user', 'عصرها', 'مشکلم رو با صدای خودم گفتم')) and 'فرمِ درمانگر رسید' in A.inner_text('#busyWa') and A.evaluate("document.documentElement.scrollHeight <= innerHeight"), 'the form that went along with other choices can go to his WhatsApp from the waiting page (his wish)'); shot(A, 'M1-whatsapp')
    A.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000)
    hook('?slow=900')
    ok(A.is_hidden('#busy') and up(A) > sun, 'overlay closes when the result is ready; until then the sun has been rising')
    txt = A.inner_text('#v-analysis')
    ok(A.locator('#v-analysis .an').count() == 4 and A.locator('#v-analysis .an .pic svg').count() == 4 and A.locator('#v-analysis .band').count() == 2 and A.locator('#v-analysis .loop li').all_inner_texts() == ['اون دیر میاد و خبر نمیده', 'تو نگران و دلخور میشی', 'با گله شروع می‌کنی', 'اون ساکت میشه'], 'analysis: a small drawing for each part, two bands of colour, and the loop is drawn (his wishes)')
    ok(A.locator('#v-analysis .an .lede').count() == 4 and all(t.count('«') == t.count('»') and t.rstrip('»')[-1] in '.؟!…' for t in A.locator('#v-analysis .lede').all_inner_texts()), 'the first sentence of each part stands larger, and is a whole sentence')
    ok(A.evaluate("(async () => { const l = document.querySelector('#v-analysis .along'), d = document.querySelector('#v-analysis .along b'), p = [...document.querySelectorAll('#v-analysis .an')], y = () => d.getBoundingClientRect().top - l.getBoundingClientRect().top, r = l.getBoundingClientRect(); const fits = Math.abs(r.top - p[0].getBoundingClientRect().top - 17) < 2 && r.bottom < p[3].getBoundingClientRect().bottom && r.left > p[0].getBoundingClientRect().right; const a = y(); scrollTo(0, p[2].getBoundingClientRect().top + scrollY - innerHeight * .4); await new Promise(r => setTimeout(r, 300)); const b = y(); scrollTo(0, 0); return fits && b > a + 300; })()"), 'the way in the margin runs along the parts, outside the text, and its lemon dot goes along with whoever reads')
    COL = "v => { const e = [...document.querySelectorAll(v + ' .page :is(.pull,.sec > p,dd)')].filter(x => x.offsetParent).map(x => x.getBoundingClientRect()); return e.length > 5 && new Set(e.map(r => Math.round(r.left) + ':' + Math.round(r.right))).size === 1; }"
    ok(all(A.locator('#v-choose [data-pick=%s] .goal' % p).text_content() == 'هدف: ' + g for p, g in (('analysis', 'شناختِ عمیق‌ترِ خودت.'), ('consult', 'تصمیم‌گیریِ آگاهانه.'), ('plan', 'تغییرِ عملی و پایدار.'))) and A.inner_text('#v-analysis .lead').endswith('هدف: شناختِ عمیق‌ترِ خودت.') and A.locator('#v-choose .svc .pic svg').count() == 4, 'the choices and the page of a result name the same goal; each choice has its drawing')
    ok(A.evaluate(COL, '#v-analysis'), 'analysis: every text stands in the same column (his wish: they were in no order)')
    ok(A.evaluate("(() => { const r = document.querySelector('#v-analysis .ring'), b = r.getBoundingClientRect(), d = [...document.querySelectorAll('#v-analysis .round li')].map(e => e.getBoundingClientRect()), p = parseFloat(getComputedStyle(r).getPropertyValue('--p')); return Math.abs(p - r.querySelector('rect').getTotalLength()) < 3 && d.every(x => Math.abs(x.right - 18 - b.right) < 1 && x.left > b.left + 8); })()"), 'the stops stand on the way round, the words inside it, and the dot knows how long the way is')
    ok('این قدم چقدر جواب میده؟' in txt and txt.count('٪') == 1 and '۶۷٪' in txt and 'از کسایی که برنامه‌ی کاملش رو رفتن، طبقِ پژوهش‌ها، نتیجه‌ی بهتری از حدِ وسطِ بقیه گرفتن.' in txt, 'analysis: the first step has one number and one line that says whose it is (his wish)'); ok(A.evaluate("(() => { const p = document.querySelector('#v-analysis .pct'), b = p.querySelector('b'), k = parseFloat(getComputedStyle(b).fontSize) / parseFloat(getComputedStyle(p).fontSize); return k > 1.05 && k < 1.35 && getComputedStyle(b).display === 'inline'; })()"), 'the number opens its sentence and is only a little larger than it (his wish)')
    ok(all(x not in txt for x in ('پژوهش‌هایی که پشتشه', 'Carrère', 'Hawkins', 'بدونش', 'این نباید دیده بشه')) and A.locator('#v-analysis .sec h2').count() >= 5, 'analysis: no list of studies, no comparison, no names')
    ok('حرف زدن بدونِ دعوا' not in txt and 'دیر اومدن و خبر' not in txt, 'a result does not repeat the name of the story, and does not say what is wrong')
    ok('هوش مصنوعی' not in txt, 'no line about AI under a result (his wish); the consent sheet says it before anyone speaks')
    rq = hook()['DB']['requests'][0]
    ok(rq['case_id'] and len(rq['voices']) == 1 and rq['type'] == 'درمان' and rq['want'] == '', 'therapy form went out linked to the case; an old choice of a therapist does not go along')
    ok('فرمِت رسیده' in A.inner_text('#v-analysis [data-open="therapy"]') and 'آماده‌ست' in A.inner_text('#v-analysis [data-open="plan"]'), 'other choices: plan ready, therapy sent')
    ls = A.evaluate("localStorage.getItem('binesh-cases')")
    ok('"fx"' not in ls and 'heard' not in ls and HEARD not in ls, 'nothing private stored on the phone')
    shapes = A.evaluate("JSON.parse(localStorage.getItem('binesh-shapes') || '{}')")
    ok(list(shapes) == [rq['case_id']] and 2 < len(shapes[rq['case_id']]) <= 120 and '"lv"' not in json.dumps(hook()['DB']), "the shape of the voice is kept on the phone only")
    shot(A, 'M2-analysis', True)

    A.click('#v-analysis [data-open="plan"]'); A.wait_for_selector('#v-plan:not([hidden]) .xc')
    rows = [r.inner_text() for r in A.locator('#v-plan .xc').all()]
    ok(len(rows) == 4 and all('تمرینِ من‌درآوردی' not in r for r in rows) and 'اسمِ این حس چیه؟' in rows[2] and all(x not in A.inner_text('#v-plan') for x in ('٪', 'درصد', 'بی‌اثر', 'حرف زدن بدونِ دعوا')), 'plan list: the exercises, without numbers (his wish)')
    shot(A, 'M3a-plan', True)
    A.click('#v-plan .xc >> nth=1'); A.wait_for_selector('#v-exercise:not([hidden]) .steps li')
    ex = A.inner_text('#v-exercise')
    ok('چرا به دردت می‌خوره' in ex and 'قدم‌به‌قدم' in ex and 'قرارت با خودت' in ex and 'حواست باشه' in ex and 'بیست دقیقه آتش‌بس' in ex, 'exercise page: why, step by step, if-then and caution')
    ok('یه خط بنویس' not in ex and A.locator('#v-exercise .pact + .note').count() == 0, 'exercise page: it asks once how it went, no tinted box before that (his wish)')
    ok(all(x not in ex for x in ('چقدر جواب میده', '٪', 'Levenson', 'Fight Right', 'Shadish', 'کتابِ')) and A.locator('#v-exercise a[href*="doi.org"]').count() == 0, 'exercise page: no numbers, no studies, no books (his wish)')
    shot(A, 'M3-exercise', True)
    A.go_back(); A.wait_for_selector('#v-plan:not([hidden])'); A.go_back(); A.wait_for_selector('#v-analysis:not([hidden])')

    # possibilities asked later: overlay starts at the writing step
    n = len(hook()['LOG']['prompts'])
    A.click('#v-analysis [data-open="consult"]')
    A.wait_for_selector('#busySteps li[data-s="write"].on', timeout=8000)
    ok(A.is_hidden('#busySteps li[data-s="hear"]'), 'later part skips hearing and understanding')
    A.wait_for_selector('#v-consult:not([hidden]) .optc', timeout=30000)
    co = A.inner_text('#v-consult'); ok('حرف زدن بدونِ دعوا' not in co, 'possibilities: the name of the story is not repeated')
    ok('احتمالاً چی پیش میاد' in co and 'یه قدمِ کوچیک برای این هفته' in co and all(x not in co for x in ('چقدر جواب داده', 'پژوهش ·', 'پشتشه', 'Rusbult', 'Lebow', 'Samuelson', 'Dippel', 'کتابخونه‌مون')) and co.count('٪') == 1 and '۶۲٪' in co and 'از کسایی که این تمرین رو انجام دادن، طبقِ پژوهش‌ها، نتیجه‌ی بهتری' in co, 'possibilities: the paths without numbers and studies; the small step with its one number (his wish)')
    ok([x['kind'] for x in hook()['LOG']['prompts'][n:]] == ['consult'], 'only the new part was written')
    shot(A, 'M4-possibilities', True)
    n = A.locator('#v-consult .fan [role=tab]').count(); SEEN = "[...document.querySelectorAll('#v-consult [role=tabpanel]')].filter(e => e.offsetParent).map(e => e.id).join()"
    ok(n == 3 and A.locator('#v-consult .fan .f').count() == n and A.locator('#v-consult .fan .lit').count() == 1 and A.evaluate(SEEN) == 'way0' and A.evaluate(COL, '#v-consult'), 'possibilities: a line leads to each way, one is lit, only that one is told, and every text stands in the same column')
    A.click('#v-consult .fan [role=tab] >> nth=1'); A.wait_for_timeout(900); one = A.evaluate(SEEN) == 'way1' and A.get_attribute('#wayT1', 'aria-selected') == 'true' and A.evaluate("document.querySelector('#way1').getBoundingClientRect().top < innerHeight * .68")
    A.click('#way1 .lrow'); A.wait_for_timeout(1200); ok(one and A.evaluate(SEEN) == 'way2' and A.locator('#way2 .lrow').count() == 0 and A.evaluate("Math.abs(document.querySelector('#v-consult .ways').getBoundingClientRect().top - 12) < 3"), 'a tap on a way tells that one; «راهِ بعدی» leads to the next and back up to the lines')

    tell(A); ok(A.is_hidden('#tellExtra') and A.input_value('#story') == '' and A.is_visible('#v-tell .lead'), '«روایتِ من» is free for the next story'); A.click('[data-tab=home]'); ok(A.is_hidden('#homeExtra') and A.inner_text('#toTell') == 'روایتت رو بگو', 'and so is the first page')
    shot(A, 'M6-home', True)

    # archive: what was told and everything that came back
    A.click('[data-tab=archive]'); A.wait_for_selector('#v-archive .ar')
    ok(A.locator('#v-archive .ar').count() == 1 and A.locator('#v-archive .chip').all_inner_texts() == ['تحلیل', 'احتمالات', 'راه‌حل و تمرین', 'فرمِ درمانگر'], 'archive: the story with every result and the form')
    ok(A.locator('#v-archive .svc.bar .way i svg').count() == 4 and A.locator('#v-archive .svc.bar .way i.on').count() == 0, '«تمرینام»: one stop with its drawing for each exercise'); ok(A.evaluate("getComputedStyle(document.querySelector('#v-archive .svc.bar')).backgroundColor") == 'rgb(36, 75, 99)', '«تمرینام» is deep blue (his wish, after an hour in white)'); ok('۴ تا تمرینِ مخصوصِ خودت' in A.inner_text('#v-archive .svc.bar') and 'همین گوشی و همین مرورگر' in A.inner_text('#v-archive'), 'archive: the exercises on top, and where it can be opened')
    shot(A, 'M10-archive', True)
    A.click('#v-archive .lrow[data-story]'); A.wait_for_selector('#v-story:not([hidden]) [data-kept] .cplay', timeout=8000)
    ok(HEARD not in A.inner_text('#v-story') and 'حرف زدن بدونِ دعوا' not in A.inner_text('#v-story') and A.locator('#v-story [data-kept] .clip').count() == 1, 'story page: the voice, not its text')
    A.click('#v-story [data-kept] .cplay'); A.wait_for_selector('#v-story [data-kept] .cplay.playing', timeout=5000); ok(True, 'the voice can be heard again')
    A.click('#v-story [data-kept] .cplay')
    ok(A.locator('#v-story .rows >> nth=0').locator('.lrow').count() == 4 and A.locator('#v-story .sec h2').all_inner_texts() == ['چیزایی که گرفتی'], 'story page: all that was given, nothing left to offer')
    shot(A, 'M10-story', True)
    A.click('#v-story [data-form]'); A.wait_for_selector('#v-form:not([hidden]) .kv'); fo = A.inner_text('#v-form')
    ok('آرین تست' in fo and '@test_user' in fo and 'عصرها' in fo and 'درمانگری که انتخاب کردی' not in fo and A.locator('#v-form [data-kept] .cplay').count() == 1, 'the form that was sent can be read again, with its voice'); to, said = WA(A, '#v-form .wa a'); ok(to == HIS(A) and '@test_user' in said and 'جوابی که از سایت گرفتم هم همراهِ فرمه' in said, 'and from its page it can still go to his WhatsApp')
    A.go_back(); A.wait_for_selector('#v-story:not([hidden])'); A.go_back(); A.wait_for_selector('#v-archive:not([hidden])'); A.wait_for_timeout(400)
    A.reload(); A.wait_for_load_state('networkidle'); A.wait_for_selector('#v-archive .ar'); ok(A.locator('#v-archive .chip').count() == 4, 'the archive is still there after a reload')
    A.click('#v-archive .svc.bar'); A.wait_for_selector('#v-plan:not([hidden]) .xc'); A.click('#v-plan .xc >> nth=0'); A.wait_for_selector('#v-exercise:not([hidden]) .steps li')
    box = A.inner_text('#logBox'); ok('اگه خواستی' in box and 'تا ببینی کم‌کم چی عوض شده' in box and A.inner_text('#logSave') == 'انجامش دادم' and A.is_enabled('#logSave'), 'exercise: one button says that it was done; writing is up to the person, and the page says what it is good for (his wishes)')
    A.fill('#logIn', 'امشب امتحانش کردم.'); A.click('#logSave'); A.wait_for_selector('#logHist:has-text("امشب امتحانش کردم")'); ok(A.input_value('#logIn') == '' and A.is_disabled('#logSave'), 'what was written is saved with the tap, and the button rests for a moment')
    A.click('#logSave'); A.wait_for_function("document.querySelectorAll('#logHist time').length === 2"); ok(A.locator('#logHist > div >> nth=0').inner_text().strip() == A.locator('#logHist time >> nth=0').inner_text().strip(), 'done once more without a word: only the day stands there')
    A.click('[data-tab=archive]')
    ok('۲ بار انجامشون دادی' in A.inner_text('#v-archive .svc.bar') and A.locator('#v-archive .svc.bar .way i.on').count() == 1, 'archive counts the exercises that were done, and their stop is lit')

    # the partner's link: made under a result, sent as a message
    A.click('#v-archive .chip[data-to="analysis"]'); A.wait_for_selector('#v-analysis:not([hidden]) [data-pair]')
    t = A.inner_text('#v-analysis .inv'); ok('ماجرا از چشمِ\u00a0اون چه شکلیه؟' in t and 'حرفای همدیگه رو نمی‌بینین.' in t and 'پارتنر' not in A.inner_text('#v-analysis') and A.locator('#v-analysis .sights .own path').count() == 1 and A.locator('#v-analysis .sights .both').count() == 1, 'the link is offered, and not only for a partner (his wish), with the two sights of the story')
    mine = A.evaluate("JSON.parse(localStorage.getItem('binesh-cases')).find(c => c.area === 'rel' && !c.couple && c.analysis)")
    def offered(**k): # the same story on a phone without a connection, with somebody else in it
        c = {x: y for x, y in {**mine, 'pair': None, **k}.items() if y != 'drop'}; x = browser.new_context(viewport={'width': 390, 'height': 844}, locale='fa-IR', service_workers='block')
        x.route('**/config.js', lambda r: r.fulfill(content_type='application/javascript', body=TEST_CONFIG)); x.route('http://localhost:8000/**', lambda r: r.abort()); g = x.new_page()
        g.add_init_script("localStorage.setItem('binesh-cases', %s); localStorage.setItem('binesh-state', %s)" % (json.dumps(json.dumps([c])), json.dumps(json.dumps({'ver': 2, 'view': 'analysis', 'caseId': c['id']})))); g.goto(BASE); g.wait_for_selector('#v-analysis:not([hidden]) .sec'); n = g.locator('#v-analysis [data-pair]').count(); x.close(); return n
    ok(mine['other'] == 'partner' and offered(area='self', other='friend') == 1 and offered(area='rel', other='drop') == 1 and offered(area='fam', other='drop') == 0 and offered(area='self', other='') == 0 and offered(other='partner', quiet=True) == 0, 'the link is for whoever the story is with; not where there is nobody, and not where somebody is afraid')
    A.click('#v-analysis [data-pair]'); A.wait_for_selector('#v-analysis [data-copy]')
    ok(A.locator('#v-analysis .sights.sent').count() == 1 and 'حالا لینک رو براش بفرست' in A.inner_text('#v-analysis .inv'), 'once the link is there, the box says what to do with it')
    msg = A.get_attribute('#v-analysis [data-copy]', 'data-copy'); link = msg.split('\n')[-1]; code = link.split('#')[-1]
    ok(re.fullmatch(re.escape(BASE) + r'#BN-[2-9A-HJ-NP-Z]{6}', link) and msg.count('http') == 1 and 'مشکلم' not in msg and 'صفحه‌ی اول' not in msg and HEARD not in msg, 'the message to the partner carries a link with the code in it, and nothing of the story')
    A.evaluate("void (navigator.clipboard.writeText = t => { window.copied = t; return Promise.resolve(); })"); A.click('#v-analysis [data-copy]'); A.wait_for_selector('#toast:has-text("کپی شد")')
    ok(A.evaluate('window.copied') == msg and A.is_hidden('#v-analysis .plink'), 'one tap copies the message')
    A.evaluate("void (navigator.clipboard.writeText = () => Promise.reject())"); A.click('#v-analysis [data-copy]'); A.wait_for_selector('#v-analysis .plink:not([hidden])')
    ok(A.inner_text('#v-analysis .plink').strip() == link and A.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'where copying is not allowed, the link itself is shown')
    A.click('.tab[data-tab=home]'); A.evaluate('l => { location.href = l; }', link); A.wait_for_selector('#v-analysis:not([hidden]) [data-copy]')
    ok('باید توی گوشیِ خودش' in A.inner_text('#toast') and A.evaluate('location.hash') == '' and A.is_hidden('#pairNote .note'), 'their own link leads to their own result and says who it is for')

    # ---- B: opens the link; leaves the waiting screen; gets told when ready
    ctxB, B = new_page(browser, 'B')
    ok('کد' not in B.inner_text('#v-home') and 'پارتنر' not in B.inner_text('#v-home') and B.locator('#v-home input').count() == 0, 'first page: no line about a code')
    B.goto(BASE + '#BN-7'); B.wait_for_selector('#v-tell #pairNote .note'); ok('کامل نرسیده' in B.inner_text('#pairNote') and B.evaluate("!JSON.parse(localStorage.getItem('binesh-state')).draft.pair"), 'a link that was cut off says so')
    B.goto(BASE + '#BN-222222'); B.wait_for_selector('#pairNote :text("دیگه کار نمی‌کنه")'); ok(B.evaluate("!JSON.parse(localStorage.getItem('binesh-state')).draft.pair"), 'a link that nobody made says so, and ties nothing')
    B.click('.tab[data-tab=home]'); tell(B); ok(B.is_hidden('#pairNote .note') and B.is_visible('#v-tell .lead'), 'and it is gone the next time')
    down = lambda route: route.fulfill(status=503, content_type='application/json', body='{"error":"busy"}') if '"pairJoin"' in (route.request.post_data or '') else route.fallback()
    ctxB.route('**/*', down); B.goto('about:blank'); B.goto(link); B.wait_for_selector('#pairNote [data-rejoin]'); ok('هنوز وصل نشدی' in B.inner_text('#pairNote'), 'no connection: the page says so and offers to try again')
    ctxB.unroute('**/*', down); B.click('#pairNote [data-rejoin]'); B.wait_for_selector('#pairNote :text("حالا نوبتِ توئه")')
    B.click('#pairNote [data-unpair]'); B.wait_for_timeout(400); ok(B.is_hidden('#pairNote .note') and B.is_visible('#v-tell .lead') and B.evaluate("!JSON.parse(localStorage.getItem('binesh-state')).draft.pair"), 'nobody is held: «برای خودم» leaves the link')
    B.fill('#story', 'یه چیزِ دیگه که مالِ خودمه'); B.wait_for_timeout(400); B.goto('about:blank'); B.goto(link); B.wait_for_selector('#pairNote :text("حالا نوبتِ توئه")'); ok('اول پاکش کن' in B.inner_text('#pairNote') and B.input_value('#story') != '', 'words from before stay, and the page points at them'); shot(B, 'M20-partner-before'); B.fill('#story', ''); ok('اول پاکش کن' not in B.inner_text('#pairNote'), 'once they are erased it no longer does')
    B.click('#pairNote [data-unpair]'); B.goto('about:blank'); B.goto(link); B.wait_for_selector('#pairNote :text("حالا نوبتِ توئه")'); B.wait_for_timeout(1300)
    ok(B.evaluate('location.hash') == '' and around(B, '#bigMic') and B.evaluate("['#pairNote .note', '#bigMic', '#story'].every(s => { const b = document.querySelector(s).getBoundingClientRect(); return b.top >= 0 && b.bottom <= document.querySelector('.tabs').getBoundingClientRect().top; })"), 'the link opens «روایتِ من»: note, microphone and line to write on are on one screen, the code is out of the address')
    shot(B, 'M20-partner')
    B.reload(); B.wait_for_load_state('networkidle'); ok('حالا نوبتِ توئه' in B.inner_text('#pairNote'), 'still tied to the partner after a reload')
    B.fill('#story', STORY_B); B.click('#s1next')
    B.wait_for_selector('#consent:not([hidden])'); B.click('#consentYes')
    B.click('[data-pick="analysis"]'); B.click('[data-pick="consult"]'); B.click('#s2next')
    B.wait_for_selector('#busy:not([hidden])'); B.click('#busyStop')
    B.wait_for_selector('#v-home:not([hidden])')
    ok('داره آماده میشه' in B.inner_text('#homeExtra'), 'not waiting: home says it is being prepared'); tell(B); ok('داره آماده میشه' in B.inner_text('#tellExtra'), 'not waiting: and so does the page where it was told')
    B.click('[data-tab=archive]'); ok('داره آماده میشه' in B.inner_text('#v-archive'), 'not waiting: so does the archive')
    B.wait_for_selector('#toast:has-text("آماده شد؛ از «مسیرِ من»")', timeout=30000)
    ok(B.locator('#v-archive .chip').all_inner_texts() == ['تحلیلِ دونفره', 'احتمالات'] and 'نتیجه‌ی دونفره' in B.inner_text('#v-archive .ar') and 'داره آماده میشه' not in B.inner_text('#v-archive'), 'told when ready; the result is in the archive')
    B.click('#v-archive .chip[data-to="analysis"]'); B.wait_for_selector('#v-analysis:not([hidden]) .sec')
    ok('دونفره' in B.inner_text('#v-analysis h1') and 'بینتون چی داره اتفاق می‌افته؟' in B.inner_text('#v-analysis') and 'هر دوتون' in B.inner_text('#v-analysis .lead'), 'joint analysis opens, and says that it is for both')
    B.click('[data-tab=home]'); B.wait_for_selector('#v-home:not([hidden])')
    tell(B); ok(B.input_value('#story') == '' and B.is_hidden('#pairNote .note'), 'draft cleared after the result arrived')
    B.goto('about:blank'); B.goto(link); B.wait_for_selector('#v-analysis:not([hidden]) .sec'); ok('دونفره' in B.inner_text('#v-analysis h1'), 'the link opened again later leads to the joint result')
    ctxG, G = new_page(browser, 'G'); G.goto(link); G.wait_for_selector('#pairNote :text("قبلاً نتیجه‌ی دونفره")'); ok(G.evaluate("!JSON.parse(localStorage.getItem('binesh-state')).draft.pair"), 'a third phone gets nothing from a used link'); ctxG.close()

    # ---- A imports the joint result
    A.click('[data-tab=home]'); A.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    A.wait_for_selector('#homeExtra [data-import]', timeout=8000)
    # someone impatient: two taps at once and a third one while it opens
    A.evaluate("(() => { const b = document.querySelector('#homeExtra [data-import]'); b.click(); b.click(); })()"); say = A.inner_text('#homeExtra'); A.evaluate("document.querySelector('#homeExtra [data-import]')?.click()")
    A.wait_for_selector('#v-analysis:not([hidden]) .sec'); A.wait_for_timeout(900)
    ok('داره باز میشه' in say, 'the joint result says that it is opening')
    ok(sum(1 for x in hook()['DB']['cases'] if x['data'].get('couple') and (x['data'].get('pair') or {}).get('role') == 'a') == 1, 'three taps bring one joint result')
    ok('دونفره' in A.inner_text('#v-analysis h1') and 'آماده‌ست' in A.inner_text('#v-analysis [data-open="consult"]'), 'first partner opens the joint result')
    A.click('#v-analysis [data-open="consult"]'); A.wait_for_selector('#v-consult:not([hidden]) .optc'); jc = A.inner_text('#v-consult'); ok(A.locator('#v-consult .optc h3 i').all_inner_texts()[:2] == ['۱', '۲'] and A.locator('#v-plan .xc > b i').count() == 0, 'the possibilities are numbered, the exercises are not'); ok('پیشِ روتون' in jc and 'چی به دست میارین؟' in jc and 'از خودتون بپرسین' in jc and 'میاری؟' not in jc, 'joint possibilities speak to both')
    A.click('[data-tab=archive]'); A.wait_for_timeout(300); ok(A.locator('#v-archive .ar:has-text("نتیجه‌ی دونفره")').count() == 1 and A.locator('#v-archive .chip:has-text("تحلیلِ دونفره")').count() == 1, 'the archive shows the joint result once, and says what it is'); shot(A, 'M21-joint-archive', True)

    # ---- C: reload in the middle of a job; it resumes and finishes
    hook('?slow=2500')
    ctxC, C = new_page(browser, 'C')
    C.click('#toTell'); C.fill('#story', STORY_C); C.click('#s1next'); C.wait_for_selector('#consent:not([hidden])'); C.click('#consentYes')
    C.click('[data-pick="plan"]'); C.click('#s2next'); C.wait_for_selector('#busy:not([hidden])')
    C.wait_for_timeout(600); C.reload(); C.wait_for_load_state('networkidle')
    ok(C.is_visible('#busy'), 'after a reload the waiting screen comes back')
    C.wait_for_selector('#v-plan:not([hidden]) .xc', timeout=40000)
    n = C.locator('#v-plan .xc').count(); tell(C); ok(n == 4 and C.input_value('#story') == '', 'job finished across the reload')
    hook('?slow=900')

    # ---- D: therapists, and the form straight from there
    ctxD, D = new_page(browser, 'D', 'Asia/Tehran')
    D.click('[data-tab=contact]'); door(D); D.wait_for_selector('#v-team:not([hidden]) .tp'); te = D.inner_text('#v-team')
    ok('آرین فروغمند' in te and 'میلانو-بیکوکا' in te and D.locator('#v-team .tp').count() == D.evaluate('AZNO.therapists.length'), 'therapists page: one card for each therapist in info.js')
    shot(D, 'M12-team', True)
    D.click('#v-team [data-go="session"]'); D.wait_for_selector('#v-session:not([hidden])')
    n = len(hook()['LOG']['prompts']); had = len(hook()['DB']['requests'])
    WAY = "() => [...document.querySelectorAll('#sessWay li')].map(e => e.innerText.split('\\n').pop().trim())"
    ok(people(D, '#v-session', 'talk') and D.evaluate(WAY) == ['فرم رو می‌فرستی', 'آقای فروغمند می‌خوندش', 'برای هماهنگی، بهت پیام میدیم'], 'the form: two people talking, and how it goes on as three stops (his wish: more attractive)'); shot(D, 'M12-form', True)
    D.fill('#fName', 'سارا'); D.fill('#fContact', '+49 170 0000000'); D.fill('#fProblem', STORY_C)
    ok(D.locator('#fRisk .note').count() == 0, 'therapist form: no crisis note without a reason')
    ok(D.locator('#v-session .tp').count() == 0 and D.is_hidden('#fWant'), 'the form has no therapists to choose from (his wish); nobody has to choose')
    D.click('#sessGo'); D.wait_for_selector('#consent:not([hidden])'); D.click('#consentYes'); D.wait_for_selector('#sessDone:not([hidden])', timeout=10000)
    ok(len(hook()['LOG']['prompts']) == n and len(hook()['DB']['requests']) == had + 1 and hook()['DB']['requests'][-1]['want'] == '', 'the form went out, no AI used')
    ok(D.evaluate(WAY)[0] == 'فرمِت رسید' and D.locator('#sessWay u').count() == 1 and D.is_visible('#sessDone .pic svg') and D.is_hidden('#sessForm'), 'after sending: the first stop is done, and a dot is on its way'); shot(D, 'M12-form-sent', True)
    to, said = WA(D, '#doneWa a'); ok(to == HIS(D) and said.startswith('سلام، فرمِ «کار با درمانگر»') and all(x in said for x in ('اسمم: سارا', '+49 170 0000000', 'مشکلم:\n' + STORY_C)) and 'undefined' not in said and D.get_attribute('#doneWa a', 'target') == '_blank', 'after sending: one tap opens his WhatsApp with the whole form written out (his wish)')
    D.evaluate("AZNO.choose = true") # choosing a therapist is switched off for now (info.js); this is how it works once he wants it back
    D.go_back(); D.wait_for_selector('#v-team:not([hidden])'); D.click('#v-team [data-want] >> nth=0'); D.click('#v-team [data-go="session"]')
    line = D.inner_text('#fWant'); D.click('[data-rechoose]'); ok('آرین فروغمند' in line and D.get_attribute('#v-team [data-want] >> nth=0', 'aria-pressed') == 'true', 'chosen on their page: the form says who, and it can still be changed'); D.click('#v-team [data-go="session"]')
    D.fill('#fProblem', 'دیگه نمی‌کشم، گاهی به خودکشی فکر می‌کنم.')
    ok('۱۴۸۰' in D.inner_text('#fRisk'), 'therapist form: signs of danger bring the crisis note at once')
    D.click('#sessGo'); D.wait_for_selector('#sessDone:not([hidden])', timeout=10000); D.wait_for_timeout(400)
    ok(D.is_hidden('#sessWay') and D.is_hidden('#sessDone .pic') and '۱۴۸۰' in D.inner_text('#sessDone') and 'بهت پیام میدیم' in D.inner_text('#sessDone'), 'signs of danger: after sending there are only words, with the numbers'); ok(D.locator('#doneWa a').count() == 0, 'and no way to WhatsApp')
    ok('خودکشی' not in D.evaluate('JSON.stringify(localStorage)') and 'خودکشی' in hook()['DB']['requests'][-1]['problem'] and hook()['DB']['requests'][-1]['want'] == 'آرین فروغمند', 'words like these reach the therapist and do not stay on the phone')
    D.click('[data-tab=archive]'); D.click('#v-archive [data-form] >> nth=0'); D.wait_for_selector('#v-form:not([hidden]) .note'); ok('برای امنیتِ خودت' in D.inner_text('#v-form') and D.locator('#v-form :is(.trail,.wa)').count() == 0, 'its page says so, in words only')
    D.go_back(); D.wait_for_selector('#v-archive:not([hidden])'); D.click('#v-archive [data-form] >> nth=1'); D.wait_for_selector('#v-form:not([hidden]) .said')
    ok(STORY_C in D.inner_text('#v-form .said') and '+49 170 0000000' in D.inner_text('#v-form .kv'), 'a form sent on its own is in the archive too'); ok(D.inner_text('#v-form .kv > div >> nth=0').split('\n')[0] == 'مشکلت', 'what they wrote stands under its label, so that nobody takes it for a message from the site'); ok(D.locator('#v-form .trail li').count() == 3, 'with the three stops')

    # ---- W: the form in his WhatsApp (his wish, 30 Dec 2026), and choosing a therapist, which is switched off for now. On a small phone
    ctxW, W = new_page(browser, 'W', 'Asia/Tehran'); W.set_viewport_size({'width': 375, 'height': 553})
    SEEN = "(() => { const b = document.querySelector('#doneWa .btn').getBoundingClientRect(), t = document.querySelector('.capn').getBoundingClientRect(); return b.top > 0 && b.bottom < t.top; })()"
    def write(text):
        tell(W); W.fill('#story', text); W.click('#s1next')
        if W.is_visible('#consentYes'): W.click('#consentYes')
        W.wait_for_selector('#v-choose:not([hidden])'); W.click('[data-pick=therapy]')
    def off(): W.fill('#pName', 'نیما'); W.fill('#pContact', '@nima_test'); W.click('#s2next'); W.wait_for_selector('#sessDone:not([hidden])', timeout=10000); W.wait_for_timeout(300); return hook()['DB']['requests'][-1]
    write(STORY_B); W.wait_for_timeout(400); W.evaluate("(() => { const s = JSON.parse(localStorage.getItem('binesh-state')); s.form.want = AZNO.therapists[0].id; localStorage.setItem('binesh-state', JSON.stringify(s)); })()"); W.reload(); W.wait_for_load_state('networkidle')
    r = off(); ok(r['problem'] == STORY_B and r['want'] == '', 'a therapist somebody had chosen before the choice was taken away does not go along'); shot(W, 'M12-whatsapp')
    to, said = WA(W, '#doneWa a'); ok(to == HIS(W) and STORY_B in said and '@nima_test' in said and W.evaluate(SEEN), 'only «کار با درمانگر»: the way to his WhatsApp, with its button in sight on a small phone')
    W.set_viewport_size({'width': 402, 'height': 714}); W.evaluate('scrollTo(0, 0)'); W.wait_for_timeout(200); ok(W.evaluate(SEEN), 'and on his phone without scrolling')
    write('کلمه‌ای که تکرار میشه ' * 300); r = off(); u = W.get_attribute('#doneWa a', 'href'); ok(len(r['problem']) > 6000 and len(u) < 8000 and re.search(r'(کلمه‌ای|که|تکرار|میشه)… \(بقیه‌ش توی سایت هست\.\)$', WA(W, '#doneWa a')[1]), 'a long story goes with its beginning, so that the link stays short; the server has all of it')
    write('با همکارم مشکل دارم و ازش می‌ترسم.'); off(); ok(W.locator('#doneWa a').count() == 0 and W.is_visible('#sessWay') and 'فرمِت رسید' in W.inner_text('#sessDone'), 'words of fear never go into a chat that stays on their phone')
    write('این روزها همش با خودم میگم کاش نبودم.'); off(); W.click('[data-tab=archive]'); W.click('#v-archive [data-form] >> nth=0'); W.wait_for_selector('#v-form:not([hidden]) .said'); ok(W.locator('#doneWa a').count() == 0 and W.locator('#v-form .wa').count() == 0, 'nor do words of despair')
    W.evaluate('AZNO.choose = true'); write(STORY_B); ok(W.is_visible('#pickTeam') and W.is_hidden('#pickWho') and W.locator('#pickForm .tp').count() == W.evaluate('AZNO.therapists.length') and 'همراه مناسب خودت را پیدا کن' in W.inner_text('#pickForm'), 'one word in info.js brings the therapists back, for when he wants that')
    P = '#pickForm [data-want] >> nth=0'; W.click(P); on = W.get_attribute(P, 'aria-pressed'); W.click(P); no = W.get_attribute(P, 'aria-pressed'); W.click(P); ok((on, no) == ('true', 'false') and off()['want'] == 'آرین فروغمند', 'then a tap chooses one, a second one takes it back, and the name goes along')

    # ---- V: «up to a day or two»: they close the page and come back after a day (31 Dec 2026)
    ctxV, V = new_page(browser, 'V', 'Asia/Tehran')
    def yesterday(): V.wait_for_timeout(400); V.evaluate("(() => { const s = JSON.parse(localStorage.getItem('binesh-state')); s.pending.t0 -= 26 * 3600000; localStorage.setItem('binesh-state', JSON.stringify(s)); })()"); V.goto('about:blank')
    def ask(text):
        tell(V); V.fill('#story', text); V.click('#s1next')
        if V.is_visible('#consentYes'): V.click('#consentYes')
        V.wait_for_selector('#v-choose:not([hidden])'); V.click('[data-pick=analysis]'); V.click('#s2next'); V.wait_for_selector('#busy:not([hidden])')
    hook('?slow=300'); ask(STORY_B); yesterday(); V.wait_for_timeout(3000); V.goto(BASE); V.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=15000)
    ok(V.is_hidden('#busy') and V.evaluate("JSON.parse(localStorage.getItem('binesh-state')).draft.story") in ('', STORY_B), 'back after a day: the answer opens by itself'); V.wait_for_timeout(400); V.click('[data-tab=home]'); ok('ادامه' not in V.inner_text('#v-home .btn'), 'and the story no longer waits on the table')
    hook('?claude=fail'); ask(STORY_C); V.wait_for_timeout(500); yesterday(); V.wait_for_timeout(6000); n = len(hook()['DB']['cases']); hook('?age=93600000&caseage=93600000&claude=ok&slow=2500'); V.goto(BASE); V.wait_for_selector('#busy:not([hidden])', timeout=8000)
    V.wait_for_timeout(1500); ok('دیگه چیزی نمونده' in V.inner_text('#busyHint') and 'یکی دو روز' not in V.inner_text('#busyHint'), 'it broke off while nobody looked: back after a day it is made without a tap, and nobody is sent away for another day'); shot(V, 'M1-back')
    V.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000); ok(len(hook()['DB']['cases']) == n and STORY_C in [c['data']['story'] for c in hook()['DB']['cases']], 'and the story was there all the time'); hook('?slow=900')

    # ---- R: how much one can tell: 15 minutes, 1500 words. The clock of this phone can jump ahead; its microphone and its screen are watched
    ctxR, R = new_page(browser, 'R')
    ctxR.add_init_script('''{ const n = Date.now; window.skew = 0; Date.now = () => n() + window.skew;
      const m = navigator.mediaDevices, g = m.getUserMedia.bind(m); m.getUserMedia = async c => (window.mic = await g(c));
      window.screenOn = 0; Object.defineProperty(navigator, 'wakeLock', { value: { request: async () => { window.screenOn++; return { addEventListener() {}, release: async () => { window.screenOn--; } }; } } }); }''')
    R.goto(BASE); R.evaluate("localStorage.setItem('binesh-consent', '1')"); R.reload(); R.wait_for_load_state('networkidle'); tell(R)
    ok('تا ۱۵ دقیقه' in R.inner_text('#bigMic') and R.inner_text('#wordCap') == 'تا ۱۵۰۰ کلمه', 'both limits are written where one speaks and where one writes')
    def speak(): R.click('#bigMic'); R.wait_for_selector('#recBar:not([hidden]):not(.up)', timeout=8000); R.wait_for_timeout(1600)
    speak(); ok('از ۱۵:۰۰' in R.inner_text('#recTime') and R.evaluate('screenOn') == 1 and 'تا ۱۵ دقیقه' not in R.inner_text('#bigMic'), 'while speaking: how long, out of how much; the screen stays on')
    R.evaluate('void (window.skew = 400000)'); R.wait_for_timeout(500); fit = []
    for w in (344, 360, 375, 390, 402, 430): R.set_viewport_size({'width': w, 'height': 760}); R.wait_for_timeout(120); fit.append(free(R))
    ok(all(fit), f'the recorder fits narrow phones {"" if all(fit) else fit}'.rstrip()); R.set_viewport_size({'width': 390, 'height': 844}); R.click('#recCancel'); ok(R.is_visible('#recDone') and 'یه بارِ دیگه بزن' in R.inner_text('#toast'), 'one tap does not throw a long recording away')
    R.evaluate("void mic.getTracks()[0].dispatchEvent(new Event('ended'))"); R.wait_for_selector('[data-clips="story"] .cst:text("ذخیره شد")', timeout=15000)
    ok('ضبط قطع شد' in R.inner_text('#toast') and '۶:۴' in R.inner_text('[data-clips="story"] .clen') and R.evaluate('screenOn') == 0, 'a call that takes the microphone away: what was said until then is kept')
    speak(); left = R.inner_text('#recTime').split('از')[1].strip(); ok(left.startswith('۸:'), f'the next recording has what is left of the 15 minutes {left}')
    R.evaluate('void (window.skew += 460000)'); R.wait_for_timeout(500); fit = []
    for w in (344, 360, 390, 402, 430): R.set_viewport_size({'width': w, 'height': 760}); R.wait_for_timeout(120); fit.append(free(R))
    R.set_viewport_size({'width': 390, 'height': 844}); ok('کمتر از یه دقیقه' in R.inner_text('#recLabel') and all(fit), 'the last minute is announced, on narrow phones too'); shot(R, 'M21-last-minute')
    R.evaluate('void (window.skew += 60000)'); R.wait_for_function("document.querySelectorAll('[data-clips=\"story\"] .cst').length === 2 && [...document.querySelectorAll('[data-clips=\"story\"] .cst')].every(e => e.textContent === 'ذخیره شد')", timeout=15000)
    ok('۱۵ دقیقه شد' in R.inner_text('#toast') and 'سقفِ صدا پر شد' in R.inner_text('#micHint'), 'at 15 minutes it stops by itself, and the recording is kept'); R.click('#bigMic'); R.wait_for_timeout(400)
    ok(R.is_hidden('#recBar') and 'پر شده' in R.inner_text('#toast'), 'then there is no more to record')
    X = '[data-unclip] >> nth=0'; R.click(X); one = R.locator('[data-clips="story"] .clip').count(); R.click(X); ok((one, R.locator('[data-clips="story"] .clip').count()) == (2, 1) and R.inner_text('#micHint').startswith('اگه حرفی مونده'), 'a long recording needs two taps to go; then there is room again')
    R.fill('#story', ' '.join(['حرف'] * 1350)); ok(R.inner_text('#wordCap') == '۱۵۰ کلمه مونده', 'near the end the page counts the words that are left')
    R.fill('#story', ' '.join(['حرف'] * 1512)); ok(R.inner_text('#wordCap') == '۱۲ کلمه زیادیه', 'and the words that are too many'); R.click('#s1next'); ok(R.is_visible('#v-tell') and '۱۲ کلمه از سقف بیشتره' in R.inner_text('#s1Msg'), 'nothing is cut silently: it asks to shorten the text')
    R.fill('#story', ' '.join(['حرف'] * 1500)); R.click('#s1next'); R.wait_for_selector('#v-choose:not([hidden])'); ok(True, 'exactly 1500 words may go on'); ctxR.close()

    # ---- S: a phone whose owner has switched motion off
    ctxS = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='fa-IR', reduced_motion='reduce'); ctxS.route('**/config.js', lambda r: r.fulfill(content_type='application/javascript', body=TEST_CONFIG)); S_ = ctxS.new_page(); S_.goto(BASE); S_.wait_for_load_state('networkidle'); still = []
    for tab, view in (('home', 'home'), ('archive', 'archive'), ('contact', 'contact')):
        S_.click(f'.tab[data-tab={tab}]'); S_.wait_for_timeout(600); one = S_.evaluate(PIXELS, '#v-' + view); S_.wait_for_timeout(700); still.append(bool(one) and one[0] > .1 and one == S_.evaluate(PIXELS, '#v-' + view))
    ok(all(still), 'where motion is switched off, the people are there and keep still'); ctxS.close()

    # ---- W: words on «روایتِ من». However many there are, the page keeps one shape: nothing lies over them, and a longer text moves inside its frame.
    # The keyboard of the phone is a stand-in: it covers the lower part of the screen, as Safari and Chrome do it
    ctxW, W = new_page(browser, 'W')
    ctxW.add_init_script('''{ const f = new EventTarget(); let kb = 0; for (const [k, get] of Object.entries({ height: () => innerHeight - kb, width: () => innerWidth, offsetTop: () => 0, offsetLeft: () => 0, pageTop: () => scrollY, scale: () => 1 })) Object.defineProperty(f, k, { get });
      Object.defineProperty(window, 'visualViewport', { get: () => f, configurable: true }); window.keyboard = px => { kb = px; f.dispatchEvent(new Event('resize')); }; }''')
    W.goto(BASE); W.wait_for_load_state('networkidle'); bad = {}
    for w, h in ((402, 714), (390, 664), (375, 553), (360, 616), (820, 1100), (1280, 760)):
        W.set_viewport_size({'width': w, 'height': h}); tell(W)
        for n in (1, 45): W.fill('#story', WORDS * n); W.evaluate('document.activeElement.blur()'); W.wait_for_timeout(500); x = W.evaluate(SHAPE); good = x['one'] and x['wide'] and x['under'] and (x['tabs'] or w > 999) and x['apart'] and x['room'] > (57 if w > 999 else 130) and x['inside'] == (n > 1) and x['dir'].startswith('rtl') and 'plaintext' not in x['dir'] and not x['marks']; good or bad.update({f'{w}x{h}/{n}': x})
        if w in (402, 1280): shot(W, f'M22-words-{w}')
    ok(not bad, f'words on «روایتِ من»: one screen, from right to left, nothing over them, on phones, a tablet and a laptop {bad or ""}'.rstrip())
    W.fill('#story', 'Dishab ba khaharam bahsam shod. Goftam: "chera?"'); ok(W.get_attribute('#story', 'dir') == 'ltr', 'Finglish runs from the left'); W.fill('#story', ''); W.evaluate('document.activeElement.blur()'); W.wait_for_timeout(500)
    for w, h, kb in ((402, 714, 326), (375, 553, 260), (750, 340, 200)):
        W.set_viewport_size({'width': w, 'height': h}); W.reload(); W.wait_for_load_state('networkidle'); tell(W); W.wait_for_timeout(300); W.tap('#story'); W.wait_for_timeout(200); early = W.evaluate("document.body.classList.contains('typing') && document.activeElement.id === 'story'"); W.evaluate(f'keyboard({kb})'); W.wait_for_timeout(1200)
        W.keyboard.insert_text(WORDS * 6); W.keyboard.type('آخرش', delay=20); W.wait_for_timeout(300)
        x = W.evaluate("(() => { const t = document.querySelector('.words').getBoundingClientRect(), s = document.querySelector('#story'); return [t.top, t.bottom, s.scrollHeight - s.clientHeight - s.scrollTop, getComputedStyle(document.querySelector('.tabs')).visibility, scrollY]; })()"); bad = not (early and 0 < x[0] and h - kb - 24 < x[1] <= h - kb and x[1] - x[0] > 80 and x[2] < 24 and x[3] == 'hidden' and x[4] == 0)
        if w == 402: shot(W, 'M23-writing')
        W.evaluate('keyboard(0)'); W.evaluate('document.activeElement.blur()'); W.wait_for_timeout(600); y = W.evaluate(SHAPE); ok(not bad and y['under'] and (y['tabs'] or h < 400) and 'آخرش' in W.input_value('#story') and W.is_visible('.tabs'), f'{w}x{h}, the keyboard open: only paper and words above it, the line being written in sight; afterwards the page as before {x if bad else ""}'.rstrip())
        W.fill('#story', ''); W.evaluate('document.activeElement.blur()'); W.wait_for_timeout(500); ok(W.is_visible('#v-tell .lead') or h < 400, f'{w}x{h}: without words the page is as at the beginning') if w == 402 else None
    W.set_viewport_size({'width': 844, 'height': 390}); W.reload(); W.wait_for_load_state('networkidle'); tell(W); W.fill('#story', WORDS * 3); W.evaluate('document.activeElement.blur()'); W.wait_for_timeout(500); W.set_viewport_size({'width': 390, 'height': 844}); W.wait_for_timeout(900)
    ok(W.evaluate('innerWidth') == 390 and W.evaluate(SHAPE)['tabs'], 'a phone that is turned: the page is as wide as the screen again')
    ctxW.close()

    # ---- F: the first page and the choices, in detail
    ctxF, F = new_page(browser, 'F', 'Asia/Tehran')
    TOP = "document.querySelector('.capn').getBoundingClientRect().top"
    for w, h in ((390, 664), (375, 667), (360, 640), (412, 700), (430, 739)): # phones as they are with the browser's own bars
        F.set_viewport_size({'width': w, 'height': h}); F.click('.tab[data-tab=home]'); F.wait_for_timeout(250)
        ok(F.evaluate("document.querySelector('#toTell').getBoundingClientRect().bottom < " + TOP + " && [...document.querySelectorAll('.intro li')].every(e => e.clientHeight < 48) && document.documentElement.scrollWidth <= innerWidth"), f'{w}x{h}: the whole introduction and the way to «روایتِ من» are on the first screen')
        tell(F); F.wait_for_timeout(250)
        ok(F.evaluate("document.querySelector('#story').getBoundingClientRect().bottom < " + TOP + " && document.querySelector('#v-tell .lead').getBoundingClientRect().bottom < document.querySelector('#bigMic').getBoundingClientRect().top && (r => r.left >= 8 && r.right <= innerWidth - 8 && r.height < 56)(document.querySelector('.capn').getBoundingClientRect())"), f'{w}x{h}: title, sentence, microphone and the line to write on fit one screen; the four names stand on one line')
    for w, h in ((320, 568), (820, 1180), (1000, 700), (1280, 800), (1680, 1000)): # a small phone, a tablet, a laptop, large screens: the people stand under the words or beside them, never on them
        F.set_viewport_size({'width': w, 'height': h}); bad = []
        for view, way in (('home', '.tab[data-tab=home]'), ('archive', '.tab[data-tab=archive]'), ('contact', '.tab[data-tab=contact]'), ('team', None)):
            F.click(way) if way else door(F); F.wait_for_timeout(250)
            if not F.evaluate("""v => { const f = document.querySelector('#v-' + v + ' .folk').getBoundingClientRect(), box = e => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); };
              return document.documentElement.scrollWidth <= innerWidth && f.width > 280 && f.left > -1 && [...document.querySelectorAll('#v-' + v + ' .cover :is(.eyebrow,h1,.lead,.intro,.btn)')].map(box).filter(b => b.width).every(b => b.left >= f.right - 1 || b.bottom <= f.top + 1); }""", view): bad.append(view)
        ok(not bad, f'{w}x{h}: the drawings fit the screen and leave the words free {bad or ""}'.rstrip())
    F.set_viewport_size({'width': 390, 'height': 844}); tell(F)
    F.fill('#story', 'حالم بده'); F.click('#s1next')
    ok('بیشتر بگو' in F.inner_text('#s1Msg') and F.is_visible('#v-tell'), 'too short to go on: says so right there')
    F.fill('#story', 'حالم خوب نیست و گاهی به خودکشی فکر می‌کنم.'); ok(F.inner_text('#s1Msg') == '', 'the note goes when more is written')
    F.click('#s1next'); F.wait_for_selector('#consent:not([hidden])'); F.click('#consentYes'); F.wait_for_selector('#v-choose:not([hidden])')
    ok('۱۴۸۰' in F.inner_text('#riskBox') and F.is_hidden('#s2next'), 'signs of danger: the crisis note comes before anything is chosen')
    F.click('#backBtn'); F.wait_for_selector('#v-tell:not([hidden])'); ok('خودکشی' in F.input_value('#story'), 'back from the choices: the words are still there')
    F.evaluate("localStorage.setItem('binesh-state', JSON.stringify({ view: 'problem', step: 2, fromTab: true, draft: { story: '" + STORY_C + "', voices: [], picks: ['plan'], pre: 'plan' } }))"); F.evaluate("window.addEventListener('beforeunload', () => {})")
    F.goto('about:blank'); F.goto(BASE); F.wait_for_load_state('networkidle')
    ok(F.is_visible('#v-choose') and F.get_attribute('[data-pick="plan"]', 'aria-checked') == 'true', 'a visit saved before the new structure goes on where it was')
    F.click('#backBtn'); ok(F.is_visible('#v-tell') and F.input_value('#story') == STORY_C, 'back from the choices after a reload: to what was told, not to the first page')
    F.evaluate("localStorage.setItem('binesh-state', JSON.stringify({ view: 'home', draft: { story: '" + STORY_C + "', voices: [], picks: ['plan'] } }))"); F.goto('about:blank'); F.goto(BASE); F.wait_for_load_state('networkidle')
    ok(F.is_visible('#v-tell') and F.input_value('#story') == STORY_C, 'told on the first page, before telling had a page of its own: the words are not lost'); F.click('#s1next')
    n = len(hook()['LOG']['prompts']); F.click('#s2next'); F.wait_for_selector('#v-plan:not([hidden]) .xc', timeout=30000)
    ok([x['kind'] for x in hook()['LOG']['prompts'][n:]] == ['books', 'fx', 'plan'], 'only the chosen part is made')
    F.evaluate("localStorage.setItem('binesh-state', JSON.stringify({ ver: 2, view: 'method', draft: { story: '', voices: [], picks: [] } }))"); F.goto('about:blank'); F.goto(BASE); F.wait_for_load_state('networkidle')
    ok(F.is_visible('#v-home') and F.locator('[data-tab=method], [data-go=method], #v-method').count() == 0, 'the method page is gone; a visit saved there opens on the first page')
    F.click('[data-tab=home]'); F.click('[data-tab=contact]'); F.wait_for_selector('#v-contact:not([hidden]) .lrow')
    hrefs = F.evaluate("[...document.querySelectorAll('#v-contact a')].map(a => [a.href, a.target, a.rel])")
    ok([h[0] for h in hrefs] == ['https://www.instagram.com/foorooghmand/', 'https://wa.me/989023507918', 'mailto:Azno.psy@gmail.com'] and all(h[1] == '_blank' and 'noopener' in h[2] for h in hrefs[:2]) and 'از طریقِ ایمیل' in F.inner_text('#v-contact .help') and '0902 350 7918' in F.inner_text('#v-contact') and F.locator('#v-contact .page button').count() == 0, 'contact page: his Instagram, his WhatsApp, and under them the address for problems, questions and comments')
    shot(F, 'M13-contact', True)

    # ---- E: failures speak plainly; urgent material is handled as urgent
    hook('?thin=1')
    ctxE, E = new_page(browser, 'E', 'Asia/Tehran')
    tell(E); E.fill('#story', 'سلام این فقط یه تسته همین'); E.click('#s1next'); E.wait_for_selector('#consent:not([hidden])'); E.click('#consentYes')
    E.click('[data-pick="analysis"]'); E.click('#s2next')
    E.wait_for_selector('#genMsg:has-text("چیزِ زیادی دستگیرم نشد")', timeout=20000)
    ok(E.is_visible('#v-choose') and E.is_hidden('#busy') and E.is_enabled('#s2next'), 'too little to go on: asks for more, invents nothing')
    hook('?thin=&risk=high')
    E.go_back(); E.wait_for_selector('#v-tell:not([hidden])')
    E.fill('#story', 'دیگه نمی‌کشم. هر شب دعوا داریم و حس می‌کنم هیچ راهی نمونده و خسته شدم از همه چی.'); E.click('#s1next')
    E.click('#s2next'); E.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000)
    an = A.inner_text('#v-analysis'); ae = E.inner_text('#v-analysis')
    ok(E.locator('#v-analysis .an, #v-analysis .loop, #v-analysis .pic').count() == 0 and E.locator('#v-analysis .sec').count() >= 4, 'high risk: words only, no drawings and no loop')
    ok('لازم نیست اینو تنهایی تحمل کنی' in ae and '۱۴۸۰' in ae, 'high risk: crisis note on top')
    ok(E.locator('#v-analysis .lines a[href="tel:1480"]').count() == 1 and E.locator('#v-analysis .lines a[href="tel:115"]').count() == 1 and E.locator('#v-analysis .lede, #v-analysis .along').count() == 0, 'the numbers can be tapped')
    rows = E.locator('#v-analysis [data-open]')
    ok(rows.nth(0).get_attribute('data-open') == 'therapy' and 'قدمِ بعدیِ درست' in rows.nth(0).inner_text() and E.locator('#v-analysis [data-pair]').count() == 0, 'high risk: therapy offered first, no partner invite')
    E.click('#v-analysis [data-open="therapy"]'); E.wait_for_selector('#v-session:not([hidden])'); ok(E.locator('#v-session .tp').count() == 0 and E.is_visible('#fName'), 'from a result: the form, and no choice of a therapist in it (his wish)')
    E.fill('#fName', 'مهسا'); E.fill('#fContact', '@m'); E.click('#sessGo'); E.wait_for_selector('#sessDone:not([hidden])', timeout=10000)
    ok(E.locator('#doneWa a').count() == 0, 'high risk: no way to WhatsApp under the form'); hook('?risk=none')
    shot(E, 'M7-sent')

    # ---- Q: someone they fear may look at the phone
    hook('?flags=violence&risk=watch')
    ctxQ, Q = new_page(browser, 'Q')
    tell(Q); Q.fill('#story', 'از واکنشش می‌ترسم. گوشیم رو چک می‌کنه و نمی‌ذاره دوستام رو ببینم.'); Q.click('#s1next'); Q.wait_for_selector('#consent:not([hidden])'); Q.click('#consentYes')
    Q.click('[data-pick="plan"]'); Q.click('[data-pick="therapy"]'); Q.fill('#pName', 'ن'); Q.fill('#pContact', '@n_test'); Q.click('#s2next'); Q.wait_for_selector('#v-plan:not([hidden]) .xc', timeout=30000)
    ok(Q.evaluate("JSON.parse(localStorage.getItem('binesh-forms')).every(f => f.hush && !f.problem && !f.contact)"), 'fear at home: the form that went along keeps no words on the phone'); ok(Q.locator('#busyWa a').count() == 0, 'fear at home: nothing of it goes to WhatsApp')
    qp = Q.inner_text('#v-plan')
    ok('٪' not in qp, 'fear at home: no success rates')
    box = lambda s: Q.evaluate("s => { const b = document.querySelector(s).getBoundingClientRect(); return [b.top, b.bottom, b.height]; }", s)
    ok('حواست به امنیتت باشه' in qp and '116 016' not in qp and 'پاکش کن' not in qp and box('#v-plan .alert')[2] < 100, 'fear at home: the note is one line, like an alert (his wish: open it took half the screen)')
    ok(box('#v-plan .tip')[0] - box('#v-plan .alert')[1] >= 36 and Q.evaluate("getComputedStyle(document.querySelector('#v-plan .tip')).fontSize") == '17px', 'the line under it has room, and is as large as the text of a page')
    Q.click('#v-plan .alert summary'); qp = Q.inner_text('#v-plan'); ok('همین حالا پاکش کن' in qp and Q.is_visible('#v-plan .lines'), 'a tap opens it')
    ok('حواست به امنیتت باشه' in qp and '116 016' in qp and '۱۲۳' not in qp and 'نقشه‌ی امنیتِ بی‌سروصدا' in qp and Q.locator('#v-plan [data-pair]').count() == 0, 'fear at home: safety note with the numbers of the country the phone is in, and quiet plan, no partner code')
    said = []; Q.on('request', lambda r: said.append((r.post_data or '') + r.url)); nums = lambda: [a.get_attribute('href') for a in Q.locator('#v-plan .lines dd a').all()]
    ok(nums() == ['tel:116016', 'tel:110'] and Q.input_value('#v-plan [data-land]') == 'de', 'each number is one tap away')
    Q.select_option('#v-plan [data-land]', 'ca'); ok(nums() == ['tel:911', 'https://findahelpline.com/countries/ca'], 'another country, other numbers; where one is missing, a directory of that country')
    Q.select_option('#v-plan [data-land]', '-'); ok(nums() == ['https://findahelpline.com'] and 'همون‌جایی که هستی' in Q.inner_text('#v-plan .lines'), 'somewhere else: no number that does not work there')
    Q.select_option('#v-plan [data-land]', 'ir'); Q.wait_for_timeout(500); Q.reload(); Q.wait_for_selector('#v-plan:not([hidden]) .alert'); ok(Q.is_hidden('#v-plan .lines'), 'folded up again when the page is opened anew'); Q.click('#v-plan .alert summary'); ok(nums() == ['tel:123', 'tel:110'] and Q.input_value('#v-plan [data-land]') == 'ir', 'the choice stays'); ok(not any('land' in x for x in said), 'nobody else hears of the country')
    lands = [o.get_attribute('value') for o in Q.locator('#v-plan [data-land] option').all()]
    def works(l): Q.select_option('#v-plan [data-land]', l); n = nums(); return any(re.fullmatch(r'tel:\d{3,}', x) for x in n) and all(re.fullmatch(r'tel:\d{3,}|https://findahelpline\.com/countries/' + l, x) for x in n) and Q.evaluate('document.documentElement.scrollWidth <= innerWidth')
    ok(len(lands) == 20 and all(works(l) for l in lands if l != '-'), 'every country in the list has numbers that can be called'); Q.select_option('#v-plan [data-land]', 'de'); Q.wait_for_timeout(400)
    shot(Q, 'M9-quiet', True)
    Q.click('#v-plan [data-open="consult"]'); Q.wait_for_selector('#v-consult:not([hidden]) .optc', timeout=30000); ok(Q.locator('#v-consult .fan').count() == 1 and Q.locator('#v-consult .optc:visible').count() == 1, 'fear at home: the possibilities look as they do for everybody')
    Q.go_back(); Q.wait_for_selector('#v-plan:not([hidden]) .xc')
    Q.click('#v-plan .xc >> nth=0'); Q.wait_for_selector('#v-exercise:not([hidden]) .steps li')
    Q.click('#v-exercise .alert summary'); ok('Lundy Bancroft' not in Q.inner_text('#v-exercise') and 'همین حالا پاکش کن' in Q.inner_text('#v-exercise'), 'quiet exercise shows the erase button')
    Q.click('[data-tab=archive]')
    ok('یه ماجرای قبلی' in Q.inner_text('#v-archive .ar') and 'دیر اومدن' not in Q.inner_text('#v-archive'), 'fear at home: the title is not shown in the archive')
    Q.click('#v-archive .lrow[data-story]'); Q.wait_for_selector('#v-story:not([hidden]) .alert'); Q.click('#v-story .alert summary'); qs = Q.inner_text('#v-story')
    ok('همین حالا پاکش کن' in qs and 'گوشیم رو چک' not in qs and 'دیر اومدن' not in qs and Q.locator('#v-story [data-open="plan"]').count() == 1, 'fear at home: the story page offers to erase and does not show their words')
    hook('?flags=&risk=none')

    # ---- admin: sees urgency, level, voice and its text
    A.goto(BASE + '#admin'); A.wait_for_selector('#adminForm:not([hidden])')
    A.fill('#adminKey', 'test-admin'); A.click('#adminForm button[type=submit]')
    A.wait_for_selector('#reqList .req', timeout=8000)
    urgent = A.inner_text('#reqList .req:has-text("مهسا")')
    ok(A.locator('#reqList .req').count() == len(hook()['DB']['requests']) and 'فوری' in urgent and 'نیاز به درمان' in urgent and 'فکرِ آسیب به خود' in urgent, 'admin: the urgent form is flagged')
    mine = A.locator('#reqList .req:has-text("آرین تست")'); own = A.locator('#reqList .req:has-text("خودش انتخاب کرده: آرین فروغمند")'); ok(own.count() == 2 and own.nth(0).locator('.field').input_value() == 'آرین فروغمند' and 'خودش انتخاب کرده' not in mine.inner_text() + urgent and mine.locator('.field').input_value() == '', 'admin: whom somebody chose stands on the form; where nobody did, the field waits for him')
    ok(A.locator('#reqList audio').count() == 1 and A.locator('#reqList details.heard').count() == 1, 'admin: voice and its automatic text on the linked form')
    shot(A, 'M8-admin', True)

    # ---- wipe
    B.click('[data-tab=home]'); B.click('#v-home [data-wipe]'); B.click('#wipeYes')
    B.wait_for_selector('#toast:has-text("پاک شد")', timeout=8000)
    ok(B.evaluate("['binesh-cases', 'binesh-shapes', 'binesh-forms', 'binesh-requested'].every(k => localStorage.getItem(k) === null)"), 'wipe clears everything')

    # ---- G: an archive that opens by e-mail, on two phones
    KEYS = "['binesh-cases', 'binesh-shapes', 'binesh-forms', 'binesh-requested', 'binesh-mail', 'binesh-consent'].filter(k => localStorage.getItem(k) !== null)"
    def code(): return re.search(r'\d{6}', hook()['MAILS'][-1]['subject']).group()
    def sign_in(pg, mail):
        pg.click('[data-tab=archive]'); pg.click('#v-archive [data-go=mail]'); pg.wait_for_selector('#mailForm:not([hidden])'); pg.fill('#mailIn', mail); pg.click('#mailGo')
        pg.wait_for_selector('#codeMail:not([hidden])', timeout=8000); pg.locator('#codeNum').press_sequentially(code()); pg.wait_for_selector('#v-archive:not([hidden])', timeout=8000)
    Q.click('#v-story [data-open="plan"]'); Q.wait_for_selector('#v-plan:not([hidden]) .xc')
    qm = Q.evaluate("JSON.parse(localStorage.getItem('binesh-mail')).mail") and Q.locator('#v-plan :is([data-go=mail],[data-keep])').count() == 0; Q.click('[data-tab=archive]')
    ok(qm and Q.locator('#v-archive :is([data-go=mail],[data-keep])').count() == 0 and Q.locator('#v-archive [data-wipe]').count() == 1 and D.locator('#v-home :is([data-go=mail],[data-keep])').count() == 0, 'e-mail and link: not offered on the first page, nor to someone who has to fear a person at home')
    A.goto(BASE); A.wait_for_load_state('networkidle'); A.click('[data-tab=archive]'); n = A.locator('#v-archive .ar').count(); titles = A.locator('#v-archive .ar .lt').all_inner_texts(); ok(any('حرف زدن بدونِ دعوا' in x for x in titles) and all('دیر اومدن' not in x for x in titles), 'archive: a story is called by where it wants to get to, not by the problem (his wish)')
    A.click('#v-archive .chip[data-to="analysis"] >> nth=0'); A.wait_for_selector('#v-analysis:not([hidden]) .sec'); ok(A.locator('#v-analysis .hint [data-go=mail]').count() == 1 and A.locator('#v-analysis .hint [data-keep]').count() == 1, 'e-mail: under a result, one line says how to keep it for good, by the link or by e-mail')
    tell(A); record(A, '#bigMic', 1200); A.wait_for_selector('[data-clips="story"] .cst:text("ذخیره شد")', timeout=15000); A.fill('#story', 'یه ماجرای تازه که هنوز نفرستادمش.')
    A.click('[data-tab=archive]'); A.click('#v-archive .box [data-go=mail]'); A.wait_for_selector('#v-mail:not([hidden])'); ok('هر کی به این ایمیل دسترسی داشته باشه' in A.inner_text('#v-mail') and A.is_visible('#backBtn') and A.is_hidden('#codeMail'), 'e-mail: it says who will be able to open the archive')
    A.fill('#mailIn', 'sara@'); A.click('#mailGo'); ok('درست به نظر نمیاد' in A.inner_text('#mailMsg') and not hook()['MAILS'], 'e-mail: a slip in the address is noticed before anything is sent')
    hook('?mail=login'); A.fill('#mailIn', 'Sara.Test@example.com'); A.click('#mailGo'); A.wait_for_selector('#mailMsg:has-text("الان کار نمی‌کنه")', timeout=8000); hook('?mail=later'); A.click('#mailGo'); A.wait_for_selector('#mailMsg:has-text("ایمیل نرفت")', timeout=8000); hook('?mail=ok')
    ok(A.is_enabled('#mailGo') and A.input_value('#mailIn') == 'Sara.Test@example.com', 'e-mail: when sending fails the page says so, and the address is still there')
    A.press('#mailIn', 'Enter'); A.wait_for_selector('#codeMail:not([hidden])', timeout=8000)
    ok('sara.test@example.com' in A.inner_text('#mailLead') and A.is_disabled('#codeAgain') and 'میره توی همون مسیر' in A.inner_text('#codeMail') and hook()['MAILS'][-1]['to'] == '<sara.test@example.com>', 'e-mail: the code is on its way'); shot(A, 'M15-code', True)
    A.reload(); A.wait_for_load_state('networkidle'); ok(A.is_visible('#codeMail') and 'sara.test@example.com' in A.inner_text('#mailLead'), 'e-mail: someone who went to look for the code finds the page as they left it')
    bad = '%06d' % ((int(code()) + 1) % 1000000); A.locator('#codeNum').press_sequentially(bad); A.wait_for_selector('#codeNote:has-text("کد درست نیست")', timeout=8000); ok(A.input_value('#codeNum') == '', 'e-mail: a wrong code is refused')
    A.locator('#codeNum').press_sequentially(' ' + ''.join('۰۱۲۳۴۵۶۷۸۹'[int(d)] for d in code())); A.wait_for_selector('#toast:has-text("به ایمیلت وصل شد")', timeout=8000)
    ar = A.inner_text('#v-archive'); ok(A.locator('#v-archive .ar').count() == n and A.locator('#v-archive .ar .lt').all_inner_texts() == titles and 'sa…@example.com' in ar and 'sara.test' not in ar and 'همین گوشی و همین مرورگر' not in ar, 'e-mail: the sixth digit opens it; everything is where it was'); shot(A, 'M16-archive-mail', True)
    ok('sara.test@example.com' not in A.evaluate('JSON.stringify(localStorage)') and 'sara' not in json.dumps(hook()['DB']), 'e-mail: the address stays neither on the phone nor in the tables')
    A.click('#v-archive .lrow[data-story] >> nth=-1'); A.wait_for_selector('#v-story:not([hidden]) [data-kept] .cplay', timeout=8000); ok(True, 'e-mail: an old recording still plays')
    tell(A); A.click('#s1next'); A.wait_for_selector('#v-choose:not([hidden])'); A.click('[data-pick="analysis"]'); A.click('#s2next'); A.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000)
    last = hook()['DB']['cases'][-1]; ok(HEARD in last['data']['heard'] and last['data']['voices'][0].startswith(last['device'] + '/') and A.locator('#v-analysis .hint [data-go=mail]').count() == 0, 'e-mail: what was recorded before signing in is still heard afterwards')
    # the second phone
    ctxG, G = new_page(browser, 'G'); G.click('[data-tab=archive]'); G.wait_for_selector('#v-archive [data-go=mail]', timeout=8000); shot(G, 'M17-new-phone')
    G.click('#v-archive [data-go=mail]'); ok(G.inner_text('#mailT') == 'مسیرت رو باز کن', 'e-mail: a new phone asks for the address of an archive that exists'); G.go_back(); G.wait_for_selector('#v-archive:not([hidden])')
    sign_in(G, 'sara.test@example.com'); G.wait_for_selector('#toast:has-text("مسیرت باز شد")', timeout=8000)
    ok(G.locator('#v-archive .ar').count() == n + 1 and G.locator('#v-archive .svc.bar').count() == 1 and 'آرین تست' not in G.inner_text('#v-archive'), 'e-mail: the same archive on another phone')
    G.click('#v-archive .lrow[data-story] >> nth=-1'); G.wait_for_selector('#v-story:not([hidden]) [data-kept] .cplay', timeout=8000); G.click('#v-story [data-form]'); G.wait_for_selector('#v-form:not([hidden]) .kv'); fo = G.inner_text('#v-form')
    ok('آرین تست' in fo and '@test_user' in fo and G.locator('#v-form [data-kept] .cplay').count() == 1, 'e-mail: with the recordings, and the form that was sent')
    G.reload(); G.wait_for_load_state('networkidle'); G.click('[data-tab=archive]'); ok(G.locator('#v-archive .ar').count() == n + 1 and G.is_hidden('#consent'), 'e-mail: and it stays, without asking for consent twice')
    tell(G); G.fill('#story', 'از گوشیِ دوم هم یه چیزی میگم که تو همون مسیر باشه.'); G.click('#s1next'); G.click('[data-pick="consult"]'); G.click('#s2next'); G.wait_for_selector('#v-consult:not([hidden]) .optc', timeout=30000)
    A.reload(); A.wait_for_selector('#toast:has-text("اگه خودت نبودی")', timeout=8000); ok(True, 'e-mail: when another phone has come in, the first one says so')
    A.click('[data-tab=archive]'); A.wait_for_timeout(300); ok(A.locator('#v-archive .ar').count() == n + 2 and 'روی یه گوشی یا مرورگرِ دیگه هم بازه' in A.inner_text('#v-archive'), 'e-mail: what is told on one phone is there on the other; it says how many are in')
    # leaving, from here and from there
    A.click('#v-archive [data-others]'); A.wait_for_selector('#toast:has-text("فقط روی همین گوشی")', timeout=8000); ok(A.locator('#v-archive [data-others]').count() == 0 and A.locator('#v-archive .ar').count() == n + 2, 'e-mail: the other phones can be put out')
    G.reload(); G.wait_for_selector('#toast:has-text("دیگه روی این گوشی باز نیست")', timeout=8000); ok(G.is_visible('#v-archive') and 'هنوز چیزی اینجا نیست' in G.inner_text('#v-archive') and 'دیر اومدن' not in G.evaluate('JSON.stringify(localStorage)'), 'e-mail: the phone that was put out keeps nothing')
    sign_in(G, 'sara.test@example.com'); G.wait_for_selector('#v-archive .ar'); G.click('#v-archive [data-ask=leave]'); shot(G, 'M18-leave'); G.click('#askNo'); G.click('#v-archive [data-ask=leave]'); G.click('#askYes'); G.wait_for_selector('#toast:has-text("خارج شدی")', timeout=8000)
    ok(G.evaluate(KEYS) in ([], ['binesh-mail']) and 'on":true' not in str(G.evaluate("localStorage.getItem('binesh-mail')")) and G.is_visible('#v-home'), 'e-mail: leaving takes everything off this phone')
    sign_in(G, 'sara.test@example.com'); G.wait_for_selector('#v-archive .ar'); ok(G.locator('#v-archive .ar').count() == n + 2, 'e-mail: and the archive opens again whenever they like')
    # another address: the archive leaves the old one, whole, with a recording that was not sent yet
    tell(A); record(A, '#bigMic', 1300); A.wait_for_selector('[data-clips="story"] .cst:text("ذخیره شد")', timeout=15000)
    A.click('[data-tab=archive]'); A.click('#v-archive [data-ask=part]'); ok('از این ایمیل جدا بشه؟' in A.inner_text('#askSheet'), 'e-mail: it can leave the address'); A.click('#askYes'); A.wait_for_selector('#toast:has-text("جدا شد")', timeout=8000)
    ok(A.is_hidden('#askSheet') and A.locator('#v-archive .ar').count() == n + 2 and A.locator('#v-archive .box [data-go=mail]').count() == 1 and not hook()['DB']['accounts'], 'e-mail: then it is on this phone only, with everything in it')
    tell(A); A.click('#s1next'); A.click('[data-pick="analysis"]'); A.click('#s2next'); A.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000); ok(HEARD in hook()['DB']['cases'][-1]['data']['heard'], 'e-mail: and the recording is heard')
    G.reload(); G.wait_for_selector('#toast:has-text("دیگه روی این گوشی باز نیست")', timeout=8000); hook('?newday=1'); sign_in(A, 'sara.new@example.com'); sign_in(G, 'sara.new@example.com'); G.wait_for_selector('#v-archive .ar'); ok(G.locator('#v-archive .ar').count() == n + 3 and 'sa…@example.com' in G.inner_text('#v-archive'), 'e-mail: tied to the new address, it opens on the other phone again')
    # erasing on one phone erases for all
    A.click('[data-tab=archive]'); A.click('#v-archive [data-wipe]'); ok('از همه‌ی گوشی‌هایی که مسیرت روشون بازه' in A.inner_text('#wipeSheet'), 'e-mail: erasing says that it is for every phone'); A.click('#wipeYes'); A.wait_for_selector('#toast:has-text("پاک شد")', timeout=8000)
    G.reload(); G.wait_for_selector('#toast:has-text("دیگه روی این گوشی باز نیست")', timeout=8000); st = hook(); ok('هنوز چیزی اینجا نیست' in G.inner_text('#v-archive') and not st['DB']['accounts'] and not st['DB']['logins'], 'e-mail: erased here, gone there')
    hook('?maillogin='); ctxH, H = new_page(browser, 'H'); H.click('[data-tab=archive]'); H.wait_for_timeout(600); ok(H.locator('[data-go=mail]:visible').count() == 0, 'e-mail: as long as the site has no mailbox, nothing of this is shown')

    # ---- X: the mailbox is connected on the owner's page, and the waiting page shows the way in: whoever closes it may come back in another browser (31 Dec 2026)
    def asks(pg, text, *picks): # tells it, picks, and stands on the waiting page
        tell(pg); pg.fill('#story', text); pg.click('#s1next')
        if pg.is_visible('#consentYes'): pg.click('#consentYes')
        pg.wait_for_selector('#v-choose:not([hidden])')
        for x in picks: pg.click(f'[data-pick="{x}"]')
        pg.click('#s2next'); pg.wait_for_selector('#busy:not([hidden])', timeout=9000)
    hook('?slow=1500&newday=1&prices='); asks(H, STORY_C, 'analysis'); ok(H.is_visible('#busyKeep') and H.is_hidden('#busyTie') and 'همین‌جاست' in H.inner_text('#busyHint'), 'waiting page: without a mailbox it offers the link alone'); H.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000)
    ctxX, X = new_page(browser, 'X'); X.goto(BASE + '#admin'); X.reload(); X.wait_for_selector('#adminForm:not([hidden])'); X.fill('#adminKey', 'test-admin'); X.click('#adminForm .btn'); X.wait_for_selector('#boxForm', timeout=10000); shot(X, 'M20a-admin-mailbox', True)
    ok(X.input_value('#boxMail') == X.evaluate('AZNO.help.mail') and X.locator('#mailSet a[href="https://myaccount.google.com/apppasswords"][target=_blank]').count() == 1 and X.evaluate("document.querySelector('#mailSet').getBoundingClientRect().top >= document.querySelector('#reqList').getBoundingClientRect().bottom") and 'اختیاریه' in X.inner_text('#mailSet'), 'his page: a mailbox can be connected, with the way to its password; since there is the link it does not stand in his way')
    X.fill('#boxMail', 'azno.test@gmail.com'); X.fill('#boxPass', 'my own password'); X.click('#boxGo'); X.wait_for_selector('#boxMsg:has-text("رمزِ خودِ جیمیل اینجا کار نمی‌کنه")', timeout=8000); X.fill('#boxMail', 'codes@azno.test'); X.fill('#boxPass', 'abcd efgh ijkl mnoq'); X.click('#boxGo'); X.wait_for_selector('#boxMsg:has-text("قبول نکرد")', timeout=8000)
    ok(not hook()['VAULT'] and X.input_value('#boxMail') == 'codes@azno.test', 'his page: what does not work is not kept, and he reads why')
    X.fill('#boxPass', 'abcd efgh ijkl mnop'); X.click('#boxGo'); X.wait_for_selector('#boxOff', timeout=8000); ok('codes@azno.test' in X.inner_text('#mailSet') and X.locator('#boxPass').count() == 0 and not re.search('abcd ?efgh', X.evaluate('JSON.stringify(localStorage) + document.documentElement.innerHTML')) and 'وصل شد' in hook()['MAILS'][-1]['subject'], 'his page: it is connected, has written to itself, and the password is nowhere to be seen')
    X.click('#boxNew'); X.wait_for_selector('#boxForm'); ok(X.input_value('#boxMail') == 'codes@azno.test' and X.input_value('#boxPass') == '', 'his page: another one can take its place'); X.click('#adminReload'); X.wait_for_timeout(500)
    ctxY, Y = new_page(browser, 'Y'); hook('?slow=3500'); asks(Y, STORY_C, 'analysis'); ok(Y.is_visible('#busyKeep.btn') and Y.is_visible('#busyTie.linkish') and Y.evaluate("document.querySelector('#busyTie').getBoundingClientRect().bottom < innerHeight"), 'waiting page: the link and, quieter, the way in by e-mail stand there at once, on the first screen'); shot(Y, 'M20b-wait-mail')
    Y.click('#busyTie'); ok(Y.is_visible('#v-mail') and Y.is_hidden('#busy') and Y.inner_text('#mailT') == 'جوابت رو همه‌جا ببین', 'waiting page: from there to the address'); Y.click('#backBtn'); a = Y.is_visible('#busy') and Y.is_hidden('#v-mail'); Y.click('#busyTie'); Y.go_back(); Y.wait_for_timeout(300); ok(a and Y.is_visible('#busy'), 'and back again, with the button here and the one of the browser')
    Y.click('#busyTie'); Y.fill('#mailIn', 'mina.test@example.com'); Y.click('#mailGo'); Y.wait_for_selector('#codeMail:not([hidden])', timeout=8000); Y.locator('#codeNum').press_sequentially(code()); Y.wait_for_selector('#codeNote:has-text("کدت درسته")', timeout=8000); ok(not hook()['DB']['accounts'], 'waiting page: while something is being written into the story, the code waits')
    Y.wait_for_selector('#v-archive .ar', timeout=40000); ok(Y.locator('#v-archive .ar').count() == 1 and len(hook()['DB']['accounts']) == 1 and Y.is_hidden('#busy'), 'then the story goes along by itself')
    asks(Y, STORY_B, 'analysis'); ok(Y.is_hidden('#busyMail') and 'با ایمیلت، از هر گوشی و مرورگری می‌بینیش' in Y.inner_text('#busyHint'), 'waiting page: whoever is in already reads where the answer will be'); Y.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000)
    ctxZ, Z = new_page(browser, 'Z'); Z.click('[data-tab=archive]'); Z.wait_for_selector('#v-archive [data-go=mail]', timeout=8000); ok('با لینکی که نگه داشتی، یا با ایمیلت' in Z.inner_text('#v-archive'), 'another browser: an empty archive says how to open it'); hook('?codeage=60000'); sign_in(Z, 'mina.test@example.com'); Z.wait_for_selector('#v-archive .ar'); ok(Z.locator('#v-archive .ar').count() == 2, 'and both answers are there')
    ctxT, T = new_page(browser, 'T'); hook('?flags=violence'); asks(T, STORY_C, 'analysis'); a = T.is_visible('#busyMail'); T.wait_for_selector('#busySteps li[data-s=write].on', timeout=20000); T.wait_for_timeout(300); ok(a and T.is_hidden('#busyMail') and 'یکی دو دقیقه' in T.inner_text('#busyHint'), 'waiting page: once the story turns out to be one of fear, the offer goes'); hook('?flags='); T.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000)
    ctxU, U = new_page(browser, 'U'); asks(U, 'شوهرم وقتی عصبانی میشه کتکم می‌زنه و گوشیم رو چک می‌کنه.', 'analysis'); ok(U.is_hidden('#busyMail'), 'waiting page: with clear words of danger it never stands there'); U.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000)
    for c in (ctxX, ctxY, ctxZ, ctxT, ctxU, ctxH): c.close()
    hook('?slow=900')

    # ---- L: a link to one's own archive (his yes, 31 Dec 2026): kept with a tap, and it opens everything in any other browser, without an address and without a code
    def seen(p): # what the page does when somebody comes back to it
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    def visit(link, tag): # another browser, opened by the link
        c, g = new_page(browser, tag); g.goto('about:blank'); g.goto(link); return c, g
    def kept(p): return p.evaluate("(JSON.parse(localStorage.getItem('binesh-link')) || {}).k || ''")
    hook('?slow=3500&newday=1&flags=&risk=none&gate=&prices=&codeage=900001&nobox=1&maillogin='); base, had, was = (len(hook()['DB'][k]) for k in ('cases', 'links', 'logins')); came = lambda: len(hook()['DB']['logins']) - was
    ctxI, I = new_page(browser, 'I'); ctxI.route('https://wa.me/**', lambda r: r.fulfill(content_type='text/html', body='WA')); ctxI.grant_permissions(['clipboard-read', 'clipboard-write'], origin='http://localhost:8080'); asks(I, STORY_C, 'analysis')
    ok(I.evaluate("document.querySelector('#busyKeep.btn').getBoundingClientRect().bottom < innerHeight") and len(hook()['DB']['links']) == had, 'link: the waiting page offers it, on the first screen; nothing is made before somebody wants it')
    I.click('#busyKeep'); I.wait_for_selector('#linkWa[href]', timeout=8000); t = I.inner_text('#linkSheet'); to, text = WA(I, '#linkWa'); LINK = re.search(r'http\S+', text).group(); shot(I, 'M21a-link')
    ok(to == 'https://wa.me/' and re.fullmatch(re.escape(BASE) + '#MY-[2-9A-HJKMNP-Z]{26}', LINK) and 'فقط برای خودمه' in text and not re.search('روان|درمان|مشکل|تحلیل', text) and 'به کسی نده' in t and 'توی واتساپ برای خودم بفرست' in t and I.is_hidden('#linkOld'), 'link: one tap sends it to themselves in WhatsApp, and the message says nothing about what the site is for')
    ok(len(hook()['DB']['links']) == had + 1 and LINK[-26:] not in json.dumps(hook()['DB']), 'link: the server keeps only a fingerprint of it')
    I.click('#linkCopy'); I.wait_for_selector('#toast:has-text("کپی شد")'); a = I.evaluate('navigator.clipboard.readText()') == LINK and I.is_hidden('#linkAt')
    with I.expect_popup() as pop: I.click('#linkWa')
    pop.value.close(); I.click('#linkNo'); ok(a and I.is_hidden('#linkSheet') and I.is_visible('#busy') and I.locator('#busyKeep.linkish').count() == 1 and 'با لینکت، از هر گوشی و مرورگری می‌بینیش' in I.inner_text('#busyHint'), 'link: it can be copied as well; once it is kept, the button rests'); shot(I, 'M21b-kept')
    # another browser, while the answer is still being made
    ctxJ, J = visit(LINK, 'J'); J.wait_for_selector('[data-door=yes]', timeout=8000); t = J.inner_text('#v-archive'); shot(J, 'M21c-ask')
    ok(J.url == BASE and 'اگه کسِ دیگه‌ای برات فرستاده، بازش نکن' in t and 'روی همین گوشی' not in t and came() == 0 and J.evaluate("document.querySelector('[data-door=yes]').getBoundingClientRect().bottom < document.querySelector('.capn').getBoundingClientRect().top"), 'link: another browser asks first, because somebody else may have sent it; the key is out of the address bar')
    J.click('[data-door=no]'); ok(J.is_visible('#v-home') and kept(J) == '' and came() == 0, 'link: no means no'); J.reload(); J.wait_for_load_state('networkidle'); ok(J.is_visible('#v-home'), 'link: and it does not ask again by itself')
    J.goto('about:blank'); J.goto(LINK); J.wait_for_selector('[data-door=yes]'); J.reload(); J.wait_for_selector('[data-door=yes]', timeout=8000); J.click('[data-door=yes]'); J.wait_for_selector('#toast:has-text("مسیرت باز شد")', timeout=8000); t = J.inner_text('#v-archive')
    ok('جوابت داره آماده میشه' in t and 'یه جای دیگه هم بازه' in t and J.locator('#v-archive .ar').count() == 1 and kept(J) == LINK[-26:] and came() == 1, 'link: then everything is there, also while the answer is being made'); shot(J, 'M21d-in', True)
    I.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000); ok(I.locator('#v-analysis .hint [data-keep]').count() == 0, 'link: under the answer nothing more is offered to somebody who has it'); seen(J); J.reload(); J.wait_for_selector('#v-archive :text("جوابت آماده‌ست")', timeout=15000); J.click('#v-archive .lrow:has-text("جوابت آماده‌ست")'); J.wait_for_selector('#v-analysis:not([hidden]) .sec'); ok('دیر اومدن براتون' in J.inner_text('#v-analysis'), 'link: and the answer comes to both')
    I.reload(); I.wait_for_selector('#toast:has-text("اگه خودت نبودی")', timeout=8000); I.click('[data-tab=archive]'); ok('یه جای دیگه هم بازه' in I.inner_text('#v-archive') and I.locator('#v-archive [data-ask=only]').count() == 1 and I.locator('#v-archive [data-go=mail]').count() == 0, 'link: the first browser says that another one has come in')
    I.goto('about:blank'); I.goto(LINK); I.wait_for_selector('#v-archive:not([hidden]) .ar', timeout=8000); I.wait_for_timeout(300); ok(I.locator('[data-door]').count() == 0 and I.is_hidden('#toast'), 'link: where the archive is open already it simply opens')
    # whatever is told there from now on is seen by whoever else has it: that is said once more before the first word goes out
    hook('?slow=700'); tell(J); J.fill('#story', STORY_B); J.click('#s1next'); ok(J.is_visible('#consentVia') and 'هر جای دیگه‌ای که همین مسیر بازه هم دیده میشه' in J.inner_text('#consentVia'), 'link: a browser that came in by it reads who will see what is told there'); shot(J, 'M21e-sheet'); J.click('#consentYes'); J.click('[data-pick="consult"]'); J.click('#s2next'); J.wait_for_selector('#v-consult:not([hidden]) .optc', timeout=30000)
    tell(J); J.fill('#story', STORY_C); J.click('#s1next'); ok(J.is_visible('#v-choose') and J.is_hidden('#consent'), 'link: but only once'); I.reload(); I.wait_for_function("document.querySelectorAll('#v-archive .ar').length === 2", timeout=10000); I.click('.by', force=True); ok(I.is_hidden('#consentVia'), 'link: and what was told on one is there on the other')
    # no connection, a link that was cut off, and one that never was
    ctxK, K1 = new_page(browser, 'K2'); down = lambda r: r.abort(); K1.goto('about:blank'); ctxK.route('http://localhost:8000/**', down); K1.goto(LINK); K1.wait_for_selector('[data-door=again]', timeout=8000); a = 'به سرور وصل نشد' in K1.inner_text('#v-archive'); ctxK.unroute('http://localhost:8000/**', down); errors[:] = [x for x in errors if not (x.startswith('K2: ') and 'ERR_FAILED' in x)]; K1.click('[data-door=again]'); K1.wait_for_selector('[data-door=yes]', timeout=8000); ok(a, 'link: without a connection it can be tried again')
    K1.goto('about:blank'); K1.goto(LINK[:-4]); K1.wait_for_selector('#v-archive :text("این لینک کامل نرسیده")', timeout=8000); K1.goto('about:blank'); K1.goto(LINK[:-1] + ('2' if LINK[-1] != '2' else '3')); K1.wait_for_selector('#v-archive :text("این لینک دیگه کار نمی‌کنه")', timeout=8000); K1.click('#v-archive [data-tab=tell]'); a = K1.is_visible('#v-tell'); K1.click('[data-tab=archive]'); ok(a and 'هنوز چیزی اینجا نیست' in K1.inner_text('#v-archive') and 'با لینکی که نگه داشتی.' in K1.inner_text('#v-archive'), 'link: one that was cut off or never was says so, and does not stay in the way')
    # a browser with something of its own, and one that is in another archive
    asks(K1, STORY_B, 'analysis'); K1.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000); ok(K1.locator('#v-analysis .hint [data-keep]').count() == 1, 'link: under an answer one line offers it'); K1.click('[data-tab=archive]'); K1.click('#v-archive .box [data-keep]'); K1.wait_for_selector('#linkWa[href]'); K1.evaluate("Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true })"); K1.click('#linkCopy'); OTHER = K1.inner_text('#linkAt'); ok(OTHER.startswith(BASE + '#MY-') and OTHER != LINK, 'link: where a browser does not let us copy, it stands there to be copied by hand'); K1.click('#linkNo')
    J.goto('about:blank'); J.goto(OTHER); J.wait_for_selector('#v-archive :text("این گوشی به یه مسیرِ دیگه وصله")', timeout=8000); J.click('[data-door=ok]'); ok(J.locator('#v-archive .ar').count() == 2, 'link: a browser is in one archive at a time')
    K1.goto('about:blank'); K1.goto(LINK); K1.wait_for_selector('[data-door=yes]'); ok('هر چی روی همین گوشی گفتی هم، میره توی همون مسیر' in K1.inner_text('#v-archive'), 'link: what this browser has goes along, and it says so before'); K1.click('[data-door=yes]'); K1.wait_for_function("document.querySelectorAll('#v-archive .ar').length === 3", timeout=10000); ok('۲ جای دیگه هم بازه' in K1.inner_text('#v-archive'), 'link: now it is open in three places')
    # leaving, and coming back by the same link
    K1.click('#v-archive [data-ask=out]'); ok('فقط با لینکش دوباره باز میشه' in K1.inner_text('#askSheet'), 'link: whoever leaves is told that only the link brings them back'); K1.click('#askYes'); K1.wait_for_selector('#toast:has-text("خارج شدی")', timeout=8000); ok(kept(K1) == '' and 'دیر اومدن' not in K1.evaluate('JSON.stringify(localStorage)') and K1.is_visible('#v-home'), 'link: leaving takes everything off this browser')
    K1.goto('about:blank'); K1.goto(LINK); K1.wait_for_selector('[data-door=yes]'); K1.click('[data-door=yes]'); K1.wait_for_function("document.querySelectorAll('#v-archive .ar').length === 3", timeout=10000)
    # somebody else has got hold of it: one browser stays, all the others are out, and the link is dead
    J.click('[data-tab=archive]'); J.reload(); J.wait_for_selector('#v-archive .ar'); J.click('#v-archive [data-keep]'); J.wait_for_selector('#linkWa[href]'); a = J.is_visible('#linkOld'); J.click('#linkOld [data-ask=only]'); shot(J, 'M21f-only'); b = J.is_hidden('#linkSheet') and 'لینکی که نگه داشتی دیگه کار نمی‌کنه' in J.inner_text('#askSheet'); J.click('#askYes'); J.wait_for_selector('#toast:has-text("فقط روی همین گوشی")', timeout=8000); J.wait_for_timeout(500)
    ok(a and b and J.locator('#v-archive .ar').count() == 3 and J.locator('#v-archive .box [data-keep]').count() == 1 and kept(J) == '' and came() == 0, 'link: one tap, and the archive is here alone, with everything in it')
    for g in (I, K1): g.reload(); g.wait_for_selector('#toast:has-text("دیگه روی این گوشی باز نیست")', timeout=8000)
    ok('هنوز چیزی اینجا نیست' in I.inner_text('#v-archive') and 'دیر اومدن' not in I.evaluate('JSON.stringify(localStorage)') and kept(I) == '', 'link: the others keep nothing, not even the browser it began in'); I.goto('about:blank'); I.goto(LINK); I.wait_for_selector('#v-archive :text("این لینک دیگه کار نمی‌کنه")', timeout=8000); ok(True, 'link: and the old one opens nothing any more')
    # a new one, an address later on, and erasing
    J.click('#v-archive .box [data-keep]'); J.wait_for_selector('#linkWa[href]'); NEW = re.search(r'http\S+', WA(J, '#linkWa')[1]).group(); J.evaluate("document.querySelector('#linkWa').addEventListener('click', e => e.preventDefault())"); J.click('#linkWa'); J.click('#linkNo'); ok(NEW != LINK and 'هر جایی که لینکش رو باز کنی' in J.inner_text('#v-archive'), 'link: a new one can be had at once')
    I.goto('about:blank'); I.goto(NEW); I.wait_for_selector('[data-door=yes]'); I.click('[data-door=yes]'); I.wait_for_function("document.querySelectorAll('#v-archive .ar').length === 3", timeout=10000); hook('?maillogin=' + urllib.parse.quote('codes@azno.test abcd efgh ijkl mnop')); I.reload(); I.wait_for_selector('#v-archive [data-go=mail]', timeout=8000)
    sign_in(I, 'lina.test@example.com'); I.wait_for_selector('#toast:has-text("به ایمیلت وصل شد")', timeout=8000); t = I.inner_text('#v-archive'); J.reload(); J.wait_for_selector('#v-archive .ar'); J.wait_for_timeout(500); ok('li…@example.com' in t and I.locator('#v-archive .ar').count() == 3 and J.locator('#v-archive .ar').count() == 3 and 'با همین ایمیل' in J.inner_text('#v-archive') and J.locator('#v-archive [data-keep]').count() == 0, 'link: an archive with a link can get an address, and nobody falls out')
    J.click('#v-archive [data-wipe]'); J.click('#wipeYes'); J.wait_for_selector('#toast:has-text("پاک شد")', timeout=8000); st = hook()['DB']; ok(kept(J) == '' and len(st['cases']) == base and len(st['links']) == had, 'link: erased on one, erased everywhere, the links too')
    # fear at home: no link, and one from before opens nothing any more
    hook('?maillogin=&newday=1'); ctxE, E1 = new_page(browser, 'E2'); asks(E1, STORY_C, 'analysis'); E1.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000); E1.click('#v-analysis .hint [data-keep]'); E1.wait_for_selector('#linkWa[href]'); OLD = re.search(r'http\S+', WA(E1, '#linkWa')[1]).group(); E1.click('#linkNo'); hook('?flags=violence'); asks(E1, STORY_B, 'analysis'); E1.wait_for_selector('#v-analysis:not([hidden]) .fold, #v-analysis:not([hidden]) details', timeout=30000); hook('?flags=')
    a = E1.locator('#v-analysis [data-keep]').count(); E1.click('[data-tab=archive]'); I.goto('about:blank'); I.goto(OLD); I.wait_for_selector('#v-archive :text("این لینک دیگه کار نمی‌کنه")', timeout=8000); ok(a == 0 and E1.locator('#v-archive [data-keep]').count() == 0 and 'فقط از همین گوشی و همین مرورگر' in E1.inner_text('#v-archive'), 'link: where somebody is afraid at home there is none, and an older one is dead')
    for c in (ctxI, ctxJ, ctxK, ctxE): c.close()
    hook('?slow=900')

    # ---- Y: Mr. Foroughmand reads an answer before it goes out, while he has switched that on (31 Dec 2026)
    def look(p): # what the page does by itself now and then, or when somebody comes back to it
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    KEEPS = 'JSON.stringify(localStorage)'; hook('?slow=700&newday=1&gate=&codeage=900001&maillogin=' + urllib.parse.quote('codes@azno.test abcd efgh ijkl mnop')); base = len(hook()['DB']['cases'])
    ctxX, X = new_page(browser, 'X2'); X.goto(BASE + '#admin'); X.reload(); X.wait_for_selector('#adminForm:not([hidden])'); X.fill('#adminKey', 'test-admin'); X.click('#adminForm .btn'); X.wait_for_selector('#gateOn', timeout=10000)
    ok(not X.is_checked('#gateOn') and 'خاموشه' in X.inner_text('#gateSet') and X.inner_text('#waitList') == '', 'approval, his page: off until he switches it on')
    ctxV, V = new_page(browser, 'V2'); X.click('#gateSet .sw'); X.wait_for_selector('#toast:has-text("روشن شد")'); ok(X.is_checked('#gateOn') and 'الان جوابی منتظرِ تأییدت نیست' in X.inner_text('#waitList') and [x['data'] for x in hook()['DB']['settings'] if x['id'] == 'gate'] == [{'on': True}], 'approval, his page: one tap, and it is on')
    tell(V); V.fill('#story', STORY_C); V.click('#s1next'); a = V.is_hidden('#consentRead'); V.click('#consentYes'); V.click('[data-pick="analysis"]'); V.click('#s2next'); V.wait_for_selector('#consent:not([hidden])'); V.wait_for_timeout(300)
    ok(a and V.is_visible('#consentRead') and 'آقای فروغمند حرفات و جوابت رو می‌خونه' in V.inner_text('#consentRead') and len(hook()['DB']['cases']) == base, 'approval: a page that was open before learns it now: people read that he reads it before anything goes to him'); shot(V, 'M20c-sheet')
    ok(V.evaluate("(() => { const b = document.querySelector('#consentNo').getBoundingClientRect(); return b.bottom <= innerHeight && b.top > 0; })()"), 'and the buttons of the sheet are in sight, however long it is')
    V.click('#consentYes'); V.wait_for_selector('#busyTitle:has-text("جوابت پیشِ آقای فروغمنده")', timeout=30000); t = V.inner_text('#busy'); shot(V, 'M20d-with-him')
    ok('آقای فروغمند جوابت رو می‌خونه' in t and 'تا یکی دو روز' in t and 'با ایمیل خبرم کن' in t and names(V.locator('#busySteps li.on')) == ['آقای فروغمند جوابت رو می‌خونه'], 'approval: written; the waiting page says where the answer is'); ok('دیر اومدن براتون' not in V.evaluate(KEEPS) and 'دیر اومدن براتون' in json.dumps(hook()['DB'], ensure_ascii=False), 'approval: and the phone does not have it')
    V.reload(); V.wait_for_selector('#busyTitle:has-text("جوابت پیشِ آقای فروغمنده")', timeout=10000); V.click('#busyStop'); V.wait_for_selector('#v-home:not([hidden])'); ok('جوابت پیشِ آقای فروغمنده' in V.inner_text('#homeExtra') and V.input_value('#story') == '' and V.inner_text('#toTell') == 'روایتت رو بگو', 'approval: whoever leaves it finds it on the first page; the story is off the table')
    asks(V, STORY_B, 'consult'); V.wait_for_selector('#busyTitle:has-text("جوابت پیشِ آقای فروغمنده")', timeout=30000); ok(V.is_hidden('#consent') and len(hook()['DB']['cases']) == base + 2, 'approval: another story can be told meanwhile, and nobody is asked twice'); V.click('#busyStop'); ok(V.locator('#homeExtra .lrow').count() == 2, 'both wait on the first page')
    V.click('[data-tab=archive]'); ok(V.locator('#v-archive .ar').count() == 2 and 'داره آماده میشه' in V.inner_text('#v-archive') and names(V.locator('#v-archive .ar .lt >> nth=0'))[0].startswith('روایتِ تو'), 'approval: in the archive they have no name yet')
    # he reads, changes and lets go
    X.click('#adminReload'); X.wait_for_function("document.querySelectorAll('#waitList .rev').length === 2", timeout=10000); r = X.evaluate("['#waitList', '#reqList'].map(s => document.querySelector(s).getBoundingClientRect().top)"); X.click('#waitList [data-rev] >> nth=0'); X.wait_for_selector('#waitList .revb'); t = X.inner_text('#waitList .revb'); shot(X, 'M20e-review', True)
    ok(r[0] < r[1] and STORY_C in t and 'برداشتِ کلی و کتاب‌ها' in t and X.input_value('#waitList [data-ed="analysis|summary"]').startswith('دیر اومدن براتون') and X.evaluate("[...document.querySelectorAll('#waitList textarea')].every(t => t.scrollHeight <= t.clientHeight + 4)"), 'approval, his page: the oldest first; the story, what it stands on, and the whole answer to read')
    c1 = hook()['DB']['cases'][base]['id']; now = lambda: next(x['data'] for x in hook()['DB']['cases'] if x['id'] == c1)
    X.fill('#waitList [data-ed="analysis|summary"]', 'این جمله رو خودم نوشتم.'); X.wait_for_timeout(1900); ok(now()['analysis']['summary'] == 'این جمله رو خودم نوشتم.', 'approval, his page: a change is saved by itself')
    n = X.locator('#waitList .bit').count(); cut = X.inner_text('#waitList .bit:has([data-cut="analysis|sections.1"]) h4'); X.click('[data-cut="analysis|sections.1"]'); X.wait_for_selector('#waitList .bit.off'); X.click('[data-cut="analysis|first"]'); X.wait_for_function("document.querySelectorAll('#waitList .bit.off').length === 2"); X.click('[data-cut="analysis|first"]'); X.wait_for_function("document.querySelectorAll('#waitList .bit.off').length === 1")
    X.fill('#waitList [data-ed="analysis|seek"]', ''); X.click('#waitList [data-let]'); X.wait_for_selector('#toast:has-text("یه بارِ دیگه بزن")', timeout=8000); ok(n >= 4 and now()['analysis']['sections'][1].get('off') and now()['analysis']['seek'] == '' and 'hold_analysis' in now() and now()['hold_analysis'], 'approval, his page: one tap is no yes yet, and what he wrote last is saved')
    look(V); V.wait_for_timeout(700); ok('این جمله رو خودم' not in V.evaluate(KEEPS), 'approval: until then the phone sees nothing of it')
    X.click('#waitList [data-let]'); X.wait_for_function("document.querySelectorAll('#waitList .rev').length === 1", timeout=10000); ok(now()['hold_analysis'] is None, 'approval, his page: his yes: it goes out, and off his list')
    V.click('.brand'); V.wait_for_timeout(400); V.reload(); V.wait_for_selector('#homeExtra :text("جوابت آماده‌ست")', timeout=15000); ok('جوابت پیشِ آقای فروغمنده' in V.inner_text('#homeExtra'), 'approval: the first page says that one is there, and the other still with him'); V.click('#homeExtra .lrow:has-text("جوابت آماده‌ست")'); V.wait_for_selector('#v-analysis:not([hidden]) .sec'); t = V.inner_text('#v-analysis'); shot(V, 'M20f-answer', True)
    ok('این جمله رو خودم نوشتم.' in t and cut not in t and 'کِی بهتره با درمانگر' not in t and '٪' in t, 'approval: they read what he let go, as he left it')
    # a page that is still open on the waiting page goes on by itself; whoever left an address hears of it
    ctxW, W = new_page(browser, 'W2'); W.wait_for_timeout(300); tell(W); W.fill('#story', STORY_C); W.click('#s1next'); ok(W.is_visible('#consentRead'), 'approval: from then on the sheet says it before anything is told'); W.click('#consentYes'); W.click('[data-pick="plan"]'); W.click('#s2next'); W.wait_for_selector('#busyTitle:has-text("جوابت پیشِ آقای فروغمنده")', timeout=30000)
    W.click('#busyTie'); t = W.inner_text('#v-mail'); ok('به همین ایمیل خبر میدیم' in t and 'خبرِ آماده شدنِ جوابت' in t, 'approval: the page with the address says what it is kept for'); W.fill('#mailIn', 'nora.test@example.com'); W.click('#mailGo'); W.wait_for_selector('#codeMail:not([hidden])', timeout=8000); W.locator('#codeNum').press_sequentially(code()); W.wait_for_selector('#busy:not([hidden])', timeout=10000); W.wait_for_selector('#toast:has-text("به همین ایمیل خبر میدیم")')
    ok('جوابت پیشِ آقای فروغمنده' in W.inner_text('#busy') and W.is_hidden('#busyMail') and json.dumps(hook()['DB']).count('nora.test') == 1, 'approval: tied while it waits, and back on the waiting page'); n = len(hook()['MAILS'])
    X.click('#adminReload'); X.wait_for_function("document.querySelectorAll('#waitList .rev').length === 2", timeout=10000); X.click('#waitList [data-rev] >> nth=1'); X.wait_for_selector('#waitList .revb'); X.click('#waitList [data-let]'); X.wait_for_selector('#toast:has-text("یه بارِ دیگه بزن")', timeout=8000); X.click('#waitList [data-let]'); X.wait_for_function("document.querySelectorAll('#waitList .rev').length === 1", timeout=10000)
    look(W); W.wait_for_selector('#v-plan:not([hidden]) .xc', timeout=20000); ok(W.is_hidden('#busy'), 'approval: the open page goes on by itself'); m = hook()['MAILS'][n:]; link = re.search(r'http://localhost:8080/#path', m[0]['text']); ok([x['to'] for x in m] == ['<nora.test@example.com>'] and link and 'nora.test' not in json.dumps(hook()['DB']), 'approval: they get one message with a link, and their address is gone')
    W.goto(link.group(0)); W.wait_for_selector('#v-archive:not([hidden]) .ar', timeout=10000); W.wait_for_timeout(500); W3 = ctxW.new_page(); W3.goto(link.group(0)); W3.wait_for_selector('#v-archive:not([hidden]) .ar', timeout=10000); a = W.url == W3.url == BASE; ctxS, S1 = new_page(browser, 'S2'); S1.close(); S2 = ctxS.new_page(); S2.goto(BASE + '#path'); S2.wait_for_selector('#v-mail:not([hidden])', timeout=10000); ok(a and S2.inner_text('#mailT') == 'مسیرت رو باز کن' and S2.url == BASE, 'the link leads to the archive where it is open, and anywhere else to the page where it is opened')
    X.click('#gateSet .sw'); X.wait_for_selector('#toast:has-text("خاموش شد")'); ok(X.locator('#waitList .rev').count() == 1 and not X.is_checked('#gateOn'), 'approval, his page: off again; what waits stays there for him')
    S2.click('.brand'); S2.wait_for_timeout(400); S2.reload(); S2.wait_for_load_state('networkidle'); tell(S2); S2.fill('#story', STORY_C); S2.click('#s1next'); a = S2.is_hidden('#consentRead'); S2.click('#consentYes'); S2.click('[data-pick="analysis"]'); S2.click('#s2next'); S2.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=30000); ok(a, 'approval: switched off, nothing of it is to be seen, and answers go out by themselves')
    for c in (ctxX, ctxV, ctxW, ctxS): c.close()
    hook('?gate=&slow=900')

    # ---- payment: a card number inside Iran, PayPal everywhere else; people send a receipt, and only the owner's yes starts the work (his wish, 28 Dec 2026)
    from PIL import Image, ImageDraw
    import io, tempfile
    TMP = tempfile.mkdtemp()
    def receipt(name, tone=0): # an invented picture, larger than what goes to the server
        im = Image.new('RGB', (1800, 3000), '#f4f6f8'); d = ImageDraw.Draw(im); d.rectangle((150, 200, 1650, 2600), fill='white')
        for i in range(14): d.rectangle((250, 500 + i * 130, 700 + (i * 97 + tone) % 300, 540 + i * 130), fill='#8fa1ac')
        im.save(f'{TMP}/{name}.png'); return f'{TMP}/{name}.png'
    ONE, TWO = receipt('one'), receipt('two', 55); open(f'{TMP}/note.txt', 'w').write('no picture')
    open(f'{TMP}/slip.pdf', 'wb').write(b'%PDF-1.4\n' + b'% invented\n' * 40)
    def shopper(tag, zone): return new_page(browser, tag, zone)
    def told(p, text, *picks): # tells it, and picks
        tell(p); p.fill('#story', text); p.click('#s1next')
        if p.is_visible('#consentYes'): p.click('#consentYes')
        p.wait_for_selector('#v-choose:not([hidden])')
        for x in picks: p.click(f'[data-pick="{x}"]')
    def slip(p): # from the prices to the card number or PayPal
        p.click('#payGo'); p.wait_for_selector('#slip:not([hidden]) .slip', timeout=20000)
    def send(p, f=ONE, to=''): # picks the picture and sends it
        p.set_input_files('#proofIn', f); p.wait_for_selector('.drop.on')
        if to: p.fill('#payTo', to)
        p.click('#proofGo'); p.wait_for_selector('#payBody .trail', timeout=20000)
    def look(p): # what the page does by itself now and then, or when somebody comes back to it
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    def owner(tag='OW'):
        c, p = new_page(browser, tag); p.goto(BASE + '#admin'); p.reload(); p.wait_for_selector('#adminForm:not([hidden])'); p.fill('#adminKey', 'test-admin'); p.click('#adminForm .btn'); p.wait_for_selector('#adminBox:not([hidden]) #setForm'); return c, p
    def fresh(a, n): a.click('#adminReload'); a.wait_for_function(f"document.querySelectorAll('.fresh').length === {n}", timeout=10000)
    def yes(a, tag): # a yes needs two taps, so that nobody says it by mistake
        b = a.locator('.fresh', has_text=tag).locator('[data-pay-yes]'); b.click(); b.click()
    ORDER = lambda i=-1: hook()['DB']['orders'][i]
    SETS = lambda: next((x['data'] for x in hook()['DB']['settings'] if x['id'] == 'pay'), None) # what he has filled in
    TAG = lambda i=-1: ORDER(i)['id'].replace('-', '')[:8].upper()
    PRICES = lambda p: p.locator('#v-choose [data-cost]').all_inner_texts()
    KEPT = "k => Object.keys(localStorage).some(x => localStorage.getItem(x).includes(k))"
    hook('?maillogin=' + urllib.parse.quote('codes@azno.test abcd efgh ijkl mnop')); hook('?newday=1&slow=900&prices='); ctxK, K = shopper('K', 'Asia/Tehran'); told(K, STORY_C, 'analysis'); ok(PRICES(K) == ['', '', ''] and K.inner_text('#pickLess') == '' and K.is_hidden('#pickZone') and 'تومان' not in body_text(K), 'as long as the owner has not switched it on, nothing of payment is to be seen')

    # his page: he types in the card, the link and the prices himself
    ctxOW, OW = owner(); ok('فعلاً خاموشه' in OW.inner_text('#paySet') and OW.locator('#checkList').inner_text() == '' and not OW.is_checked('#setOn'), 'his page says that payment is off')
    def fill(**v):
        for k, x in v.items(): OW.fill('[data-set="' + k.replace('__', '.') + '"]', x)
    fill(card='۱۲۳۴ ۵۶۷۸ ۱۲۳۴ ۵۶۷۱', name='آزمایشِ آزمایشی', link='aznotest', eta='چند ساعت', ir__analysis='۱۱۱۰۰۰', ir__consult='222,000', ir__plan='۳۳۳٬۰۰۰', ir__all='۶۶۶۰۰۰', world__analysis='۱۱', world__consult='22', world__plan='۳۳٫۵')
    OW.click('#setForm .sw'); OW.click('#setGo'); OW.wait_for_selector('.set .bad'); shot(OW, 'M19-admin-wrong', True)
    ok(OW.evaluate("[...document.querySelectorAll('.set .bad')].map(e => e.dataset.set).join()") == 'card,link,ir.all' and not SETS() and 'ذخیره نشد' in OW.inner_text('#setMsg') and OW.input_value('[data-set="name"]') == 'آزمایشِ آزمایشی', 'a digit that is wrong, a link that is none, and «all three» that is not cheaper: red, and nothing is saved')
    fill(card='1234 5678 1234 5670', link='paypal.me/aznotest', ir__all='۵۵۵۰۰۰'); OW.click('#setGo'); OW.wait_for_selector('#setMsg:has-text("هنوز روشن نمیشه")'); ok('هر سه با هم (یورو)' in OW.inner_text('#setMsg') and not SETS()['on'] and not OW.is_checked('#setOn'), 'one price is missing: saved, but not switched on, and it says which one')
    fill(world__all='۵۵'); OW.click('#setForm .sw'); OW.click('#setGo'); OW.wait_for_selector('#setMsg:has-text("پرداخت روشنه")'); d = SETS()
    ok(d['on'] and d['card'] == '1234567812345670' and d['link'] == 'https://paypal.me/aznotest' and d['world'] == {'analysis': 1100, 'consult': 2200, 'plan': 3350, 'all': 5500} and OW.input_value('[data-set="card"]') == '۱۲۳۴ ۵۶۷۸ ۱۲۳۴ ۵۶۷۰' and 'روشنه' in OW.inner_text('#paySet .hint'), 'everything there: payment is on')

    # the prices
    K.wait_for_timeout(500); K.reload(); K.wait_for_selector('[data-cost=plan]:has-text("تومان")'); shot(K, 'M20-choose', True)
    ok(PRICES(K) == ['۱۱۱٬۰۰۰ تومان', '۲۲۲٬۰۰۰ تومان', '۳۳۳٬۰۰۰ تومان'] and K.inner_text('#pickLess') == 'سه تای اول رو با هم بگیری، ۱۱۱٬۰۰۰ تومان کمتر میشه.' and 'داخلِ ایرانه' in K.inner_text('#pickZone') and K.locator('[data-pick=therapy] [data-cost]').count() == 0 and not K.evaluate(KEPT, '1234567812345670'), 'each has its price; all three together cost less, and that is written there; the card number is not on the phone yet')
    K.click('#pickZone [data-region]'); w = PRICES(K); K.click('#pickZone [data-region]'); ok(w == ['۱۱ یورو', '۲۲ یورو', '۳۳٫۵۰ یورو'] and PRICES(K)[0] == '۱۱۱٬۰۰۰ تومان', 'the region is a guess from the clock of the phone, and a tap changes it')
    K.click('#s2next'); K.wait_for_selector('#v-pay:not([hidden])'); K.wait_for_timeout(700); t = K.inner_text('#payBody'); shot(K, 'M21-pay', True)
    ok(K.locator('.gt b').all_inner_texts() == ['داخلِ ایران', 'خارج از ایران'] and 'کارت‌به‌کارت' in K.inner_text('.gt[data-region=ir]') and K.get_attribute('.gt[data-region=ir]', 'aria-checked') == 'true' and 'تعرفه‌ها رو با هر منطقه هماهنگ کردیم (PPP)، تا هر جا که هستی، «از نو» با همین کیفیت کنارت بمونه.' in t and 'روان‌درمانی' not in t and 'Purchasing' not in t, 'two cards, and why the prices are different, in the words he wanted')
    ok(K.evaluate("(() => { const r = s => document.querySelector(s).getBoundingClientRect(); return r('#payBody .band').bottom < r('#payGo').top && r('#gates').bottom <= r('#payBody .band').top + 1 && document.documentElement.scrollWidth <= innerWidth; })()"), 'the two cards, the reason and the button are on the first screen')
    front = lambda p: p.evaluate("(() => { const at = (x, y) => document.elementFromPoint(x, y).closest('.gt').dataset.region, b = document.querySelector('#gates').getBoundingClientRect(); return [at(b.left + b.width / 2, b.top + 24), at(b.left + b.width / 2, b.bottom - 60)]; })()")
    ok(front(K) == ['world', 'ir'] and K.locator('.gt svg').count() == 2, 'the one that is chosen lies in front, the other one looks out behind it')
    ok(K.inner_text('#payGo') == 'پرداختِ ۱۱۱٬۰۰۰ تومان' and 'اگه هر سه رو با هم انتخاب کنی، از قیمتِ کلی ۱۱۱٬۰۰۰ تومان کم میشه' in t and 'معمولاً چند ساعت طول می‌کشه.' in t and not hook()['DB']['orders'], 'the button says how much; nothing has happened yet')
    K.click('[data-all]'); t = K.inner_text('#payBody .bill'); ok(K.inner_text('#payGo') == 'پرداختِ ۵۵۵٬۰۰۰ تومان' and 'هر سه با هم' in t and '۱۱۱٬۰۰۰ تومان کمتر' in t and K.locator('#payBody .bill .sum').inner_text().split() == ['جمع', '۵۵۵٬۰۰۰', 'تومان'] and K.locator('#payBody .tip').count() == 0, 'all three with one tap: the discount stands on the bill')
    TOP = {'x': 70, 'y': 20}; K.click('.gt[data-region=world]', position=TOP); ok(K.inner_text('#payGo') == 'پرداختِ ۵۵ یورو' and 'با پی‌پل' in K.inner_text('#payBody > .hint'), 'a tap on the other card: euro, and PayPal'); K.wait_for_timeout(900); ok(front(K) == ['ir', 'world'] and K.locator('.swap').count() == 0, 'now that one lies in front'); K.click('.gt[data-region=ir]', position=TOP); K.wait_for_timeout(900)

    # the card number
    ctxK.grant_permissions(['clipboard-read', 'clipboard-write', 'microphone'], origin='http://localhost:8080'); slip(K); K.wait_for_timeout(600); shot(K, 'M22-card'); t = K.inner_text('#slip'); o = ORDER()
    ok(o['amount'] == 555000 and o['status'] == 'new' and o['gate'] == 'card' and not hook()['DB']['cases'][-1]['data']['job'] and '۵۵۵٬۰۰۰ تومان' in t and '۵٬۵۵۰٬۰۰۰ ریال' in t and '۱۲۳۴ ۵۶۷۸ ۱۲۳۴ ۵۶۷۰' in t and 'به نامِ آزمایشِ آزمایشی' in t, 'where the money goes: the sum, the card number, and whose it is; nothing is made yet')
    K.click('[data-put="1234567812345670"]'); K.wait_for_selector('.put:has-text("کپی شد")'); a = K.evaluate('navigator.clipboard.readText()'); K.click('.puts .put:nth-child(2)'); K.wait_for_timeout(200); ok(a == '1234567812345670' and K.evaluate('navigator.clipboard.readText()') == '5550000', 'one tap copies the number, one the sum in rial, the way a bank wants them'); K.wait_for_timeout(1900)
    ok(K.evaluate("(() => { const r = s => document.querySelector(s).getBoundingClientRect(); return r('.puts').bottom < r('#proofGo').top && r('.send h2').bottom < r('#proofGo').top && document.documentElement.scrollWidth <= innerWidth; })()") and not K.evaluate(KEPT, '1234567812345670'), 'the card, both buttons and «send your receipt» are on the first screen; the number is not kept on the phone')
    K.click('#backBtn'); ok(K.inner_text('#payGo') == 'پرداختِ ۵۵۵٬۰۰۰ تومان', '«برگشت»: back to the prices'); slip(K); K.go_back(); K.wait_for_selector('#payGo'); K.wait_for_timeout(200); slip(K); ok(len(hook()['DB']['orders']) == 1, 'and forth again: it stays the same order')
    K.reload(); K.wait_for_selector('#slip:not([hidden]) .slip'); ok('۱۲۳۴ ۵۶۷۸' in K.inner_text('#slip'), 'they come back from their bank and the page was loaded anew: it is still there')
    K.click('.brand'); K.wait_for_selector('#v-home:not([hidden])'); t = K.inner_text('#homeExtra'); K.click('#homeExtra [data-bill]'); K.wait_for_selector('.slip'); ok('فیشت رو هنوز نفرستادی' in t and '۵۵۵٬۰۰۰ تومان' in t, 'the first page leads back to it')

    # the receipt
    K.set_input_files('#proofIn', f'{TMP}/note.txt'); K.wait_for_selector('#toast:has-text("این فایل باز نشد")'); ok(K.locator('.drop.on').count() == 0, 'a file that is no picture is not taken')
    K.set_input_files('#proofIn', ONE); K.wait_for_selector('.drop.on img'); K.wait_for_timeout(900); shot(K, 'M23-picked'); ok(K.inner_text('#proofGo') == 'فرستادنِ فیش' and K.evaluate("(() => { const r = document.querySelector('.drop').getBoundingClientRect(); return r.top > 60 && r.bottom < document.querySelector('#proofGo').getBoundingClientRect().top; })()"), 'the picture is shown before it goes, and nothing lies over it')
    K.click('#proofGo'); K.wait_for_selector('#payBody .trail', timeout=20000); K.wait_for_timeout(500); shot(K, 'M24-sent', True); t = K.inner_text('#v-pay'); f = hook()['proofs']; o = ORDER()
    ok('فیشت رسید' in t and 'معمولاً چند ساعت طول می‌کشه' in t and TAG() in t and o['status'] == 'sent' and [x[0] for x in f.values()] == ['image/jpeg'] and list(f.values())[0][1] < 900000 and list(f)[0].startswith(o['id']), 'it has arrived, made smaller; what comes next, and the number of the order')
    ok(not K.evaluate("JSON.parse(localStorage.getItem('binesh-state')).draft.story"), 'the next story starts from nothing')
    for _ in range(40): # it goes out after the phone has got its answer
        if any('فیشِ تازه' in m['subject'] for m in hook()['MAILS']): break
        K.wait_for_timeout(250)
    ok(any('فیشِ تازه: ۵۵۵٬۰۰۰ تومان' in m['subject'] and 'codes@azno.test' in m['to'] for m in hook()['MAILS']), 'and the mailbox of the site hears of a new receipt')
    ok(K.is_visible('[data-tab=archive]') and K.is_visible('[data-tab=home]'), 'the bar at the bottom is there again, so nobody is stuck on this page'); K.click('.brand'); t = K.inner_text('#homeExtra'); K.click('[data-tab=archive]'); K.wait_for_selector('#v-archive:not([hidden])'); a = K.inner_text('#v-archive'); K.click('#v-archive .lrow[data-story]'); s = K.inner_text('#v-story'); shot(K, 'M25-waits', True)
    ok('فیشت داره چک میشه' in t and 'فیشت داره چک میشه' in a and s.count('فیشت داره چک میشه') == 3 and 'تومان' not in s, 'the first page, «مسیرِ من» and the story say that it is being looked at'); K.click('#v-story [data-bill]'); K.wait_for_selector('#payBody .trail'); ok(len(hook()['DB']['orders']) == 1, 'nobody is asked for the same money again')

    # his no, and his yes
    fresh(OW, 1); t = OW.inner_text('.fresh'); shot(OW, 'M26-admin', True); ok('۵۵۵٬۰۰۰ تومان' in t and 'کارت‌به‌کارت' in t and TAG() in t and OW.evaluate("document.querySelector('.fresh img').naturalWidth") > 900, 'his page shows the picture, the sum and the order')
    OW.click('[data-pay-no]'); OW.fill('#payWhy', 'مبلغش با سفارشت یکی نیست.'); OW.click('[data-pay-why=own]'); OW.wait_for_selector('.fresh', state='detached'); ok(ORDER()['status'] == 'back' and not hook()['proofs'], 'his no: the reason goes to them, and the picture is deleted')
    look(K); K.wait_for_selector('#payT:has-text("فیشت تأیید نشد")'); K.wait_for_timeout(400); shot(K, 'M27-back'); ok('مبلغش با سفارشت یکی نیست.' in K.inner_text('#payLead') and '۱۲۳۴ ۵۶۷۸' in K.inner_text('#slip'), 'they read why, on the same page, and can send another one')
    send(K, TWO, '۰۹۱۲۰۰۰۰۰۰۰'); ok('برات هم می‌فرستیمش' in K.inner_text('#payBody') and ORDER()['contact'] == '۰۹۱۲۰۰۰۰۰۰۰', 'and where the answer should be sent, if they like'); n = len(hook()['LOG']['prompts'])
    fresh(OW, 1); OW.click('[data-pay-yes]'); OW.wait_for_selector('#toast:has-text("یه بارِ دیگه بزن")'); ok(ORDER()['status'] == 'sent', 'one tap is no yes yet'); OW.click('[data-pay-yes]'); OW.wait_for_selector('.fresh', state='detached'); ok(ORDER()['status'] == 'paid' and not hook()['proofs'] and len(hook()['LOG']['prompts']) > n, 'his yes: the work begins at once, and the picture is deleted')
    look(K); K.wait_for_selector('#busy:not([hidden]), #v-analysis:not([hidden]) .sec', timeout=15000); K.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000); ok([p['kind'] for p in hook()['LOG']['prompts'][n:]].count('fx') == 1 and 'تومان' not in K.inner_text('#v-analysis') and K.locator('#v-analysis [data-open=plan]').inner_text().endswith('ببینش'), 'the page goes on by itself, up to the answer')
    K.wait_for_timeout(400); K.click('.brand'); ok(K.is_hidden('#homeExtra'), 'and nothing waits any more'); K.click('[data-tab=archive]'); K.click('#v-archive .lrow[data-story]'); t = K.inner_text('#v-story .bill'); ok('تحلیل، احتمالات، راه‌حل و تمرین' in t and TAG() in t and '۵۵۵٬۰۰۰ تومان' in t, 'the story shows what was paid for it')

    # the answer goes out as a link
    OW.click('#adminReload'); OW.wait_for_selector('[data-pay-send]', timeout=10000); OW.click('[data-pay-send]'); OW.wait_for_selector('[data-pay-sent]'); shot(OW, 'M28-admin-send', True); h = OW.get_attribute('.out a.put', 'href'); link = re.search(r'http://localhost:8080/#AZ-[0-9A-Z]{16}', urllib.parse.unquote(h)); ok(h.startswith('https://wa.me/989120000000?text=') and link, 'WhatsApp opens with the message and a link of their own')
    OW.click('[data-pay-sent]'); OW.wait_for_selector('[data-pay-sent]', state='detached'); ok(ORDER()['contact'] == '', 'and once it is sent, the number goes')
    ctxN, N = shopper('N', 'Asia/Tehran'); N.close(); N = ctxN.new_page(); N.goto(link.group(0)); N.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=15000); ok(N.url == BASE and not N.evaluate("localStorage.getItem('binesh-consent')"), 'the link opens the answer in another browser, and leaves the address bar'); N.click('[data-tab=archive]'); ok(N.locator('#v-archive .lrow[data-story]').count() == 1, 'and it stays there')
    N.goto(BASE + '#AZ-ABCDEFGH23456789'); N.wait_for_selector('#v-story:has-text("این لینک دیگه کار نمی‌کنه")'); ok(N.url == BASE, 'a link that is no good says so')

    # abroad: PayPal, with the sum in the link. The form for a therapist is free and goes along; and one more part later on, for its own price
    ctxL, L = shopper('L', 'Europe/Berlin'); told(L, STORY_B, 'analysis', 'therapy'); L.fill('#pName', 'سارا'); L.fill('#pContact', '@sara_test'); L.click('#s2next'); L.wait_for_selector('#v-pay:not([hidden])')
    ok(L.get_attribute('.gt[data-region=world]', 'aria-checked') == 'true' and 'فرمش رایگانه' in L.inner_text('#payBody .bill') and L.inner_text('#payGo') == 'پرداختِ ۱۱ یورو', 'outside Iran; the form for a therapist costs nothing'); slip(L); L.wait_for_timeout(500); shot(L, 'M29-paypal'); r = hook()['DB']['requests'][-1]
    ok(L.get_attribute('.puts a', 'href') == 'https://paypal.me/aznotest/11EUR' and L.get_attribute('.puts a', 'target') == '_blank' and 'paypal.me/aznotest' in L.inner_text('#slip') and '۱۲۳۴' not in L.inner_text('#slip') and ORDER()['gate'] == 'paypal', 'PayPal opens with the sum in it; no card number here')
    ok(r['name'] == 'سارا' and r['case_id'] == hook()['DB']['cases'][-1]['id'], 'the form is with the therapist, whether they pay or not'); send(L, f'{TMP}/slip.pdf'); to, said = WA(L, '#payBody .wa a'); ok(to == HIS(L) and '@sara_test' in said and STORY_B in said, 'while the receipt is looked at, the form can go to his WhatsApp'); ok('رسیدت رو گرفتیم' in L.inner_text('#payT') and [x[0] for x in hook()['proofs'].values()] == ['application/pdf'], 'a PDF is fine as well')
    fresh(OW, 1); ok('PDF' in OW.inner_text('.fresh .see') and '۱۱ یورو' in OW.inner_text('.fresh'), 'his page offers the PDF'); yes(OW, TAG()); OW.wait_for_selector('.fresh', state='detached'); look(L); L.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000)
    row = L.locator('#v-analysis [data-open=plan]'); ok('۳۳٫۵۰ یورو' in row.inner_text() and 'فرمِت رسیده' in L.inner_text('#v-analysis [data-open=therapy]'), 'under a result: what the other parts cost'); row.click(); L.wait_for_selector('#v-pay:not([hidden])')
    ok(L.locator('#payBody .bill > div').count() == 1 and L.locator('#payBody .tip').count() == 0 and L.inner_text('#payGo') == 'پرداختِ ۳۳٫۵۰ یورو', 'one more part: only that one'); L.click('#backBtn'); ok(L.is_visible('#v-analysis'), '«برگشت» leads back to the result')
    L.locator('#v-analysis [data-open=plan]').click(); slip(L); ok(L.get_attribute('.puts a', 'href') == 'https://paypal.me/aznotest/33.50EUR', 'with cents in the link'); send(L, TWO); L.click('#backBtn'); L.wait_for_timeout(300)
    fresh(OW, 1); ok('همین عکس برای سفارشِ' in OW.inner_text('.fresh'), 'the same picture for a second order: his page warns him'); yes(OW, TAG()); OW.wait_for_selector('.fresh', state='detached'); L.wait_for_timeout(5000); look(L); L.click('.brand'); L.wait_for_selector('#homeExtra :text("جوابت آماده‌ست")', timeout=30000); shot(L, 'M30-ready')
    ok(len([x for x in hook()['DB']['orders'] if x['status'] == 'paid']) == 3 and L.locator('#homeExtra .lrow').count() == 1, 'made while nobody looked; the first page says that it is there, and only once it is'); L.click('#homeExtra .lrow'); L.wait_for_selector('#v-plan:not([hidden])'); L.wait_for_timeout(300); L.click('.brand'); ok(L.is_hidden('#homeExtra'), 'and once it was seen, it stops saying so')
    L.click('[data-tab=archive]'); L.click('#v-archive .lrow[data-story]'); L.click('#v-story [data-open=consult]'); L.wait_for_selector('#v-pay:not([hidden])'); hook('?prices='); L.click('#payGo'); L.wait_for_selector('#v-consult:not([hidden]) .optc', timeout=40000); ok(True, 'it has become free meanwhile: it is made at once'); hook('?prices=on')

    # too little to go on: said before anybody pays; and if it only comes out afterwards, a few words more and no second payment
    ctxM, M = shopper('M', 'Asia/Tehran'); hook('?scant=1'); told(M, 'این روزها با برادرم سرد شدیم.', 'consult'); M.click('#s2next'); M.wait_for_selector('#payT:has-text("یه‌کم بیشتر بگو")', timeout=15000); shot(M, 'M31-thin'); ok(M.is_hidden('#gates') and 'تومان' not in M.inner_text('#v-pay'), 'too little to go on: they are asked for a few words more, not for money'); hook('?scant=')
    M.click('#payGo'); M.wait_for_selector('#v-tell:not([hidden])'); ok('برادرم' in M.input_value('#story'), 'and their words are still there'); M.fill('#story', 'این روزها با برادرم سرد شدیم؛ از عید به بعد.'); M.click('#s1next'); M.click('#s2next'); M.wait_for_selector('#payGo:has-text("۲۲۲")'); slip(M); send(M); hook('?thin=1'); fresh(OW, 1); yes(OW, TAG()); OW.wait_for_selector('.fresh', state='detached')
    look(M); M.wait_for_selector('#v-tell:not([hidden])', timeout=30000); M.wait_for_selector('#toast:has-text("پرداختت سرِ جاشه")'); hook('?thin='); OW.click('#adminReload'); OW.wait_for_selector('#payList :text("باید یه‌کم بیشتر بگه")', timeout=10000); ok('از عید' in M.input_value('#story'), 'paid, but it was too little after all: their words lie on the table again, and his page says so')
    M.fill('#story', 'این روزها با برادرم سرد شدیم؛ از عید به بعد. ' + STORY_C); M.click('#s1next'); M.wait_for_selector('#v-choose:not([hidden])'); ok(PRICES(M) == ['۱۱۱٬۰۰۰ تومان', 'پرداخت شده', '۳۳۳٬۰۰۰ تومان'], 'what was paid for stays paid'); n = len(hook()['DB']['orders']); M.click('#s2next'); M.wait_for_selector('#v-consult:not([hidden]) .optc', timeout=40000); ok(len(hook()['DB']['orders']) == n, 'a few words more, and it goes on without paying again')
    # prices that change under their eyes, and a text that is corrected after the order
    told(M, STORY_B, 'analysis'); M.click('#s2next'); M.wait_for_selector('#v-pay:not([hidden])'); hook('?prices=dear'); M.click('#payGo'); M.wait_for_selector('#payMsg:has-text("قیمت‌ها تازه عوض شده")', timeout=10000); ok(M.inner_text('#payGo') == 'پرداختِ ۱۲۱٬۰۰۰ تومان', 'a new price is shown before anybody pays it'); hook('?prices=on'); M.wait_for_timeout(300); M.reload(); M.wait_for_selector('#payGo:has-text("۱۱۱")'); slip(M); n = len(hook()['DB']['orders']); c = ORDER()['case_id']
    M.click('.brand'); tell(M); M.fill('#story', STORY_B + ' فرداش هم حرف نزدیم.'); M.click('#s1next'); M.click('#s2next'); M.wait_for_selector('#payGo:has-text("۱۱۱")'); slip(M); o = ORDER(); ok(len(hook()['DB']['orders']) == n and o['case_id'] == c and 'فرداش' in [x for x in hook()['DB']['cases'] if x['id'] == c][0]['data']['story'], 'they correct their text before they pay: it stays one story and one order')

    # somebody may be in danger: no price, no card number, the numbers for help first
    ctxO, O = shopper('O', 'Asia/Tehran'); O.wait_for_timeout(500); told(O, 'دیگه نمی‌کشم، گاهی به خودکشی فکر می‌کنم.', 'analysis'); ok(PRICES(O) == ['', '', ''] and '۱۴۸۰' in O.inner_text('#riskBox') and O.is_hidden('#pickZone'), 'words of danger: the numbers, and no price'); k = len(hook()['DB']['orders']); O.click('#s2next'); O.wait_for_selector('#busy:not([hidden])'); ok('معمولاً یکی دو دقیقه' in O.inner_text('#busy') and 'روز' not in O.inner_text('#busyHint'), 'nobody who may be in danger is told to wait for days'); O.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000); ok(len(hook()['DB']['orders']) == k and 'تومان' not in O.inner_text('#v-analysis'), 'and the answer comes without paying')
    hook('?says=' + urllib.parse.quote('دیگه نمی‌خوام زنده باشم')); tell(O); record(O, '#bigMic', 1300); O.wait_for_selector('[data-clips="story"] .cst:text("ذخیره شد")', timeout=15000); O.click('#s1next'); O.click('[data-pick="analysis"]'); O.click('#s2next'); O.wait_for_selector('#payT:has-text("لازم نیست پرداخت کنی")', timeout=15000); O.wait_for_timeout(400); shot(O, 'M32-care', True)
    ok('۱۴۸۰' in O.inner_text('#payBody') and O.is_hidden('#gates') and 'تومان' not in O.inner_text('#v-pay') and O.inner_text('#payGo') == 'ادامه', 'said aloud: the page of payment gives way to the numbers'); O.click('#payGo'); O.wait_for_selector('#v-analysis:not([hidden]) .sec', timeout=40000); ok(len(hook()['DB']['orders']) == k, 'nobody pays there'); hook('?says=')
    hook('?care=1'); told(O, 'این روزها همش فکر می‌کنم کاش صبح دیگه چشمام باز نشه.', 'plan'); O.click('#s2next'); O.wait_for_selector('#payT:has-text("لازم نیست پرداخت کنی")', timeout=15000); ok('۱۴۸۰' in O.inner_text('#payBody'), 'written in other words: it is read by the quick model'); hook('?care=')

    # what is erased, and what stays; and off again
    K.click('.brand'); told(K, STORY_C, 'plan'); K.click('#s2next'); slip(K); send(K); o = ORDER()['id']; K.click('[data-tab=archive]'); K.click('#v-archive [data-wipe]'); t = K.inner_text('#wipeSheet'); ok('کِی و چقدر پرداخت شده' in t and 'هنوز داره چک میشه' in t, 'erasing says what stays, and that a payment is still being looked at'); K.click('#wipeYes'); K.wait_for_selector('#toast:has-text("پاک شد")', timeout=10000)
    d = [x for x in hook()['DB']['orders'] if x['id'] == o][0]; ok(not hook()['proofs'] and not d['device'] and not d['case_id'] and not d['contact'] and K.evaluate("['binesh-bills','binesh-receipts'].every(k => !JSON.parse(localStorage.getItem(k) || '[]').length)"), 'gone: the story, the receipt, and who it was'); fresh(OW, 1); ok('همه‌چیز رو پاک کرده' in OW.inner_text('.fresh') and OW.locator('.fresh [data-pay-yes]').count() == 0, 'his page says so'); OW.click('[data-pay-gone]'); OW.wait_for_selector('.fresh', state='detached')
    OW.click('#setForm .sw'); OW.click('#setGo'); OW.wait_for_selector('#setMsg:has-text("پرداخت خاموشه")'); told(K, STORY_C, 'analysis'); K.reload(); K.wait_for_load_state('networkidle'); K.wait_for_timeout(400); ok(PRICES(K) == ['', '', ''], 'he switches it off: everything is free again')
    hook('?prices=')
    browser.close()

print('\n'.join(checks))
print('ERRORS:', json.dumps(errors, ensure_ascii=False))
sys.exit(1 if errors or any(c.startswith('FAIL') for c in checks) else 0)
