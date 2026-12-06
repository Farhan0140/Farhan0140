"""Builds animated SVGs (3D contribution city + project map) from live GitHub data.
Env: GH_USER (default Farhan0140), GH_TOKEN, OUT_DIR (default assets), MOCK=1 for offline test."""
import os, re, json, math, random, base64, datetime, textwrap, urllib.request, colorsys

USER = os.environ.get('GH_USER', 'Farhan0140')
TOKEN = os.environ.get('GH_TOKEN', '')
OUT = os.environ.get('OUT_DIR', 'assets')
TODAY = datetime.date.today().isoformat()

QUERY = """query($login:String!){user(login:$login){name login avatarUrl(size:160) followers{totalCount}
contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}
repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,orderBy:{field:STARGAZERS,direction:DESC}){
nodes{name stargazerCount primaryLanguage{name} repositoryTopics(first:5){nodes{topic{name}}}}}
all:repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount}
recent:repositories(first:1,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{name}}
pinned:pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{name description stargazerCount forkCount url pushedAt primaryLanguage{name}}}}}}"""

def fetch():
    if os.environ.get('MOCK'):
        return mock()
    req = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {'login': USER}}).encode(),
        headers={'Authorization': 'bearer ' + TOKEN, 'Content-Type': 'application/json', 'User-Agent': 'svg-updater'})
    d = json.load(urllib.request.urlopen(req, timeout=60))
    if 'errors' in d: raise SystemExit(d['errors'])
    u = d['data']['user']
    r = urllib.request.urlopen(urllib.request.Request(u['avatarUrl'], headers={'User-Agent': 'svg-updater'}), timeout=60)
    mime = r.headers.get('Content-Type', 'image/png').split(';')[0]
    u['avatar'] = 'data:%s;base64,%s' % (mime, base64.b64encode(r.read()).decode())
    return u

def mock():
    rnd = random.Random(1); start = datetime.date.today() - datetime.timedelta(days=52 * 7 + (datetime.date.today().weekday() + 1) % 7)
    weeks = []
    for w in range(53):
        days = []
        for d in range(7):
            dt = start + datetime.timedelta(days=w * 7 + d)
            if dt <= datetime.date.today(): days.append({'date': str(dt), 'contributionCount': rnd.choice([0, 0, 0, 1, 2, 4, 9, 14]), 'weekday': d})
        weeks.append({'contributionDays': days})
    langs = ['JavaScript', 'C++', 'Python', 'HTML', 'TypeScript', 'Go', None, 'Java']
    repos = [{'name': 'repo%d' % i, 'stargazerCount': rnd.choice([0, 1, 2, 3]), 'primaryLanguage': ({'name': langs[i % 8]} if langs[i % 8] else None),
              'repositoryTopics': {'nodes': []}} for i in range(24)]
    tot = sum(x['contributionCount'] for w in weeks for x in w['contributionDays'])
    return {'avatar': '', 'name': '__Farhan_Nadim____', 'followers': {'totalCount': 12}, 'all': {'totalCount': 33}, 'recent': {'nodes': [{'name': 'Arcade_Test'}]}, 'pinned': {'nodes': [{'name': n, 'description': 'A short sample description for the %s project that wraps nicely across lines.' % n, 'stargazerCount': i, 'forkCount': i % 2, 'url': 'https://github.com/Farhan0140/' + n, 'pushedAt': '2026-12-01T00:00:00Z', 'primaryLanguage': {'name': l}} for i, (n, l) in enumerate([('Arcade_Test', 'JavaScript'), ('XPSC', 'C++'), ('Django-Blog', 'Python'), ('CSE-Lab-Courses', 'HTML'), ('Frontend', 'TypeScript'), ('Go-API', 'Go')])]}, 'contributionsCollection': {'contributionCalendar': {'totalContributions': tot, 'weeks': weeks}},
            'repositories': {'nodes': repos}}

# ---------------- shared theme ----------------
def rgb(c, f): return 'rgb(%d,%d,%d)' % tuple(min(255, round(v * f)) for v in c)
def pick(mode, css_fn):
    if mode == 'auto': return css_fn('light') + '@media (prefers-color-scheme:dark){' + css_fn('dark') + '}'
    return css_fn(mode)

