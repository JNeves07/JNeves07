#!/usr/bin/env python3
"""
João Marcelo — cards do README de perfil.

Cada card é um SVG animado independente (CSS keyframes + SMIL, fontes
embutidas como WOFF em data URI) para tocar dentro do sandbox de <img> do GitHub.

  python profile/render.py          # gera todos os cards em profile/cards/
  STATIC=1 python profile/render.py # apenas o quadro final, sem animação

Com GITHUB_TOKEN definido (a Action define), busca o avatar real, o calendário
de contribuições, as estatísticas e as linguagens. Sem token, o script falha:
nenhum número é inventado.
"""
import base64, io, json, math, os, random, re, unicodedata, urllib.request, datetime as dt
from pathlib import Path

from fontTools import subset as ftsubset
from fontTools.ttLib import TTFont
from PIL import Image, ImageOps, ImageFilter

USER = "JNeves07"
NAME = "João Marcelo"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "cards"
FONTS = ROOT / "fonts"
STATIC = os.environ.get("STATIC") == "1"
OUT.mkdir(exist_ok=True)
ICONS = json.loads((ROOT / "icons.json").read_text())
PRODUCTION_PROJECTS = 10  # portfólio, 6 projetos novos, Juris-Lab, VariantScope, Astraverso

# ─────────── paleta: navy + azul royal / ciano / gelo / sky ───────────
BG, BG2, LINE = "#080E20", "#0F1730", "#1E2B4F"
TEXT, MUTE, DIM, INK = "#F2F6FF", "#A8B7D8", "#5B6C90", "#050B18"
BLUE, CYAN, ICE, SKY = "#4F7CFF", "#5FD4FF", "#9DBCFF", "#6E8FFF"
HEAT = ["#121A32", "#173468", "#1E4DA8", "#2F6BFF", "#5FD4FF", "#9DBCFF"]

FONT_FILES = {
    "b5": ("Brico", "bricolage-grotesque-latin-500-normal.woff", 500, "normal"),
    "b7": ("Brico", "bricolage-grotesque-latin-700-normal.woff", 700, "normal"),
    "b8": ("Brico", "bricolage-grotesque-latin-800-normal.woff", 800, "normal"),
    "mo": ("Frag", "fragment-mono-latin-400-normal.woff", 400, "normal"),
    "sr": ("Serif", "instrument-serif-latin-400-normal.woff", 400, "normal"),
    "sri": ("Serif", "instrument-serif-latin-400-italic.woff", 400, "italic"),
}
_tt, _faces = {}, {}


def tw(key, s, size, ls=0.0):
    if key not in _tt:
        _tt[key] = TTFont(FONTS / FONT_FILES[key][1])
    f = _tt[key]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap.get(32))][0] for c in s) / upm * size + ls * max(0, len(s) - 1)


def face(key, chars):
    fam, fn, wt, st = FONT_FILES[key]
    chars = "".join(sorted(set(chars + " ")))
    if (key, chars) not in _faces:
        f = TTFont(FONTS / fn)
        o = ftsubset.Options()
        o.flavor, o.layout_features, o.name_IDs, o.notdef_outline = "woff", ["kern", "liga"], [], True
        s = ftsubset.Subsetter(o)
        s.populate(text=chars)
        s.subset(f)
        b = io.BytesIO()
        f.flavor = "woff"
        f.save(b)
        _faces[(key, chars)] = (f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:{st};"
                                f"src:url(data:font/woff;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff')}}")
    return _faces[(key, chars)]


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


BASE_CSS = """
.b{font-family:'Brico',system-ui,sans-serif}.m{font-family:'Frag',ui-monospace,monospace}
.sr{font-family:'Serif',Georgia,serif}.sri{font-family:'Serif',Georgia,serif;font-style:italic}
.rise{animation:rise .9s cubic-bezier(.16,1,.3,1) both}@keyframes rise{from{opacity:0;transform:translateY(16px)}}
.fade{animation:fade 1s ease both}@keyframes fade{from{opacity:0}}
.pop{transform-box:fill-box;transform-origin:center;animation:pop .7s cubic-bezier(.34,1.56,.64,1) both}@keyframes pop{from{opacity:0;transform:scale(.3)}}
.blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.breathe{animation:breathe 2.4s ease-in-out infinite}@keyframes breathe{50%{opacity:.35}}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 1.3s cubic-bezier(.16,1,.3,1) both}@keyframes grow{from{transform:scaleX(0)}}
.shine{animation:shine 6s ease-in-out infinite}@keyframes shine{0%,55%{transform:translateX(-120%)}85%,100%{transform:translateX(220%)}}
"""
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def doc(name, w, h, body, css="", fonts=("b7", "mo")):
    text = "".join(re.findall(r">([^<>]+)<", body)).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    style = "".join(face(k, text) for k in fonts) + BASE_CSS + css + REDUCED + ("*{animation:none!important}" if STATIC else "")
    if STATIC:
        body = re.sub(r"<(animate|animateTransform|animateMotion|set)\b[^>]*/>", "", body)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" fill="none"><style>{style}</style>{body}</svg>')
    (OUT / name).write_text(svg, encoding="utf-8")
    print(f"  {name:<28} {len(svg) / 1024:7.1f} KB")


def card(w, h, title=None, sub=None, rx=18, fill=BG):
    s = (f'<defs><linearGradient id="topglow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".045"/>'
         f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
         f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="{fill}" stroke="{LINE}"/>'
         f'<rect x="1" y="1" width="{w - 2}" height="80" rx="{rx}" fill="url(#topglow)" opacity=".5"/>')
    if title:
        s += f'<text x="32" y="48" class="b fade" font-weight="700" font-size="21" fill="{TEXT}">{esc(title)}</text>'
    if sub:
        s += f'<text x="{w - 32}" y="47" text-anchor="end" class="m fade" font-size="11.5" letter-spacing="1" fill="{DIM}">{esc(sub)}</text>'
    return s


def _lum(hx):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return .2126 * r + .7152 * g + .0722 * b


def shade(hx, f):
    """f<1 darkens, f>1 lightens toward white"""
    hx = hx.lstrip("#")
    c = [int(hx[i:i + 2], 16) for i in (0, 2, 4)]
    c = [min(255, int(v * f)) if f <= 1 else int(v + (255 - v) * (f - 1)) for v in c]
    return "#" + "".join(f"{v:02X}" for v in c)


def icon(slug, x, y, size, color=None):
    ic = ICONS[slug]
    col = color or "#" + ic["hex"]
    if _lum(col) < 0.18:
        col = TEXT
    return f'<g transform="translate({x} {y}) scale({size / 24:.4f})"><path d="{ic["d"]}" fill="{col}"/></g>'


def star(cx, cy, r, fill, n=5, inner=.45):
    pts = []
    for k in range(2 * n):
        a = math.pi * k / n - math.pi / 2
        rr = r if k % 2 == 0 else r * inner
        pts.append(f"{cx + rr * math.cos(a):.1f} {cy + rr * math.sin(a):.1f}")
    return f'<path d="M{"L".join(pts)}Z" fill="{fill}"/>'


