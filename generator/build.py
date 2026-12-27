"""Build the README panels from profile.json.

To update the profile:
  1. Edit generator/profile.json (jobs, numbers, tools, certifications, goal...).
  2. Run:  python generator/build.py
  3. Look at assets/*.svg, then commit.

Needs only Python 3.9+. New tool logo: add its 24x24 path to icons.json
(simpleicons.org has most of them). New company logo: put a square image of
about 110px in generator/logos/.

The script writes assets/*.svg and refreshes the image alt text in README.md.
All other README text, and assets/buttons/, are edited by hand.
Vehicles: old-car, sedan, van, truck, sports-car, train.
Scenes:   security, platform, delivery, reliability, architecture, ai.
"""
import base64
import json
import re
import textwrap
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "assets"
P = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
ICONS = json.loads((HERE / "icons.json").read_text(encoding="utf-8"))

GREEN, BLUE, INK, WHITE, SOFT, MUTE = "#78F713", "#0EA5E9", "#0D1117", "#F2F7FA", "#DCE7EE", "#9DB2C0"
AMBER, RED, VIOLET, ORANGE, LINE, GLASS = "#FFC145", "#FF4D5E", "#A98BFF", "#FF9A3D", "#22313F", "#12293A"
COLORS = {"green": GREEN, "blue": BLUE, "amber": AMBER, "violet": VIOLET, "orange": ORANGE, "red": RED}
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
FRAME = f'stroke="{LINE}" stroke-width="1.5"'

# Simple line drawings, for things that have no brand logo
LINES = {
    "clock": "M12 2.5A9.5 9.5 0 1 0 12 21.5A9.5 9.5 0 1 0 12 2.5M12 7V12L15.5 14.5",
    "cap": "M1.5 9L12 4L22.5 9L12 14ZM6 11.5V17Q12 21 18 17V11.5M22.5 9V15.5",
    "bat": "M20.5 2.5L15.5 7.5M13.5 6L17.5 10L8 20.5Q6 22 4 20Q2 18 3.5 16ZM19 16.5A2.5 2.5 0 1 0 19 21.5A2.5 2.5 0 1 0 19 16.5",
    "mic": "M12 2.5Q15.5 2.5 15.5 6V11Q15.5 14.5 12 14.5Q8.5 14.5 8.5 11V6Q8.5 2.5 12 2.5M4.5 11Q4.5 18 12 18Q19.5 18 19.5 11M12 18V22M8 22H16",
    "bank": "M2.5 9L12 3L21.5 9ZM5 9V18M9.7 9V18M14.3 9V18M19 9V18M2.5 21H21.5",
    "chain": "M12 2L20.5 7V17L12 22L3.5 17V7ZM3.5 7L12 12L20.5 7M12 12V22",
    "bot": "M5 8H19Q20.5 8 20.5 9.5V18.5Q20.5 20 19 20H5Q3.5 20 3.5 18.5V9.5Q3.5 8 5 8M12 8V4M12 2.6V3M8.5 13V14.5M15.5 13V14.5M1 13V15.5M23 13V15.5",
    "doc": "M5 2.5H15L20 7.5V21.5H5ZM14.5 2.5V8H20M8.5 15L11 17.5L16 12.5",
    "chat": "M3 4H21V17H12L7 21.5V17H3ZM9.5 11.5H14.5V14H9.5ZM10.5 11.5V9.7Q12 7.6 13.5 9.7V11.5",
    "eye": "M1.5 12Q12 -1.5 22.5 12Q12 25.5 1.5 12M12 8.5A3.5 3.5 0 1 0 12 15.5A3.5 3.5 0 1 0 12 8.5",
    "shield": "M12 1.5L21 5V11.5C21 17 17.2 21 12 22.8C6.8 21 3 17 3 11.5V5ZM8 12L11 15L16.5 9",
    "server": "M3 3H21V8H3ZM3 9.8H21V14.8H3ZM3 16.6H21V21.6H3ZM6 5.5H6.1M6 12.3H6.1M6 19.1H6.1",
    "gpu": "M2 5H22V17H2ZM12 7.5A3.5 3.5 0 1 0 12 14.5A3.5 3.5 0 1 0 12 7.5M6 17V20M10 17V20M14 17V20M18 17V20",
}
LINE_COLORS = {"server": MUTE, "gpu": VIOLET, "shield": AMBER}


# ---------- drawing helpers ----------
def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else v


def rect(x, y, w, h, fill, r=0, extra=""):
    return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="{fill}" {extra}/>'


def text(x, y, s, fill=WHITE, size=15, anchor="start", weight=400, extra=""):
    return f'<text x="{num(x)}" y="{num(y)}" fill="{fill}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{escape(s)}</text>'


def lines(x, y, s, width, gap=19, size=14, fill=SOFT, max_lines=2):
    parts = textwrap.wrap(s, width, break_on_hyphens=False)
    if len(parts) > max_lines:
        raise SystemExit(f'Too long for its space, please shorten: "{s}"')
    return "".join(text(x, y + i * gap, p, fill, size) for i, p in enumerate(parts))