# ---------------- contribution city ----------------
CT = {'dark': dict(floor=(18, 70, 64), lv=[(24, 92, 84), (32, 160, 140), (45, 212, 191), (94, 234, 212), (153, 246, 228)],
                   g1='#12554d', g2='#062f2b', bd='#1fbfa3', tx='#d9fff6', mu='#5fd6c0', ac='#5eead4'),
      'light': dict(floor=(196, 226, 220), lv=[(183, 219, 211), (134, 214, 190), (64, 196, 150), (22, 160, 110), (10, 112, 80)],
                    g1='#ffffff', g2='#dff0ec', bd='#9fd3c7', tx='#0b3b34', mu='#3f7a6f', ac='#0f9c86')}
SH = {'t': 1.08, 'r': .74, 'l': .58}

def city(mode, u):
    cal = u['contributionsCollection']['contributionCalendar']
    cells = [(wi, x['weekday'], x['contributionCount']) for wi, w in enumerate(cal['weeks']) for x in w['contributionDays']]
    W = len(cal['weeks']); mx = max([c[2] for c in cells] + [1]); active = sum(1 for c in cells if c[2] > 0)
    def css(t):
        T = CT[t]; o = []
        for f, sh in SH.items():
            o.append('.f%s{fill:%s}' % (f, rgb(T['floor'], sh)))
            for i, c in enumerate(T['lv']): o.append('.c%d%s{fill:%s}' % (i + 1, f, rgb(c, sh)))
        o.append('.s1{stop-color:%s}.s2{stop-color:%s}.bd{stroke:%s}.tx{fill:%s}.mu{fill:%s}.ac{fill:%s}' % (T['g1'], T['g2'], T['bd'], T['tx'], T['mu'], T['ac']))
        return ''.join(o)
    S = 12; a = .866 * S; b = .5 * S; ox, oy = 330 + (53 - W) * a * .5, 115; HS = min(5.2, 70 / mx)
    P = lambda x, y, z: '%.1f,%.1f' % (ox + (x - z) * a, oy + (x + z) * b - y)
    out = []
    for w, d, n in sorted(cells, key=lambda c: (c[0] + c[1], c[0])):
        x, z = w + .5, d + .5; h = 2 + (n * HS if n > 0 else 0)
        x0, x1, z0, z1 = x - .43, x + .43, z - .43, z + .43
        k = 'f' if n == 0 else 'c%d' % min(4, max(1, math.ceil(n / mx * 4)))
        lf = '<polygon class="%sl" points="%s %s %s %s"/>' % (k, P(x0, 0, z1), P(x1, 0, z1), P(x1, h, z1), P(x0, h, z1))
        rt = '<polygon class="%sr" points="%s %s %s %s"/>' % (k, P(x1, 0, z0), P(x1, 0, z1), P(x1, h, z1), P(x1, h, z0))
        tp = '<polygon class="%st" points="%s %s %s %s"/>' % (k, P(x0, h, z0), P(x1, h, z0), P(x1, h, z1), P(x0, h, z1))
        out.append('<g class="tw" style="animation-delay:%.2fs">%s%s%s</g>' % (w * .03 + d * .012, lf, rt, tp) if n > 0 else lf + rt + tp)
    style = pick(mode, css) + '''.tw{transform-box:fill-box;transform-origin:50% 100%;animation:rise .9s cubic-bezier(.2,.8,.2,1) backwards}
@keyframes rise{from{transform:scaleY(0);opacity:0}to{transform:scaleY(1);opacity:1}}
@keyframes pulse{0%,100%{opacity:.5}50%{opacity:1}}.dot{animation:pulse 2.4s ease-in-out infinite}
text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}'''
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="100%%" viewBox="0 0 900 480" role="img" aria-label="3D GitHub contribution graph: %d contributions in the last year">
<style>%s</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop class="s1" offset="0"/><stop class="s2" offset="1"/></linearGradient></defs>
<rect x="1" y="1" width="898" height="478" rx="22" fill="url(#bg)" class="bd" stroke-width="1"/>
<text x="36" y="48" class="ac" font-size="11" letter-spacing="3.3">CONTRIBUTION CITY</text>
<text x="36" y="98" class="tx" font-size="44" font-weight="700">%d</text>
<text x="36" y="124" class="mu" font-size="14">contributions in the last year</text>
<text x="36" y="158" class="tx" font-size="13" font-weight="600">%d active days</text>
<text x="36" y="178" class="tx" font-size="13" font-weight="600">Busiest day: %d</text>
%s
<circle cx="40" cy="438" r="3" class="ac dot"/>
<text x="52" y="442" class="ac" font-size="12" font-weight="600">@%s</text>
<text x="864" y="442" text-anchor="end" class="mu" font-size="10">updated %s</text>
</svg>''' % (cal['totalContributions'], style, cal['totalContributions'], active, mx, '\n'.join(out), USER, TODAY)

# ---------------- project map ----------------
LC = {'JavaScript': '#f7df4a', 'C++': '#f43f6e', 'Python': '#3d72b0', 'HTML': '#e8532b', 'TypeScript': '#3178c6', 'Go': '#00acd7',
      'Java': '#b07219', 'C': '#6b7280', 'C#': '#178600', 'Rust': '#dea584', 'PHP': '#777bb4', 'Dart': '#00b4ab', 'Kotlin': '#a97bff',
      'Swift': '#f05138', 'Ruby': '#cc342d', 'CSS': '#563d7c', 'Shell': '#4eaa25', 'Vue': '#41b883', 'Jupyter Notebook': '#da5b0b'}
GL = {'JavaScript': 'JS', 'C++': 'C++', 'Python': 'Py', 'HTML': '5', 'TypeScript': 'TS', 'Go': 'GO', 'C': 'C', 'CSS': 'CSS'}
def lcolor(n):
    if n is None: return '#8b93a1'
    if n in LC: return LC[n]
    h = (sum(map(ord, n)) * 37 % 360) / 360; r, g, b = colorsys.hls_to_rgb(h, .55, .6); return '#%02x%02x%02x' % (int(r * 255), int(g * 255), int(b * 255))

def pmap(mode, u):
    repos = u['repositories']['nodes'][:18]
    AV = (385, 255, 27); nodes = []
    for i, r in enumerate(repos):
        lg = (r['primaryLanguage'] or {}).get('name'); st = r['stargazerCount']
        nodes.append(dict(id=i, name=r['name'], lang=lg, stars=st, r=19 + min(13, st * 4), label=i < 12, col=lcolor(lg),
                          topics={t['topic']['name'] for t in r['repositoryTopics']['nodes']}))
    links = set()
    for i, a in enumerate(nodes):
        for j in range(i + 1, len(nodes)):
            b = nodes[j]
            if (a['lang'] and a['lang'] == b['lang'] and abs(i - j) <= 4) or (a['topics'] & b['topics']): links.add((i, j))
    rnd = random.Random(3)
    for n in nodes:
        n['x'] = AV[0] + math.cos(rnd.random() * 6.283) * rnd.uniform(90, 300); n['y'] = AV[1] + math.sin(rnd.random() * 6.283) * rnd.uniform(60, 150)
    for it in range(500):
        t = 1 - it / 500; F = {n['id']: [0, 0] for n in nodes}
        for i, A in enumerate(nodes):
            for B in nodes[i + 1:]:
                dx, dy = A['x'] - B['x'], A['y'] - B['y']; d = max(math.hypot(dx, dy), 1); f = 9000 / (d * d)
                F[A['id']][0] += dx / d * f; F[A['id']][1] += dy / d * f; F[B['id']][0] -= dx / d * f; F[B['id']][1] -= dy / d * f
            dx, dy = A['x'] - AV[0], A['y'] - AV[1]; d = max(math.hypot(dx, dy), 1); f = 9000 / (d * d) * 1.5
            F[A['id']][0] += dx / d * f; F[A['id']][1] += dy / d * f
            F[A['id']][0] += (AV[0] - A['x']) * .004; F[A['id']][1] += (AV[1] - A['y']) * .006
        for i, j in links:
            A, B = nodes[i], nodes[j]; dx, dy = B['x'] - A['x'], B['y'] - A['y']; d = max(math.hypot(dx, dy), 1); f = (d - 150) * .01
            F[i][0] += dx / d * f; F[i][1] += dy / d * f; F[j][0] -= dx / d * f; F[j][1] -= dy / d * f
        for n in nodes:
            n['x'] += max(-12, min(12, F[n['id']][0])) * (.6 * t + .1); n['y'] += max(-12, min(12, F[n['id']][1])) * (.6 * t + .1)
            n['x'] = max(n['r'] + 25, min(770 - n['r'] - 25, n['x'])); n['y'] = max(90 + n['r'], min(425 - n['r'], n['y']))
    for _ in range(60):
        for i, A in enumerate(nodes):
            for B in nodes[i + 1:]:
                dx, dy = A['x'] - B['x'], A['y'] - B['y']; d = max(math.hypot(dx, dy), .1); m = A['r'] + B['r'] + 40
                if d < m: s = (m - d) / 2; A['x'] += dx / d * s; A['y'] += dy / d * s; B['x'] -= dx / d * s; B['y'] -= dy / d * s
            dx, dy = A['x'] - AV[0], A['y'] - AV[1]; d = max(math.hypot(dx, dy), .1); m = A['r'] + AV[2] + 40
            if d < m: A['x'] += dx / d * (m - d); A['y'] += dy / d * (m - d)
            A['x'] = max(A['r'] + 25, min(770 - A['r'] - 25, A['x'])); A['y'] = max(90 + A['r'], min(425 - A['r'], A['y']))
    R = random.Random(7); lk = []; dots = []; sp = []
    for k, (i, j) in enumerate(sorted(links)):
        A, B = nodes[i], nodes[j]; mx_, my_ = (A['x'] + B['x']) / 2, (A['y'] + B['y']) / 2; dx, dy = B['x'] - A['x'], B['y'] - A['y']
        s = .14 * (1 if k % 2 else -1); cx, cy = mx_ - dy * s, my_ + dx * s
        f = 'M%.0f,%.0f Q%.0f,%.0f %.0f,%.0f' % (A['x'], A['y'], cx, cy, B['x'], B['y']); rv = 'M%.0f,%.0f Q%.0f,%.0f %.0f,%.0f' % (B['x'], B['y'], cx, cy, A['x'], A['y'])
        col = A['col'] if A['lang'] else B['col']; lk.append('<path d="%s" class="lk" stroke="%s"/>' % (f, col)); L = math.hypot(dx, dy)
        for q in range(2 if k % 3 == 0 else 1):
            dur = L / R.uniform(40, 65) + 1
            dots.append('<g><animateMotion dur="%.1fs" repeatCount="indefinite" begin="-%.1fs" path="%s"/><circle r="5" fill="%s" opacity=".25"/><circle r="2.3" fill="%s"/></g>' % (dur, R.uniform(0, dur), f if (k + q) % 2 == 0 else rv, col, col))
    for k, n in enumerate(nodes):
        sp.append('<line x1="%d" y1="%d" x2="%.0f" y2="%.0f" class="sp"/>' % (AV[0], AV[1], n['x'], n['y']))
        if k % 2 == 0:
            dur = math.hypot(n['x'] - AV[0], n['y'] - AV[1]) / R.uniform(40, 60) + 1
            d = 'M%d,%d L%.0f,%.0f' % ((AV[0], AV[1], n['x'], n['y']) if k % 4 == 0 else (n['x'], n['y'], AV[0], AV[1]))
            dots.append('<g><animateMotion dur="%.1fs" repeatCount="indefinite" begin="-%.1fs" path="%s"/><circle r="1.8" class="sd"/></g>' % (dur, R.uniform(0, dur), d))
    nd = []; lb = []
    for k, n in enumerate(nodes):
        x, y, r, col = n['x'], n['y'], n['r'], n['col']; dur = 2.6 + (k % 5) * .45
        nd.append('<circle cx="%.0f" cy="%.0f" r="%d" class="rg" stroke="%s"><animate attributeName="r" values="%d;%d;%d" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/><animate attributeName="stroke-opacity" values=".55;.15;.55" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/></circle>' % (x, y, r + 5, col, r + 4, r + 8, r + 4, dur, k * .37, dur, k * .37))
        nd.append('<circle cx="%.0f" cy="%.0f" r="%d" fill="%s"/>' % (x, y, r, col)); fs = max(9, r * .55)
        sqlish = (n['lang'] in ('TSQL', 'PLpgSQL', 'PLSQL')) or 'sql' in n['name'].lower()
        if n['lang'] == 'JavaScript':
            s = r; nd.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="#161616"/><text x="%.0f" y="%.1f" text-anchor="middle" font-size="%.1f" font-weight="800" fill="%s">JS</text>' % (x - s / 2, y - s / 2, s, s, x, y + fs * .34, fs * .95, col))
        elif sqlish:
            q = r * .45; nd.append('<g fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"><ellipse cx="%.0f" cy="%.1f" rx="%.1f" ry="%.1f"/><path d="M%.1f,%.1f v%.1f a%.1f,%.1f 0 0 0 %.1f,0 v%.1f"/><path d="M%.1f,%.1f a%.1f,%.1f 0 0 0 %.1f,0"/></g>' % (x, y - q * .9, q, q * .38, x - q, y - q * .9, q * 1.8, q, q * .38, 2 * q, -q * 1.8, x - q, y, q, q * .38, 2 * q))
        elif n['lang']:
            g = GL.get(n['lang'], n['lang'][:2]); nd.append('<text x="%.0f" y="%.1f" text-anchor="middle" font-size="%.1f" font-weight="800" fill="#fff">%s</text>' % (x, y + fs * .34, fs * (1 if len(g) < 3 else .8), g))
        if n['label']:
            nm = n['name'] if len(n['name']) <= 20 else n['name'][:19] + '…'
            lb.append('<text x="%.0f" y="%.0f" text-anchor="middle" class="nm" font-size="11" font-weight="700">%s</text>' % (x, y + r + 16, nm.replace('&', '&amp;')))
            if n['stars']: lb.append('<text x="%.0f" y="%.0f" text-anchor="middle" class="mu" font-size="9">★ %d</text>' % (x, y + r + 28, n['stars']))
    ax, ay, ar = AV
    face = '<image href="%s" x="%d" y="%d" width="%d" height="%d" clip-path="url(#ac)" preserveAspectRatio="xMidYMid slice"/>' % (u['avatar'], ax - ar, ay - ar, 2 * ar, 2 * ar) if u.get('avatar') else ''
    avatar = '<clipPath id="ac"><circle cx="%d" cy="%d" r="%d"/></clipPath><circle cx="%d" cy="%d" r="%d" class="rg" stroke="#cbd5e1"><animate attributeName="r" values="%d;%d;%d" dur="3s" repeatCount="indefinite"/></circle><circle cx="%d" cy="%d" r="%d" fill="#475569"/>%s' % (ax, ay, ar, ax, ay, ar + 5, ar + 4, ar + 8, ar + 4, ax, ay, ar, face)
    cnt = {}
    for n in nodes:
        if n['lang']: cnt[n['lang']] = cnt.get(n['lang'], 0) + 1
    cx = 20; parts = []
    for lg, c in sorted(cnt.items(), key=lambda kv: -kv[1])[:7]:
        t = '%s · %d' % (lg, c); parts.append('<rect x="%.0f" y="463" width="14" height="14" rx="4" fill="%s"/><text x="%.0f" y="474" class="tx" font-size="11">%s</text>' % (cx, lcolor(lg), cx + 21, t)); cx += 21 + len(t) * 6.1 + 30
    TH = {'dark': dict(a='#12181b', b='#080d0f', bd='#1f2a2e', tx='#e6edf3', mu='#8b98a5', st='#0d1215', rg='rgba(0,0,0,.45)', sd='#cbd5e1', sp='#94a3b8'),
          'light': dict(a='#f7fafb', b='#e4edf0', bd='#c8d6db', tx='#0f172a', mu='#5b6b7b', st='#f1f5f7', rg='rgba(255,255,255,.7)', sd='#475569', sp='#64748b')}
    def css(t):
        T = TH[t]; return '.s1{stop-color:%s}.s2{stop-color:%s}.bd{stroke:%s}.tx{fill:%s}.mu{fill:%s}.nm{fill:%s;stroke:%s;stroke-width:3;paint-order:stroke;stroke-linejoin:round}.rg{fill:%s;stroke-width:1.5}.sd{fill:%s}.sp{stroke:%s;stroke-opacity:.22;stroke-width:.8}.lk{fill:none;stroke-opacity:.55;stroke-width:1.2}' % (T['a'], T['b'], T['bd'], T['tx'], T['mu'], T['tx'], T['st'], T['rg'], T['sd'], T['sp'])
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="100%%" viewBox="0 0 770 505" role="img" aria-label="Project map: repositories grouped by language">
<style>%s text{font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop class="s1" offset="0"/><stop class="s2" offset="1"/></linearGradient></defs>
<rect x=".5" y=".5" width="769" height="504" rx="18" fill="url(#bg)" class="bd" stroke-width="1"/>
<text x="28" y="27" fill="#22c55e" font-size="10" letter-spacing="2.5" style="font-family:ui-monospace,Menlo,Consolas,monospace">PROJECT MAP</text>
<text x="28" y="52" class="tx" font-size="21" font-weight="800">Everything I build, and how it connects</text>
<text x="28" y="71" class="mu" font-size="11.5">Size is stars. Lines join projects that share a language or topic.</text>
<text x="742" y="27" text-anchor="end" class="mu" font-size="11">@%s · %s</text>
%s
%s
%s
%s
%s
%s
</svg>''' % (pick(mode, css), USER, TODAY, '\n'.join(sp), '\n'.join(lk), '\n'.join(dots), avatar, '\n'.join(nd), '\n'.join(lb) + ''.join(parts))

