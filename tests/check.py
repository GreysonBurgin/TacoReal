#!/usr/bin/env python3
"""Checks the built site before it is published.  python3 tests/check.py   (needs only Python 3; uses Node for two extra tests if it is installed)

A failure stops the publish step, so the site that is already online stays as it is."""
import json, os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import build
node = shutil.which('node')
STALE_AFTER_HOURS = 24      # a last good copy older than this means the sheet has been unreadable for a day: say so loudly
if '--from-sheet' in sys.argv:      # the scheduled rebuild: read the owner's sheet first; if it cannot be read, use the last good copy the site itself keeps; only then src/data.
    import datetime, urllib.request
    facts = os.path.join(ROOT, '.sheet-facts.json'); stale = os.path.join(ROOT, '.sheet-stale'); why = ''
    if os.path.exists(stale): os.remove(stale)
    now = datetime.datetime.now(datetime.timezone.utc)
    def use(data): open(facts, 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False)); os.environ['TACO_FACTS'] = facts
    def flag(msg): open(stale, 'w', encoding='utf-8').write(msg + '\n'); print(msg)
    try:
        r = subprocess.run([node, os.path.join(ROOT, 'tools', 'sheet-facts.js')], capture_output=True, text=True, timeout=60) if node else None
        data = json.loads(r.stdout) if r and r.returncode == 0 and r.stdout.strip() else None
        if data and build.usable(data): data['readAt'] = now.strftime('%Y-%m-%dT%H:%M:%SZ'); use(data)
        else: why = ((r.stderr.strip() or 'what it sent was incomplete') if r else 'Node is not installed')
    except (subprocess.TimeoutExpired, OSError, ValueError) as e: why = str(e)
    connected = bool(json.loads(build.read('data', 'site.json')).get('sheet', {}).get('api'))
    if why and connected:
        last = None
        try:
            base_url = (os.environ.get('TACO_URL') or json.loads(build.read('data', 'site.json')).get('site', {}).get('url', '')).rstrip('/')
            with urllib.request.urlopen(os.environ.get('TACO_LAST_GOOD') or base_url + '/last-good.json', timeout=20) as resp: last = json.loads(resp.read().decode('utf-8'))
        except Exception as e: print('No last good copy on the site (%s).' % e)
        if last and build.usable(last):
            use(last); read_at = str(last.get('readAt', ''))
            try: age = (now - datetime.datetime.strptime(read_at, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)).total_seconds() / 3600
            except ValueError: age = None
            print('Sheet not read (%s); building from the last good copy, read %s.' % (why, read_at or 'at an unknown time'))
            if age is None or age > STALE_AFTER_HOURS: flag('The owner\'s sheet has not been readable since %s (%s). The site is showing the facts from that time. See setup/HOSTING.md, "If the sheet stops answering".' % (read_at or 'an unknown time', why))
        else: flag('Sheet not read (%s) and the site has no last good copy; built from src/data. See setup/HOSTING.md, "If the sheet stops answering".' % why)
    elif why: print('Sheet not read (%s); building from src/data.' % why)
pages = build.build(); DIST = build.DIST
site, menu = build.load_data()
files = set(os.listdir(DIST)); bad = []
def check(ok, msg):
    if not ok: bad.append(msg)