def icon(name, x, y, size, color=None):
    at = f'transform="translate({num(x)} {num(y)}) scale({size / 24:.4f})"'
    if name in LINES:
        c = color or LINE_COLORS.get(name, WHITE)
        return f'<path {at} d="{LINES[name]}" fill="none" stroke="{c}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
    if name not in ICONS:
        raise SystemExit(f'Unknown icon "{name}". Add it to generator/icons.json.')
    return f'<path {at} fill="{color or ICONS[name]["color"]}" d="{ICONS[name]["path"]}"/>'


def data_uri(name):
    f = HERE / "logos" / name
    if not f.exists():
        raise SystemExit(f"Missing logo: {f}")
    kind = "svg+xml" if f.suffix == ".svg" else f.suffix[1:]
    return f"data:image/{kind};base64," + base64.b64encode(f.read_bytes()).decode()


def logo(name, cx, cy, r, color):
    key = re.sub(r"\W", "", f"k{name}{cx}{cy}")
    return (f'<clipPath id="{key}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<image href="{data_uri(name)}" x="{num(cx - r)}" y="{num(cy - r)}" width="{2 * r}" height="{2 * r}" clip-path="url(#{key})"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r + 1}" fill="none" stroke="{color}" stroke-width="2.5"/>')


def sweep(k, n, x, y, w, h, color, seconds):
    """A highlight that moves across n cards, one after another."""
    a, e = 100 / n * k, 100 / n * (k + 1)
    before = f"0%,{a - .1:.1f}%{{opacity:0}}" if k else ""
    after = f"{e + 3:.1f}%,100%{{opacity:0}}" if e + 3 < 100 else "100%{opacity:0}"
    css = f".s{k}{{opacity:0;animation:s{k} {seconds}s linear infinite}}@keyframes s{k}{{{before}{a + 1:.1f}%,{e - 1:.1f}%{{opacity:1}}{after}}}"
    return rect(x, y, w, h, color, 12, f'class="s{k}" fill-opacity=".07" stroke="{color}" stroke-width="2"'), css


ALTS = {}


def save(name, w, h, title, alt, css, body):
    ALTS[name] = alt
    (OUT / f"{name}.svg").write_bytes((
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">'
        f'<title id="t">{escape(title)}</title><desc id="d">{escape(alt)}</desc>\n'
        f"<style>text{{font-family:{SANS}}}.m{{font-family:{MONO}}}{css}"
        f"@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>\n"
        f'<clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath><g clip-path="url(#c)">{body}</g></svg>\n').encode("utf-8"))


def panel(w, h):
    return rect(1, 1, w - 2, h - 2, INK, 12, FRAME)


def night(top):
    return f'<linearGradient id="bg" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="#10273A"/></linearGradient>'


# ---------- vehicles (origin: middle of the wheels, on the road) ----------
def rail_wheel(x):
    return f'<circle cx="{x}" cy="307" r="7" fill="#0B1218" stroke="#8FA7B5" stroke-width="2.5"/>'


def wheels(xs, r=6.5):
    return "".join(f'<circle cx="{x}" cy="{-r}" r="{r}" fill="#0B1218" stroke="#B9C9D4" stroke-width="2.4"/>' for x in xs)


ENGINE = ('<path d="M592 302V254Q592 246 600 246H664Q690 246 706 278L714 294Q716 302 708 302Z" fill="#E6EEF3"/>'
          f'<path d="M660 254H666Q682 254 693 276H660Z" fill="{GLASS}"/><path d="M592 284H709L714 294H592Z" fill="{GREEN}"/>'
          + "".join(rect(x, 256, 16, 16, GLASS, 3) for x in (602, 622, 641))
          + '<circle cx="706" cy="288" r="3.5" fill="#FFE3A3"/>' + "".join(map(rail_wheel, (610, 630, 674, 694))))

