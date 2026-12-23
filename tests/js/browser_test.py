# -*- coding: utf-8 -*-
"""End-to-end browser test: real PINS server, real Edge/Chrome (headless, DevTools protocol), the Quote Desk UI served from web/.

Usage: python -I browser_test.py <path-to-msedge-or-chrome> [output-dir]
Before driving the UI it calls tools/qa/emulate_build.py (where the edition needs a build step) and removes the generated files afterwards.
THAT STEP IS A PYTHON EMULATION OF THE BUILD, NOT THE REAL TOOL (see docs/STATUS.md). Python 3 only: this is a test tool, not part of the application."""
import base64
import datetime
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'backend'))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'py'))
sys.dont_write_bytecode = True

from cdp import Cdp, new_page          # noqa: E402
from pins.server import make_server    # noqa: E402
from pins import rules as brules       # noqa: E402
import support                          # noqa: E402

STEPS = []
SHOTS = []
OUT = None


def check(name, ok, user='', note=''):
    STEPS.append(dict(n=len(STEPS) + 1, title=name, user=user or '-', route='UI', args='', expect='ok', note=note or ('ok' if ok else 'FAILED'), passed=bool(ok)))
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, ('  [' + str(note) + ']') if (note and not ok) else ''))
    return ok


def wait_for(page, expr, seconds=12):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if page.eval(expr):
                return True
        except RuntimeError:
            pass
        time.sleep(0.1)
    return False


def shot(page, name):
    if not OUT:
        return
    time.sleep(0.3)
    data = page.call('Page.captureScreenshot', format='png')['data']
    with open(os.path.join(OUT, name + '.png'), 'wb') as f:
        f.write(base64.b64decode(data))
    SHOTS.append(name + '.png')


