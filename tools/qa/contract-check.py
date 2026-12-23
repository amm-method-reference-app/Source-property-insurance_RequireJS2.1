# -*- coding: utf-8 -*-
"""Contract and configuration check for the front-end-tooling editions (Grunt, Gulp, Bower, RequireJS, Browserify).

Reads the client source and the tool configuration as TEXT and compares them with the live PINS backend (started in-process on loopback):
  routes, argument names and required arguments of every backend call; response fields the client reads; rating constants and tables; claim machine;
  permission names; module member existence and call arity; every data-act in the markup has a handler and vice versa; every DOM id used exists;
  module-system correctness (script order / Gruntfile concat list / gulpfile list / AMD define ids / CommonJS require paths); pinned tool versions in
  package.json or bower.json; era bans (no ES2015+); bracket balance.
It does NOT run any build tool and does not run the client. With --mutate it plants deliberate breakages and proves each one is detected.
Usage: python -I tools/qa/contract-check.py [--mutate]      Python 3 only, standard library only."""
from __future__ import print_function
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'backend'))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'py'))
ENVELOPE = set(['ok', 'data', 'message', 'code'])
NAMES = ['rules', 'api', 'session', 'dom', 'ui', 'main']


def exists(p):
    return os.path.exists(os.path.join(ROOT, p.replace('/', os.sep)))


if exists('Gruntfile.js'):
    EDITION = 'grunt'
elif exists('gulpfile.js'):
    EDITION = 'gulp'
elif exists('bower.json'):
    EDITION = 'bower'
elif exists('build.js'):
    EDITION = 'requirejs'
else:
    EDITION = 'browserify'

if EDITION == 'requirejs':
    SRC = dict((n, 'web/js/app/%s.js' % n) for n in NAMES[:5])
    SRC['main'] = 'web/js/main.js'
elif EDITION == 'bower':
    SRC = dict((n, 'web/js/%s.js' % n) for n in NAMES)
else:
    SRC = dict((n, 'src/js/%s.js' % n) for n in NAMES)
HTML = 'src/index.html' if EDITION in ('grunt', 'gulp', 'browserify') else 'web/index.html'
CSS = 'src/css/app.css' if EDITION in ('grunt', 'gulp', 'browserify') else 'web/css/app.css'
CFG = {'grunt': ['Gruntfile.js', 'package.json', '.jshintrc'], 'gulp': ['gulpfile.js', 'package.json', '.jshintrc'], 'bower': ['bower.json', '.bowerrc'],
       'requirejs': ['build.js', 'package.json', '.jshintrc'], 'browserify': ['package.json', '.jshintrc']}[EDITION]
PINNED = {
    'grunt': ('package.json', {'grunt': '0.4.5', 'grunt-cli': '0.1.13', 'grunt-contrib-concat': '0.5.0', 'grunt-contrib-uglify': '0.6.0'}),
    'gulp': ('package.json', {'gulp': '3.9.1', 'gulp-concat': '2.6.0', 'gulp-uglify': '1.5.1', 'del': '2.2.0'}),
    'bower': ('bower.json', {'jquery': '1.11.1'}),
    'requirejs': ('package.json', {'requirejs': '2.1.22'}),
    'browserify': ('package.json', {'browserify': '11.0.1', 'uglify-js': '2.4.24'}),
}[EDITION]


def read(p):
    with io.open(os.path.join(ROOT, p.replace('/', os.sep)), encoding='utf-8') as f:
        return f.read()


def load_texts():
    t = {}
    for p in list(SRC.values()) + [HTML, CSS] + CFG:
        t[p] = read(p)
    return t


def blank(s, keep_strings):
    out, i, n, prev = [], 0, len(s), ''
    while i < n:
        c = s[i]
        nx = s[i + 1] if i + 1 < n else ''
        if c == '/' and nx == '/':
            while i < n and s[i] != '\n':
                out.append(' ')
                i += 1
            continue
        if c == '/' and nx == '*':
            j = s.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append(''.join('\n' if ch == '\n' else ' ' for ch in s[i:j]))
            i = j
            continue
        if c in '"\'':
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == '\\' else 1
            body = s[i:j + 1]
            out.append(body if keep_strings else c + ''.join(' ' for _ in body[1:-1]) + c)
            i = j + 1
            prev = c
            continue
        if c == '/' and (prev in '(,=:[!&|?{};' or prev == ''):
            j = i + 1
            while j < n and s[j] != '/' and s[j] != '\n':
                j += 2 if s[j] == '\\' else 1
            out.append(''.join(' ' for _ in s[i:j + 1]))
            i = j + 1
            prev = ')'
            continue
        out.append(c)
        if not c.isspace():
            prev = c
        i += 1
    return ''.join(out)


