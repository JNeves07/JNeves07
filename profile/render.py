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
    "px": ("Pixel", "silkscreen-regular.ttf", 400, "normal"),
    "pxb": ("Pixel", "silkscreen-bold.ttf", 700, "normal"),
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
        ("out", "Eng. Software (7º) + ADS (4º) · UniFacema. 2º lugar na Hackathon e 1º na MIC. Estudando ML, Cibersegurança (Pentest) e Análise de Malware. Buscando estágio."),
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
    ("LINGUAGENS & FRONT-END", ["php", "javascript", "typescript", "python", "csharp", "html5", "css", "react", "bootstrap", "tailwindcss", "astro"], 1),
    ("APIs & DADOS", ["laravel", "fastapi", "dotnet", "nodedotjs", "express", "postgresql", "mysql", "mongodb", "redis", "duckdb", "sqlite"], -1),
    ("INFRA & FERRAMENTAS", ["docker", "linux", "nginx", "git", "github", "githubactions", "vercel", "postman", "githubpages", "vite", "whatsapp"], 1),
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


# ─────────── 14 · CONQUISTAS (medalhas) ───────────
def conquistas():
    W, H = 1280, 272
    A = [("1º", "LUGAR", "MIC UniFacema", "Pesquisa e inovação", "MIC", "#F3C969", "#C9923A", "#7A4E12"),
         ("2º", "LUGAR", "Hackathon UniFacema", "Desafio de desenvolvimento", "HACKATHON", "#E8EDF7", "#A8B7D8", "#45536B")]
    body = card(W, H, "Conquistas")
    body += (f'<text x="{W - 32}" y="47" text-anchor="end" class="m fade" font-size="11.5" '
             f'letter-spacing="1" fill="{MUTE}">PREMIAÇÕES ACADÊMICAS</text>')
    w = (W - 64 - 20) / 2
    for k, (rank, lab, event, sub, chip, hi, mid, lo) in enumerate(A):
        x = 32 + k * (w + 20)
        y, h = 96, 148
        cx, cy = x + 92, y + 74
        body += (
            f'<defs><linearGradient id="mt{k}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{hi}"/><stop offset=".5" stop-color="{mid}"/><stop offset="1" stop-color="{lo}"/></linearGradient>'
            f'<linearGradient id="pn{k}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{mid}" stop-opacity=".16"/><stop offset="1" stop-color="{mid}" stop-opacity="0"/></linearGradient></defs>'
            f'<g class="rise" style="animation-delay:{.15 + k * .12:.2f}s">'
            f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" rx="18" fill="url(#pn{k})" stroke="{LINE}"/>'
            f'<rect x="{x + 24:.0f}" y="{y + 18}" width="3" height="{h - 36}" rx="1.5" fill="{mid}"/>'
            f'<path d="M{cx - 30:.0f} {cy - 30:.0f}l-15 -25l21 6z" fill="{lo}"/>'
            f'<path d="M{cx + 30:.0f} {cy - 30:.0f}l15 -25l-21 6z" fill="{lo}"/>'
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="44" fill="url(#mt{k})"/>'
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="35" fill="{BG}" stroke="{mid}" stroke-width="1.6"/>'
            f'<text x="{cx:.0f}" y="{cy + 12:.0f}" text-anchor="middle" class="b" font-weight="800" font-size="27" fill="{hi}">{rank}</text>'
            f'<text x="{x + 168:.0f}" y="{y + 44}" class="m" font-size="11" letter-spacing="2.4" fill="{mid}">{chip}</text>'
            f'<text x="{x + 168:.0f}" y="{y + 80}" class="b" font-weight="800" font-size="25" fill="{TEXT}">{esc(event)}</text>'
            f'<text x="{x + 168:.0f}" y="{y + 106}" class="m" font-size="12" fill="{MUTE}">{esc(sub)}</text>'
            f'<text x="{x + 168:.0f}" y="{y + 132}" class="b" font-weight="700" font-size="14" fill="{hi}">{rank} {lab.lower()}</text>'
            f'<g class="breathe" style="animation-delay:{k * .8:.1f}s">'
            f'<path d="M{x + w - 56:.0f} {y + 30}l4 8l8 4l-8 4l-4 8l-4 -8l-8 -4l8 -4z" fill="{mid}" opacity=".7"/>'
            f'<path d="M{x + w - 88:.0f} {y + 22}l2.6 5l5 2.6l-5 2.6l-2.6 5l-2.6 -5l-5 -2.6l5 -2.6z" fill="{hi}" opacity=".45"/></g>'
            f'</g>')
    doc("14-conquistas.svg", W, H, body, "", fonts=("b7", "b8", "mo"))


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


# ─────────── 13 · RPG PROJECT CARDS ───────────
PIN_W, PIN_H, PIN_ART = 440, 680, 396
RPG_SKY = "#070E22"
RPG_PANEL = "#0A1730"
RPG_PANEL2 = "#0D1E3D"
RPG_LINE = "#203A63"
RPG_BLUE = "#2F6BFF"
RPG_CYAN = "#5FD4FF"
RPG_ICE = "#A9C6FF"
RPG_TEXT = "#EEF4FF"
RPG_MUTE = "#9FB6DE"
RPG_GOLD = "#F3C969"
RPG_GOLD2 = "#C9923A"
RPG_RED = "#E8465A"

PINS = [
    ("Juris-Lab", "Legal tech", "Busca e organização de jurisprudência com filtros combináveis e rastreabilidade.",
     "Python", "#3572A5", ["FastAPI", "PostgreSQL", "Docker"], "scales", True),
    ("VariantScope", "Genômica", "Evidências de variantes genômicas cruzando ClinVar, PubMed e ClinicalTrials.",
     "Python", "#3572A5", ["FastAPI", "Docker", "Vercel"], "flask", True),
    ("Nebula", "Plataforma acadêmica", "Sistema modular em .NET 10 com identidade, marketplace e agenda.",
     "C#", "#68217A", [".NET", "SQLite", "JWT"], "castle", True),
    ("Trilha Certa", "Educação inclusiva", "Tutor adaptativo offline com roteamento por incerteza e SMS.",
     "JavaScript", "#F1E05A", ["Offline", "SMS", "PWA"], "trail", True),
    ("Astraverso", "Literatura", "Loja oficial do universo literário Astraverso, em Astro e GitHub Pages.",
     "Astro", "#BC52EE", ["Astro", "TypeScript", "Pages"], "book", True),
    ("Retinova", "Saúde móvel", "Triagem de retinopatia diabética por celular, com IA offline.",
     "Dart", "#00B4AB", ["Dart", "Flutter", "IA offline"], "eye", False),
    ("Aegis Twin Core", "Segurança de APIs", "Grafo de intenção, Envoy, eBPF e aprendizado federado com privacidade.",
     "Python", "#3572A5", ["Envoy", "eBPF", "Federação"], "shield", False),
    ("Ronin", "Agentes de IA", "OpenCode, Claude e Codex em paralelo, cada um na sua branch: logs ao vivo, diff e merge.",
     "Python", "#3572A5", ["OpenCode", "Claude Code", "Codex"], "samurai", True),
]


class _Pix:
    """Grade de pixels 16-bit desenhada com retângulos SVG fundidos."""

    def __init__(self, w, h, px):
        self.w, self.h, self.px, self.d = w, h, px, {}

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                if 0 <= xx < self.w and 0 <= yy < self.h:
                    self.d[(xx, yy)] = c

    def disc(self, cx, cy, r, c):
        rr = r * r
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= rr and 0 <= x < self.w and 0 <= y < self.h:
                    self.d[(x, y)] = c

    def ring(self, cx, cy, r, c):
        inner = (r - 1.2) ** 2
        outer = r * r
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if inner < d <= outer and 0 <= x < self.w and 0 <= y < self.h:
                    self.d[(x, y)] = c

    def line(self, x0, y0, x1, y1, c, t=1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def render(self):
        d = dict(self.d)
        out = []
        for y in range(self.h):
            x = 0
            while x < self.w:
                c = d.get((x, y))
                if not c:
                    x += 1
                    continue
                x2 = x
                while d.get((x2 + 1, y)) == c:
                    x2 += 1
                y2 = y
                while all(d.get((xx, y2 + 1)) == c for xx in range(x, x2 + 1)):
                    y2 += 1
                for yy in range(y, y2 + 1):
                    for xx in range(x, x2 + 1):
                        d.pop((xx, yy), None)
                out.append(f'<rect x="{x * self.px}" y="{y * self.px}" width="{(x2 - x + 1) * self.px}" height="{(y2 - y + 1) * self.px}" fill="{c}"/>')
                x = x2 + 1
        return "".join(out)


def _sky(P, seed=1):
    bands = [("#060C1C", 0, 13), ("#081228", 13, 27), ("#0A1734", 27, 41),
             ("#0D1F44", 41, 55), ("#102752", 55, 70), ("#13305F", 70, 99)]
    for c, y0, y1 in bands:
        P.rect(0, y0, P.w, y1 - y0, c)
    for c, y0, _ in bands[1:]:
        for x in range(0, P.w, 2):
            P.rect(x, y0 - 1, 1, 1, c)
    rnd = random.Random(seed)
    cols = ["#2A4474", "#3C5F9C", "#6E8FFF", "#A9C6FF", "#F3C969"]
    for _ in range(54):
        x, y = rnd.randrange(0, P.w), rnd.randrange(0, 74)
        c = rnd.choice(cols)
        w = 1 if rnd.random() < .8 else 2
        P.rect(x, y, w, 1, c)
        if rnd.random() < .1:
            P.rect(x - 1, y, 3, 1, c)
            P.rect(x, y - 1, 1, 3, c)


def _ground(P, base=80, col="#091830", edge="#12264A"):
    for x in range(P.w):
        h = base + int(2.4 * math.sin(x * .13) + 1.4 * math.sin(x * .33 + 1.2))
        P.rect(x, h, 1, P.h - h, col)
        P.rect(x, h, 1, 1, edge)


def _planet(P, cx, cy, r):
    half, slope = r + 9, .16
    for x in range(cx - half, cx + half + 1):
        y = cy + int((x - cx) * slope)
        P.rect(x, y - 2, 1, 1, "#3C6BB0")
    P.disc(cx, cy, r, "#17356B")
    P.disc(cx - 2, cy - 2, r - 2, "#24509C")
    P.disc(cx - 4, cy - 4, r - 5, "#2F6BFF")
    for dx, dy, rr in ((-3, 3, 2), (3, -4, 1), (5, 3, 1), (-5, -2, 1), (0, 6, 1)):
        P.disc(cx + dx, cy + dy, rr, "#1E4488")
    for x in range(cx - half, cx + half + 1):
        y = cy + int((x - cx) * slope)
        P.rect(x, y + 2, 1, 1, "#5A8AD6")
    P.rect(cx - r + 3, cy - r + 4, 3, 1, "#A9C6FF")


def _tri(P, cx, base, half, height, c, hi=None):
    for k in range(height):
        w = int(half * k / height)
        P.rect(cx - w, base - k, 2 * w + 1, 1, c)
        if hi and k > height * .55:
            P.rect(cx - w, base - k, 1, 1, hi)


def _scales(P):
    gold, gold2, dark = "#F3C969", "#C9923A", "#7A5320"
    stone, light, deep = "#142848", "#1D3763", "#0C1A33"
    for k in range(10):
        w = 12 + k * 6
        P.rect(55 - w // 2, 52 + k, w, 1, light if k % 2 else stone)
    P.rect(20, 61, 70, 4, stone)
    P.rect(20, 61, 70, 1, light)
    for x in (24, 36, 48, 60, 72):
        P.rect(x, 65, 5, 13, light)
        P.rect(x + 4, 65, 1, 13, deep)
    P.rect(18, 78, 74, 3, stone)
    P.rect(54, 28, 3, 46, gold)
    P.rect(56, 28, 1, 46, gold2)
    P.rect(45, 74, 21, 3, gold2)
    P.rect(42, 77, 27, 2, gold)
    P.rect(28, 30, 54, 3, gold)
    P.rect(28, 32, 54, 1, gold2)
    P.rect(54, 24, 3, 4, gold)
    P.rect(55, 21, 1, 1, RPG_RED)
    P.rect(54, 22, 3, 1, RPG_RED)
    P.rect(55, 23, 1, 1, RPG_RED)
    P.rect(29, 30, 2, 3, "#FFE6A6")
    for y in range(34, 45, 2):
        P.rect(32, y, 1, 1, gold2)
        P.rect(78, y, 1, 1, gold2)
    for cx in (32, 78):
        P.rect(cx - 9, 45, 19, 1, "#FFE6A6")
        P.rect(cx - 9, 46, 19, 2, gold)
        P.rect(cx - 8, 48, 17, 2, gold2)
        P.rect(cx - 6, 50, 13, 1, dark)
    for x, y in ((16, 24), (92, 20), (20, 58), (90, 62)):
        P.rect(x, y, 2, 1, "#FFE6A6")
        P.rect(x + 1, y - 1, 1, 3, "#FFE6A6")


def _flask(P):
    glass, glass2, liquid = "#5FD4FF", "#2C7FBF", "#123C7A"
    gold, gold2 = "#F3C969", "#C9923A"
    P.rect(50, 16, 10, 3, gold2)
    P.rect(50, 19, 10, 2, "#8A5F22")
    P.rect(52, 21, 6, 5, "#A9C6FF")
    P.rect(53, 21, 1, 5, "#E7F0FF")
    P.disc(55, 52, 18, glass)
    P.rect(50, 26, 10, 24, glass)
    P.disc(55, 52, 16, "#0B1E3D")
    P.rect(52, 27, 6, 23, "#0B1E3D")
    P.disc(55, 55, 14, liquid)
    P.rect(41, 44, 28, 2, "#2F6BFF")
    P.rect(41, 44, 28, 1, "#5FD4FF")
    P.ring(55, 52, 17, glass)
    P.rect(50, 26, 1, 26, glass)
    P.rect(59, 26, 1, 26, glass2)
    for y in range(42, 67):
        x = 55 + int(7 * math.sin((y - 40) * .52))
        P.rect(x, y, 2, 1, gold if (y // 3) % 2 else "#5FD4FF")
        if y % 4 == 0:
            x2 = 55 - int(7 * math.sin((y - 40) * .52))
            P.rect(min(x, x2), y, abs(x - x2) + 2, 1, "#C9923A")
    for bx, by, br in ((48, 58, 2), (61, 62, 1), (52, 50, 1), (58, 48, 1)):
        P.disc(bx, by, br, "#A9C6FF" if br > 1 else "#5FD4FF")
    for cx, cy, c in ((23, 26, "#E8465A"), (86, 33, "#F3C969"), (83, 58, "#5FD4FF")):
        P.disc(cx, cy, 3, c)
        P.disc(cx - 1, cy - 1, 1, "#EEF4FF")
        P.rect(cx - 5, cy, 2, 1, c)
        P.rect(cx + 4, cy, 2, 1, c)
        P.rect(cx, cy - 5, 1, 2, c)
        P.rect(cx, cy + 4, 1, 2, c)


def _castle(P):
    st, hi, deep = "#132A4F", "#1E437A", "#0B1830"
    gold, red = "#F3C969", "#E8465A"
    P.rect(44, 52, 22, 27, st)
    for x in range(44, 66, 4):
        P.rect(x, 49, 2, 4, st)
    for x in (34, 68):
        P.rect(x, 46, 8, 33, st)
        for k in range(0, 8, 4):
            P.rect(x + k, 43, 2, 4, st)
    P.rect(44, 52, 2, 27, hi)
    P.rect(34, 46, 2, 33, hi)
    P.rect(68, 46, 2, 33, hi)
    P.rect(51, 63, 8, 16, deep)
    P.rect(53, 66, 4, 13, "#050B18")
    for x, y in ((47, 56), (58, 56), (37, 52), (71, 52), (37, 64), (71, 64)):
        P.rect(x, y, 2, 3, gold)
    P.rect(54, 21, 1, 18, "#A9C6FF")
    P.rect(55, 22, 5, 3, red)
    P.rect(37, 29, 1, 14, "#A9C6FF")
    P.rect(38, 30, 4, 2, red)
    P.rect(71, 31, 1, 12, "#A9C6FF")
    P.rect(72, 32, 4, 2, red)


def _trail(P):
    mount, hi = "#12294F", "#1E437A"
    _tri(P, 24, 82, 22, 35, mount, hi)
    _tri(P, 86, 84, 28, 45, mount, hi)
    for cx, base, half, height in ((24, 82, 22, 35), (86, 84, 28, 45)):
        k = int(height * .82)
        w = int(half * k / height)
        P.rect(cx - w, base - height + 1, 2 * w + 1, 4, "#C9DBFF")
        P.rect(cx - w, base - height + 5, 2 * w + 1, 1, "#6E8FFF")
    for y in range(67, 99):
        t = (y - 67) / 32
        cx = 55 + int(7 * math.sin(t * 4.2))
        hw = int(2 + 15 * t)
        P.rect(cx - hw, y, 2 * hw, 1, "#24406F")
        P.rect(cx - hw, y, 1, 1, "#4C74B4")
        if y % 5 == 0:
            P.rect(cx - 1, y, 3, 1, "#F3C969")
    P.rect(80, 55, 2, 29, "#8A5F22")
    P.rect(72, 55, 12, 4, "#C9923A")
    P.rect(72, 55, 12, 1, "#F3C969")
    P.rect(84, 56, 2, 2, "#C9923A")
    P.rect(80, 64, 13, 4, "#C9923A")
    P.rect(80, 64, 13, 1, "#F3C969")
    P.rect(80, 65, 3, 2, "#8A5F22")
    P.rect(19, 48, 1, 22, "#A9C6FF")
    P.rect(20, 49, 7, 4, "#E8465A")
    P.rect(20, 49, 7, 1, "#FF8A98")


def _comet(P, x, y, length=12):
    for k in range(length):
        c = "#A9C6FF" if k < 3 else ("#3C5F9C" if k < 8 else "#1E4488")
        P.rect(x - 2 * k, y + k, 2, 1, c)
    P.rect(x - 1, y - 1, 3, 3, "#FFE6A6")
    P.rect(x, y, 1, 1, "#FFFFFF")
    P.rect(x - 4, y, 4, 1, "#F3C969")
    P.rect(x, y - 4, 1, 4, "#F3C969")


def _book(P):
    page, page2, shade = "#E7F0FF", "#B9CDF2", "#7E9BD0"
    cover, cover2 = "#14315F", "#0B1D3D"
    gold, gold2 = "#F3C969", "#C9923A"

    for k in range(0, 30, 2):
        a = math.pi + math.pi * k / 29
        P.rect(55 + int(31 * math.cos(a)), 78 + int(23 * math.sin(a)), 1, 1,
               ("#2F6BFF", "#F3C969", "#5FD4FF")[(k // 2) % 3])

    for i, (w, c) in enumerate(((58, "#071226"), (46, "#050E20"), (30, "#040A18"))):
        P.rect(55 - w // 2, 92 + i, w, 1, c)

    for x in range(27, 54):
        t = (x - 27) / 26
        top = 67 + int(5 * t * t)
        P.rect(x, top, 1, 84 - top, page)
        P.rect(x, top, 1, 1, "#F9FBFF")
    for x in range(57, 84):
        t = (83 - x) / 26
        top = 67 + int(5 * t * t)
        P.rect(x, top, 1, 84 - top, page)
        P.rect(x, top, 1, 1, "#F9FBFF")

    for y, x0, x1 in ((84, 27, 83), (85, 28, 82), (86, 29, 81)):
        P.rect(x0, y, x1 - x0, 1, page if y % 2 == 0 else page2)

    P.rect(51, 72, 1, 12, shade)
    P.rect(58, 72, 1, 12, shade)

    P.rect(33, 71, 4, 4, gold2)
    P.rect(33, 71, 2, 2, gold)
    for y, x0, x1 in ((73, 39, 50), (76, 33, 50), (79, 33, 48), (82, 33, 45),
                      (73, 60, 78), (76, 60, 80), (79, 60, 76), (82, 60, 71)):
        P.rect(x0, y, x1 - x0, 1, page2)

    P.rect(52, 70, 6, 18, gold2)
    P.rect(53, 70, 4, 18, gold)
    P.rect(54, 70, 1, 18, "#FFE6A6")
    P.rect(52, 75, 6, 1, "#8A5F22")
    P.rect(52, 81, 6, 1, "#8A5F22")

    P.rect(24, 87, 62, 5, cover)
    P.rect(24, 87, 62, 1, "#1E4488")
    P.rect(24, 91, 62, 1, cover2)
    P.rect(24, 87, 2, 5, gold2)
    P.rect(84, 87, 2, 5, gold2)

    P.rect(57, 70, 3, 22, "#E8465A")
    P.rect(57, 70, 1, 22, "#FF8A98")
    P.rect(59, 70, 1, 22, "#C13A4E")
    P.rect(57, 92, 1, 2, "#E8465A")
    P.rect(59, 92, 1, 2, "#C13A4E")

    stars = [(41, 52), (50, 44), (44, 35), (55, 28), (64, 34), (59, 43), (69, 48), (74, 38)]
    edges = ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (4, 7), (7, 6))
    for a, b in edges:
        P.line(stars[a][0], stars[a][1], stars[b][0], stars[b][1], "#2F6BFF", 1)
    for x, y in stars:
        P.rect(x - 1, y, 3, 1, "#F3C969")
        P.rect(x, y - 1, 1, 3, "#F3C969")
        P.rect(x, y, 1, 1, "#FFF3CE")
    for x, y in ((38, 45), (67, 29), (52, 55), (76, 45)):
        P.rect(x, y, 1, 1, "#6E8FFF")

    for x, y, c in ((48, 62, "#F3C969"), (62, 58, "#5FD4FF"), (52, 50, "#F3C969"),
                    (68, 64, "#A9C6FF"), (43, 47, "#5FD4FF"), (59, 56, "#F3C969")):
        P.rect(x, y, 1, 1, c)
    for x, y in ((48, 62), (59, 56)):
        P.rect(x - 1, y, 3, 1, "#FFE6A6")
        P.rect(x, y - 1, 1, 3, "#FFE6A6")


def _eye(P):
    sclera, lid, iris, pupil = "#DCE8FF", "#8FB0E8", "#2F6BFF", "#071126"
    for x in range(22, 89):
        t = (x - 22) / 66
        yt = 46 - 14 * math.sin(math.pi * t)
        yb = 46 + 11 * math.sin(math.pi * t)
        P.rect(x, int(yt), 1, int(yb) - int(yt) + 1, sclera)
        P.rect(x, int(yt), 1, 1, lid)
        P.rect(x, int(yb), 1, 1, lid)
    P.disc(55, 46, 11, iris)
    P.disc(55, 46, 8, "#5FD4FF")
    P.disc(55, 46, 4, pupil)
    P.disc(52, 43, 2, "#FFFFFF")
    P.rect(58, 50, 2, 2, "#8FE6FF")
    P.rect(12, 18, 10, 2, "#F3C969")
    P.rect(12, 18, 2, 10, "#F3C969")
    P.rect(88, 18, 10, 2, "#F3C969")
    P.rect(96, 18, 2, 10, "#F3C969")
    P.rect(12, 72, 10, 2, "#F3C969")
    P.rect(12, 64, 2, 10, "#F3C969")
    P.rect(88, 72, 10, 2, "#F3C969")
    P.rect(96, 64, 2, 10, "#F3C969")
    P.rect(18, 46, 4, 1, "#5FD4FF")
    P.rect(88, 46, 4, 1, "#5FD4FF")
    for x, y in ((36, 30), (76, 34), (40, 62), (70, 64)):
        P.rect(x, y, 1, 3, "#F3C969")
        P.rect(x - 1, y + 1, 3, 1, "#F3C969")


def _net(P):
    nodes = [(13, 18), (23, 10), (9, 33), (97, 18), (87, 10), (101, 33), (12, 74), (100, 72)]
    for a, b in ((0, 1), (0, 2), (3, 4), (3, 5)):
        P.line(nodes[a][0], nodes[a][1], nodes[b][0], nodes[b][1], "#12264A", 1)
    for x, y in nodes:
        P.rect(x - 1, y - 1, 3, 3, "#153A78")
        P.rect(x, y, 1, 1, "#5FD4FF")


def _rune(P, cx, cy, rx, ry):
    for k in range(90):
        a = 2 * math.pi * k / 90
        x, y = cx + int(rx * math.cos(a)), cy + int(ry * math.sin(a))
        P.rect(x, y, 1, 1, "#16305A")
    for k in range(0, 90, 12):
        a = 2 * math.pi * k / 90
        x, y = cx + int(rx * math.cos(a)), cy + int(ry * math.sin(a))
        P.rect(x, y, 1, 1, "#C9923A")


def _sword(P, hx, hy, tx, ty):
    dx, dy = tx - hx, ty - hy
    ln = math.hypot(dx, dy)
    gx, gy = hx + dx * .12, hy + dy * .12
    px, py = -dy / ln * 5, dx / ln * 5
    P.line(hx, hy, tx, ty, "#4C74B4", 3)
    P.line(hx, hy, tx, ty, "#B9CDF2", 1)
    P.rect(tx - 1, ty - 1, 3, 3, "#EEF4FF")
    P.line(gx - px, gy - py, gx + px, gy + py, "#C9923A", 2)
    P.line(gx - px, gy - py, gx + px, gy + py, "#F3C969", 1)
    P.line(hx, hy, gx, gy, "#8A5F22", 3)
    P.line(hx, hy, gx, gy, "#C9923A", 1)
    P.disc(hx, hy, 2, "#C9923A")
    P.disc(hx, hy, 1, "#F3C969")


def _shield(P):
    gold, gold2 = "#F3C969", "#C9923A"
    cyan, red = "#5FD4FF", "#E8465A"

    def hw(y):
        if y < 27:
            return 0
        if y <= 56:
            return 25
        t = (y - 56) / 26
        return max(0, int(round(25 * (1 - t) ** 1.1)))

    def field(y):
        if y < 36:
            return "#22509B"
        if y < 48:
            return "#1B4488"
        if y < 62:
            return "#153A78"
        return "#0F2C60"

    _sword(P, 20, 6, 88, 84)
    _sword(P, 90, 6, 22, 84)

    for y in range(27, 83):
        w = hw(y)
        if w <= 0:
            continue
        P.rect(55 - w, y, 2 * w, 1, gold2)
        if w >= 2:
            P.rect(55 - w + 1, y, 2 * w - 2, 1, gold)
        if w >= 3:
            P.rect(55 - w + 2, y, 2 * w - 4, 1, field(y))
        if w >= 4:
            P.rect(55 - w + 2, y, 1, 1, "#3C6BB0")
            P.rect(55 + w - 3, y, 1, 1, "#0A1B3A")

    P.rect(31, 28, 48, 5, "#0C2348")
    P.rect(31, 28, 48, 1, gold)
    P.rect(31, 32, 48, 1, gold2)
    P.rect(55, 28, 1, 1, "#FFE6A6")
    P.rect(54, 29, 3, 1, gold)
    P.rect(53, 30, 5, 1, gold)
    P.rect(54, 31, 3, 1, gold)
    P.rect(55, 32, 1, 1, gold2)

    for y in range(34, 78, 8):
        w = hw(y)
        if w >= 6:
            P.rect(55 - w + 1, y, 2, 2, "#FFE6A6")
            P.rect(55 + w - 3, y, 2, 2, "#FFE6A6")

    P.rect(54, 34, 3, 41, "#1E4488")
    P.rect(54, 34, 1, 41, "#3C6BB0")
    P.rect(56, 34, 1, 41, "#0F2857")

    for cx, mid, glow in ((45, "#2F6BFF", "#5FD4FF"), (65, "#A32036", "#FF8A98")):
        P.disc(cx, 46, 9, "#0A1734")
        P.disc(cx, 46, 7, mid)
        P.disc(cx, 46, 4, glow)
        P.disc(cx - 1, 45, 2, "#EEF4FF" if cx == 45 else "#FFD9DE")
        P.ring(cx, 46, 9, gold)

    P.rect(50, 45, 10, 2, "#2F6BFF")
    P.rect(50, 45, 10, 1, "#A9C6FF")
    P.rect(50, 46, 10, 1, "#5FD4FF")
    P.rect(49, 44, 2, 3, "#5FD4FF")
    P.rect(59, 44, 2, 3, "#5FD4FF")

    w = hw(62)
    P.rect(55 - w + 3, 62, 2 * w - 6, 1, gold2)
    P.rect(55, 64, 1, 1, "#FFE6A6")
    P.rect(54, 65, 3, 1, gold)
    P.rect(55, 66, 1, 1, gold2)

    for x, y, c in ((33, 38, cyan), (76, 38, red), (31, 56, cyan), (79, 56, red)):
        P.rect(x, y, 1, 1, c)


def _samurai(P):
    """Ronin pixel art: chifres dourados, armadura vermelha, katana de aço."""
    preto, cinza = "#161A22", "#2A3040"
    vermelho, vermelho2 = "#E63950", "#9B2438"
    laranja, amarelo, ciano, aco = "#F58A2A", "#FFD23E", "#7FE7F5", "#C7CEDA"
    # chifres do kabuto
    P.rect(28, 6, 3, 3, laranja)
    P.rect(79, 6, 3, 3, laranja)
    P.rect(28, 9, 3, 13, amarelo)
    P.rect(79, 9, 3, 13, amarelo)
    P.rect(31, 20, 8, 3, laranja)
    P.rect(71, 20, 8, 3, laranja)
    # elmo e rosto
    P.rect(38, 14, 34, 6, preto)
    P.rect(34, 20, 42, 6, preto)
    P.rect(42, 15, 26, 3, cinza)
    P.rect(32, 26, 46, 4, preto)
    P.rect(40, 33, 30, 10, preto)
    P.rect(42, 35, 6, 6, vermelho)
    P.rect(62, 35, 6, 6, vermelho)
    P.rect(56, 36, 3, 3, ciano)
    P.rect(50, 41, 10, 2, cinza)
    P.rect(42, 43, 26, 4, vermelho2)
    # ombreiras vermelhas (sode)
    P.rect(22, 46, 18, 5, vermelho)
    P.rect(20, 51, 22, 6, vermelho)
    P.rect(22, 57, 18, 5, vermelho2)
    P.rect(26, 48, 3, 2, "#F2F4F8")
    P.rect(70, 46, 18, 5, vermelho)
    P.rect(68, 51, 22, 6, vermelho)
    P.rect(70, 57, 18, 5, vermelho2)
    P.rect(78, 48, 3, 2, "#F2F4F8")
    # peito, cinto e nó dourado
    P.rect(44, 47, 22, 8, vermelho)
    P.rect(42, 55, 26, 4, preto)
    P.rect(52, 54, 6, 4, laranja)
    P.rect(42, 59, 26, 4, preto)
    # katana à esquerda e lâmina curta à direita
    P.line(8, 52, 38, 48, aco, 2)
    P.rect(5, 51, 4, 3, amarelo)
    P.rect(2, 52, 3, 2, laranja)
    P.rect(38, 46, 3, 6, vermelho2)
    P.rect(40, 49, 4, 4, preto)
    P.rect(84, 58, 6, 12, vermelho)
    P.rect(85, 70, 5, 5, preto)
    P.line(90, 72, 101, 70, laranja, 2)
    P.rect(101, 69, 4, 3, amarelo)
    # skirt de armadura, pernas e botas
    P.rect(40, 63, 30, 4, vermelho)
    P.rect(38, 67, 34, 4, vermelho2)
    P.rect(40, 71, 30, 4, vermelho)
    P.rect(42, 75, 10, 12, preto)
    P.rect(58, 75, 10, 12, preto)
    P.rect(42, 80, 4, 6, vermelho)
    P.rect(64, 80, 4, 6, vermelho)
    P.rect(46, 77, 2, 4, cinza)
    P.rect(62, 77, 2, 4, cinza)
    P.rect(40, 87, 14, 4, preto)
    P.rect(56, 87, 14, 4, preto)
    P.rect(18, 91, 74, 2, preto)


def _icon_scales(P):
    gold, gold2 = "#F3C969", "#C9923A"
    P.rect(54, 32, 3, 42, gold)
    P.line(28, 34, 82, 34, gold, 2)
    P.disc(55, 28, 3, RPG_RED)
    P.line(28, 34, 20, 52, gold)
    P.line(28, 34, 36, 52, gold)
    P.rect(18, 52, 20, 3, gold2)
    P.line(82, 34, 74, 52, gold)
    P.line(82, 34, 90, 52, gold)
    P.rect(72, 52, 20, 3, gold2)
    P.rect(42, 74, 26, 3, gold2)
    P.rect(47, 77, 16, 2, gold)


def _icon_flask(P):
    glass, deep = "#5FD4FF", "#2C7FBF"
    P.rect(47, 18, 16, 4, "#DFF3FF")
    P.rect(50, 22, 10, 12, glass)
    P.disc(55, 54, 20, "#16406E")
    P.rect(43, 60, 24, 9, deep)
    P.rect(45, 42, 3, 12, "#A9C6FF")
    for bx, by in ((50, 63), (59, 58), (63, 65)):
        P.rect(bx, by, 2, 2, "#DFF3FF")


def _icon_castle(P):
    stone, stone2, gold, red = "#243A63", "#1B2C4C", "#F3C969", "#E8465A"
    P.rect(30, 50, 50, 32, stone)
    P.rect(22, 38, 14, 44, stone2)
    P.rect(74, 38, 14, 44, stone2)
    for bx in (22, 28, 74, 80):
        P.rect(bx, 34, 4, 5, stone2)
    P.rect(48, 44, 14, 6, stone)
    P.rect(48, 40, 4, 5, stone)
    P.rect(58, 40, 4, 5, stone)
    P.rect(50, 66, 10, 16, "#070E22")
    for wx, wy in ((27, 52), (79, 52), (54, 58)):
        P.rect(wx, wy, 3, 5, gold)
    P.line(29, 34, 29, 22, gold)
    P.rect(29, 22, 8, 4, red)
    P.line(81, 34, 81, 22, gold)
    P.rect(81, 22, 8, 4, red)


def _icon_trail(P):
    gold, red = "#F3C969", "#E8465A"
    for i in range(18):
        x = 18 + i * 4
        y = int(74 - i * 2.6 + 4 * math.sin(i * .7))
        P.disc(x, y, 1, "#5FD4FF")
    P.disc(18, 74, 4, gold)
    P.line(88, 52, 88, 26, gold, 2)
    P.rect(88, 26, 11, 6, red)


def _icon_book(P):
    cover, page, line, gold = "#6D28D9", "#EAF6FF", "#8FB3D9", "#F3C969"
    P.rect(26, 38, 28, 38, cover)
    P.rect(56, 38, 28, 38, cover)
    P.rect(30, 42, 23, 30, page)
    P.rect(59, 42, 22, 30, page)
    P.rect(53, 38, 4, 38, "#3B1470")
    for yy in (48, 54, 60, 66):
        P.rect(34, yy, 15, 2, line)
        P.rect(63, yy, 14, 2, line)
    P.disc(55, 28, 2, gold)
    P.rect(55, 24, 1, 9, gold)
    P.rect(51, 28, 9, 1, gold)


def _icon_eye(P):
    P.disc(55, 52, 23, "#DCE8FF")
    P.disc(55, 52, 12, "#2F6BFF")
    P.disc(55, 52, 6, "#0A1734")
    P.rect(51, 47, 3, 3, "#FFFFFF")
    P.rect(38, 34, 34, 3, "#2C7FBF")
    P.rect(40, 68, 30, 3, "#2C7FBF")


def _icon_shield(P):
    gold, blue = "#F3C969", "#1D3763"
    P.rect(32, 20, 46, 8, gold)
    P.rect(30, 28, 50, 30, gold)
    P.rect(34, 58, 42, 6, gold)
    P.rect(38, 64, 34, 6, gold)
    P.rect(43, 70, 24, 5, gold)
    P.rect(48, 75, 14, 5, gold)
    P.rect(52, 80, 6, 4, gold)
    P.rect(36, 24, 38, 6, blue)
    P.rect(34, 30, 42, 26, blue)
    P.rect(38, 56, 34, 5, blue)
    P.rect(42, 61, 26, 5, blue)
    P.rect(47, 66, 16, 4, blue)
    P.disc(55, 44, 10, "#2F6BFF")
    P.line(50, 44, 54, 48, "#FFFFFF", 2)
    P.line(54, 48, 61, 40, "#FFFFFF", 2)


def _ronin_head(P):
    """Cabeça minimalista do ronin: chifres dourados, olho ciano, ombros vermelhos."""
    preto, cinza = "#161A22", "#2A3040"
    vermelho, vermelho2 = "#E63950", "#9B2438"
    laranja, amarelo, ciano = "#F58A2A", "#FFD23E", "#7FE7F5"
    P.rect(24, 10, 5, 5, laranja)
    P.rect(81, 10, 5, 5, laranja)
    P.rect(24, 15, 5, 13, amarelo)
    P.rect(81, 15, 5, 13, amarelo)
    P.rect(29, 26, 10, 4, laranja)
    P.rect(71, 26, 10, 4, laranja)
    P.rect(40, 18, 30, 10, preto)
    P.rect(36, 28, 38, 8, preto)
    P.rect(44, 20, 22, 4, cinza)
    P.rect(34, 36, 42, 6, preto)
    P.rect(32, 42, 46, 4, vermelho2)
    P.rect(42, 46, 26, 14, preto)
    P.rect(44, 48, 6, 8, vermelho)
    P.rect(60, 48, 6, 8, vermelho)
    P.rect(54, 49, 3, 4, ciano)
    P.rect(50, 57, 10, 2, cinza)
    P.rect(46, 60, 18, 4, vermelho2)
    P.rect(26, 66, 58, 8, vermelho)
    P.rect(30, 74, 50, 6, vermelho2)


def _scene(kind, seed):
    P = _Pix(110, 99, 4)
    _sky(P, seed)
    if kind == "scales":
        _ground(P, 79, "#081428", "#12264A")
        _icon_scales(P)
    elif kind == "flask":
        P.disc(86, 18, 12, "#143571")
        P.disc(83, 15, 8, "#1E4488")
        _ground(P, 82, "#091830", "#12264A")
        _icon_flask(P)
    elif kind == "castle":
        _planet(P, 80, 24, 13)
        _ground(P, 80, "#081428", "#12264A")
        _icon_castle(P)
    elif kind == "trail":
        P.disc(18, 20, 9, "#DCE8FF")
        P.disc(21, 18, 7, "#0A1734")
        _ground(P, 83, "#091830", "#12264A")
        _icon_trail(P)
    elif kind == "book":
        _comet(P, 32, 20)
        _planet(P, 88, 21, 8)
        _ground(P, 83, "#081428", "#12264A")
        _icon_book(P)
    elif kind == "eye":
        P.disc(18, 78, 14, "#0C1E3E")
        P.disc(94, 22, 16, "#0C1E3E")
        _ground(P, 86, "#081428", "#12264A")
        _icon_eye(P)
    elif kind == "samurai":
        _ground(P, 86, "#081428", "#12264A")
        _ronin_head(P)
    else:
        _ground(P, 86, "#081428", "#12264A")
        _icon_shield(P)
    return P.render()


def pins():
    for i, (name, cat, desc, lang, lc, tags, kind, live) in enumerate(PINS):
        cw, cap = PIN_W, PIN_H - PIN_ART
        body = (f'<defs><clipPath id="p{i}"><rect width="{cw}" height="{PIN_H}" rx="22"/></clipPath>'
                f'<linearGradient id="top{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#040A18" stop-opacity=".82"/>'
                f'<stop offset="1" stop-color="#040A18" stop-opacity="0"/></linearGradient>'
                f'<linearGradient id="btm{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#040A18" stop-opacity="0"/>'
                f'<stop offset="1" stop-color="#040A18" stop-opacity=".55"/></linearGradient>'
                f'<linearGradient id="gl{i}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{RPG_GOLD}" stop-opacity=".05"/>'
                f'<stop offset=".5" stop-color="{RPG_GOLD}" stop-opacity=".8"/><stop offset="1" stop-color="{RPG_BLUE}" stop-opacity=".05"/></linearGradient>'
                f'<filter id="s{i}" x="-25%" y="-16%" width="150%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="18" flood-color="#000" flood-opacity=".4"/></filter></defs>'
                f'<g class="rise" style="animation-delay:{i * .07:.2f}s"><g filter="url(#s{i})"><g clip-path="url(#p{i})">'
                f'<rect width="{cw}" height="{PIN_H}" fill="{RPG_SKY}"/>'
                f'<rect width="{cw}" height="{PIN_ART}" fill="{RPG_SKY}"/>'
                + _scene(kind, 11 + i * 7) +
                f'<rect width="{cw}" height="84" fill="url(#top{i})"/>'
                f'<rect y="{PIN_ART - 74}" width="{cw}" height="74" fill="url(#btm{i})"/>'
                f'<rect x="12" y="12" width="16" height="2" fill="{RPG_GOLD}"/><rect x="12" y="12" width="2" height="16" fill="{RPG_GOLD}"/>'
                f'<rect x="{cw - 28}" y="12" width="16" height="2" fill="{RPG_GOLD}"/><rect x="{cw - 14}" y="12" width="2" height="16" fill="{RPG_GOLD}"/>'
                f'<rect x="22" y="27" width="7" height="7" transform="rotate(45 25.5 30.5)" fill="{RPG_GOLD}"/>'
                f'<text x="38" y="37" class="pxb" font-size="14" letter-spacing="1.2" fill="{RPG_GOLD}">MISSÃO {i + 1:02d}/{len(PINS):02d}</text>'
                f'<text x="{cw - 24}" y="36" text-anchor="end" class="px" font-size="11.5" letter-spacing="1" fill="{RPG_ICE}">{esc(cat.upper())}</text>'
                f'<text x="26" y="{PIN_ART - 22}" class="pxb" font-size="11" letter-spacing="2" fill="{RPG_CYAN}">PROJETO</text>'
                f'<rect y="{PIN_ART}" width="{cw}" height="{cap}" fill="{RPG_PANEL}"/>'
                f'<rect y="{PIN_ART}" width="{cw}" height="2" fill="url(#gl{i})"/>'
                f'<rect y="{PIN_ART}" width="{cw}" height="1" fill="{RPG_BLUE}" opacity=".7"/>')
        tsize = 27
        while tw("pxb", name.upper(), tsize, .4) > cw - 56 and tsize > 17:
            tsize -= 1
        body += (f'<text x="26" y="{PIN_ART + 54}" class="pxb" font-size="{tsize}" letter-spacing=".4" fill="{RPG_TEXT}">{esc(name.upper())}</text>'
                 f'<text x="27" y="{PIN_ART + 86}" class="b" font-weight="700" font-size="20" fill="{RPG_GOLD}">{esc(cat)}</text>')
        lines, cur = [], ""
        for wd in desc.split():
            if tw("b5", (cur + " " + wd).strip(), 18) > cw - 54:
                lines.append(cur.strip())
                cur = wd
            else:
                cur += " " + wd
        lines.append(cur.strip())
        for k, ln in enumerate(lines[:3]):
            body += f'<text x="26" y="{PIN_ART + 118 + k * 23}" class="b" font-weight="500" font-size="18" fill="{RPG_MUTE}">{esc(ln)}</text>'
        x = 26
        for k, tg in enumerate(tags[:3]):
            w = tw("px", tg.upper(), 10.5, .6) + 20
            if x + w > cw - 26:
                break
            body += (f'<g class="pop" style="animation-delay:{.25 + k * .07:.2f}s"><rect x="{x:.0f}" y="{PIN_ART + 186}" width="{w:.0f}" height="24" rx="7" '
                     f'fill="{RPG_PANEL2}" stroke="{RPG_LINE}"/>'
                     f'<text x="{x + w / 2:.0f}" y="{PIN_ART + 202}" text-anchor="middle" class="px" font-size="10.5" letter-spacing=".6" fill="{RPG_ICE}">{esc(tg.upper())}</text></g>')
            x += w + 7
        body += (f'<rect x="26" y="{PIN_H - 58}" width="{cw - 52}" height="1" fill="{RPG_LINE}"/>'
                 f'<circle cx="33" cy="{PIN_H - 30}" r="5" fill="{lc}"/>'
                 f'<text x="46" y="{PIN_H - 25.5}" class="m" font-size="15" fill="{RPG_MUTE}">{esc(lang)}</text>')
        if live:
            body += (f'<path d="M{cw - 42} {PIN_H - 35}l10 -10M{cw - 42} {PIN_H - 46}h10v10" stroke="{RPG_CYAN}" stroke-width="2"/>'
                     f'<text x="{cw - 56}" y="{PIN_H - 25.5}" text-anchor="end" class="pxb" font-size="11" letter-spacing="1" fill="{RPG_CYAN}">VER PROJETO</text>')
        else:
            body += (f'<rect x="{cw - 182}" y="{PIN_H - 44}" width="156" height="24" rx="7" fill="#2A1720" stroke="#6E2A3A"/>'
                     f'<text x="{cw - 104}" y="{PIN_H - 27}" text-anchor="middle" class="pxb" font-size="9.5" letter-spacing=".7" fill="#FF9AAA">EM DESENVOLVIMENTO</text>')
        body += (f'<rect x="1" y="1" width="{cw - 2}" height="{PIN_H - 2}" rx="22" stroke="{RPG_LINE}"/>'
                 f'<rect x="5.5" y="5.5" width="{cw - 11}" height="{PIN_H - 11}" rx="18" stroke="{RPG_BLUE}" stroke-opacity=".28"/>'
                 '</g></g></g>')
        doc(f"13-pin-{i + 1}.svg", PIN_W, PIN_H, body, fonts=("b5", "b7", "mo", "px", "pxb"))
    print(f"  13-pin-*.svg                  {len(PINS)} cards")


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
            + f'<circle cx="{W / 2}" cy="40" r="16" fill="{RPG_RED}" opacity=".1" class="breathe"/>'
            + f'<rect x="56" y="40" width="{W / 2 - 80:.0f}" height="1" fill="{LINE}"/>'
            + f'<rect x="{W / 2 + 24:.0f}" y="40" width="{W / 2 - 80:.0f}" height="1" fill="{LINE}"/>'
            + f'<rect x="{W / 2 - 5:.0f}" y="35" width="10" height="10" rx="2" transform="rotate(45 {W / 2} 40)" fill="{RPG_RED}"/>'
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
    activity(st); trophies(st); trajetoria(); conquistas(); repos(); pins(); connect()