def money(cents):
    return '{:,}.{:02d}'.format(cents // 100, cents % 100)


def load_emulator():
    p = os.path.join(ROOT, 'tools', 'qa', 'emulate_build.py')
    spec = importlib.util.spec_from_file_location('emulate_build', p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    global OUT
    browser = sys.argv[1]
    if len(sys.argv) > 2:
        OUT = os.path.abspath(sys.argv[2])
        os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    emu = load_emulator()
    built = emu.build(ROOT)
    check('build step (EMULATED in Python where the edition has one): %s' % emu.DESCRIPTION, bool(built) or emu.NOOP_OK)
    env = support.Env(customers=12)
    srv = make_server(env.app, 0)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever)
    th.daemon = True
    th.start()
    base = 'http://127.0.0.1:%d/' % port
    dbg = 9457
    prof = tempfile.mkdtemp(prefix='pins-tool-profile-')
    proc = subprocess.Popen([browser, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--user-data-dir=' + prof,
                             '--remote-debugging-port=%d' % dbg, '--remote-allow-origins=*', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    today = datetime.date.today()
    ver = None
    try:
        for _ in range(60):
            try:
                ver = json.loads(urllib.request.urlopen('http://127.0.0.1:%d/json/version' % dbg, timeout=2).read().decode())
                break
            except Exception:
                time.sleep(0.5)
        check('browser starts and exposes DevTools', ver is not None)
        if ver is None:
            return 1
        print('browser: %s' % ver.get('Browser'))
        page = Cdp(new_page(dbg, 'about:blank')['webSocketDebuggerUrl'])
        page.call('Runtime.enable')
        page.call('Page.enable')
        page.call('Emulation.setDeviceMetricsOverride', width=900, height=800, deviceScaleFactor=1, mobile=False)
        page.call('Page.addScriptToEvaluateOnNewDocument', source="window.__errs=[]; window.addEventListener('error', function(e){ window.__errs.push(String(e.message)); });")
        page.call('Page.navigate', url=base)

        def js(expr):
            return page.eval(expr)

        def click(sel):
            return js("(function(){var e=document.querySelector(%s); if(!e){return false;} e.click(); return true;}())" % json.dumps(sel))

        def setv(eid, value):
            js("document.getElementById(%s).value = %s; 1" % (json.dumps(eid), json.dumps(value)))

        def status():
            return js("(document.getElementById('status')||{}).textContent || ''")

        def login(user, pw):
            setv('user', user)
            setv('pass', pw)
            click('[data-act=login]')

        def click_in_li(text, act):
            return js("(function(){var l=document.querySelectorAll('li');for(var i=0;i<l.length;i++){if(l[i].textContent.indexOf(%s)>=0){var b=l[i].querySelector('[data-act=%s]');if(b){b.click();return true;}}}return false;}())" % (json.dumps(text), act))

        # ---- a customer with one property that can be quoted without a referral
        row = env.sql("select c.customer_id, c.full_name, p.property_id, p.address_line, p.construction, p.year_built, p.replacement_value, p.flood_zone from pins_customer c "
                      "join pins_property p on p.customer_id = c.customer_id where p.flood_zone = 'N' and p.replacement_value < 40000000 and p.replacement_value >= 10000000 order by c.customer_id limit 1")[0]
        cust_id, cust_name, prop_id, addr, constr, year, rv, flood = row
        sum_dollars = rv // 100                      # replacement_value is stored in cents
        ded_dollars = max(1, sum_dollars * 2 // 100)
        expected = brules.Rating.rate(sum_dollars * 100, ded_dollars * 100, constr, year, today.year, False, 50000000).premium

        check('login screen is shown', wait_for(page, "!!document.querySelector('[data-act=login]')"))
        shot(page, 'tool_01_login')
        login('demo01', 'wrong-password-1')
        check('wrong password shows a generic failure', wait_for(page, "document.getElementById('status').textContent === 'Login failed'"))
        login('', '')
        check('empty credentials are blocked on the client', wait_for(page, "/required/.test(document.getElementById('status').textContent)"))

        # ---- agent
        login('demo01', support.PASSWORD)
        check('agent signs in', wait_for(page, "(document.getElementById('who')||{}).textContent === 'demo01 (AGENT)'"), 'demo01')
        setv('q', cust_name.split(' ')[0])
        click('[data-act=find-customers]')
        check('customer search lists the customer', wait_for(page, "document.getElementById('list') && document.getElementById('list').textContent.indexOf(%s) >= 0" % json.dumps(cust_name)), 'demo01')
        shot(page, 'tool_02_customers')
        click_in_li(cust_name, 'open-customer')
        check('customer detail opens', wait_for(page, "(document.getElementById('cust-title')||{}).textContent === %s" % json.dumps(cust_name)), 'demo01')
        check('agent sees a Quote button for the property', js("(function(){var l=document.querySelectorAll('li');for(var i=0;i<l.length;i++){if(l[i].textContent.indexOf(%s)>=0&&l[i].querySelector('[data-act=quote-form]')){return true;}}return false;}())" % json.dumps(addr)), 'demo01')
        shot(page, 'tool_03_customer')
        click_in_li(addr, 'quote-form')
        check('quote form opens', wait_for(page, "/^Quote:/.test((document.getElementById('quote-title')||{}).textContent || '')"), 'demo01')
        setv('sum', '')
        click('[data-act=estimate]')
        check('blank sum insured is blocked on the client', wait_for(page, "/Sum insured is required/.test(document.getElementById('status').textContent)"), 'demo01')
        setv('sum', str(sum_dollars)); setv('ded', str(sum_dollars))
        click('[data-act=estimate]')
        check('deductible not below sum insured is blocked', wait_for(page, "/Deductible must be between/.test(document.getElementById('status').textContent)"), 'demo01')
        setv('ded', str(ded_dollars)); setv('eff', (today - datetime.timedelta(days=30)).isoformat())
        click('[data-act=estimate]')
        check('client estimate equals the backend rating (%s)' % money(expected), wait_for(page, "(document.getElementById('est')||{}).textContent.indexOf('Estimated premium %s') === 0" % money(expected)), 'demo01')
        shot(page, 'tool_04_estimate')
        click('[data-act=quote]')
        check('quote is created', wait_for(page, "/^Quote policy id \\d+ created\\.$/.test(document.getElementById('status').textContent)"), 'demo01')
        pol_id, pol_no, status_db, prem = env.sql('select policy_id, policy_no, status, premium from pins_policy order by policy_id desc limit 1')[0]
        check('database: server premium equals the client estimate and status is QUOTE', (status_db, prem) == ('QUOTE', expected), 'demo01', '%s %s expected %s' % (status_db, prem, expected))
        click('[data-act=nav-policies]')
        setv('st', 'quote')
        click('[data-act=find-policies]')
        check('policy search by status lists the new quote', wait_for(page, "document.getElementById('plist') && document.getElementById('plist').textContent.indexOf(%s) >= 0" % json.dumps(pol_no)), 'demo01')
        click_in_li(pol_no, 'open-policy')
        check('agent cannot bind or activate (buttons disabled)', wait_for(page, "(function(){var b=document.querySelector('[data-act=bind]'),a=document.querySelector('[data-act=activate]');return !!b&&!!a&&b.disabled&&a.disabled;}())"), 'demo01')
        click('[data-act=logout]')
        check('sign out returns to the login screen', wait_for(page, "!!document.querySelector('[data-act=login]')"), 'demo01')

        # ---- underwriter
        login('demo03', support.PASSWORD)
        check('underwriter signs in', wait_for(page, "(document.getElementById('who')||{}).textContent === 'demo03 (UNDERWRITER)'"), 'demo03')
        setv('q', cust_name.split(' ')[0])
        click('[data-act=find-customers]')
        wait_for(page, "document.getElementById('list') && document.getElementById('list').textContent.indexOf(%s) >= 0" % json.dumps(cust_name))
        click_in_li(cust_name, 'open-customer')
        check('customer detail lists the new policy', wait_for(page, "document.body.textContent.indexOf(%s) >= 0 && !!document.getElementById('cust-title')" % json.dumps(pol_no)), 'demo03')
        click_in_li(pol_no, 'open-policy-of-customer')
        check('policy detail opens with Bind enabled and Activate disabled', wait_for(page, "(function(){var b=document.querySelector('[data-act=bind]'),a=document.querySelector('[data-act=activate]');return !!b&&!!a&&!b.disabled&&a.disabled;}())"), 'demo03')
        shot(page, 'tool_05_policy_quote')
        click('[data-act=bind]')
        check('underwriter binds the policy', wait_for(page, "document.getElementById('status').textContent === 'Policy bound.'"), 'demo03')
        check('after binding, Activate is enabled and Bind is not', wait_for(page, "(function(){var b=document.querySelector('[data-act=bind]'),a=document.querySelector('[data-act=activate]');return !!b&&!!a&&b.disabled&&!a.disabled;}())"), 'demo03')
        click('[data-act=activate]')
        check('underwriter activates the policy', wait_for(page, "document.getElementById('status').textContent === 'Policy activated.'"), 'demo03')
        check('database: policy is ACTIVE', env.sql('select status from pins_policy where policy_id = ?', pol_id)[0][0] == 'ACTIVE', 'demo03')
        shot(page, 'tool_06_policy_active')

        # ---- server unavailable
        srv.shutdown()
        srv.server_close()
        click('[data-act=nav-policies]')
        click('[data-act=find-policies]')
        check('server unreachable shows a safe message', wait_for(page, "document.getElementById('status').textContent === 'The server could not be reached.'"), 'demo03')
        shot(page, 'tool_07_server_unreachable')
        errs = page.eval('window.__errs')
        check('no JavaScript errors were raised during the run', errs == [], note=str(errs))
        page.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        env.close()
        emu.clean(ROOT)
    passed = sum(1 for s in STEPS if s['passed'])
    print('\n%d of %d checks passed' % (passed, len(STEPS)))
    if OUT:
        summary = dict(edition=os.path.basename(ROOT), flavour='tooling-browser', steps=len(STEPS), passed=passed, failed=[s['title'] for s in STEPS if not s['passed']],
                       seconds=round(time.time() - t0, 1), date=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), all_passed=passed == len(STEPS),
                       browser=ver.get('Browser') if ver else '', screenshots=SHOTS, build_step=emu.DESCRIPTION)
        with io.open(os.path.join(OUT, 'results.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(summary=summary, steps=STEPS), f, indent=1)
    return 0 if passed == len(STEPS) else 1


if __name__ == '__main__':
    sys.exit(main())