VEHICLES = {
    "old-car": '<path d="M-25 -7V-17Q-25 -20 -22 -20H-15V-31Q-15 -33 -13 -33H8Q10 -33 10 -31V-20H22Q25 -20 25 -17V-7Z" fill="#A9B4BC"/>'
               f'<path d="M-11 -29H-4V-20H-11ZM-1 -29H6V-20H-1Z" fill="{GLASS}"/>' + wheels((-15, 15)),
    "sedan": '<path d="M-33 -7V-16Q-33 -19 -29 -20L-20 -21L-12 -31Q-11 -32 -9 -32H9Q12 -32 13 -30L20 -21L30 -19Q34 -18 34 -14V-7Z" fill="#3D8BFD"/>'
             f'<path d="M-14 -21L-8 -28H-1V-21ZM3 -21V-28H9L14 -21Z" fill="{GLASS}"/>' + wheels((-20, 21)),
    "van": '<path d="M-36 -7V-35Q-36 -39 -32 -39H12Q16 -39 19 -35L28 -22L35 -20Q38 -19 38 -16V-7Z" fill="#E6EEF3"/>'
           f'<path d="M8 -34H12L22 -22H8Z" fill="{GLASS}"/><path d="M-36 -18H38V-13H-36Z" fill="#FF6B4A"/><rect x="-16" y="-44" width="14" height="5" rx="2" fill="{AMBER}"/>'
           '<path d="M-21 -34H-15V-30H-11V-24H-15V-20H-21V-24H-25V-30H-21Z" fill="#FF6B4A" transform="translate(5 -1) scale(.8)"/>' + wheels((-22, 23), 7),
    "truck": '<rect x="-48" y="-40" width="60" height="30" rx="2.5" fill="#2C5FC4"/>' + icon("kubernetes", -28, -36, 21, WHITE)
             + '<path d="M16 -8V-34Q16 -36 18 -36H30Q33 -36 34 -34L41 -22L46 -20Q48 -19 48 -16V-8Z" fill="#78D92B"/>'
             f'<path d="M22 -31H30L36 -21H22Z" fill="{GLASS}"/><rect x="-48" y="-10" width="96" height="4" fill="#5C7284"/>' + wheels((-36, -20, 32)),
    "sports-car": '<path d="M-42 -6V-17Q-40 -21 -32 -21L-16 -28Q-10 -30 -2 -30H4Q10 -30 24 -20L38 -16Q45 -14 45 -9V-6Z" fill="#F0364C"/>'
                  f'<path d="M-12 -21L-6 -26H4Q9 -26 17 -20Z" fill="{GLASS}"/><path d="M-43 -26H-32V-23H-37V-18H-41V-23H-43Z" fill="#F0364C"/>'
                  '<path d="M30 -14H43V-11H30Z" fill="#FFE3A3"/>' + wheels((-25, 27), 7),
    "train": '<g transform="translate(6 0) scale(.66) translate(-640 -314)"><path d="M534 302V250Q534 246 538 246H590V302Z" fill="#E6EEF3"/>'
             f'<path d="M534 284H590V294H534Z" fill="{GREEN}"/>' + "".join(rect(x, 256, 14, 16, GLASS, 3) for x in (541, 559))
             + rail_wheel(548) + rail_wheel(574) + '<path d="M588 296H594V300H588Z" fill="#8FA7B5"/>' + ENGINE + "</g>",
}
ROCKET = (f'<g fill="none" stroke="{AMBER}" stroke-width="2.4" stroke-linejoin="round"><path d="M0 -60Q12 -48 12 -30V-14H-12V-30Q-12 -48 0 -60Z"/>'
          '<path d="M-12 -28L-22 -14V-6L-12 -14M12 -28L22 -14V-6L12 -14"/><circle cx="0" cy="-35" r="5"/></g>'
          f'<path class="fl" d="M-6 -11H6L0 0Z" fill="{AMBER}"/>')
FLAME = ".fl{animation:fl .5s steps(2) infinite}@keyframes fl{50%{opacity:.35}}"


# ---------- banner ----------
def typed_titles(titles):
    """Titles type themselves in, hold, erase, then the next one starts."""
    char, cycle, left, slot = 14.6, 3.5 * len(titles), 500 - (28 * len(titles) - 6) / 2, 100 / len(titles)
    hide, show = "clip-path:inset(-4px 100% -8px 0)", "clip-path:inset(-4px 0% -8px 0)"
    b = ['<g class="st">' + text(500, 116, "  |  ".join(titles), GREEN, 17.5, "middle", 600) + '</g><g class="ro">']
    css = []
    for q, title in enumerate(titles):
        tw, a = len(title) * char, q * slot
        x, t1, t2, t3, e = 500 - tw / 2, a + slot * .34, a + slot * .86, a + slot * .97, a + slot
        st, pre = f"animation-timing-function:steps({len(title)})", "0%," if a else ""
        b.append(f'<g class="on{q}">' + text(x, 117, title, GREEN, 24, "start", 700, f'class="m ty{q}" textLength="{tw:.1f}" lengthAdjust="spacingAndGlyphs"')
                 + f'<g class="cu{q}">' + rect(x + 3, 97, 3, 25, GREEN, 0, 'class="bl"') + "</g></g>")
        b.append(rect(left + q * 28, 158, 22, 4, "#2B4256", 2) + rect(left + q * 28, 158, 22, 4, GREEN, 2, f'class="on{q}"'))
        css.append(f".ty{q}{{animation:ty{q} {cycle}s infinite}}@keyframes ty{q}{{{pre}{a:.2f}%{{{hide};{st}}}{t1:.2f}%,{t2:.2f}%{{{show};{st}}}{t3:.2f}%,100%{{{hide}}}}}")
        css.append(f".cu{q}{{animation:cu{q} {cycle}s infinite}}@keyframes cu{q}{{{pre}{a:.2f}%{{transform:translateX(0);{st}}}"
                   f"{t1:.2f}%,{t2:.2f}%{{transform:translateX({tw:.1f}px);{st}}}{t3:.2f}%,100%{{transform:translateX(0)}}}}")
        keys = f"0%,{a - .01:.2f}%{{opacity:0}}" if a else ""
        keys += f"{a:.2f}%,{e - .02:.2f}%{{opacity:1}}"
        keys += f"{e - .01:.2f}%,100%{{opacity:0}}" if q < len(titles) - 1 else "100%{opacity:1}"
        css.append(f".on{q}{{animation:on{q} {cycle}s infinite}}@keyframes on{q}{{{keys}}}")
    css.append(".st{display:none}.bl{animation:bl 1s steps(1) infinite}@keyframes bl{50%{opacity:0}}"
               "@media (prefers-reduced-motion:reduce){.st{display:inline}.ro{display:none}}")
    return "".join(b) + "</g>", "".join(css)