# ---------------- profile card ----------------
def esc(t): return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def card(mode, u):
    name = u.get('name') or USER
    langs = {}
    for r in u['repositories']['nodes']:
        l = (r['primaryLanguage'] or {}).get('name')
        if l: langs[l] = langs.get(l, 0) + 1
    top = max(langs, key=langs.get) if langs else 'Software'
    rec = u['recent']['nodes']; cur = rec[0]['name'] if rec else None
    fol = u['followers']['totalCount']; nrepo = u['all']['totalCount']; stars = sum(r['stargazerCount'] for r in u['repositories']['nodes'])
    tag = '%s developer.' % esc(top) + (' Working on <tspan class="rd" font-weight="700">%s</tspan> right now.' % esc(cur) if cur else '')
    fs = 30 if len(name) <= 18 else max(18, 30 * 18 / len(name))
    TH = {'light': dict(bg='#f6f0dd', gr='#e6dcbd', tx='#1e2a4a', mu='#5b6475', rd='#c0392b', cr='#fbf7ea'),
          'dark': dict(bg='#161b2e', gr='#232a45', tx='#f3ead2', mu='#9aa3b8', rd='#e8604f', cr='#1d2440')}
    def css(t):
        T = TH[t]; return '.bg{fill:%s}.gr{stroke:%s}.tx{fill:%s}.mu{fill:%s}.rd{fill:%s}.rs{stroke:%s}.cr{fill:%s}' % (T['bg'], T['gr'], T['tx'], T['mu'], T['rd'], T['rd'], T['cr'])
    grid = ''.join('M%d,0V200' % x for x in range(30, 720, 30)) + ''.join('M0,%dH720' % y for y in range(30, 200, 30))
    face = '<image href="%s" x="584" y="68" width="88" height="88" clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>' % u['avatar'] if u.get('avatar') else ''
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="100%%" viewBox="0 0 720 200" role="img" aria-label="Profile card for %s">
<style>%s text{font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}</style>
<defs><clipPath id="av"><circle cx="628" cy="112" r="42"/></clipPath></defs>
<rect width="720" height="200" rx="16" class="bg"/>
<path d="%s" class="gr" stroke-width="1" fill="none" opacity=".7"/>
<rect x="8" y="8" width="704" height="184" rx="12" fill="none" class="rs" stroke-width="1" stroke-dasharray="5 5" opacity=".4"><animate attributeName="stroke-dashoffset" values="0;-20" dur="3s" repeatCount="indefinite"/></rect>
<g class="rd m" font-size="11" font-weight="700" letter-spacing="2"><path d="M44,40 l5,5 -5,5 -5,-5z" class="rd"><animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/></path><text x="58" y="49" class="rd m">THE CARTOGRAPHER</text></g>
<text x="38" y="96" class="tx" font-size="%.0f" font-weight="800">%s</text>
<text x="38" y="124" class="mu" font-size="14">%s</text>
<text x="38" y="161" class="mu m" font-size="11.5">%d followers · %d repositories · ★ %d stars</text>
<circle cx="628" cy="112" r="46" fill="none" class="rs" stroke-width="4"><animate attributeName="r" values="46;48;46" dur="3s" repeatCount="indefinite"/></circle>
<circle cx="628" cy="112" r="42" fill="#64748b"/>%s
<text x="672" y="25" text-anchor="middle" class="mu m" font-size="7">N</text>
<circle cx="672" cy="45" r="16" class="cr rs" stroke-width="1.2"/>
<g transform="translate(672 45)"><g><animateTransform attributeName="transform" type="rotate" values="-22;28;-22" dur="7s" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" keyTimes="0;.5;1"/><path d="M0,-12 L4,0 L-4,0z" class="rd"/><path d="M0,12 L4,0 L-4,0z" class="tx" opacity=".55"/></g></g>
</svg>''' % (esc(name), pick(mode, css), grid, fs, esc(name), tag, fol, nrepo, stars, face)

# ---------------- pinned project cards (periodic-table theme) ----------------
PT = {'dark': dict(a='#0f1330', b='#080a1c', bd='#252c55', gl='#2a3266', tx='#e8ecff', mu='#8e97c4', ac='#22d3ee', c0='#fb923c', c1='#f472b6', c2='#34d399', c3='#60a5fa', fo='.14'),
      'light': dict(a='#fbfcff', b='#e9eefb', bd='#c9d3ee', gl='#c7d1ee', tx='#141a3a', mu='#5d6797', ac='#0891b2', c0='#ea580c', c1='#db2777', c2='#059669', c3='#2563eb', fo='.10')}
WEB = {'JavaScript', 'TypeScript', 'HTML', 'CSS', 'Vue', 'Svelte'}; SYS = {'C', 'C++', 'Go', 'Rust', 'Java', 'C#', 'Swift', 'Kotlin', 'Dart'}; DATA = {'Python', 'Jupyter Notebook', 'Shell', 'PLpgSQL', 'TSQL', 'R'}
def symbol(name):
    p = [x for x in re.split(r'[_\-\s.]+|(?<=[a-z])(?=[A-Z])', name) if x]
    if not p: return 'Rp'
    if len(p) > 1: return p[0][0].upper() + p[1][0].lower()
    return p[0][0].upper() + (p[0][1].lower() if len(p[0]) > 1 else '')

def pin_card(mode, r, i):
    lang = (r['primaryLanguage'] or {}).get('name') or 'Code'
    g = 'c0' if lang in WEB else 'c1' if lang in SYS else 'c2' if lang in DATA else 'c3'
    desc = r.get('description') or 'No description yet.'
    lines = textwrap.wrap(desc, 56)
    if len(lines) > 2: lines = lines[:2]; lines[1] = lines[1].rstrip('.,;: ')[:54] + '\u2026'
    name = r['name'] if len(r['name']) <= 22 else r['name'][:21] + '\u2026'
    nfs = 17 if len(name) <= 16 else 14
    sym = symbol(r['name'])
    def css(t):
        T = PT[t]; return '.s1{stop-color:%s}.s2{stop-color:%s}.bd{stroke:%s}.gl{stroke:%s}.tx{fill:%s}.mu{fill:%s}.ac{fill:%s}.g{color:%s}.tl{fill-opacity:%s}.sc{stop-color:%s}' % (T['a'], T['b'], T['bd'], T['gl'], T['tx'], T['mu'], T['ac'], T[g], T['fo'], T['ac'])
    ds = ''.join('<text x="22" y="%d" class="tx" font-size="12" opacity=".85">%s</text>' % (122 + k * 16, esc(l)) for k, l in enumerate(lines))
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="100%%" viewBox="0 0 380 172" role="img" aria-label="Pinned project %s">
<style>%s text{font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop class="s1" offset="0"/><stop class="s2" offset="1"/></linearGradient>
<pattern id="gp" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" class="gl" stroke-width=".6" opacity=".5"/></pattern>
<linearGradient id="sc" x1="0" y1="0" x2="1" y2="0"><stop class="sc" offset="0" stop-opacity="0"/><stop class="sc" offset=".5" stop-opacity=".25"/><stop class="sc" offset="1" stop-opacity="0"/></linearGradient>
<clipPath id="cc"><rect x="0" y="0" width="380" height="172" rx="14"/></clipPath></defs>
<rect x=".5" y=".5" width="379" height="171" rx="14" fill="url(#bg)" class="bd" stroke-width="1"/>
<rect x=".5" y=".5" width="379" height="171" rx="14" fill="url(#gp)"/>
<g class="g"><text x="22" y="27" class="mu m" font-size="10" letter-spacing="1.5">No. %02d</text>
<circle cx="%d" cy="23" r="3.5" fill="currentColor"><animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>
<text x="358" y="27" text-anchor="end" class="mu m" font-size="10">%s</text>
<rect x="22" y="40" width="58" height="58" rx="10" fill="currentColor" class="tl" stroke="currentColor" stroke-width="1.6"><animate attributeName="stroke-opacity" values=".45;1;.45" dur="3.2s" repeatCount="indefinite"/></rect>
<text x="51" y="78" text-anchor="middle" font-size="27" font-weight="800" fill="currentColor" class="m">%s</text></g>
<text x="94" y="64" class="tx" font-size="%d" font-weight="800">%s</text>
<text x="94" y="84" class="mu m" font-size="10.5">%s</text>
%s
<text x="22" y="160" class="ac m" font-size="11" font-weight="700">\u2605 %d</text>
<text x="70" y="160" class="mu m" font-size="11">%d fork%s</text>
<text x="358" y="160" text-anchor="end" class="mu m" font-size="10">pushed %s</text>
<g clip-path="url(#cc)"><rect y="0" width="70" height="172" fill="url(#sc)"><animateTransform attributeName="transform" type="translate" values="-70 0;380 0" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/></rect></g>
</svg>''' % (esc(r['name']), pick(mode, css), i + 1, 358 - 8 - len(lang) * 6 - 4, esc(lang), esc(sym), nfs, esc(name), esc(lang), ds, r['stargazerCount'], r['forkCount'], '' if r['forkCount'] == 1 else 's', (r.get('pushedAt') or '')[:10], 5 + i * .4, i * 1.1)