def code(t):
    return blank(t, False)


def match_close(s, open_at):
    pairs = {'(': ')', '{': '}', '[': ']'}
    o, c, depth = s[open_at], pairs[s[open_at]], 0
    for i in range(open_at, len(s)):
        if s[i] == o:
            depth += 1
        elif s[i] == c:
            depth -= 1
            if depth == 0:
                return i
    return len(s) - 1


def split_top(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return out


def api_calls(texts):
    t = blank(texts[SRC['api']], True)
    calls = {}
    for m in re.finditer(r"(?:\binvoke|\bpost)\(\s*'((?:/api/)?[a-z_]+(?:/[a-z_]+)?)'\s*,\s*\{", t):
        route = m.group(1).replace('/api/', '')
        inner = t[m.end():match_close(t, m.end() - 1)]
        calls[route] = [p.split(':', 1)[0].strip() for p in split_top(inner) if ':' in p]
    return calls


def declared(texts, name, var):
    t = code(texts[SRC[name]])
    out = {}
    for m in re.finditer(r'\b%s\.(\w+)\s*=\s*function\s*\(([^)]*)\)' % var, t):
        out[m.group(1)] = len([x for x in m.group(2).split(',') if x.strip()])
    for m in re.finditer(r'\b%s\.(\w+)\s*=\s*(?!function)' % var, t):
        out.setdefault(m.group(1), None)
    return out


def constants(texts):
    t = code(texts[SRC['rules']])
    k = {'base': int(re.search(r'BASE_RATE_BP\s*=\s*(\d+)', t).group(1)), 'threshold': int(re.search(r'DEFAULT_REFERRAL_THRESHOLD\s*=\s*(\d+)', t).group(1))}
    for name, v in re.findall(r'(\w+)\s*:\s*(\d+)', re.search(r'FACTORS\s*=\s*\{([^}]*)\}', t).group(1)):
        k[name] = int(v)
    return k


def claim_table(texts):
    raw = blank(texts[SRC['rules']], True)
    body = re.search(r'CLAIM_TABLE\s*=\s*\{(.*?)\n\s*\};', raw, re.S).group(1)
    return dict((n, tuple(re.findall(r"'([A-Z]+)'", lst))) for n, lst in re.findall(r'(\w+)\s*:\s*\[([^\]]*)\]', body))


def tables(texts, which, key):
    t = code(texts[SRC['rules']])
    fn = re.search(r'R\.%s\s*=\s*function[^{]*\{(.*?)\n\s*\};' % which, t, re.S).group(1)
    rows = [(int(a), int(b)) for a, b in re.findall(key + r'\s*(<=|>=)?\s*(\d+)\)\s*\{\s*return\s*(\d+);', fn) for a, b in [(b, 0)]] if False else None
    pat = r'%s\s*(?:<=|>=)\s*(\d+)\)\s*\{\s*return\s*(\d+);' % key
    rows = [(int(a), int(b)) for a, b in re.findall(pat, fn)]
    last = int(re.findall(r'return\s*(\d+);\s*$', fn.strip(), re.S)[-1])
    return rows, last


def lookup(rows, last, v, le):
    for lim, val in rows:
        if (v <= lim) if le else (v >= lim):
            return val
    return last


def era_bans(texts):
    p = []
    for n in SRC.values():
        m = code(texts[n])
        for pat, why in ((r'=>', 'arrow function (ES2015)'), (r'\blet\s+\w', 'let (ES2015)'), (r'\bconst\s+\w', 'const (ES2015)'), (r'`', 'template literal (ES2015)'),
                         (r'\bPromise\b', 'Promise (ES2015)'), (r'\basync\s+function|\bawait\s', 'async/await (ES2017)'), (r'\bclass\s+\w+\s*\{', 'class (ES2015)'),
                         (r'\.\.\.\w', 'spread/rest (ES2015)'), (r'\bfetch\s*\(', 'fetch (not in the era)'), (r'\bconsole\.', 'console left in source'),
                         (r'\bimport\s+[\w{*]|\bexport\s+(?:default|const|function)', 'ES module syntax (ES2015)')):
            if re.search(pat, m):
                p.append('%s: %s' % (n, why))
        if EDITION != 'bower' and re.search(r'\$\(|\bjQuery\b', m):
            p.append('%s: uses jQuery but this edition has no jQuery dependency' % n)
    return p


def balance(texts):
    p = []
    for n, t in texts.items():
        if n.endswith('.js'):
            m = code(t)
            for o, c in (('{', '}'), ('(', ')'), ('[', ']')):
                if m.count(o) != m.count(c):
                    p.append('%s: unbalanced %s%s (%d vs %d)' % (n, o, c, m.count(o), m.count(c)))
    return p


def modules_and_markup(texts):
    p = []
    decl = {'rules': declared(texts, 'rules', 'R'), 'api': declared(texts, 'api', 'M'), 'session': declared(texts, 'session', 'M'), 'dom': declared(texts, 'dom', 'M')}
    ui = code(texts[SRC['ui']])
    for r in re.finditer(r'(?<![.\w])(api|rules|session|dom)\.(\w+)(\()?', ui):
        mod, fn, call = r.group(1), r.group(2), r.group(3)
        d = decl[mod]
        if fn not in d:
            p.append('%s: %s.%s is not defined in %s' % (SRC['ui'], mod, fn, SRC[mod]))
        elif call and d[fn] is not None:
            inner = ui[r.end():match_close(ui, r.end() - 1)].strip()
            cnt = len(split_top(inner)) if inner else 0
            if cnt != d[fn]:
                p.append('%s: %s.%s called with %d args, declared with %d' % (SRC['ui'], mod, fn, cnt, d[fn]))
    if 'start' not in declared(texts, 'ui', 'M'):
        p.append('ui module does not define start()')
    # markup: data-act vs handlers, ids
    raw = blank(texts[SRC['ui']], True)
    acts = set(re.findall(r'data-act="([\w-]+)"', raw))
    handled = set(re.findall(r"act === '([\w-]+)'", raw))
    for a in sorted(acts - handled):
        p.append('data-act "%s" has no handler in handle()' % a)
    for a in sorted(handled - acts):
        p.append('handler for "%s" has no element that carries it' % a)
    ids = set(re.findall(r'\bid="([\w-]+)"', raw)) | set(re.findall(r'\bid="([\w-]+)"', texts[HTML]))
    for u in sorted(set(re.findall(r"dom\.(?:setHtml|val|setVal|onClick)\(\s*'([\w-]+)'", raw))):
        if u not in ids:
            p.append('ui uses element id "%s" which no markup defines' % u)
    for rule in ('login', 'logout', 'bind', 'activate', 'quote', 'estimate'):
        if rule not in acts:
            p.append('expected action "%s" is missing' % rule)
    return p


def module_system(texts):
    p = []
    html = texts[HTML]
    srcs = re.findall(r'src="([^"]+)"', html)
    files = [SRC[n] for n in NAMES]
    order = ['rules', 'api', 'session', 'dom', 'ui', 'main']
    if EDITION in ('grunt', 'gulp'):
        cfg = texts['Gruntfile.js' if EDITION == 'grunt' else 'gulpfile.js']
        blockstart = cfg.index('concat:') if EDITION == 'grunt' else cfg.index('var scripts')
        listed = re.findall(r"'(src/js/\w+\.js)'", cfg[blockstart:blockstart + 400])
        if listed != files:
            p.append('%s concat/script list %s != expected order %s' % (CFG[0], listed, files))
        for f in listed:
            if not exists(f):
                p.append('%s lists %s which does not exist' % (CFG[0], f))
        if srcs != ['js/app.min.js']:
            p.append('index.html must load only the built js/app.min.js, found %s' % srcs)
        if 'web' not in cfg or "dest: 'web/js/app.js'" in cfg and EDITION == 'gulp':
            p.append('build output is not web/')
        for need in ("'web/css/app.css'" if EDITION == 'grunt' else "gulp.dest('web/css')", "'src/index.html'"):
            if need not in cfg:
                p.append('%s does not produce/copy %s' % (CFG[0], need))
    elif EDITION == 'bower':
        want = ['bower_components/jquery/dist/jquery.min.js'] + ['js/%s.js' % n for n in order]
        if srcs != want:
            p.append('index.html script order %s != expected %s' % (srcs, want))
        rc = json.loads(texts['.bowerrc'])
        if rc.get('directory') != 'web/bower_components':
            p.append('.bowerrc directory must be web/bower_components')
        if not re.search(r'jQuery|\$', code(texts[SRC['dom']])):
            p.append('dom module does not use jQuery although Bower installs it')
    elif EDITION == 'requirejs':
        if not any('data-main="js/main"' in s for s in re.findall(r'<script[^>]*>', html)):
            p.append('index.html must start RequireJS with data-main="js/main"')
        if not exists('web/js/lib/require.js'):
            p.append('web/js/lib/require.js is missing')
        for n in order[:5]:
            t = code(texts[SRC[n]])
            m = re.match(r'\s*define\(\s*\[([^\]]*)\]\s*,\s*function\s*\(([^)]*)\)', t)
            if not m:
                p.append('%s: not an AMD define([deps], function (params))' % SRC[n])
                continue
            ids = re.findall(r"'([^']+)'", blank(texts[SRC[n]], True)[:blank(texts[SRC[n]], True).index(']') + 1]) if m.group(1).strip() else []
            params = [x.strip() for x in m.group(2).split(',') if x.strip()]
            if len(ids) != len(params):
                p.append('%s: define has %d dependencies but %d parameters' % (SRC[n], len(ids), len(params)))
            for i in ids:
                if not i.startswith('app/') or not exists('web/js/%s.js' % i):
                    p.append('%s: dependency "%s" does not resolve to web/js/%s.js' % (SRC[n], i, i))
        mn = code(texts[SRC['main']])
        if "require(['app/ui']" not in blank(texts[SRC['main']], True):
            p.append('main.js must require app/ui')
        b = texts['build.js']
        if "name: 'main'" not in b or "baseUrl: 'web/js'" not in b:
            p.append('build.js does not point at web/js and main')
    else:
        if srcs != ['js/bundle.js']:
            p.append('index.html must load only js/bundle.js, found %s' % srcs)
        for n in order:
            t = code(texts[SRC[n]])
            if n != 'main' and 'module.exports' not in t:
                p.append('%s does not assign module.exports' % SRC[n])
            for r in re.findall(r"require\('\./(\w+)'\)", blank(texts[SRC[n]], True)):
                if not exists('src/js/%s.js' % r):
                    p.append('%s requires ./%s which does not exist' % (SRC[n], r))
        if "require('./ui').start()" not in blank(texts[SRC['main']], True):
            p.append('main.js must require ./ui and call start()')
    if EDITION in ('grunt', 'gulp', 'browserify'):
        for n in order:
            if n != 'main' and re.search(r'\bPins\b', code(texts[SRC[n]])) and EDITION == 'browserify':
                p.append('%s uses the Pins global in a CommonJS edition' % SRC[n])
    if EDITION in ('grunt', 'gulp', 'bower'):
        ui = code(texts[SRC['ui']])
        if 'Pins.ui = (function (rules, api, session, dom)' not in ui and 'Pins.ui = (function (rules, api, session, dom)' not in texts[SRC['ui']]:
            p.append('ui module wrapper does not take (rules, api, session, dom)')
    return p


def versions(texts):
    p = []
    name, want = PINNED
    try:
        data = json.loads(texts[name])
    except ValueError as e:
        return ['%s is not valid JSON (%s)' % (name, e)]
    have = {}
    have.update(data.get('devDependencies', {}))
    have.update(data.get('dependencies', {}))
    for k, v in want.items():
        if have.get(k) != v:
            p.append('%s: %s is %r, the %s profile needs %r' % (name, k, have.get(k), EDITION, v))
    for k, v in have.items():
        if not re.match(r'^\d+\.\d+\.\d+$', v):
            p.append('%s: %s version %r is not pinned exactly' % (name, k, v))
    if '.jshintrc' in texts:
        try:
            json.loads(texts['.jshintrc'])
        except ValueError:
            p.append('.jshintrc is not valid JSON')
    return p


def run_checks(texts, live):
    P = []
    calls = api_calls(texts)
    if len(calls) < 9:
        P.append('only %d backend operations found in the client source (expected 9)' % len(calls))
    for route, names in calls.items():
        if route in ('login', 'logout'):
            continue
        if route not in live['routes']:
            P.append('route %s does not exist in the backend' % route)
            continue
        sig = live['sigs'][route]
        for n in names:
            if n not in sig['params']:
                P.append('%s: argument "%s" is not a backend parameter %s' % (route, n, sig['params']))
        for r in sig['required']:
            if r not in names:
                P.append('%s: required argument "%s" is never sent' % (route, r))
        if route not in live['calls']:
            P.append('%s: the live scenario never exercised this route' % route)
    for route in ('login', 'logout'):
        if route not in calls:
            P.append('client never calls /api/%s' % route)
    live_keys = set(live['login_keys'] or [])
    for rt in live['calls'].values():
        live_keys |= rt['keys']
    read_keys = set(re.findall(r'\.([a-z]+(?:_[a-z0-9]+)+)\b', code(texts[SRC['ui']]) + code(texts[SRC['api']])))
    for k in sorted(read_keys - ENVELOPE):
        if k not in live_keys:
            P.append('client reads response field "%s" that no live reply contained' % k)
    from pins import rules as brules
    from pins import dbtool
    k = constants(texts)
    if k['base'] != brules.Rating.BASE_RATE_BP:
        P.append('base rate %s != backend %s' % (k['base'], brules.Rating.BASE_RATE_BP))
    for c, v in brules.Rating.CONSTRUCTION.items():
        if k.get(c) != v:
            P.append('construction factor %s: client %s, backend %s' % (c, k.get(c), v))
    if k['threshold'] != 50000000:
        P.append('default referral threshold %s != 50000000' % k['threshold'])
    rows, last = tables(texts, 'ageFactor', 'age')
    for age in range(0, 130):
        if lookup(rows, last, age, True) != brules.Rating.age_factor(1900, 1900 + age):
            P.append('age factor at age %d differs from the backend' % age)
            break
    rows, last = tables(texts, 'deductibleCredit', 'pct')
    for pct in range(0, 30):
        if lookup(rows, last, pct, False) != brules.Rating.deductible_credit(pct, 100):
            P.append('deductible credit at %d percent differs from the backend' % pct)
            break
    for st, nxt in brules.ClaimStatus.TABLE.items():
        if tuple(sorted(claim_table(texts).get(st, ('?',)))) != tuple(sorted(nxt)):
            P.append('claim machine %s differs from the backend' % st)
    allowed = set(['CUSTOMER_READ'])
    for v in dbtool.PERMS.values():
        allowed |= set(v)
    used = set(re.findall(r"\bcan\(\s*'([A-Z_]+)'", blank(texts[SRC['ui']], True)))
    if not used:
        P.append('client checks no permission')
    for pm in sorted(used):
        if pm not in allowed:
            P.append('client uses permission %s which the backend does not define' % pm)
    P += era_bans(texts)
    P += balance(texts)
    P += modules_and_markup(texts)
    P += module_system(texts)
    P += versions(texts)
    return P, calls


def mutations():
    ver_file, ver_want = PINNED
    first = sorted(ver_want)[0]
    muts = [
        ('argument name misspelt', 'api', 'sum_insured: sumInsured', 'sum_insure: sumInsured'),
        ('required argument dropped', 'api', 'effective: effective', 'effectiv: effective'),
        ('route misspelt', 'api', 'policies/bind', 'policies/bnd'),
        ('response field misspelt', 'ui', 'customer_ref', 'customer_reference'),
        ('base rate changed', 'rules', 'BASE_RATE_BP = 35', 'BASE_RATE_BP = 36'),
        ('construction factor changed', 'rules', 'STEEL: 85', 'STEEL: 80'),
        ('claim machine widened', 'rules', "SETTLED: ['CLOSED'],", "SETTLED: ['CLOSED', 'OPEN'],"),
        ('age table changed', 'rules', 'if (age <= 40) { return 100; }', 'if (age <= 45) { return 100; }'),
        ('deductible table changed', 'rules', 'if (pct >= 1) { return 95; }', 'if (pct >= 1) { return 96; }'),
        ('permission renamed', 'ui', "session.can('POLICY_BIND')", "session.can('POLICY_BINDS')"),
        ('module function missing', 'ui', 'api.activate(', 'api.activat('),
        ('arity wrong', 'ui', "rules.parsePositive(dom.val('sum'), 'Sum insured')", "rules.parsePositive(dom.val('sum'))"),
        ('data-act without handler', 'ui', "act === 'estimate'", "act === 'estimat'"),
        ('DOM id missing', 'ui', "dom.setHtml('status'", "dom.setHtml('statuz'"),
        ('ES2015 arrow function', 'session', "var user = '';", "var user = ''; var bad = function (x) { return (y) => y; };"),
        ('brace removed', 'api', 'function parse(text) {', 'function parse(text) {{'),
        ('tool version changed', ver_file, '"%s": "%s"' % (first, ver_want[first]), '"%s": "%s"' % (first, '9.9.9')),
        ('version unpinned', ver_file, '"%s": "%s"' % (first, ver_want[first]), '"%s": "^%s"' % (first, ver_want[first])),
    ]
    spec = {
        'grunt': [('file dropped from concat list', 'Gruntfile.js', "'src/js/ui.js', ", ''), ('concat order broken', 'Gruntfile.js', "'src/js/rules.js', 'src/js/api.js'", "'src/js/api.js', 'src/js/rules.js'"),
                  ('html loads wrong file', HTML, 'js/app.min.js', 'js/app.js')],
        'gulp': [('file dropped from script list', 'gulpfile.js', "'src/js/ui.js', ", ''), ('script order broken', 'gulpfile.js', "'src/js/rules.js', 'src/js/api.js'", "'src/js/api.js', 'src/js/rules.js'"),
                 ('html loads wrong file', HTML, 'js/app.min.js', 'js/app.js')],
        'bower': [('script order broken', HTML, 'js/rules.js"></script>\n<script src="js/api.js"', 'js/api.js"></script>\n<script src="js/rules.js"'), ('bower directory wrong', '.bowerrc', 'web/bower_components', 'bower_components'),
                  ('jQuery script removed', HTML, 'bower_components/jquery/dist/jquery.min.js', 'bower_components/jquery/dist/jquery.js')],
        'requirejs': [('AMD dependency id wrong', 'ui', "'app/rules'", "'app/rule'"), ('define arity wrong', 'ui', 'function (rules, api, session, dom)', 'function (rules, api, session)'),
                      ('data-main removed', HTML, 'data-main="js/main"', 'data-main="js/mian"'), ('r.js name wrong', 'build.js', "name: 'main'", "name: 'mian'")],
        'browserify': [('require path wrong', 'ui', "require('./api')", "require('./apii')"), ('module.exports removed', 'session', 'module.exports = M;', ''),
                       ('entry does not start ui', 'main', "require('./ui').start()", "require('./ui')"), ('html loads wrong file', HTML, 'js/bundle.js', 'js/app.js')],
    }[EDITION]
    return muts + spec


def main():
    mutate = '--mutate' in sys.argv
    import live_scenario
    live = live_scenario.run_live()
    texts = load_texts()
    problems, calls = run_checks(texts, live)
    problems = list(live['problems']) + problems
    print('edition: %s' % EDITION)
    print('backend operations called by the client source: %d (%s)' % (len(calls), ', '.join(sorted(calls))))
    print('backend operations in the live scenario: %d; permission gate probes: %d' % (len(live['calls']), live['gate_checked']))
    for q in problems:
        print('PROBLEM  ' + q)
    print('contract check: %s (%d problem(s))' % ('PASS' if not problems else 'FAIL', len(problems)))
    rc = 1 if problems else 0
    if mutate:
        caught, ms = 0, mutations()
        for label, key, old, new in ms:
            fname = SRC.get(key, key)
            t2 = dict(texts)
            if old not in t2[fname]:
                print('MUTATION  %-34s NOT APPLICABLE (text not found in %s)' % (label, fname))
                rc = 1
                continue
            t2[fname] = t2[fname].replace(old, new, 1)
            try:
                got, _ = run_checks(t2, live)
            except Exception as e:
                got = ['checker raised %s' % e]
            if got:
                caught += 1
                print('MUTATION  %-34s caught: %s' % (label, got[0][:90]))
            else:
                print('MUTATION  %-34s NOT CAUGHT' % label)
                rc = 1
        print('mutations caught: %d of %d' % (caught, len(ms)))
    return rc


if __name__ == '__main__':
    sys.exit(main())