def hero():
    stations, w, h, gap, front = P["train"]["stations"], 1000, 396, 290, 792
    period = gap * len(stations)
    secs = round(period / 60)
    titles, title_css = typed_titles(P["titles"])
    css = [title_css, f".near{{animation:near {secs}s linear infinite}}@keyframes near{{to{{transform:translateX(-{period}px)}}}}"]
    b = [night(INK), '<linearGradient id="bm"><stop stop-color="#FFE3A3" stop-opacity=".3"/><stop offset="1" stop-color="#FFE3A3" stop-opacity="0"/></linearGradient>',
         rect(0, 0, w, h, "url(#bg)"), text(500, 78, P["name"], WHITE, 58, "middle", 700, 'letter-spacing="-1.2"'), titles,
         text(500, 147, P["tagline"], "#C3D3DE", 17, "middle")]
    # stations scroll past; each signal turns green when the train reaches it
    near, n = [], 0
    while 130 + n * gap <= period + w + 130:
        x, s = 130 + n * gap, stations[n % len(stations)]
        soon = s.get("upcoming", False)
        edge = AMBER if soon else "#3C5468"
        near.append(rect(x - 1.5, 250, 3, 100, "#3C5468") + rect(x - 124, 172, 248, 80, "#0D1B28", 10, f'stroke="{edge}" stroke-width="1.5"'))
        near.append(text(x - 90, 198, s["name"], WHITE, 17, weight=600) + text(x - 108, 232, s["text"], "#C3D3DE", 14))
        near += [icon(i, x + 114 - 26 * (len(s["icons"]) - q), 182, 20) for q, i in enumerate(s["icons"])]
        f, cls = (x - front) / period * 100, ""
        if 0 < f < 100 and not soon:
            css.append(f".l{n}{{animation:l{n} {secs}s linear infinite}}@keyframes l{n}{{0%,{f:.2f}%{{fill:{AMBER}}}{f + .1:.2f}%,100%{{fill:{GREEN}}}}}")
            cls = f'class="l{n}"'
        near.append(f'<circle cx="{x - 103}" cy="192" r="6" fill="{GREEN if f <= 0 and not soon else AMBER}" {cls}/>')
        n += 1
    near.append(f'<pattern id="ti" width="20" height="4" patternUnits="userSpaceOnUse">{rect(0, 0, 10, 4, "#2B3F50")}</pattern>' + rect(0, 356, period + w, 4, "url(#ti)"))
    b.append(f'<g class="near">{"".join(near)}</g>' + rect(0, 350, w, 3, "#8FA7B5") + '<path d="M788 322L980 294V350H788z" fill="url(#bm)"/><g transform="translate(0 36)">')
    cx = 668 - 112 * len(P["train"]["containers"])
    for c in P["train"]["containers"]:
        b.append(rect(cx, 250, 104, 48, c["color"], 4) + rect(cx, 250, 104, 4, "#fff", 0, 'opacity=".18"') + rect(cx, 293, 104, 5, "#000", 0, 'opacity=".18"')
                 + icon(c["icon"], cx + 8, 264, 20, WHITE) + text(cx + 34, 280, c["name"], WHITE, 15.5, weight=600) + rect(cx - 1, 298, 106, 5, "#31475A", 2)
                 + "".join(rail_wheel(cx + d) for d in (18, 36, 68, 86)) + rect(cx + 104, 299, 10, 3, "#8FA7B5"))
        cx += 112
    b.append(f'<g transform="translate(76 0)">{ENGINE}</g></g>')
    save("hero", w, h, P["name"], f'{P["name"]}: {", ".join(P["titles"])}. {P["tagline"]} A train travels the DevOps journey: '
         f'{", ".join(s["name"] for s in stations)}.', "".join(css), "".join(b))


# ---------- about ----------
def hexagon(cx, cy, r, fill, extra=""):
    pts = " ".join(f"{cx + r * a:.1f},{cy + r * b:.1f}" for a, b in ((0, -1), (.87, -.5), (.87, .5), (0, 1), (-.87, .5), (-.87, -.5)))
    return f'<polygon points="{pts}" fill="{fill}" {extra}/>'