def pinned_files(u):
    pins = [n for n in u['pinned']['nodes'] if n]
    nodes = pins[:6] or u['repositories']['nodes'][:6]
    print('pinned repos found:', [n['name'] for n in pins] or 'NONE (fallback: top starred)')
    for i, r in enumerate(nodes):
        for m in ('auto', 'dark', 'light'):
            open(os.path.join(OUT, 'pin-%d%s.svg' % (i + 1, '' if m == 'auto' else '-' + m)), 'w', encoding='utf-8').write(pin_card(m, r, i))
    for j in range(len(nodes) + 1, 7):
        for m in ('', '-dark', '-light'):
            p = os.path.join(OUT, 'pin-%d%s.svg' % (j, m))
            if os.path.exists(p): os.remove(p)
    return nodes

def update_readme(nodes):
    path = os.environ.get('README', '')
    if not path:
        found = [f for f in os.listdir('.') if f.lower() in ('readme.md', 'readme.markdown')]
        path = found[0] if found else 'README.md'
    if not os.path.exists(path): print('README not found in', os.getcwd()); return
    t = open(path, encoding='utf-8').read(); a, b = '<!--PINNED:START-->', '<!--PINNED:END-->'
    if a not in t or b not in t: print('README markers not found in', path, '- skipped'); return
    base = os.environ.get('ASSETS_URL', 'assets'); cells = []
    for i, r in enumerate(nodes):
        n = 'pin-%d' % (i + 1)
        cells.append('<td width="50%%"><a href="%s"><picture><source media="(prefers-color-scheme: dark)" srcset="%s/%s-dark.svg"/><source media="(prefers-color-scheme: light)" srcset="%s/%s-light.svg"/><img alt="%s" width="100%%" src="%s/%s-light.svg"/></picture></a></td>' % (r['url'], base, n, base, n, esc(r['name']), base, n))
    rows = ''.join('<tr>%s</tr>' % ''.join(cells[k:k + 2]) for k in range(0, len(cells), 2))
    block = a + '\n<table>' + rows + '</table>\n' + b
    open(path, 'w', encoding='utf-8').write(t[:t.index(a)] + block + t[t.index(b) + len(b):])
    print('README updated:', path)

if __name__ == '__main__':
    u = fetch(); os.makedirs(OUT, exist_ok=True)
    for name, fn in (('contribution-city', city), ('project-map', pmap), ('profile-card', card)):
        for m in ('auto', 'dark', 'light'):
            open(os.path.join(OUT, name + ('' if m == 'auto' else '-' + m) + '.svg'), 'w', encoding='utf-8').write(fn(m, u))
    update_readme(pinned_files(u))
    print('done', OUT)