base = build.urlparse(site.get('site', {}).get('url', '')).path or '/'
for name in sorted(f for f in files if f.endswith('.html')):
    src = open(os.path.join(DIST, name), encoding='utf-8').read(); public = name[:-5] in pages
    for attr, ref in re.findall(r'\b(href|src|poster)="([^"]+)"', src):
        if re.match(r'https?:|tel:|mailto:|data:|#', ref): continue
        target = ref.split('#')[0].split('?')[0]
        if name == '404.html':
            check(ref.startswith(base), '404.html: %s is not an absolute address' % ref); target = target[len(base):] if target.startswith(base) else target
        check(not target or target in files, '%s: %s points at a file that is not in the site' % (name, ref))
    for img in re.findall(r'<img\b[^>]*>', src):
        check(' alt=' in img, '%s: an image has no alt text: %s' % (name, img[:80])); check(' width=' in img and ' height=' in img, '%s: an image has no width and height: %s' % (name, img[:80]))
    if not public: check('noindex' in src, '%s: the editor must not be indexed' % name); continue
    check(len(re.findall(r'<h1\b', src)) == 1, '%s: needs exactly one main heading' % name)
    foot = src[src.find('<footer class="site-foot"'):]; foot = foot[:foot.find('</footer>')]; check(not re.search(r'<h[1-6]\b', foot), '%s: footer labels must not be headings' % name)
    check('class="skip"' in src, '%s: no skip link' % name)
    if name != '404.html': check('rel="canonical"' in src, '%s: no canonical address' % name)
    if site.get('site', {}).get('concept'):
        check('noindex' in src, '%s: a concept page must not be indexed' % name); check('id="concept"' in src, '%s: the concept line is missing' % name)
    check(site['info']['phone'] in src, '%s: the phone number is not the one in site.json' % name)
    check(site['info']['street'] in src, '%s: the street address is not the one in site.json' % name)
    for key, url in site['links'].items():
        for href in re.findall(r'data-link="%s"[^>]*?href="([^"]*)"' % key, src): check(build.html.unescape(href) == url, '%s: the %s link is not the one in site.json' % (name, key))
m = open(os.path.join(DIST, 'menu.html'), encoding='utf-8').read()
for g in menu['groups']:
    check('id="%s"' % g['id'] in m, 'menu.html: section %s is not in the page' % g['id'])
    for it in g['items']:
        check(build.mesc(it['name']) in m, 'menu.html: %s is not in the page' % it['name'])
check(len({g['id'] for g in menu['groups']}) == len(menu['groups']), 'menu.json: two sections share an id')
check('class="pr"' not in m and 'class="p"' not in m and 'money(' not in m, 'menu.html: a price is drawn; prices live on Toast')
for name in ('menu', 'secret', 'about'):      # the prices ruling: no per-item price on these pages. Happy hour, T/aco Tuesday, catering and event figures are elsewhere and stay.
    check(not re.search(r'\$\s?\d', re.sub(r'<script.*?</script>', '', build.read('pages', name + '.html'), flags=re.S)), '%s.html: a price is typed into the page' % name)
if not os.environ.get('TACO_FACTS'): check(not re.search(r'\$\s?\d', json.dumps([[g['name'], g.get('note', ''), [(i['name'], i.get('desc', ''), i.get('tags', [])) for i in g['items']]] for g in menu['groups']])), 'menu.json: a price is written into a name, description, tag or note')
home = open(os.path.join(DIST, 'index.html'), encoding='utf-8').read()
# ---- what the owner can change is written into the pages from the data, never typed into a page
texts = build.more_texts(site.get('texts') or {})
for name, keys in (('index', ('hhHeading', 'hhStart', 'hhTime', 'hhDeal', 'hhLate', 'hhLateDeal', 'hhAlso', 'monday', 'tuesday')), ('catering', ('cateringPickup', 'cateringDropoff', 'cateringFull'))):
    built = open(os.path.join(DIST, name + '.html'), encoding='utf-8').read()
    for k in keys: check(re.search(r'data-t="%s"[^>]*>%s<' % (k, re.escape(build.esc(texts[k]))), built), '%s.html: the wording for %s is not the one in the data' % (name, k))
for name, key in (('catering', 'catering'), ('events', 'events')):
    built = open(os.path.join(DIST, name + '.html'), encoding='utf-8').read(); block = re.search(r'data-list="%s"[^>]*>(.*?)</ul>' % key, built, re.S)
    check(block and block.group(1).count('<li>') == len(site['lists'][key]) and all(build.esc(a) in block.group(1) and build.esc(b) in block.group(1) for a, b in site['lists'][key]), '%s.html: the list is not the one in the data' % name)
