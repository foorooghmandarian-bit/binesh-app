# A short check of the real site with a fake microphone: python3 tests/live.py
# It records one voice, asks for an analysis (a real one, if the keys are set) and sends a therapy form with test values, opens the
# archive, then wipes everything it made (the app's own "wipe"), so nothing is left on the server.
import os, re, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get('BASE', 'https://foorooghmandarian-bit.github.io/binesh-app/')
ORIGIN = re.match(r'https?://[^/]+', BASE).group(0)
SHOTS = os.environ.get('SHOTS', '')
errors, checks, seen = [], [], []
# invented; typed after the wordless voice
STORY = 'چند ماهه هر وقت همسرم دیر میاد و خبر نمیده دعوامون میشه. من با گله شروع می‌کنم و اون میره تو اتاق و در رو می‌بنده. بعدش دو روز قهریم.'

def ok(cond, label):
    checks.append(('PASS ' if cond else 'FAIL ') + label)

def shot(page, name, full=False):
    if SHOTS:
        page.wait_for_timeout(300)
        page.screenshot(path=f'{SHOTS}/{name}.png', full_page=full)

with sync_playwright() as p:
    proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    browser = p.chromium.launch(
        args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'],
        **({'proxy': {'server': proxy}} if proxy else {}))
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='fa-IR')
    ctx.grant_permissions(['microphone'], origin=ORIGIN)
    page = ctx.new_page()
    page.on('console', lambda m: m.type == 'error' and not re.search(r'status of (401|404|422|429|503)', m.text) and errors.append(m.text))
    page.on('pageerror', lambda e: errors.append('uncaught: ' + str(e)))
    page.on('response', lambda r: '/functions/v1/api' in r.url and seen.append(r.status))
    page.goto(BASE + '?t=' + os.urandom(3).hex())
    page.wait_for_load_state('networkidle')
    try:
        ok(page.evaluate("document.fonts.ready.then(() => document.fonts.check('16px Estedad', 'از نو'))"), 'font is loaded')
        ok(page.evaluate("fetch('manifest.webmanifest').then(r => r.json()).then(m => m.icons.length)") == 3, 'app manifest is served')
        ok(page.locator('#v-home .intro li').count() == 3 and page.locator('.tab:visible').count() == 4, 'the first page: what this is and how it goes; the four pages below')
        shot(page, 'L1-home')
        page.click('#toTell'); page.wait_for_selector('#v-tell:not([hidden])'); ok(page.is_visible('#bigMic') and page.is_visible('#story'), '«روایتِ من»: speak or write'); shot(page, 'L1-tell')

        # one voice
        page.click('#bigMic'); page.wait_for_selector('#consent:not([hidden])')
        ok('۱۸ سال' in page.inner_text('#consent'), 'consent names the 18+ rule')
        page.click('#consentYes')
        page.wait_for_selector('#recBar:not([hidden]):not(.up)', timeout=10000); page.wait_for_timeout(2500); page.click('#recDone')
        page.wait_for_selector('[data-clips="story"] .cst:text("ذخیره شد")', timeout=30000)
        ok('متن' not in page.inner_text('[data-clips="story"]'), 'voice is only "saved"')
        shot(page, 'L2-saved')

        # analysis + therapy together
        page.click('#s1next'); page.wait_for_selector('#v-choose:not([hidden])')
        page.click('[data-pick="analysis"]'); page.click('[data-pick="therapy"]')
        page.fill('#pName', 'تستِ فنی'); page.fill('#pContact', '@binesh_test'); page.fill('#pTimes', 'تست')
        priced = page.locator('#v-choose [data-cost]').first.inner_text().strip() # payment is switched on: as far as the card number, and no receipt is sent
        if priced:
            page.go_back(); page.wait_for_selector('#v-tell:not([hidden])'); page.fill('#story', STORY); page.click('#s1next'); page.wait_for_selector('#v-choose:not([hidden])')
        page.click('#s2next')
        if priced:
            page.wait_for_selector('#v-pay:not([hidden]) #payGo'); shot(page, 'L3-pay', True); page.click('#payGo'); page.wait_for_selector('#slip:not([hidden]) .slip', timeout=30000)
            ok(len(page.inner_text('.slip .no').strip()) > 8, 'payment is on: the page says where the money goes'); page.click('.brand')
        DONE = 'true' if priced else "document.querySelector('#genMsg').textContent.trim() || !document.querySelector('#v-analysis').hidden"
        page.wait_for_function(DONE, timeout=240000); page.wait_for_timeout(800)
        msg = page.inner_text('#genMsg').strip()
        if msg and 'راه‌اندازی' not in msg: # the test microphone only beeps, so there is nothing to understand in it
            ok('بنویس' in msg or 'بیشتر بگو' in msg, 'a voice with no words in it: nothing is invented, the page asks for more → ' + msg)
            page.go_back(); page.wait_for_selector('#v-tell:not([hidden])')
            page.fill('#story', STORY); page.click('#s1next'); page.wait_for_selector('#v-choose:not([hidden])')
            page.click('#s2next'); page.wait_for_function("!document.querySelector('#busy').hidden", timeout=20000)
            page.wait_for_function("document.querySelector('#busy').hidden", timeout=240000); page.wait_for_timeout(800)
            msg = page.inner_text('#genMsg').strip()
        if priced: pass
        elif page.is_visible('#v-analysis'):
            text = page.inner_text('#v-analysis')
            ok(page.locator('#v-analysis .sec').count() >= 4 and len(text) > 1200, 'a real analysis came back')
            shot(page, 'L3-analysis', True)
            print('ANALYSIS:\n' + text[:3000])
        else:
            ok('راه‌اندازی' in msg and 'فرمت رسید' in msg, 'without the AI key: a calm "not ready yet" note, and the therapy form still arrives → ' + msg)
            shot(page, 'L3-not-ready')

        # archive: the form that was sent, with its voice to listen to again
        page.click('[data-tab=archive]'); page.wait_for_selector('#v-archive [data-form]'); shot(page, 'L5-archive', True)
        page.click('#v-archive [data-form]'); page.wait_for_selector('#v-form [data-kept] .cplay', timeout=20000); page.click('#v-form [data-kept] .cplay')
        page.wait_for_selector('#v-form [data-kept] .cplay.playing', timeout=20000); ok(True, 'archive: the voice of the form plays again')

        lib = page.evaluate("fetch('model/library.json').then(r => r.json())")
        ok(len(lib['research']) >= 131 and len(lib['books']) >= 37, 'the public library file is served')
    finally:
        # always remove what this run made
        try:
            page.goto(BASE); page.wait_for_load_state('networkidle')
            page.click('[data-tab=home]'); page.click('#v-home [data-wipe]'); page.click('#wipeYes')
            page.wait_for_selector('#toast:has-text("پاک شد")', timeout=60000) # erasing takes a few seconds on the real server
            ok(page.evaluate("localStorage.getItem('binesh-cases')") is None, 'wipe clears the phone')
        except Exception as e:
            ok(False, 'wipe failed: ' + str(e)[:200])
    browser.close()

print('\n'.join(checks))
print('API statuses:', seen)
print('ERRORS:', errors)
sys.exit(1 if errors or any(c.startswith('FAIL') for c in checks) else 0)