BEAT = "M9 44H28L35 27L45 59L53 38L57 44H83"

# Small animated pictures of the work, each drawn in a 92 x 84 box: (drawing, css)
SCENES = {
    # good traffic gets through the shield, bad traffic does not
    "security": (icon("shield", 20, 14, 56, GREEN)
                 + f'<circle class="sa" cx="2" cy="28" r="5" fill="{BLUE}"/><circle class="sb" cx="2" cy="56" r="5" fill="{RED}"/>',
                 ".sa{animation:sa 3s linear infinite}@keyframes sa{0%{transform:translateX(0);opacity:1}24%,62%{opacity:0}72%{opacity:1}100%{transform:translateX(88px);opacity:1}}"
                 ".sb{animation:sb 3s ease-out infinite}@keyframes sb{0%{transform:translateX(0);opacity:1}35%{transform:translateX(17px);opacity:1}55%,100%{transform:translateX(4px);opacity:0}}"),
    # one pod fails and comes back
    "platform": (hexagon(24, 26, 20, "#2C5FC4") + hexagon(68, 26, 20, "#2C5FC4") + hexagon(46, 62, 20, "none", 'stroke="#5B8DEF" stroke-width="2" stroke-dasharray="4 4"')
                 + "".join(f'<circle cx="{x}" cy="26" r="5" fill="{GREEN}"/>' for x in (24, 68))
                 + f'<g class="pd">{hexagon(46, 62, 20, "#2C5FC4")}<circle cx="46" cy="62" r="5" fill="{GREEN}"/></g>',
                 ".pd{transform-origin:46px 62px;animation:pd 5s ease-in-out infinite}@keyframes pd{0%,40%{transform:scale(1);opacity:1}48%,66%{transform:scale(.2);opacity:0}78%,100%{transform:scale(1);opacity:1}}"),
    # a change runs through the pipeline
    "delivery": (rect(8, 41, 76, 3, "#3C5468") + "".join(f'<circle cx="{x}" cy="42" r="12" fill="{INK}" stroke="{c}" stroke-width="3"/>' for x, c in ((14, BLUE), (46, AMBER), (78, GREEN)))
                 + f'<circle class="dl" cx="14" cy="42" r="6" fill="{WHITE}"/>',
                 ".dl{animation:dl 3.4s ease-in-out infinite}@keyframes dl{0%,10%{transform:translateX(0)}38%,52%{transform:translateX(32px)}80%,100%{transform:translateX(64px)}}"),
    # a steady heartbeat
    "reliability": (rect(3, 12, 86, 60, "none", 8, 'stroke="#3C5468" stroke-width="2"') + f'<path d="{BEAT}" fill="none" stroke="#3C5468" stroke-width="3" stroke-linejoin="round"/>'
                    f'<path class="hb" pathLength="100" d="{BEAT}" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linejoin="round" stroke-dasharray="100"/>',
                    ".hb{animation:hb 2.8s linear infinite}@keyframes hb{0%{stroke-dashoffset:100}70%,100%{stroke-dashoffset:0}}"),
    # a design connects itself
    "architecture": (f'<path class="ac" pathLength="100" d="M46 24V42H16V58M46 42H76V58M46 42V58" fill="none" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="100"/>'
                     + rect(30, 6, 32, 20, "#0A6C9F", 4) + rect(4, 58, 24, 20, "#6D4AD8", 4) + rect(34, 58, 24, 20, "#2F7D0A", 4) + rect(64, 58, 24, 20, "#B3352F", 4),
                     ".ac{animation:ac 4s ease-in-out infinite}@keyframes ac{0%{stroke-dashoffset:100}45%,100%{stroke-dashoffset:0}}"),
    # a GPU under load
    "ai": (rect(14, 12, 64, 60, "none", 8, f'stroke="{VIOLET}" stroke-width="2.5"') + "".join(rect(x, y, 3, 7, VIOLET) for x in (28, 44.5, 61) for y in (3, 74))
           + "".join(rect(24 + 12 * i, 24, 8, 38, c, 2, f'class="g{i}"') for i, c in enumerate((GREEN, BLUE, VIOLET, GREEN))),
           "".join(f".g{i}{{transform-origin:0 62px;animation:gp{i % 2} {1.5 + i * .3:.1f}s ease-in-out infinite}}" for i in range(4))
           + "@keyframes gp0{0%,100%{transform:scaleY(.35)}50%{transform:scaleY(1)}}@keyframes gp1{0%,100%{transform:scaleY(.95)}50%{transform:scaleY(.4)}}"),
}