secret = open(os.path.join(DIST, 'secret.html'), encoding='utf-8').read()
check(all(build.mesc(i['name']) in secret for g in site.get('secret', []) for i in g['items']) and '{{' not in secret, 'secret.html: the secret menu is not the one in the data')
check('"price"' not in open(os.path.join(DIST, 'menu-data.js'), encoding='utf-8').read(), 'menu-data.js: a price is published in the data')
ed = open(os.path.join(DIST, 'editor.html'), encoding='utf-8').read()
check('{{' not in ed and '--surface:' in ed and ' style=' not in ed, 'editor.html: its styles were not written in from the tokens')
ld = json.loads(re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', home, re.S).group(1).replace('<\\/', '</'))
check(ld['telephone'] == site['info']['phone'] and len(ld['openingHoursSpecification']) == sum(1 for h in site['hours'] if not h.get('closed')), 'index.html: the facts for search engines do not match site.json')
check(build.clock(1440, True) == '12 am' and build.clock(720, True) == '12 pm' and build.clock(1290) == '9:30', 'build.py: times are written wrongly')
# ---- the rebuilt (fluid) system keeps to its tokens. One page at a time moves onto it; these rules hold for every file that has.
FLUID = os.path.join(build.SRC, 'css', 'fluid'); BREAKS = ('(min-width: 48em)', '(min-width: 80em)', '(prefers-reduced-motion: reduce)')
def css_files(folder): return [os.path.join(d, f) for d, _, fs in os.walk(folder) for f in sorted(fs) if f.endswith('.css')]
for path in css_files(FLUID):
    name = os.path.relpath(path, build.SRC); css = re.sub(r'/\*.*?\*/', '', open(path, encoding='utf-8').read(), flags=re.S)
    if not name.endswith('0-tokens.css'):
        check(not re.search(r'#[0-9a-fA-F]{3,8}\b|\b(rgb|hsl)a?\(', css), '%s: a colour is written here instead of in 0-tokens.css' % name)
    check(not re.search(r'\d(\.\d+)?px\b', css), '%s: a size is in px; use a token or rem' % name)
    for size in re.findall(r'font-size:\s*([^;}]+)', css):
        check(re.fullmatch(r'var\(--t-[a-z0-9-]+\)|[\d.]+em|inherit', size.strip()), '%s: font-size %s is not a step of the type scale' % (name, size.strip()))
    for short in re.findall(r'[\s;{]font:\s*([^;}]+)', css):
        check('var(--t-' in short or short.strip() == 'inherit', '%s: font %s does not use a step of the type scale' % (name, short.strip()))
    for q in re.findall(r'@media\s*([^{]+)', css): check(q.strip() in BREAKS, '%s: @media %s is not one of the named breakpoints' % (name, q.strip()))
    check('html.m' not in css and 'zoom' not in css, '%s: the old phone switch or zoom is used' % name)
check(not [f for f in os.listdir(os.path.join(build.SRC, 'css')) if f.endswith('.css')] and not os.path.exists(os.path.join(DIST, 'site.css')), 'a stylesheet exists outside src/css/fluid: the old system is back')
for p in pages:
    built = open(os.path.join(DIST, p + '.html'), encoding='utf-8').read()
    check(' style="' not in built, '%s.html: an inline style is left in a rebuilt page' % p)
    check('fluid.css' in built and 'site.css' not in built and '.style.zoom' not in built, '%s.html: a rebuilt page still loads the old frame' % p)
print('On the tokens: all %d pages.' % len(pages))
gs = open(os.path.join(ROOT, 'setup', 'editor-backend.gs'), encoding='utf-8').read()
check("var PASSCODE = 'change-me-before-deploying';" in gs, 'setup/editor-backend.gs: a real passcode must never be saved in the repository')
for t in ('backend.test.js', 'sheet.test.js'):
    if not node: print('Node is not installed: skipped tests/%s' % t); continue
    r = subprocess.run([node, os.path.join(ROOT, 'tests', t)], capture_output=True, text=True)
    check(r.returncode == 0, 'tests/%s failed:\n%s' % (t, '\n'.join(l for l in r.stdout.splitlines() if l.startswith('FAIL')) or r.stderr[-400:]))
if bad:
    print('%d problem(s):' % len(bad)); [print(' - ' + b) for b in bad]; sys.exit(1)
print('All checks passed (%d pages).' % len(pages))