def poly(pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"


# ─────────── data ───────────
def gql(q, v):
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not tok:
        raise RuntimeError("no token")
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": q, "variables": v}).encode(),
                                 headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json", "User-Agent": "profile-render"})
    out = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def load_stats():
    q = """query($u:String!){user(login:$u){createdAt followers{totalCount}
      repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){totalCount}
      pullRequests{totalCount} issues{totalCount}
      repositories(ownerAffiliations:OWNER,first:100,isFork:false,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
        nodes{stargazerCount languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{totalCommitContributions restrictedContributionsCount
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    u = gql(q, {"u": USER})["user"]
    cc = u["contributionsCollection"]
    days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    langs = {}
    for n in u["repositories"]["nodes"]:
        for e in n["languages"]["edges"]:
            k = e["node"]["name"]
            langs.setdefault(k, [0, e["node"]["color"] or "#888888"])
            langs[k][0] += e["size"]
    print("  stats: live GraphQL")
    return dict(days=days, total=cc["contributionCalendar"]["totalContributions"],
                commits=cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
                prs=u["pullRequests"]["totalCount"], issues=u["issues"]["totalCount"],
                repos=u["repositories"]["totalCount"], stars=sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
                followers=u["followers"]["totalCount"], contributed=u["repositoriesContributedTo"]["totalCount"],
                years=max(1, (dt.date.today() - dt.date.fromisoformat(u["createdAt"][:10])).days // 365),
                since=u["createdAt"][:4],
                langs=sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda x: -x[1]))


def load_avatar():
    try:
        req = urllib.request.Request(f"https://avatars.githubusercontent.com/{USER}?size=520", headers={"User-Agent": "profile-render"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=15).read())).convert("RGB")
        print("  avatar: live")
        live = True
    except Exception as e:
        im = Image.open(ROOT / "portrait_fallback.png").convert("RGB")
        im = im.resize((im.width * 4, im.width * 4), Image.LANCZOS).filter(ImageFilter.SMOOTH_MORE)
        print(f"  avatar: fallback ({type(e).__name__})")
        live = False
    s = min(im.size)
    im = ImageOps.fit(im, (s, s)).resize((440, 440), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=86, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode(), im, live


def streaks(days):
    longest = run = 0
    ls = le = start = None
    for d, c in days:
        if c:
            run += 1
            start = start or d
            if run > longest:
                longest, ls, le = run, start, d
        else:
            run, start = 0, None
    cur, cs, ce = 0, None, None
    for i, (d, c) in enumerate(reversed(days)):
        if c == 0 and i == 0:
            continue
        if c == 0:
            break
        cur += 1
        cs = d
        ce = ce or d
    return cur, cs, ce, longest, ls, le


MONTHS = "jan fev mar abr mai jun jul ago set out nov dez".split()


def fmt(d):
    if not d:
        return "-"
    day = dt.date.fromisoformat(d)
    return f"{day.day:02d} {MONTHS[day.month - 1]}"


# ─────────── 01 · HEADER: photo that assembles itself from pixel tiles ───────────
def header(st):
    W, H = 1280, 560
    src, im, live = load_avatar()
    cx, cy, R = 300, 288, 150
    D = 14  # seconds per assemble → hold → dissolve loop
    # mosaic tiles sampled from the photo
    N = 24
    cell = 2 * R / N
    small = im.resize((N, N), Image.BOX)
    rnd = random.Random(9)
    tiles = ""
    for j in range(N):
        for i in range(N):
            x, y = cx - R + i * cell, cy - R + j * cell
            if math.hypot(x + cell / 2 - cx, y + cell / 2 - cy) > R - 1:
                continue
            r, g, b = small.getpixel((i, j))
            d = math.hypot(x + cell / 2 - cx, y + cell / 2 - cy) / R
            ang = math.atan2(y - cy, x - cx) + rnd.uniform(-.6, .6)
            dist = rnd.uniform(160, 420)
            tiles += (f'<rect class="px" x="{x + .7:.1f}" y="{y + .7:.1f}" width="{cell - 1.4:.1f}" height="{cell - 1.4:.1f}" rx="2" '
                      f'fill="#{r:02X}{g:02X}{b:02X}" style="--dx:{dist * math.cos(ang):.0f}px;--dy:{dist * math.sin(ang):.0f}px;'
                      f'--r:{rnd.uniform(-220, 220):.0f}deg;animation-delay:{d * .7 + rnd.uniform(0, .25):.2f}s"/>')
    days = st["days"][-364:]
    weeks = [sum(c for _, c in days[k * 7:(k + 1) * 7]) for k in range(52)]
    mx = max(weeks) or 1
    halo = ""
    for k, v in enumerate(weeks):
        a = -90 + k * 360 / 52
        lvl = 0 if v == 0 else min(5, 1 + int(v / mx * 4.999))
        halo += (f'<g transform="rotate({a:.2f} {cx} {cy})"><rect class="bar" x="{cx + R + 20}" y="{cy - 4}" width="{8 + 30 * v / mx:.1f}" height="8" rx="3" '
                 f'fill="{HEAT[lvl] if lvl else "#2A2D32"}" style="animation-delay:{.6 + k * .02:.2f}s"/></g>')
    orbit_icons = ["php", "laravel", "python", "dotnet", "docker", "postgresql", "git", "astro"]
    RO = R + 82
    orb = ""
    for k, slug in enumerate(orbit_icons):
        a = math.radians(-90 + k * 360 / len(orbit_icons) + 22)
        x, y = cx + RO * math.cos(a), cy + RO * math.sin(a)
        orb += (f'<g transform="translate({x:.1f} {y:.1f})"><g><animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="60s" repeatCount="indefinite"/>'
                f'<circle r="23" fill="{BG2}" stroke="{LINE}"/>{icon(slug, -11, -11, 22)}</g></g>')
    sx, sy = cx + R * .72, cy + R * .72
    portrait = (
        f'<defs><clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>'
        f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BLUE}"/><stop offset=".5" stop-color="{CYAN}"/><stop offset="1" stop-color="{ICE}"/></linearGradient>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{BLUE}" stop-opacity=".28"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".9" stop-color="{CYAN}" stop-opacity=".25"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity=".8"/></linearGradient></defs>'
        f'<circle cx="{cx}" cy="{cy}" r="{R + 120}" fill="url(#glow)"/>'
        f'<g><animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="60s" repeatCount="indefinite"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{RO}" stroke="{LINE}" stroke-dasharray="2 7"/>{orb}</g>'
        f'{halo}'
        f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{BG2}"/>'
        f'<g class="photo"><image href="{src}" xlink:href="{src}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" clip-path="url(#pc)" preserveAspectRatio="xMidYMid slice"/>'
        f'<g clip-path="url(#pc)"><rect class="scan" x="{cx - R}" y="{cy - R - 60}" width="{2 * R}" height="60" fill="url(#scan)"/></g></g>'
        f'{tiles}'
        f'<circle cx="{cx}" cy="{cy}" r="{R + 7}" stroke="url(#ring)" stroke-width="4" class="ringspin" stroke-dasharray="{2 * math.pi * (R + 7) * .78:.0f} {2 * math.pi * (R + 7) * .22:.0f}" stroke-linecap="round"/>'
        f'<g class="pop" style="animation-delay:1.4s"><circle cx="{sx:.0f}" cy="{sy:.0f}" r="26" fill="{BG2}" stroke="{BG}" stroke-width="4"/>'
        f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="12" stroke="{BLUE}" stroke-width="3"/><circle cx="{sx:.0f}" cy="{sy:.0f}" r="4" fill="{BLUE}" class="breathe"/></g>'
    )
    x0 = 610
    roles = ["Desenvolvedor Full-Stack", "PHP · Python · .NET · React", "APIs REST · front-end · dados", "Engenharia de Software · UniFacema"]
    TD, n = 14, len(roles)
    per = 100 / n
    typing, css_type = "", ""
    for k, r in enumerate(roles):
        wpx = tw("mo", r, 22) + 4
        a0, a1 = k * per, (k + 1) * per
        t_in, t_out = a0 + per * .38, a0 + per * .97
        typing += (f'<g class="ty{k}"><clipPath id="tc{k}"><rect class="tw{k}" x="{x0}" y="236" width="{wpx:.0f}" height="36"/></clipPath>'
                   f'<text x="{x0}" y="262" class="m" font-size="22" fill="{CYAN}" clip-path="url(#tc{k})">{esc(r)}</text>'
                   f'<rect class="cu{k}" x="{x0}" y="240" width="11" height="27" fill="{BLUE}"/></g>')
        steps_w = "".join(f"{a0 + (t_in - a0) * j / len(r):.2f}%{{width:{tw('mo', r[:j], 22):.0f}px}}" for j in range(len(r) + 1))
        steps_x = "".join(f"{a0 + (t_in - a0) * j / len(r):.2f}%{{transform:translateX({tw('mo', r[:j], 22) + 2:.0f}px)}}" for j in range(len(r) + 1))
        css_type += (f".ty{k}{{opacity:0;animation:ty{k} {TD}s linear infinite}}@keyframes ty{k}{{0%{{opacity:0}}{max(0, a0 - .01):.2f}%{{opacity:0}}{a0:.2f}%,{a1 - .01:.2f}%{{opacity:1}}{a1:.2f}%,100%{{opacity:0}}}}"
                     f".tw{k}{{animation:tw{k} {TD}s steps(1) infinite}}@keyframes tw{k}{{0%{{width:0}}{steps_w}{t_out:.2f}%{{width:0}}}}"
                     f".cu{k}{{animation:cu{k} {TD}s steps(1) infinite}}@keyframes cu{k}{{0%{{transform:translateX(0)}}{steps_x}{t_out:.2f}%{{transform:translateX(0)}}}}")
    right = (f'<text x="{x0}" y="132" class="m rise" font-size="15" fill="{MUTE}">~/github <tspan fill="{ICE}">$</tspan> whoami</text>'
             f'<text x="{x0 - 3}" y="212" class="b rise" font-weight="800" font-size="70" letter-spacing="-2.5" fill="{TEXT}" style="animation-delay:.15s">{NAME}</text>'
             + typing)
    chips = [("pin", "Caxias, MA — Brasil", 17), ("cap", "Cursando ADS + Eng. de Software · UniFacema", 17), ("bolt", "Estudando: Machine Learning · Cibersegurança · Pentest · Análise de Malware", 16)]
    y = 322
    for k, (ic, t, fsize) in enumerate(chips):
        if ic == "pin":
            g = f'<path d="M{x0 + 9} {y - 15}a6 6 0 0 1 6 6c0 5-6 11-6 11s-6-6-6-11a6 6 0 0 1 6-6z" stroke="{BLUE}" stroke-width="1.8"/><circle cx="{x0 + 9}" cy="{y - 9}" r="2" fill="{BLUE}"/>'
        elif ic == "cap":
            g = f'<path d="M{x0} {y - 9}l9 -5l9 5l-9 5z" stroke="{CYAN}" stroke-width="1.8" stroke-linejoin="round"/><path d="M{x0 + 4} {y - 6}v5c3 2 7 2 10 0v-5" stroke="{CYAN}" stroke-width="1.8"/>'
        else:
            g = f'<path d="M{x0 + 11} {y - 16}l-7 9h5l-2 8l7 -10h-5z" fill="{ICE}"/>'
        right += f'<g class="rise" style="animation-delay:{.4 + k * .08:.2f}s">{g}<text x="{x0 + 30}" y="{y}" class="b" font-weight="500" font-size="{fsize}" fill="{MUTE}">{esc(t)}</text></g>'
        y += 34
    right += f'<rect x="{x0}" y="420" width="{W - 60 - x0}" height="1" fill="{LINE}"/>'
    x = x0
    for k, (v, lab) in enumerate([(st["followers"], "seguidores"), (st["repos"], "repositórios"), (st["total"], "contribuições / ano"), (len(st["langs"]), "linguagens")]):
        right += (f'<g class="rise" style="animation-delay:{.7 + k * .08:.2f}s"><text x="{x}" y="472" class="b" font-weight="800" font-size="34" letter-spacing="-1" fill="{TEXT}">{v:,}</text>'
                  f'<text x="{x}" y="496" class="m" font-size="12" fill="{DIM}">{lab}</text></g>')
        x += max(tw("b8", f"{v:,}", 34, -1), tw("mo", lab, 12)) + 44
    css = (css_type +
           ".bar{transform-box:fill-box;transform-origin:left center;animation:bar 1s cubic-bezier(.34,1.56,.64,1) both}@keyframes bar{from{transform:scaleX(0)}}"
           f".px{{opacity:0;transform-box:fill-box;transform-origin:center;animation:px {D}s cubic-bezier(.2,.8,.2,1) infinite}}"
           "@keyframes px{0%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.2)}"
           "3%{opacity:1}17%{opacity:1;transform:none}27%{opacity:1;transform:none}33%,84%{opacity:0;transform:none}"
           "88%{opacity:1;transform:none}92%{opacity:1;transform:scale(1.15)}100%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.2)}}"
           f".photo{{animation:photo {D}s ease infinite}}@keyframes photo{{0%,22%{{opacity:0}}31%,85%{{opacity:1}}89%,100%{{opacity:0}}}}"
           f".scan{{animation:scan {D}s linear infinite}}@keyframes scan{{0%,33%{{transform:translateY(0);opacity:0}}34%{{opacity:1}}50%{{transform:translateY({2 * R + 60}px);opacity:1}}51%,100%{{opacity:0}}}}"
           f".ringspin{{transform-box:view-box;transform-origin:{cx}px {cy}px;animation:rs 9s linear infinite}}@keyframes rs{{to{{transform:rotate(360deg)}}}}")
    body = card(W, H) + portrait + right
    if not live:
        body += f'<text x="{W - 32}" y="{H - 22}" text-anchor="end" class="m" font-size="9" fill="{DIM}">avatar local — a Action incorpora sua foto real</text>'
    doc("01-header.svg", W, H, body, css, fonts=("b5", "b8", "mo"))
    return src


# ─────────── 02 · ABOUT as a live chat ───────────
def about(avatar_src):
    W, H = 1280, 620
    msgs = [
        ("in", "Oi! Quem é você?"),
        ("out", "João Marcelo — desenvolvedor full-stack em Caxias (MA)."),
        ("in", "O que você constrói?"),
        ("out", "Sistemas institucionais, APIs REST, interfaces web e dados."),
        ("in", "Stack do dia a dia?"),
        ("out", "PHP · Laravel · Python · FastAPI · C#/.NET · React · Docker · PostgreSQL/MySQL"),
        ("in", "E agora?"),
        ("out", "Eng. Software (7º) + ADS (4º) · UniFacema. Estudando ML, Cibersegurança (Pentest) e Análise de Malware. Buscando estágio."),
    ]
    D = 22
    body = card(W, H)
    body += (f'<path d="M1 77V19A18 18 0 0 1 19 1H{W - 19}A18 18 0 0 1 {W - 1} 19V77Z" fill="{BG2}"/><rect x="0" y="77" width="{W}" height="1" fill="{LINE}"/>'
             f'<clipPath id="av"><circle cx="58" cy="39" r="22"/></clipPath><image href="{avatar_src}" xlink:href="{avatar_src}" x="36" y="17" width="44" height="44" clip-path="url(#av)"/>'
             f'<circle cx="76" cy="56" r="6" fill="{ICE}" stroke="{BG2}" stroke-width="3"/>'
             f'<text x="96" y="36" class="b" font-weight="700" font-size="18" fill="{TEXT}">João Marcelo</text>'
             f'<text x="96" y="57" class="m" font-size="12" fill="{ICE}">online · costuma responder num commit</text>'
             f'<text x="{W - 32}" y="45" text-anchor="end" class="m" font-size="12" fill="{DIM}">SOBRE MIM</text>')
    css = ""
    y = 112
    t = .6
    for k, (side, txt) in enumerate(msgs):
        # wrap
        maxw = 640
        lines, cur = [], ""
        for wd in txt.split():
            if tw("b5", (cur + " " + wd).strip(), 17) > maxw:
                lines.append(cur.strip())
                cur = wd
            else:
                cur += " " + wd
        lines.append(cur.strip())
        bw = max(tw("b5", l, 17) for l in lines) + 36
        bh = 22 * len(lines) + 22
        out = side == "out"
        bx = W - 40 - bw if out else 40
        fill, col = (BLUE, INK) if out else (BG2, TEXT)
        tail = (f'<path d="M{bx + bw - 14:.0f} {y + bh - 2}l16 6l-6 -14z" fill="{fill}"/>' if out else f'<path d="M{bx + 14} {y + bh - 2}l-16 6l6 -14z" fill="{fill}"/>')
        txts = "".join(f'<text x="{bx + 18:.0f}" y="{y + 27 + i * 22}" class="b" font-weight="500" font-size="17" fill="{col}">{esc(l)}</text>' for i, l in enumerate(lines))
        p_dots, p_show = (t - .9) / D * 100, t / D * 100
        dots = "".join(f'<circle cx="{(W - 96 if out else 72) + i * 14}" cy="{y + 20}" r="4" fill="{INK if out else MUTE}" class="dj" style="animation-delay:{i * .15:.2f}s"/>' for i in range(3))
        body += (f'<g class="d{k}"><rect x="{(W - 120) if out else 48}" y="{y}" width="72" height="40" rx="20" fill="{fill}"/>{dots}</g>'
                 f'<g class="m{k}"><rect x="{bx:.0f}" y="{y}" width="{bw:.0f}" height="{bh}" rx="20" fill="{fill}"/>{tail}{txts}</g>')
        css += (f".d{k}{{opacity:0;animation:d{k} {D}s infinite}}@keyframes d{k}{{0%,{p_dots:.2f}%{{opacity:0}}{p_dots + .5:.2f}%,{p_show - .3:.2f}%{{opacity:1}}{p_show:.2f}%,100%{{opacity:0}}}}"
                f".m{k}{{opacity:0;transform-box:fill-box;transform-origin:{'right' if out else 'left'} bottom;animation:m{k} {D}s cubic-bezier(.34,1.56,.64,1) infinite}}"
                f"@keyframes m{k}{{0%,{p_show:.2f}%{{opacity:0;transform:scale(.6) translateY(10px)}}{p_show + 2.5:.2f}%,93%{{opacity:1;transform:none}}97%,100%{{opacity:0;transform:none}}}}")
        y += bh + 14
        t += 1.1 + len(txt) * .025
    css += ".dj{animation:dj .9s ease-in-out infinite}@keyframes dj{50%{transform:translateY(-5px);opacity:.4}}"
    if STATIC:
        css += "".join(f".m{k}{{opacity:1}}" for k in range(len(msgs)))
    doc("02-about.svg", W, H, body, css, fonts=("b5", "b7", "mo"))


# ─────────── 03 · TECH STACK on spinning 3D rings ───────────
RINGS = [
    ("LINGUAGENS & FRONT-END", ["php", "javascript", "typescript", "python", "csharp", "html5", "css", "react", "bootstrap", "tailwindcss"], 1),
    ("APIs & DADOS", ["laravel", "fastapi", "dotnet", "nodedotjs", "express", "postgresql", "mysql", "mongodb", "redis", "duckdb"], -1),
    ("INFRA & FERRAMENTAS", ["docker", "linux", "nginx", "git", "github", "githubactions", "vercel", "postman", "astro", "sqlite"], 1),
]


def stack():
    W, H = 1280, 720
    total = sum(len(r[1]) for r in RINGS)
    body = card(W, H, "Stack", f"{total} FERRAMENTAS · SEMPRE GIRANDO")
    defs = "<defs>"
    for slug in {s for _, items, _ in RINGS for s in items}:
        ic = ICONS[slug]
        col = "#" + ic["hex"]
        if _lum(col) > .62:  # very light brand colours would vanish on a light ball
            col = shade(col, .62)
        defs += (f'<g id="i-{slug}"><ellipse cy="36" rx="24" ry="5" fill="#000" opacity=".45"/>'
                 f'<circle r="32" fill="url(#ball)"/>'
                 f'<g transform="translate(-16 -16) scale({32 / 24:.4f})"><path d="{ic["d"]}" fill="{col}"/></g>'
                 f'<circle r="32" fill="url(#rim)"/>'
                 f'<ellipse cx="-11" cy="-16" rx="13" ry="7" fill="#fff" opacity=".75" transform="rotate(-30 -11 -16)"/>'
                 f'<circle cx="12" cy="-20" r="2.2" fill="#fff" opacity=".8"/></g>')
    defs += (f'<radialGradient id="ball" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#FFFFFF"/>'
             f'<stop offset=".55" stop-color="#F4EFE6"/><stop offset=".85" stop-color="#D9D1C4"/><stop offset="1" stop-color="#B7AD9E"/></radialGradient>'
             f'<radialGradient id="rim" cx=".5" cy=".5" r=".5"><stop offset=".78" stop-color="#000" stop-opacity="0"/>'
             f'<stop offset="1" stop-color="#5A5145" stop-opacity=".35"/></radialGradient>'
             '</defs>')
    cx, RX, RY = 640, 520, 38
    S = 36
    back, front, mid = "", "", ""
    for ri, (label, items, dirn) in enumerate(RINGS):
        cy = 200 + ri * 185
        dur = 30 + ri * 6
        mid += (f'<ellipse cx="{cx}" cy="{cy}" rx="{RX}" ry="{RY}" stroke="{[BLUE, CYAN, ICE][ri]}" stroke-opacity=".35" stroke-dasharray="3 6"/>'
                f'<ellipse cx="{cx}" cy="{cy + 2}" rx="90" ry="10" fill="{[BLUE, CYAN, ICE][ri]}" opacity=".18"/>'
                f'<text x="{cx}" y="{cy - 74}" text-anchor="middle" class="m" font-size="12" letter-spacing="1.6" fill="{[BLUE, CYAN, ICE][ri]}">{esc(label)}</text>')
        n = len(items)
        for k, slug in enumerate(items):
            tv, sv, ov = [], [], []
            for j in range(S + 1):
                a = 2 * math.pi * (dirn * j / S + k / n)
                x, y = cx + RX * math.sin(a), cy + RY * math.cos(a)
                dpt = (math.cos(a) + 1) / 2
                tv.append(f"{x:.1f} {y:.1f}")
                sv.append(f"{.62 + .5 * dpt:.3f}")
                ov.append(f"{.6 + .4 * dpt:.2f}")
            node = (f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(tv)}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<g><animateTransform attributeName="transform" type="scale" values="{";".join(sv)}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(ov)}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<use href="#i-{slug}" xlink:href="#i-{slug}"/></g></g>')
            back += f'<g clip-path="url(#cb{ri})">{node}</g>'
            front += f'<g clip-path="url(#cf{ri})">{node}</g>'
        defs = defs.replace("</defs>", f'<clipPath id="cb{ri}"><rect x="0" y="{cy - 110}" width="{W}" height="110"/></clipPath>'
                                       f'<clipPath id="cf{ri}"><rect x="0" y="{cy}" width="{W}" height="110"/></clipPath></defs>')
    body += defs + f'<g class="fade" style="animation-delay:.2s">{back}{mid}{front}</g>'
    doc("03-stack.svg", W, H, body, "", fonts=("b7", "mo"))


# ─────────── 04 · STATS in 3D + 3D language donut ───────────
def iso_bar(x, y, w, d, h, col):
    """isometric prism standing on (x, y) — returns left, right and top faces"""
    a = [(x, y), (x + w, y + w * .5), (x + w, y + w * .5 - h), (x, y - h)]
    b = [(x + w, y + w * .5), (x + w + d, y + w * .5 - d * .5), (x + w + d, y + w * .5 - d * .5 - h), (x + w, y + w * .5 - h)]
    t = [(x, y - h), (x + w, y + w * .5 - h), (x + w + d, y + w * .5 - d * .5 - h), (x + d, y - d * .5 - h)]
    return (f'<path d="{poly(a)}" fill="{shade(col, .62)}"/><path d="{poly(b)}" fill="{shade(col, .42)}"/>'
            f'<path d="{poly(t)}" fill="{shade(col, 1.15)}"/>')


def stats_card(st):
    W, H = 630, 380
    rows = [("Repos", st["repos"], CYAN), ("Commits", st["commits"], BLUE), ("Contrib.", st["total"], ICE),
            ("Seguid.", st["followers"], SKY), ("Linguagens", len(st["langs"]), "#C9D8FF")]
    body = card(W, H, f"{NAME.split()[0]} no GitHub")
    mxl = max(math.log10(v + 1) for _, v, _ in rows) or 1
    base = 312
    floor = poly([(34, base + 4), (34 + 5 * 66, base + 4 + 5 * 66 * 0), (34 + 5 * 66 + 40, base - 16), (74, base - 16)])
    body += f'<path d="{floor}" fill="{BG2}"/>'
    for k, (lab, v, col) in enumerate(rows):
        x = 44 + k * 66
        h = 26 + 150 * math.log10(v + 1) / mxl
        body += (f'<g class="bar3" style="animation-delay:{.25 + k * .1:.2f}s">{iso_bar(x, base, 30, 22, h, col)}</g>'
                 f'<text x="{x + 26}" y="{base - h - 20:.0f}" text-anchor="middle" class="b pop" font-weight="800" font-size="17" fill="{TEXT}" style="animation-delay:{.9 + k * .1:.2f}s">{v:,}</text>'
                 f'<text x="{x + 26}" y="{base + 40}" text-anchor="middle" class="m" font-size="11" fill="{MUTE}">{lab}</text>')
    # spinning 3D coin: year the account was created (real data)
    gx, gy, r = 500, 196, 66
    coin = (f'<ellipse cx="{gx}" cy="{gy + 92}" rx="58" ry="10" fill="#000" opacity=".45" class="shadow"/>'
            f'<g class="coin"><circle cx="{gx}" cy="{gy}" r="{r}" fill="url(#cg)"/><circle cx="{gx}" cy="{gy}" r="{r - 9}" stroke="{shade(CYAN, .6)}" stroke-width="2"/>'
            f'<circle cx="{gx}" cy="{gy}" r="{r - 9}" fill="url(#cg2)"/>'
            f'<text x="{gx}" y="{gy + 12}" text-anchor="middle" class="b" font-weight="800" font-size="30" letter-spacing="-1" fill="{INK}">{st["since"]}</text></g>'
            f'<text x="{gx}" y="{gy + 124}" text-anchor="middle" class="m" font-size="11" letter-spacing="1.5" fill="{DIM}">NO GITHUB DESDE</text>')
    body += (f'<defs><linearGradient id="cg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{shade(CYAN, 1.3)}"/><stop offset=".5" stop-color="{CYAN}"/><stop offset="1" stop-color="{shade(BLUE, .8)}"/></linearGradient>'
             f'<radialGradient id="cg2" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>' + coin)
    css = (".bar3{transform-box:fill-box;transform-origin:bottom;animation:b3 1.2s cubic-bezier(.34,1.4,.64,1) both}@keyframes b3{from{transform:scaleY(0)}}"
           f".coin{{transform-box:view-box;transform-origin:{gx}px {gy}px;animation:coinin 1s .3s cubic-bezier(.34,1.56,.64,1) both,flip 6s 1.5s ease-in-out infinite}}"
           "@keyframes coinin{from{transform:scale(0)}}@keyframes flip{0%,70%,100%{transform:scaleX(1)}80%{transform:scaleX(.06)}90%{transform:scaleX(1)}}"
           ".shadow{transform-box:fill-box;transform-origin:center;animation:sh 6s 1.5s ease-in-out infinite}@keyframes sh{0%,70%,100%{transform:scaleX(1)}80%{transform:scaleX(.3)}90%{transform:scaleX(1)}}")
    doc("04-stats.svg", W, H, body, css, fonts=("b7", "b8", "mo"))


def langs_card(st):
    W, H = 630, 380
    langs = st["langs"][:7]
    tot = sum(l[1] for l in langs) or 1
    body = card(W, H, "Linguagens mais usadas")
    cx, cy, rx, ry, th = 180, 220, 140, 70, 26
    k_in = .52
    segs_side, segs_top = "", ""
    a = -math.pi / 2
    for k, (n, v, col) in enumerate(langs):
        a1 = a + 2 * math.pi * v / tot
        steps = max(3, int((a1 - a) / .08))
        outer = [(cx + rx * math.cos(a + (a1 - a) * i / steps), cy + ry * math.sin(a + (a1 - a) * i / steps)) for i in range(steps + 1)]
        inner = [(cx + rx * k_in * math.cos(a + (a1 - a) * i / steps), cy + ry * k_in * math.sin(a + (a1 - a) * i / steps)) for i in range(steps + 1)]
        top = poly(outer + inner[::-1])
        # front wall: only where the outer edge faces the viewer (sin > 0)
        wall = ""
        lo, hi = max(a, 0), min(a1, math.pi)
        for (l0, l1) in [(lo, hi), (max(a, 2 * math.pi), min(a1, 3 * math.pi))]:
            if l1 > l0:
                s2 = max(2, int((l1 - l0) / .08))
                edge = [(cx + rx * math.cos(l0 + (l1 - l0) * i / s2), cy + ry * math.sin(l0 + (l1 - l0) * i / s2)) for i in range(s2 + 1)]
                wall += f'<path d="{poly(edge + [(x, y + th) for x, y in edge[::-1]])}" fill="{shade(col, .55)}"/>'
        lift = "lift" if k == 0 else ""
        segs_side += f'<g class="seg {lift}" style="animation-delay:{.2 + k * .12:.2f}s">{wall}</g>'
        segs_top += f'<g class="seg {lift}" style="animation-delay:{.2 + k * .12:.2f}s"><path d="{top}" fill="{col}" stroke="{BG}" stroke-width="1.5"/></g>'
        a = a1
    body += (f'<ellipse cx="{cx}" cy="{cy + th + 16}" rx="{rx + 6}" ry="{ry * .5}" fill="#000" opacity=".4"/>'
             f'<g>{segs_side}{segs_top}</g>'
             f'<ellipse cx="{cx}" cy="{cy}" rx="{rx * k_in - 1:.0f}" ry="{ry * k_in - 1:.0f}" fill="{BG}"/>'
             f'<text x="{cx}" y="{cy + 7}" text-anchor="middle" class="b pop" font-weight="800" font-size="18" fill="{TEXT}" style="animation-delay:1s">{len(st["langs"])} linguagens</text>')
    for k, (n, v, col) in enumerate(langs):
        ly = 110 + k * 36
        body += (f'<g class="rise" style="animation-delay:{.5 + k * .07:.2f}s"><rect x="372" y="{ly - 13}" width="14" height="14" rx="4" fill="{col}"/>'
                 f'<text x="396" y="{ly}" class="b" font-weight="500" font-size="16" fill="{TEXT}">{esc(n)}</text>'
                 f'<text x="{W - 34}" y="{ly}" text-anchor="end" class="m" font-size="13" fill="{MUTE}">{100 * v / tot:.1f}%</text></g>')
    css = (".seg{animation:seg 1s cubic-bezier(.34,1.56,.64,1) both}@keyframes seg{from{opacity:0;transform:translateY(-40px)}}"
           ".lift{animation:seg 1s .2s cubic-bezier(.34,1.56,.64,1) both,lift 4s 1.5s ease-in-out infinite}@keyframes lift{0%,100%{transform:none}50%{transform:translateY(-12px)}}")
    doc("04-languages.svg", W, H, body, css, fonts=("b5", "b8", "mo"))


# ─────────── 05 · STREAK ───────────
def streak_card(st):
    W, H = 1280, 250
    days = st["days"][-365:]
    cur, cs, ce, longest, ls, le = streaks(days)
    body = card(W, H)
    cols = [(f"{st['total']:,}", "Contribuições totais", f"desde {fmt(days[0][0])}"),
            (f"{cur}", "Sequência atual", f"{fmt(cs)} – {fmt(ce)}" if cur else "comece hoje"),
            (f"{longest}", "Maior sequência", f"{fmt(ls)} – {fmt(le)}")]
    for k, (v, lab, sub) in enumerate(cols):
        cx = 213 + k * 427
        if k == 1:
            C = 2 * math.pi * 60
            body += (f'<circle cx="{cx}" cy="114" r="60" stroke="{BG2}" stroke-width="7"/>'
                     f'<circle cx="{cx}" cy="114" r="60" stroke="{BLUE}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{C * max(.03, min(1, cur / max(longest, 1))):.1f} {C:.1f}" '
                     f'transform="rotate(-90 {cx} 114)" class="arc" style="--c:{C:.1f}px"/>'
                     f'<g class="flame"><path d="M{cx} 30c10 12 18 20 18 32a18 18 0 0 1 -36 0c0 -8 5 -12 8 -18c2 6 5 8 8 8c0 -8 0 -14 2 -22z" fill="{BLUE}" stroke="{BG}" stroke-width="5"/>'
                     f'<path d="M{cx} 50c4 6 8 9 8 14a8 8 0 0 1 -16 0c0 -5 4 -8 8 -14z" fill="{CYAN}"/></g>'
                     f'<text x="{cx}" y="132" text-anchor="middle" class="b pop" font-weight="800" font-size="46" fill="{TEXT}" style="animation-delay:.8s">{v}</text>'
                     f'<text x="{cx}" y="208" text-anchor="middle" class="b" font-weight="700" font-size="18" fill="{BLUE}">{lab}</text>'
                     f'<text x="{cx}" y="230" text-anchor="middle" class="m" font-size="12" fill="{DIM}">{sub}</text>')
        else:
            body += (f'<g class="rise" style="animation-delay:{.2 + k * .1:.2f}s"><text x="{cx}" y="118" text-anchor="middle" class="b" font-weight="800" font-size="50" letter-spacing="-1.5" fill="{TEXT}">{v}</text>'
                     f'<text x="{cx}" y="156" text-anchor="middle" class="b" font-weight="700" font-size="18" fill="{TEXT}">{lab}</text>'
                     f'<text x="{cx}" y="180" text-anchor="middle" class="m" font-size="12" fill="{DIM}">{sub}</text></g>')
        if k < 2:
            body += f'<rect x="{cx + 213}" y="50" width="1" height="150" fill="{LINE}"/>'
    css = (".arc{animation:arc 1.6s .3s cubic-bezier(.16,1,.3,1) both}@keyframes arc{from{stroke-dashoffset:var(--c)}}"
           ".flame{transform-box:fill-box;transform-origin:bottom;animation:flame 1.2s ease-in-out infinite}@keyframes flame{50%{transform:scale(1.08,.94)}}")
    doc("05-streak.svg", W, H, body, css, fonts=("b7", "b8", "mo"))


# ─────────── 06 · CONTRIBUTION TETRIS (with a crane that drops the blocks) ───────────
def contrib(st):
    W, H = 1280, 470
    days = st["days"][-371:]
    first = dt.date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7
    nz = sorted(c for _, c in days if c)
    q = [nz[min(len(nz) - 1, int(len(nz) * p))] for p in (.25, .5, .75, .93)] if nz else [1, 2, 3, 4]
    lvl = lambda c: 0 if c == 0 else 1 + sum(c > t for t in q)
    cs, gap = 17, 4
    ncols = (pad + len(days) + 6) // 7
    gx = round((W - ncols * (cs + gap) + gap) / 2)
    gy, D, step = 184, 16, .045
    MN = MONTHS
    cells, mask, labels, last_m = "", "", "", None
    busiest = max(range(len(days)), key=lambda i: days[i][1])
    bxy = None
    for i, (ds, c) in enumerate(days):
        idx = i + pad
        col, row = idx // 7, idx % 7
        x, y = gx + col * (cs + gap), gy + row * (cs + gap)
        d = dt.date.fromisoformat(ds)
        if d.day <= 7 and d.month != last_m:
            labels += f'<text x="{x}" y="{gy - 12}" class="m" font-size="12" fill="{MUTE}">{MN[d.month - 1]}</text>'
            last_m = d.month
        cells += f'<rect class="c" x="{x}" y="{y}" width="{cs}" height="{cs}" rx="4" fill="{HEAT[lvl(c)]}" style="animation-delay:{col * step + (6 - row) * .05:.2f}s"/>'
        mask += f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="4"/>'
        if i == busiest:
            bxy = (x + cs / 2, y + cs)
        if i == len(days) - 1:
            cells += f'<rect x="{x - 2}" y="{y - 2}" width="{cs + 4}" height="{cs + 4}" rx="5" stroke="{TEXT}" stroke-width="1.5" class="breathe"/>'
    for k, lab in [(1, "seg"), (3, "qua"), (5, "sex")]:
        labels += f'<text x="{gx - 12}" y="{gy + k * (cs + gap) + 13}" text-anchor="end" class="m" font-size="11" fill="{DIM}">{lab}</text>'
    gh, gw = 7 * (cs + gap), ncols * (cs + gap)
    # the crane: gantry rail, trolley, cable and claw — travels over the grid as each column drops
    ry = 92
    crane = (f'<rect x="{gx - 30}" y="{ry - 3}" width="{gw + 60}" height="6" rx="3" fill="{BG2}" stroke="{LINE}"/>'
             + "".join(f'<rect x="{gx - 30 + k * 40}" y="{ry - 1}" width="18" height="2" fill="{LINE}"/>' for k in range(int((gw + 60) / 40)))
             + f'<rect x="{gx - 38}" y="{ry - 10}" width="12" height="{gy + gh - ry + 10}" rx="3" fill="{BG2}" stroke="{LINE}"/>'
               f'<rect x="{gx + gw + 26}" y="{ry - 10}" width="12" height="{gy + gh - ry + 10}" rx="3" fill="{BG2}" stroke="{LINE}"/>'
               f'<g class="trolley"><rect x="{gx - 14}" y="{ry - 12}" width="46" height="18" rx="5" fill="{CYAN}"/>'
               f'<circle cx="{gx - 4}" cy="{ry + 6}" r="4" fill="{INK}"/><circle cx="{gx + 22}" cy="{ry + 6}" r="4" fill="{INK}"/>'
               f'<rect x="{gx - 6}" y="{ry - 8}" width="30" height="5" rx="2" fill="{INK}" opacity=".25"/>'
               f'<g class="cable"><path d="M{gx + 9} {ry + 6}V{ry + 34}" stroke="{MUTE}" stroke-width="2"/>'
               f'<path d="M{gx + 9} {ry + 34}l-10 8v8M{gx + 9} {ry + 34}l10 8v8" stroke="{BLUE}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none" class="claw"/>'
               f'<rect x="{gx + 1}" y="{ry + 40}" width="16" height="16" rx="4" fill="{ICE}" class="held"/></g>'
               f'<circle cx="{gx + 9}" cy="{ry - 3}" r="3" fill="{BLUE}" class="blink"/></g>')
    sweep = (f'<defs><mask id="cm"><g fill="#fff">{mask}</g></mask><linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="#FFF6D6" stop-opacity="0"/>'
             f'<stop offset=".5" stop-color="#FFF6D6" stop-opacity=".8"/><stop offset="1" stop-color="#FFF6D6" stop-opacity="0"/></linearGradient></defs>'
             f'<g mask="url(#cm)"><rect class="sweep" x="{gx - 160}" y="{gy}" width="160" height="{gh}" fill="url(#sw)"/></g>')
    call = ""
    if bxy and days[busiest][1]:
        bx, by = bxy
        lab = f"{days[busiest][1]} contribuições em {fmt(days[busiest][0])}"
        lw = tw("mo", lab, 12) + 24
        lx = min(max(bx - lw / 2, 30), W - 30 - lw)
        ty = gy + gh + 16
        call = (f'<g class="tip"><path d="M{bx:.0f} {by + 2:.0f}V{ty}" stroke="{TEXT}" stroke-width="1.2" stroke-dasharray="2 3"/>'
                f'<rect x="{lx:.0f}" y="{ty}" width="{lw:.0f}" height="28" rx="8" fill="{TEXT}"/>'
                f'<text x="{lx + 12:.0f}" y="{ty + 18}" class="m" font-size="12" fill="{BG}">{esc(lab)}</text></g>')
    body = card(W, H, f"{st['total']:,} contribuições no último ano", "TETRIS DE CONTRIBUIÇÕES")
    body += crane + labels + cells + sweep + call
    lx = W - 32 - 6 * 21 - 82
    body += f'<text x="{lx}" y="{H - 26}" class="m" font-size="12" fill="{DIM}">Menos</text>'
    for k in range(6):
        body += f'<rect x="{lx + 40 + k * 21}" y="{H - 39}" width="16" height="16" rx="4" fill="{HEAT[k]}"/>'
    body += f'<text x="{lx + 46 + 6 * 21}" y="{H - 26}" class="m" font-size="12" fill="{DIM}">Mais</text>'
    body += f'<text x="32" y="{H - 26}" class="m" font-size="12" fill="{DIM}">o guindaste encaixa cada dia; no fim, o ano limpa como uma linha completa</text>'
    t_end = ncols * step / D * 100
    css = (f".c{{transform-box:fill-box;transform-origin:center;animation:drop {D}s cubic-bezier(.3,.6,.4,1) infinite}}"
           "@keyframes drop{0%{transform:translateY(-110px);opacity:0}2%{opacity:1}6%{transform:translateY(0)}7.5%{transform:translateY(-5px)}9%{transform:translateY(0)}"
           "85%{transform:none;opacity:1}87%{transform:scale(1.3);opacity:1}91%,100%{transform:scale(0);opacity:0}}"
           f".trolley{{animation:trolley {D}s linear infinite}}@keyframes trolley{{0%{{transform:translateX(0)}}{t_end:.2f}%,84%{{transform:translateX({gw - cs}px)}}96%,100%{{transform:translateX(0)}}}}"
           f".held{{animation:held .72s steps(1) infinite}}@keyframes held{{50%{{opacity:0}}}}"
           f".claw{{transform-box:fill-box;transform-origin:top;animation:claw .72s ease-in-out infinite}}@keyframes claw{{50%{{transform:scaleX(1.35)}}}}"
           f".sweep{{animation:sweep 5s 3s linear infinite}}@keyframes sweep{{from{{transform:translateX(0)}}to{{transform:translateX({gw + 320}px)}}}}"
           f".tip{{animation:tip {D}s infinite}}@keyframes tip{{0%,22%{{opacity:0}}27%,82%{{opacity:1}}86%,100%{{opacity:0}}}}")
    doc("06-contributions.svg", W, H, body, css, fonts=("b7", "mo"))


# ─────────── 07 · ACTIVITY as a 3D extruded ribbon ───────────
def activity(st):
    W, H = 1280, 400
    days = st["days"][-60:]
    vals = [c for _, c in days]
    mx = max(vals) or 1
    x0, x1, y1, ht = 90, W - 110, H - 70, 210
    dx, dy = 42, -30
    pts = [(x0 + (x1 - x0) * i / (len(vals) - 1), y1 - ht * v / mx) for i, v in enumerate(vals)]
    body = card(W, H, "Atividade de contribuições", "ÚLTIMOS 60 DIAS · 3D")
    # isometric floor grid
    for k in range(0, 61, 5):
        x = x0 + (x1 - x0) * k / 60
        body += f'<path d="M{x:.0f} {y1}l{dx} {dy}" stroke="{LINE}"/>'
    for k in range(4):
        body += f'<path d="M{x0 + dx * k / 3:.0f} {y1 + dy * k / 3:.0f}H{x1 + dx * k / 3:.0f}" stroke="{LINE}"/>'
    for k in range(1, 5):
        y = y1 - ht * k / 4
        body += (f'<path d="M{x0 + dx} {y + dy:.0f}H{x1 + dx}" stroke="{LINE}" stroke-dasharray="3 6"/>'
                 f'<text x="{x1 + dx + 10}" y="{y + dy + 4:.0f}" class="m" font-size="11" fill="{DIM}">{round(mx * k / 4)}</text>')
    roofs = ""
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        hgt = (vals[i] + vals[i + 1]) / 2 / mx
        col = (shade(CYAN, .35 + .65 * hgt) if hgt < .5 else shade(BLUE, .6 + .4 * hgt)) if hgt > 0 else "#24272B"
        roofs += f'<path d="{poly([(xa, ya), (xb, yb), (xb + dx, yb + dy), (xa + dx, ya + dy)])}" fill="{col}" stroke="{BG}" stroke-width=".6"/>'
    front = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + f"L{x1} {y1}L{x0} {y1}Z"
    side = poly([pts[-1], (pts[-1][0] + dx, pts[-1][1] + dy), (x1 + dx, y1 + dy), (x1, y1)])
    ridge = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    body += (f'<defs><linearGradient id="fr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity=".55"/>'
             f'<stop offset="1" stop-color="{BLUE}" stop-opacity=".05"/></linearGradient></defs>'
             f'<g class="up3">{roofs}<path d="{side}" fill="{shade(BLUE, .35)}"/><path d="{front}" fill="url(#fr)"/>'
             f'<path d="{ridge}" stroke="{CYAN}" stroke-width="2.2" stroke-linejoin="round"/></g>'
             f'<circle r="7" fill="{TEXT}" stroke="{BLUE}" stroke-width="3"><animateMotion path="{ridge}" dur="8s" begin="1.6s" repeatCount="indefinite"/></circle>')
    for i in range(0, len(days), 7):
        body += f'<text x="{pts[i][0]:.0f}" y="{y1 + 26}" text-anchor="middle" class="m" font-size="11" fill="{DIM}">{dt.date.fromisoformat(days[i][0]).day:02d} {MONTHS[dt.date.fromisoformat(days[i][0]).month - 1]}</text>'
    pk = max(range(len(vals)), key=lambda i: vals[i])
    px_, py_ = pts[pk]
    body += (f'<g class="pop" style="animation-delay:1.6s"><path d="M{px_:.0f} {py_ - 8:.0f}V{py_ - 34:.0f}" stroke="{TEXT}" stroke-width="1.2"/>'
             f'<rect x="{px_ - 46:.0f}" y="{py_ - 62:.0f}" width="92" height="28" rx="8" fill="{TEXT}"/>'
             f'<text x="{px_:.0f}" y="{py_ - 43:.0f}" text-anchor="middle" class="m" font-size="12" fill="{BG}">pico · {vals[pk]}</text></g>')
    css = ".up3{transform-box:fill-box;transform-origin:bottom;animation:up3 1.6s .2s cubic-bezier(.34,1.3,.64,1) both}@keyframes up3{from{transform:scaleY(0)}}"
    doc("07-activity.svg", W, H, body, css, fonts=("b7", "mo"))


# ─────────── 08 · 3D TROPHIES on pedestals ───────────
def trophies(st):
    W, H = 1280, 360
    T = [("Commits", st["commits"], [1000, 500, 200, 100, 50, 10]), ("Contribuições", st["total"], [1000, 500, 200, 100, 50, 10]),
         ("Repos", st["repos"], [50, 30, 20, 10, 5, 1]), ("Seguidores", st["followers"], [100, 50, 25, 10, 5, 1]),
         ("Linguagens", len(st["langs"]), [15, 10, 8, 5, 3, 1]), ("Projetos", PRODUCTION_PROJECTS, [10, 6, 4, 2, 1, 1])]
    ranks = ["SSS", "SS", "S", "AAA", "AA", "A"]
    metal = {"S": ("#CFF6FF", "#5FD4FF", "#0E5C8A"), "A": ("#EAF1FF", "#9DBCFF", "#3D5FA8"), "B": ("#C9D8FF", "#6E8FFF", "#2A3F7A")}
    body = card(W, H, "Marcos no GitHub", "CALCULADO A CADA DIA · 3D")
    w = (W - 64) / len(T)
    defs = "<defs>"
    for k, (name, v, th) in enumerate(T):
        r = next((ranks[i] for i, t in enumerate(th) if v >= t), "B")
        hi, mid, lo = metal[r[0]]
        cx = 32 + w * k + w / 2
        # cylindrical shading that slides sideways = the cup turning on a turntable
        defs += (f'<linearGradient id="m{k}" x1="0" x2="1"><stop offset="0" stop-color="{lo}"/><stop offset=".25" stop-color="{mid}"/>'
                 f'<stop offset=".42" stop-color="{hi}"/><stop offset=".6" stop-color="{mid}"/><stop offset="1" stop-color="{lo}"/>'
                 f'<animateTransform attributeName="gradientTransform" type="translate" values="-.25 0;.25 0;-.25 0" dur="5s" begin="{k * .3:.1f}s" repeatCount="indefinite"/></linearGradient>'
                 f'<radialGradient id="sp{k}" cx=".5" cy="0" r="1"><stop offset="0" stop-color="{hi}" stop-opacity=".22"/><stop offset="1" stop-color="{hi}" stop-opacity="0"/></radialGradient>')
        cup = (f'<path d="M{cx - 44:.0f} 70L{cx - 18:.0f} 70L{cx - 70:.0f} 300H{cx + 70:.0f}L{cx + 18:.0f} 70H{cx + 44:.0f}" fill="url(#sp{k})" opacity=".8"/>'
               f'<g class="float" style="animation-delay:{-k * .5:.1f}s">'
               f'<path d="M{cx - 40:.0f} 120a10 10 0 0 0 0 0c-22 0 -24 34 6 40M{cx + 40:.0f} 120c22 0 24 34 -6 40" stroke="url(#m{k})" stroke-width="6" fill="none" stroke-linecap="round"/>'
               f'<path d="M{cx - 40:.0f} 112h80c0 46 -16 70 -40 76c-24 -6 -40 -30 -40 -76z" fill="url(#m{k})"/>'
               f'<ellipse cx="{cx:.0f}" cy="112" rx="40" ry="9" fill="{hi}"/><ellipse cx="{cx:.0f}" cy="113" rx="33" ry="6" fill="{lo}"/>'
               f'<path d="M{cx - 6:.0f} 186h12l4 26h-20z" fill="url(#m{k})"/>'
               f'<ellipse cx="{cx:.0f}" cy="214" rx="24" ry="6" fill="url(#m{k})"/>'
               f'<text x="{cx:.0f}" y="{152}" text-anchor="middle" class="b" font-weight="800" font-size="{15 if len(r) > 2 else 19}" fill="{lo}" opacity=".9">{r}</text></g>'
               # pedestal (3D block)
               f'<path d="M{cx - 52:.0f} 232h104v50h-104z" fill="{BG2}"/><path d="M{cx - 52:.0f} 232l14 -12h104l-14 12z" fill="#22252A"/>'
               f'<path d="M{cx + 52:.0f} 232l14 -12v50l-14 12z" fill="#121315"/>'
               f'<text x="{cx:.0f}" y="252" text-anchor="middle" class="b" font-weight="700" font-size="14" fill="{TEXT}">{name}</text>'
               f'<text x="{cx:.0f}" y="272" text-anchor="middle" class="m" font-size="12" fill="{mid}">{v:,}</text>'
               f'<rect x="{cx - 40:.0f}" y="306" width="80" height="4" rx="2" fill="{LINE}"/>'
               f'<rect x="{cx - 40:.0f}" y="306" width="{max(4, 80 * min(1, v / th[0])):.0f}" height="4" rx="2" fill="{mid}" class="grow" style="animation-delay:{.6 + k * .08:.2f}s"/>')
        body += f'<g class="rise" style="animation-delay:{.15 + k * .08:.2f}s">{cup}</g>'
    body = body.replace(card(W, H, "Marcos no GitHub", "CALCULADO A CADA DIA · 3D"), card(W, H, "Marcos no GitHub", "CALCULADO A CADA DIA · 3D") + defs + "</defs>", 1)
    css = ".float{animation:float 4s ease-in-out infinite}@keyframes float{50%{transform:translateY(-6px)}}"
    doc("08-trophies.svg", W, H, body, css, fonts=("b7", "b8", "mo"))


# ─────────── 10 · TRAJETÓRIA (coloured cards) ───────────
def trajetoria():
    W, H = 1280, 300
    cap = '<path d="M-13 3L0 -4L13 3L0 10Z M-8 6v7c5 3 11 3 16 0V6" stroke="{c}" stroke-width="1.7" fill="none" stroke-linejoin="round"/>'
    case = '<rect x="-12" y="-6" width="24" height="16" rx="3" stroke="{c}" stroke-width="1.7"/><path d="M-5 -6v-3h10v3M-12 1h24" stroke="{c}" stroke-width="1.7"/>'
    globe = '<circle r="12" stroke="{c}" stroke-width="1.7"/><ellipse rx="5" ry="12" stroke="{c}" stroke-width="1.5"/><path d="M-12 0h24" stroke="{c}" stroke-width="1.5"/>'
    target = '<circle r="12" stroke="{c}" stroke-width="1.7"/><circle r="7" stroke="{c}" stroke-width="1.4"/><circle r="2.4" fill="{c}"/>'
    P = [("Formação", "7º", 54, "período · Eng. de Software", "UniFacema · ADS 4º período", BLUE, cap),
         ("Experiência", "Atual", 40, "Fábrica de Software · UniFacema", "sistemas institucionais e dados", SKY, case),
         ("Idiomas", "4", 54, "idiomas no repertório", "PT · EN B1 · ES B1 · Libras", ICE, globe),
         ("Objetivo", "Estágio", 40, "buscando oportunidade", "full-stack · APIs · dados", CYAN, target)]
    body = card(W, H, "Trajetória", "FORMAÇÃO · EXPERIÊNCIA · IDIOMAS")
    w = (W - 64 - 3 * 16) / 4
    for k, (name, num, numsize, lab, sub, col, glyph) in enumerate(P):
        x = 32 + k * (w + 16)
        body += (f'<defs><linearGradient id="cc{k}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{shade(col, 1.15)}"/><stop offset="1" stop-color="{col}"/></linearGradient>'
                 f'<clipPath id="ck{k}"><rect x="{x:.0f}" y="78" width="{w:.0f}" height="196" rx="18"/></clipPath>'
                 f'<linearGradient id="sh{k}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".4"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
                 f'<g class="rise" style="animation-delay:{.15 + k * .1:.2f}s"><g class="hover" style="animation-delay:{-k * .7:.1f}s">'
                 f'<rect x="{x:.0f}" y="78" width="{w:.0f}" height="196" rx="18" fill="url(#cc{k})"/>'
                 f'<g clip-path="url(#ck{k})"><circle cx="{x + w - 46:.0f}" cy="120" r="78" fill="{INK}" opacity=".07"/>'
                 f'<rect x="{x:.0f}" y="78" width="{w * .5:.0f}" height="196" fill="url(#sh{k})" class="shine" style="animation-delay:{k * .8:.1f}s"/></g>'
                 f'<rect x="{x + 20:.0f}" y="98" width="46" height="46" rx="12" fill="{INK}"/>'
                 f'<g transform="translate({x + 43:.0f} 121)">{glyph.format(c=col)}</g>'
                 f'<text x="{x + 80:.0f}" y="127" class="b" font-weight="800" font-size="18" fill="{INK}">{esc(name)}</text>'
                 f'<text x="{x + 20:.0f}" y="212" class="b" font-weight="800" font-size="{numsize}" letter-spacing="-1.5" fill="{INK}">{esc(num)}</text>'
                 f'<text x="{x + 22:.0f}" y="236" class="m" font-size="11.5" fill="{INK}" opacity=".78">{esc(lab)}</text>'
                 f'<text x="{x + 22:.0f}" y="256" class="m" font-size="10.5" fill="{INK}" opacity=".55">{esc(sub)}</text></g></g>')
    css = ".hover{animation:hover 5s ease-in-out infinite}@keyframes hover{50%{transform:translateY(-5px)}}"
    doc("10-trajetoria.svg", W, H, body, css, fonts=("b7", "b8", "mo"))


# ─────────── 11 · PINNED-STYLE REPO CARDS (coloured) ───────────
REPOS = [
    ("Ariadne", "Grafo de dependências, ciclos, camadas e acoplamento semântico em repositórios Python.", "Python", "#3572A5", ["python", "fastapi", "githubactions"], BLUE),
    ("Vigia", "Previsão de violação de SLO, política auditável e auto-healing com dry-run.", "Python", "#3572A5", ["python", "fastapi", "docker"], CYAN),
    ("Bussola", "Elasticidade-preço com backdoor, bootstrap e simulação contrafactual.", "Python", "#3572A5", ["python", "fastapi", "githubactions"], ICE),
    ("Farol", "Feature flags, experimentos A/B e rollback automático por guardrail.", "Python", "#3572A5", ["python", "fastapi", "sqlite"], SKY),
    ("Rastro", "Session replay semântico com timeline, fricção e SDK privado por padrão.", "Python", "#3572A5", ["python", "javascript", "docker"], BLUE),
    ("Ponte", "Idempotência, circuit breaker e conciliação entre adquirentes de pagamento.", "Python", "#3572A5", ["python", "fastapi", "docker"], CYAN),
    ("Juris-Lab", "Busca, curadoria e anotação de jurisprudência com filtros combináveis e rastreabilidade.", "Python", "#3572A5", ["fastapi", "postgresql", "docker"], ICE),
    ("VariantScope", "Evidências de variantes genômicas cruzando ClinVar, PubMed e ClinicalTrials.gov.", "Python", "#3572A5", ["fastapi", "docker", "vercel"], SKY),
    ("Nebula", "Plataforma acadêmica modular em .NET 10: identidade, marketplace, grupos, avaliação e agenda.", "C#", "#68217A", ["dotnet", "sqlite", "docker"], BLUE),
    ("astraverso", "Loja oficial do universo literário Astraverso, em Astro, publicada no GitHub Pages.", "Astro", "#BC52EE", ["astro", "typescript", "githubpages"], CYAN),
]


def repos():
    for i, (name, desc, lang, lc, ics, col) in enumerate(REPOS):
        W, H = 630, 230
        lines, cur = [], ""
        for wd in desc.split():
            if tw("b5", (cur + " " + wd).strip(), 16) > W - 80:
                lines.append(cur.strip())
                cur = wd
            else:
                cur += " " + wd
        lines.append(cur.strip())
        body = (f'<defs><linearGradient id="rg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{shade(col, 1.18)}"/><stop offset="1" stop-color="{col}"/></linearGradient>'
                f'<clipPath id="rc"><rect width="{W}" height="{H}" rx="20"/></clipPath>'
                f'<linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".4"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
                f'<rect width="{W}" height="{H}" rx="20" fill="url(#rg)"/>'
                f'<g clip-path="url(#rc)"><circle cx="{W - 40}" cy="-10" r="120" fill="#fff" opacity=".12"/><circle cx="{W - 120}" cy="{H + 40}" r="90" fill="{INK}" opacity=".06"/>'
                f'<rect width="{W * .4:.0f}" height="{H}" fill="url(#sh)" class="shine" style="animation-delay:{i * .9:.1f}s"/></g>'
                f'<path d="M34 34h14a3 3 0 0 1 3 3v19h-15a2 2 0 0 0 0 4h15M36 34v22" stroke="{INK}" stroke-width="2"/>'
                f'<text x="64" y="53" class="b" font-weight="800" font-size="22" fill="{INK}">{esc(name)}</text>'
                f'<rect x="{76 + tw("b8", name, 22):.0f}" y="35" width="58" height="24" rx="12" stroke="{INK}" stroke-opacity=".4"/>'
                f'<text x="{105 + tw("b8", name, 22):.0f}" y="52" text-anchor="middle" class="m" font-size="11" fill="{INK}">Público</text>'
                f'<circle cx="{W - 46}" cy="46" r="18" fill="{INK}"/><path d="M{W - 52} {52}l12 -12M{W - 49} 40h9v9" stroke="{col}" stroke-width="2.2" class="nudge"/>')
        for k, ln in enumerate(lines[:2]):
            body += f'<text x="34" y="{100 + k * 24}" class="b" font-weight="500" font-size="16" fill="{INK}" opacity=".8">{esc(ln)}</text>'
        body += (f'<rect x="28" y="{H - 58}" width="{tw("mo", lang, 13) + 44:.0f}" height="30" rx="15" fill="{INK}"/>'
                 f'<circle cx="46" cy="{H - 43}" r="6" fill="{lc}"/><text x="60" y="{H - 38.5}" class="m" font-size="13" fill="{TEXT}">{lang}</text>')
        x = W - 34 - len(ics) * 38 + 8
        for k, s in enumerate(ics):
            body += f'<g class="pop" style="animation-delay:{.3 + k * .08:.2f}s"><rect x="{x}" y="{H - 62}" width="32" height="32" rx="9" fill="{INK}"/>{icon(s, x + 7, H - 55, 18)}</g>'
            x += 38
        css = ".nudge{animation:ng 2.4s ease-in-out infinite}@keyframes ng{0%,60%,100%{transform:none}30%{transform:translate(3px,-3px)}}"
        doc(f"11-repo-{i + 1}.svg", W, H, body, css, fonts=("b5", "b8", "mo"))


# ─────────── 13 · PINTEREST-STYLE PROJECT PINS ───────────
PIN_W, PIN_H, PIN_CH = 440, 680, 396
PAPER, PAPER_INK, PAPER_MUTE = "#F7F1E6", "#171412", "#4C453B"
PAPER_LINK = "#2E2922"
PIN_RED = "#E60023"
PIN_LABEL = "#A8001A"
PINS = [
    ("Nebula", "Plataforma acadêmica", "Sistema modular em .NET 10 com identidade, marketplace e agenda.", "C#", "#68217A", "#232F6E", "nebula", True),
    ("Ariadne", "Auditoria de código", "Grafo de dependências, ciclos e acoplamento semântico em Python.", "Python", "#3572A5", "#2E5EA8", "ariadne", True),
    ("Vigia", "AIOps e SLO", "Previsão de violação de SLO, política auditável e auto-healing.", "Python", "#3572A5", "#17606B", "vigia", True),
    ("Ponte", "Pagamentos", "Idempotência, circuit breaker e conciliação entre adquirentes.", "Python", "#3572A5", "#A6502E", "ponte", True),
    ("Bussola", "Precificação", "Elasticidade-preço com backdoor, bootstrap e simulação contrafactual.", "Python", "#3572A5", "#46627F", "bussola", True),
    ("Retinova", "Saúde móvel", "Triagem de retinopatia diabética por celular, com IA offline.", "Dart", "#00B4AB", "#8E1B2E", "retinova", False),
]


def _pin_motif(kind, w, ch):
    c = PAPER
    if kind == "nebula":
        rnd = random.Random(3)
        s = "".join(f'<circle cx="{rnd.uniform(22, w - 22):.0f}" cy="{rnd.uniform(22, ch - 104):.0f}" '
                    f'r="{rnd.uniform(1, 3.1):.2f}" fill="{c}" opacity="{rnd.uniform(.22, .78):.2f}"/>' for _ in range(46))
        s += "".join(f'<ellipse cx="{w / 2:.0f}" cy="{ch * .34:.0f}" rx="{92 + k * 48}" ry="{24 + k * 14}" stroke="{c}" '
                     f'stroke-opacity=".2" stroke-width="1.2" transform="rotate({-18 + k * 9} {w / 2:.0f} {ch * .34:.0f})"/>' for k in range(3))
        return s
    if kind == "ariadne":
        s = "".join(f'<path d="M-10 {58 + k * 33} C {w * .3:.0f} {28 + k * 33}, {w * .58:.0f} {128 + k * 33}, {w + 10} {58 + k * 33}" '
                    f'stroke="{c}" stroke-opacity=".28" stroke-width="1.4"/>' for k in range(6))
        for k in range(3):
            s += f'<circle cx="{70 + k * 118}" cy="{88 + k * 52}" r="4.2" fill="{c}" opacity=".7"/>'
        return s
    if kind == "vigia":
        cx, cy = w * .7, ch * .32
        s = "".join(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{44 + k * 40}" stroke="{c}" stroke-opacity="{.3 - k * .05:.2f}" stroke-width="1.3"/>' for k in range(4))
        s += (f'<path d="M{cx - 18:.0f} {cy + 12:.0f}L{cx + 132:.0f} {cy - 56:.0f}" stroke="{c}" stroke-opacity=".55" stroke-width="1.6"/>'
              f'<circle cx="{cx + 132:.0f}" cy="{cy - 56:.0f}" r="4.5" fill="{c}" opacity=".8"/>'
              f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="3" fill="{c}" opacity=".8"/>')
        return s
    if kind == "ponte":
        y0, yc = ch * .62, ch * .2
        s = f'<path d="M0 {y0:.0f} Q {w / 2:.0f} {yc:.0f} {w} {y0:.0f}" stroke="{c}" stroke-opacity=".55" stroke-width="2"/>'
        s += f'<path d="M0 {y0:.0f}H{w}" stroke="{c}" stroke-opacity=".3" stroke-width="1.2"/>'
        for x in range(22, w, 30):
            t = x / w
            y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * yc + t ** 2 * y0
            s += f'<path d="M{x} {y:.0f}V{y0:.0f}" stroke="{c}" stroke-opacity=".24" stroke-width="1"/>'
        return s
    if kind == "bussola":
        cx, cy = w * .5, ch * .38
        s = (f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="96" stroke="{c}" stroke-opacity=".35" stroke-width="1.4"/>'
             f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="64" stroke="{c}" stroke-opacity=".18" stroke-width="1.1"/>')
        for a in range(0, 360, 45):
            r0, r1 = (30, 90) if a % 90 == 0 else (48, 84)
            s += (f'<path d="M{cx + r0 * math.cos(math.radians(a)):.1f} {cy + r0 * math.sin(math.radians(a)):.1f}'
                  f'L{cx + r1 * math.cos(math.radians(a)):.1f} {cy + r1 * math.sin(math.radians(a)):.1f}" stroke="{c}" stroke-opacity=".4" stroke-width="1.6"/>')
        s += f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="5" fill="{c}" opacity=".8"/>'
        return s
    # retinova
    cx, cy = w * .5, ch * .38
    s = (f'<path d="M{cx - 104:.0f} {cy:.0f}Q{cx:.0f} {cy - 74:.0f} {cx + 104:.0f} {cy:.0f}Q{cx:.0f} {cy + 74:.0f} {cx - 104:.0f} {cy:.0f}Z" '
         f'stroke="{c}" stroke-opacity=".55" stroke-width="1.8"/>'
         f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="36" stroke="{c}" stroke-opacity=".45" stroke-width="1.4"/>'
         f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="11" fill="{c}" opacity=".75"/>')
    for k in range(3):
        y = cy - 26 + k * 26
        s += f'<path d="M{cx - 118:.0f} {y:.0f}H{cx + 118:.0f}" stroke="{c}" stroke-opacity=".16" stroke-width="1"/>'
    for sx, sy in ((-120, -82), (120, -82), (-120, 82), (120, 82)):
        s += (f'<path d="M{cx + sx:.0f} {cy + sy - (12 if sy < 0 else -12):.0f}v{12 if sy < 0 else -12}" stroke="{c}" stroke-opacity=".45" stroke-width="2"/>'
              f'<path d="M{cx + sx - (12 if sx < 0 else -12):.0f} {cy + sy:.0f}h{12 if sx < 0 else -12}" stroke="{c}" stroke-opacity=".45" stroke-width="2"/>')
    return s


def pins():
    for i, (name, cat, desc, lang, lc, col, kind, live) in enumerate(PINS):
        cw, ch = PIN_W, PIN_CH
        cap = PIN_H - ch
        lines, cur = [], ""
        for wd in desc.split():
            if tw("b5", (cur + " " + wd).strip(), 21) > cw - 60:
                lines.append(cur.strip())
                cur = wd
            else:
                cur += " " + wd
        lines.append(cur.strip())
        body = (f'<defs><clipPath id="p{i}"><rect width="{cw}" height="{PIN_H}" rx="24"/></clipPath>'
                f'<linearGradient id="g{i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".16"/>'
                f'<stop offset=".55" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".18"/></linearGradient>'
                f'<linearGradient id="ts{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".38"/>'
                f'<stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>'
                f'<linearGradient id="bs{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/>'
                f'<stop offset="1" stop-color="#000" stop-opacity=".5"/></linearGradient>'
                f'<filter id="s{i}" x="-30%" y="-20%" width="160%" height="150%"><feDropShadow dx="0" dy="12" stdDeviation="16" flood-color="#000" flood-opacity=".26"/></filter></defs>'
                f'<g class="rise" style="animation-delay:{i * .08:.2f}s"><g filter="url(#s{i})"><g clip-path="url(#p{i})">'
                f'<rect width="{cw}" height="{ch}" fill="{col}"/><rect width="{cw}" height="{ch}" fill="url(#g{i})"/>'
                f'<rect width="{cw}" height="132" fill="url(#ts{i})"/>'
                f'<rect y="{ch - 176}" width="{cw}" height="176" fill="url(#bs{i})"/>'
                + _pin_motif(kind, cw, ch) +
                f'<text x="30" y="46" class="b" font-weight="600" font-size="16" letter-spacing="2.2" fill="{PAPER}">{i + 1:02d} / {len(PINS):02d}</text>'
                f'<rect x="{cw - 106}" y="22" width="84" height="32" rx="16" fill="{PIN_RED}"/>'
                f'<text x="{cw - 64}" y="43.5" text-anchor="middle" class="b" font-weight="700" font-size="14.5" fill="#fff">Salvar</text>'
                f'<text x="30" y="{ch - 36}" class="sri" font-size="74" fill="{PAPER}">{esc(name)}</text>'
                f'<rect y="{ch}" width="{cw}" height="{cap}" fill="{PAPER}"/>'
                f'<text x="30" y="{ch + 36}" class="m" font-size="18" letter-spacing="2.2" fill="{PIN_LABEL}">PROJETO</text>'
                f'<text x="30" y="{ch + 80}" class="b" font-weight="800" font-size="33" letter-spacing="-.6" fill="{PAPER_INK}">{esc(cat)}</text>')
        for k, ln in enumerate(lines[:3]):
            body += f'<text x="30" y="{ch + 116 + k * 26}" class="b" font-weight="500" font-size="21" fill="{PAPER_MUTE}">{esc(ln)}</text>'
        body += (f'<rect x="30" y="{PIN_H - 56}" width="{cw - 60}" height="1" fill="#000" opacity=".1"/>'
                 f'<circle cx="37" cy="{PIN_H - 26}" r="6" fill="{lc}"/>'
                 f'<text x="53" y="{PIN_H - 21}" class="m" font-size="17" fill="{PAPER_MUTE}">{esc(lang)}</text>'
                 + (f'<path d="M{cw - 42} {PIN_H - 31}l11 -11M{cw - 42} {PIN_H - 42}h11v11" stroke="{PAPER_LINK}" stroke-width="2"/>'
                    f'<text x="{cw - 58}" y="{PIN_H - 21}" text-anchor="end" class="m" font-size="16.5" fill="{PAPER_LINK}">ver projeto</text>'
                    if live else
                    f'<text x="{cw - 30}" y="{PIN_H - 21}" text-anchor="end" class="m" font-size="13" letter-spacing=".8" fill="{PIN_LABEL}">EM DESENVOLVIMENTO</text>')
                 + f'<rect x=".5" y=".5" width="{cw - 1}" height="{PIN_H - 1}" rx="24" stroke="#fff" stroke-opacity=".09"/>'
                 + '</g></g></g>')
        doc(f"13-pin-{i + 1}.svg", PIN_W, PIN_H, body, fonts=("b5", "b8", "mo", "sri"))
    print(f"  13-pin-*.svg                  {len(PINS)} pins")


# ─────────── 12 · CONNECT buttons + footer ───────────
LINKS = [("gmail", "Email"), ("linkedin", "LinkedIn"), ("github", "GitHub"), ("githubpages", "Portfólio"),
         ("whatsapp", "WhatsApp"), ("astro", "Astraverso")]


def connect():
    for i, (slug, lab) in enumerate(LINKS):
        w, h = 180, 56
        ic = icon(slug, 18, 16, 24) if slug in ICONS else (f'<rect x="18" y="16" width="24" height="24" rx="5" fill="#0A66C2"/>'
                                                           f'<text x="30" y="34" text-anchor="middle" class="b" font-weight="700" font-size="14" fill="#fff">in</text>')
        body = (f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="{BG}" stroke="{LINE}"/>{ic}'
                f'<text x="54" y="34" class="b" font-weight="700" font-size="16" fill="{TEXT}">{lab}</text>'
                f'<rect x="14" y="{h - 4}" width="{w - 28}" height="3" rx="1.5" fill="{[BLUE, CYAN, ICE, SKY][i % 4]}" class="glow" style="animation-delay:{i * .3:.1f}s"/>')
        css = ".glow{animation:glow 2.1s ease-in-out infinite}@keyframes glow{0%,100%{opacity:.25}50%{opacity:1}}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none"><style>'
               + face("b7", lab + "in") + BASE_CSS + css + REDUCED + f"</style>{body}</svg>")
        fname = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", lab.lower()).encode("ascii", "ignore").decode()).strip("-")
        (OUT / f"12-link-{i + 1}-{fname}.svg").write_text(svg, encoding="utf-8")
    W, H = 1280, 132
    msg = "Obrigado pela visita. Nos vemos no próximo commit."
    wpx = tw("mo", msg, 17.5)
    x = (W - wpx) / 2
    body = (card(W, H)
            + f'<circle cx="{W / 2}" cy="40" r="16" fill="{PIN_RED}" opacity=".1" class="breathe"/>'
            + f'<rect x="56" y="40" width="{W / 2 - 80:.0f}" height="1" fill="{LINE}"/>'
            + f'<rect x="{W / 2 + 24:.0f}" y="40" width="{W / 2 - 80:.0f}" height="1" fill="{LINE}"/>'
            + f'<rect x="{W / 2 - 5:.0f}" y="35" width="10" height="10" rx="2" transform="rotate(45 {W / 2} 40)" fill="{PIN_RED}"/>'
            + f'<clipPath id="ft"><rect x="{x - 5:.0f}" y="58" width="{wpx + 10:.0f}" height="30" class="type"/></clipPath>'
            + f'<text x="{x:.0f}" y="80" class="m" font-size="17.5" fill="{MUTE}" clip-path="url(#ft)">{esc(msg)}</text>'
            + f'<text x="{W / 2}" y="108" text-anchor="middle" class="m fade" font-size="10.5" letter-spacing="1.6" fill="{DIM}" style="animation-delay:1.4s">João Marcelo · Caxias, MA · 2026</text>')
    css = (f".type{{transform-box:fill-box;transform-origin:left;animation:type 2.8s steps({len(msg)}) .2s both}}"
           "@keyframes type{from{transform:scaleX(0)}}to{transform:scaleX(1)}}")
    doc("12-footer.svg", W, H, body, css, fonts=("mo",))
    print(f"  12-link-*.svg                {len(LINKS)} buttons")


if __name__ == "__main__":
    print("rendering →", OUT)
    st = load_stats()
    av = header(st)
    about(av); stack(); stats_card(st); langs_card(st); streak_card(st); contrib(st)
    activity(st); trophies(st); trajetoria(); repos(); pins(); connect()