def about():
    b, css, facts, specs = [], "", P["facts"], P["specializations"]
    step = 1008 / len(facts)
    for k, f in enumerate(facts):
        x = 1 + k * step
        b.append(rect(x, 1, step - 10, 88, INK, 12, FRAME) + icon(f["icon"], x + 16, 27, 36, COLORS[f["color"]])
                 + text(x + 64, 41, f["title"], WHITE, 16.5, weight=700) + text(x + 64, 65, f["text"], SOFT, 14.2))
    b.append(text(4, 129, "What I specialize in", WHITE, 20, weight=700))
    for k, s in enumerate(specs):
        x, y = 1 + (k % 3) * 336, 147 + (k // 3) * 136
        art, style = SCENES[s["scene"]]
        css += style
        b.append(rect(x, y, 326, 126, INK, 12, FRAME) + f'<g transform="translate({x + 15} {y + 21})">{art}</g>'
                 + text(x + 124, y + 31, s["verb"], GREEN, 15, weight=600) + text(x + 124, y + 56, s["title"], WHITE, 18, weight=700)
                 + lines(x + 124, y + 82, s["text"], 27, 20, 14.2))
    save("about", 1000, 138 + 136 * ((len(specs) + 2) // 3), "About me", "; ".join(f'{f["title"]}, {f["text"]}' for f in facts)
         + ". What I specialize in: " + ". ".join(f'{s["verb"]} {s["title"]}: {s["text"]}' for s in specs) + ".", css, "".join(b))


# ---------- tech stack and certifications ----------
def stack():
    rows, rh = P["stack"], 84
    h = rh * len(rows) + 2
    b = [panel(1000, h)]
    for r, row in enumerate(rows):
        y = r * rh
        if r:
            b.append(rect(24, y, 952, 1.5, LINE))
        if len(row["tools"]) > 8:
            raise SystemExit(f'{row["name"]}: at most 8 tools fit in one row.')
        b.append(text(24, y + 48, row["name"], WHITE, 16, weight=600))
        for k, (name, ic) in enumerate(row["tools"]):
            x = 192 + k * 98
            b.append(icon(ic, x + 34, y + 14, 30) + text(x + 49, y + 66, name, SOFT, 13.5, "middle"))
    save("tech-stack", 1000, h, "Tech stack", "Tech stack. " + ". ".join(f'{r["name"]}: ' + ", ".join(t[0] for t in r["tools"]) for r in rows) + ".", "", "".join(b))


def certifications():
    certs, b = P["certifications"], []
    for k, c in enumerate(certs):
        x, y = 1 + (k % 3) * 336, 1 + (k // 3) * 140
        b.append(rect(x, y, 326, 130, INK, 12, FRAME) + f'<image href="{data_uri(c["logo"])}" x="{x + 13}" y="{y + 21}" width="88" height="88"/>'
                 + text(x + 115, y + 49, c["title"], WHITE, 16.5, weight=600) + text(x + 115, y + 74, c["text"], SOFT, 14.5) + text(x + 115, y + 97, c["date"], GREEN, 14.5))
    save("certifications", 1000, 140 * ((len(certs) + 2) // 3) - 8, "Certifications",
         "Certifications: " + ", ".join(f'{c["title"]} ({c["text"]}, {c["date"]})' for c in certs) + ".", "", "".join(b))


# ---------- career journey ----------
def journey():
    jobs, goal, com = P["journey"], P["goal"], P["community"]
    total, road = sum(len(j["stops"]) for j in jobs), 134
    gap, leg = 825 / total, 90 / total
    b = [panel(1000, 572), text(28, 42, "Experience", WHITE, 19, weight=600), rect(24, road, 952, 16, "#1B2733", 4)
         + "".join(rect(x, road + 7, 16, 2, "#5C7284") for x in range(36, 960, 34))]
    css, n = ".gh{opacity:.22}" + FLAME, 0
    for j in jobs:
        c, xs = COLORS[j["color"]], [round(86 + gap * (n + i), 1) for i in range(len(j["stops"]))]
        mid = round((xs[0] + xs[-1]) / 2, 1)
        if len(xs) == 1:
            b.append(f'<path d="M{mid} 156V178" stroke="{c}" stroke-width="2.5"/>')
        else:  # one company, several teams: the branches share a single logo
            b.append(f'<path d="M{xs[0]} 156V192Q{xs[0]} 204 {xs[0] + 12} 204H{xs[-1] - 12}Q{xs[-1]} 204 {xs[-1]} 192V156" fill="none" stroke="{c}" stroke-width="2.5"/>'
                     f'<circle cx="{mid}" cy="204" r="30" fill="{INK}"/>')
        b.append(logo(j["logo"], mid, 204, 24, c) + text(mid, 254, j["name"], WHITE, 16.5, "middle", 600))
        for x, s in zip(xs, j["stops"]):
            b.append(text(x, 275, s["role"], SOFT, 15, "middle") + text(x, 296, s["date"], GREEN if s["date"] == "Current" else MUTE, 15, "middle"))
            v = VEHICLES[s["vehicle"]]
            b.append(f'<g transform="translate({x} {road + 4})"><g class="gh">{v}</g><g class="v{n}">{v}</g></g>')
            a, e, stay = n * leg, (n + 1) * leg, "opacity:1;transform:translateX(0)"
            keys = f"0%,{a - .01:.2f}%{{opacity:0}}{a:.2f}%{{{stay}}}" if n else f"0%{{{stay}}}"
            if n == total - 1:
                keys += f"100%{{{stay}}}"
            else:
                keys += f"{a + leg * .4:.2f}%{{{stay}}}{e:.2f}%{{opacity:1;transform:translateX({gap:.1f}px)}}{e + .01:.2f}%,100%{{opacity:0;transform:translateX({gap:.1f}px)}}"
            css += f".v{n}{{animation:v{n} {4.4 * total:.0f}s ease-in-out infinite}}@keyframes v{n}{{{keys}}}"
            n += 1
    x = round(86 + gap * total, 1)
    b.append(f'<path d="M{x} 156V178" stroke="{AMBER}" stroke-width="2.5"/><circle cx="{x}" cy="204" r="25" fill="none" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="5 5"/>'
             + icon("shield", x - 13, 191, 26, AMBER) + text(x, 254, "Next", WHITE, 16.5, "middle", 600)
             + "".join(text(x, 275 + 21 * i, t, SOFT, 15, "middle") for i, t in enumerate(goal["title"])) + text(x, 317, goal["label"], AMBER, 15, "middle", 600)
             + f'<g transform="translate({x} {road - 2})">{ROCKET}</g>')
    b.append(rect(28, 348, 944, 1.5, LINE) + text(28, 384, "Teaching and community", WHITE, 19, weight=600) + rect(86, 453, 828, 3, VIOLET))
    step = 828 / max(len(com) - 1, 1)
    for i, m in enumerate(com):
        x = round(86 + step * i, 1)
        b.append(f'<circle cx="{x}" cy="454" r="29" fill="{INK}"/>' + logo(m["logo"], x, 454, 25, VIOLET) + text(x, 506, m["name"], WHITE, 15, "middle", 600)
                 + text(x, 527, m["role"], SOFT, 14.5, "middle") + text(x, 547, m["date"], MUTE, 14.5, "middle"))
    save("timeline", 1000, 572, "Career journey",
         "Career journey: " + ", ".join(f'{j["name"]} ({", then ".join(s["role"] + " " + s["date"] for s in j["stops"])})' for j in jobs)
         + f'. Next: {" ".join(goal["title"])}. Teaching and community: ' + ", ".join(f'{m["name"]} {m["role"]}' for m in com) + ".", css, "".join(b))


# ---------- impact by company ----------
def impact_item(x, y, item, color):
    value, words, ic = item
    small = len(value) >= 7
    width = 106 if small else 9 + sum({"%": 22, "+": 17, "-": 10, "~": 17, "O": 19, "G": 18}.get(z, 14) for z in value)
    return (text(x, y + 42, value, color, 20 if small else 25, weight=700) + lines(x, y + 65, words, 20)
            + (icon(ic, x + width, y + 23, 20) if ic else ""))


def impact():
    b, y = [""], 0
    for r, e in enumerate(P["impact"]):
        c, teams = COLORS[e["color"]], e.get("teams", [])
        if r:
            b.append(rect(24, y, 952, 1.5, LINE))
        b.append(logo(e["logo"], 52, y + 53, 25, c) + text(92, y + 40, e["name"], WHITE, 20, weight=700) + text(92, y + 62, e["role"], SOFT, 14.5)
                 + text(92, y + 83, e["dates"], GREEN if "Current" in e["dates"] else MUTE, 14.5))
        if not teams:
            b += [impact_item(318 + k * 166, y, it, c) for k, it in enumerate(e["items"])]
            y += 108
            continue
        tops, yy = [], y + 6
        for t in teams:
            tops.append(yy)
            yy += 98 * ((len(t["items"]) + 2) // 3) + 10
        b.append(f'<path d="M322 {tops[0] + 48}V{tops[-1] + 48}" stroke="{c}" stroke-width="2.5"/>')
        for q, (t, top) in enumerate(zip(teams, tops)):
            if q:
                b.append(rect(338, top, 634, 1, LINE))
            b.append(f'<circle cx="322" cy="{top + 48}" r="6" fill="{c}" stroke="{INK}" stroke-width="3"/>' + text(338, top + 41, t["name"], WHITE, 15.5, weight=600)
                     + text(338, top + 62, t["role"], SOFT, 14) + text(338, top + 82, t["dates"], MUTE, 14))
            b += [impact_item(548 + (k % 3) * 148, top + (k // 3) * 98, it, c) for k, it in enumerate(t["items"])]
        y = yy + 4
    b[0] = panel(1000, y + 2)

    def said(items):
        return ", ".join(f"{v} {w}" for v, w, _ in items)

    alt = []
    for e in P["impact"]:
        did = "; ".join(f'{t["name"]}, {t["dates"]}: {said(t["items"])}' for t in e["teams"]) if "teams" in e else said(e["items"])
        alt.append(f'{e["name"]} ({e["dates"]}): {did}.')
    save("impact", 1000, y + 2, "What I did, by company", "What I did, by company. " + " ".join(alt), "", "".join(b))


# ---------- focus and portfolio ----------
def focus():
    g, css = P["goal"], FLAME + ".up{animation:up 2.4s ease-in-out infinite}@keyframes up{50%{transform:translateY(-5px)}}"
    b = [rect(1, 1, 372, 130, INK, 12, f'stroke="{AMBER}" stroke-width="1.5"') + f'<g transform="translate(54 100) scale(1.15)"><g class="up">{ROCKET}</g></g>'
         + text(100, 42, g["label"], AMBER, 15.5, weight=600) + "".join(text(100, 73 + 29 * i, t, WHITE, 23, weight=700) for i, t in enumerate(g["title"]))]
    step = 618 / len(g["focus"])
    for k, f in enumerate(g["focus"]):
        x = 389 + k * step
        b.append(rect(x, 1, step - 8, 130, INK, 12, FRAME) + icon(f["icon"], x + 18, 20, 38, AMBER) + text(x + 18, 88, f["title"], WHITE, 18, weight=700) + text(x + 18, 112, f["text"], SOFT, 14.5))
        glow, style = sweep(k, len(g["focus"]), x, 1, step - 8, 130, AMBER, 3 * len(g["focus"]))
        b.append(glow)
        css += style
    b.append(text(4, 168, "Open to roles in", WHITE, 16.5, weight=600))
    step = 1007.5 / len(g["open_to"])
    for k, o in enumerate(g["open_to"]):
        x = 1 + k * step
        b.append(rect(x, 184, step - 9.5, 76, INK, 12, FRAME) + icon(o["icon"], x + 14, 205, 32, COLORS[o["color"]])
                 + text(x + 58, 217, o["title"], WHITE, 16.5, weight=700) + text(x + 58, 240, o["text"], SOFT, 14))
    save("focus", 1000, 262, "Focus", f'{g["label"]}: {" ".join(g["title"])}. Focus: {", ".join(f["title"] for f in g["focus"])}. Open to roles in '
         + ", ".join(f'{o["title"]} ({o["text"]})' for o in g["open_to"]) + ".", css, "".join(b))


def portfolio():
    c, w, h = P["call_to_action"], 1000, 256
    b = [night("#0F1A26"), rect(0, 0, w, h, "url(#bg)"), text(36, 64, c["title"], WHITE, 38, weight=700, extra='letter-spacing="-.6"'), text(36, 98, c["text"], SOFT, 17.5),
         '<g class="pu">' + rect(650, 34, 314, 64, WHITE, 32) + "</g>" + rect(650, 34, 314, 64, WHITE, 32), text(792, 73, c["button"], INK, 20, "middle", 700),
         f'<path class="ar" d="M914 66H936M928 58L936 66L928 74" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>']
    step = 936 / len(c["highlights"])
    for k, x in enumerate(c["highlights"]):
        left = 36 + k * step
        b.append(rect(left, 124, step - 8, 46, "#0D1B28", 10, FRAME) + icon(x["icon"], left + 14, 135, 24, COLORS[x["color"]]) + text(left + 50, 153, x["title"], WHITE, 16.5, weight=600))
    b.append(rect(0, 226, w, 3, "#8FA7B5") + "".join(rect(x, 233, 10, 4, "#2B3F50") for x in range(0, w, 20))
             + f'<g class="tr"><g transform="translate(500 230) scale(.8)">{VEHICLES["train"]}</g></g>')
    css = (".ar{animation:ar 1.4s ease-in-out infinite}@keyframes ar{50%{transform:translateX(6px)}}"
           ".pu{transform-origin:807px 66px;animation:pu 2.4s ease-out infinite}@keyframes pu{0%{transform:scale(1);opacity:.45}70%,100%{transform:scale(1.08,1.3);opacity:0}}"
           ".tr{animation:tr 11s linear infinite}@keyframes tr{0%{transform:translateX(-600px)}100%{transform:translateX(600px)}}")
    save("portfolio", w, h, "Portfolio", f'{c["title"]} {c["text"]} {", ".join(x["title"] for x in c["highlights"])}. {c["button"]}.', css, "".join(b))


def refresh_alts():
    readme = ROOT / "README.md"
    t = readme.read_text(encoding="utf-8")
    for name, alt in ALTS.items():
        t, found = re.subn(rf'(assets/{name}\.svg" alt=")[^"]*', lambda m: m[1] + escape(alt), t)
        if not found:
            print(f"note: README.md does not show assets/{name}.svg")
    readme.write_bytes(t.encode("utf-8"))


if __name__ == "__main__":
    for build in (hero, about, stack, certifications, journey, impact, focus, portfolio):
        build()
    refresh_alts()
    print(f"Built {len(ALTS)} panels in {OUT}")
