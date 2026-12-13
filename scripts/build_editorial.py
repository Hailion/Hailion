"""
"Editorial / tibeb" profile kit (v3.1) -- every asset is a self-contained, animated SVG
(SMIL only, all text converted to outlines so it renders identically everywhere).

    python scripts/build_editorial.py            # full build (needs source-*.png for the halftone portrait)
    python scripts/build_editorial.py activity   # only rebuild activity.svg (used by the daily workflow)

Inputs for the full build (made by prep_photo.py):
    source-crop.png        grayscale, background-removed portrait
    source-crop-mask.png   subject mask
"""
import html
import math
import os
import re
import sys

# fontTools / Pillow are imported lazily so `activity` mode runs on a bare CI runner
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FD = "/usr/share/fonts/truetype/google-fonts/"

# --------------------------------------------------------------------------- palette
BG, PANEL, PANEL2, LINE = "#09110d", "#0f1b15", "#13241b", "#22392c"
CREAM, MUTED = "#f3ead2", "#93a595"
GOLD, GREEN, RED = "#f2b705", "#27a35c", "#e4473d"
DKGREEN = "#1b5e3f"

# --------------------------------------------------------------------------- text -> outlines
class Font:
    def __init__(self, path):
        self.path = path
        self._ok = False

    def _load(self):
        if not self._ok:
            from fontTools.ttLib import TTFont
            self.f = TTFont(self.path)
            self.gs = self.f.getGlyphSet()
            self.cmap = self.f.getBestCmap()
            self.upm = self.f["head"].unitsPerEm
            self.hmtx = self.f["hmtx"]
            self._ok = True

    def _adv(self, ch):
        self._load()
        n = self.cmap.get(ord(ch))
        return self.hmtx[n][0] if n else self.upm * 0.4

    def width(self, text, size, tracking=0.0):
        self._load()
        return sum(self._adv(c) for c in text) * size / self.upm + tracking * size * max(0, len(text) - 1)

    def d(self, text, size, x, y, anchor="start", tracking=0.0):
        self._load()
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        w = self.width(text, size, tracking)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        s = size / self.upm
        cx = x
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}")
        for ch in text:
            n = self.cmap.get(ord(ch))
            if n:
                self.gs[n].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            cx += self._adv(ch) * s + tracking * size
        return pen.getCommands()


POP_B = Font(FD + "Poppins-Bold.ttf")
POP_M = Font(FD + "Poppins-Medium.ttf")
POP_R = Font(FD + "Poppins-Regular.ttf")
LORA_I = Font(FD + "Lora-Italic-Variable.ttf")
GEEZ = Font("/usr/share/fonts/truetype/freefont/FreeSerif.ttf")


def T(font, text, size, x, y, fill=CREAM, anchor="start", tracking=0.0, extra=""):
    return f'<path d="{font.d(text, size, x, y, anchor, tracking)}" fill="{fill}" {extra}/>'


def wrap(font, text, size, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.width(t, size) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def svg(w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f"<defs>{defs}</defs>{body}</svg>")


def rise(inner, delay, dy=10, dur=0.7):
    return (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{delay:.2f}s" dur="{dur}s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 {dy}" to="0 0" begin="{delay:.2f}s" '
            f'dur="{dur}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.2 1"/>{inner}</g>')


def write(name, content):
    p = os.path.join(ROOT, name)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(content)
    print(f"wrote {name:<18} {len(content)/1024:6.1f} KB")


def lerp(a, b, t):
    return a + (b - a) * t


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    a, b = hex2rgb(c1), hex2rgb(c2)
    return "#%02x%02x%02x" % tuple(int(round(lerp(a[i], b[i], t))) for i in range(3))


# --------------------------------------------------------------------------- tibeb pattern
def tibeb(w, h=16, unit=26, uid="t", delay=0.0):
    """Ethiopian-embroidery-inspired strip of diamonds in the tricolor."""
    cols = [GREEN, GOLD, RED]
    out = [f'<line x1="0" y1="-4" x2="{w}" y2="-4" stroke="{LINE}"/><line x1="0" y1="{h+4}" x2="{w}" y2="{h+4}" stroke="{LINE}"/>']
    n = int(w // unit)
    pad = (w - n * unit) / 2
    for i in range(n):
        cx = pad + unit / 2 + i * unit
        c = cols[i % 3]
        r = unit * 0.44
        out.append(f'<polygon points="{cx:.1f},0 {cx+r:.1f},{h/2} {cx:.1f},{h} {cx-r:.1f},{h/2}" fill="{c}"/>')
        r2 = r * 0.42
        out.append(f'<polygon points="{cx:.1f},{h/2-r2*1.1:.1f} {cx+r2:.1f},{h/2} {cx:.1f},{h/2+r2*1.1:.1f} {cx-r2:.1f},{h/2}" fill="{BG}" opacity=".55"/>')
        out.append(f'<circle cx="{cx+unit/2:.1f}" cy="{h/2}" r="1.6" fill="{CREAM}" opacity=".5"/>')
    clip = (f'<clipPath id="{uid}"><rect x="0" y="-8" height="{h+16}" width="0">'
            f'<animate attributeName="width" from="0" to="{w}" begin="{delay}s" dur="1.4s" fill="freeze" '
            f'calcMode="spline" keyTimes="0;1" keySplines="0.3 0.7 0.2 1"/></rect></clipPath>')
    return clip, f'<g clip-path="url(#{uid})">{"".join(out)}</g>'


# --------------------------------------------------------------------------- hero
def halftone(gray, mask, x0, y0, w, h, spacing=6.3, bands=16):
    from PIL import Image, ImageFilter
    g = Image.open(gray).convert("L").resize((int(w), int(h)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(spacing * 0.32))
    m = Image.open(mask).convert("L").resize((int(w), int(h)), Image.LANCZOS)
    gp, mp = g.load(), m.load()
    dots = []
    dy = spacing * 0.866
    rows = int(h / dy)
    for r in range(rows):
        y = r * dy + spacing / 2
        off = spacing / 2 if r % 2 else 0
        for c in range(int(w / spacing)):
            x = c * spacing + off + spacing / 2
            if x >= w or y >= h or mp[int(x), int(y)] < 140:
                continue
            dots.append((x, y, gp[int(x), int(y)] / 255.0))
    lums = sorted(d[2] for d in dots)
    lo, hi = lums[int(len(lums) * 0.02)], lums[int(len(lums) * 0.985)]
    fx, fy = w * 0.5, h * 0.42
    maxd = max(math.hypot(x - fx, y - fy) for x, y, _ in dots)
    groups = {}
    for x, y, L in dots:
        t = min(1.0, max(0.0, (L - lo) / (hi - lo)))
        t = t ** 1.05
        rad = 0.55 + 2.95 * t
        col = mix(DKGREEN, GOLD, t * 2) if t < 0.5 else mix(GOLD, "#fff3cf", (t - 0.5) * 2)
        b = min(bands - 1, int(math.hypot(x - fx, y - fy) / maxd * bands))
        qcol = mix(col, col, 0)
        groups.setdefault(b, {}).setdefault(qcol, []).append(f'<circle cx="{x0+x:.1f}" cy="{y0+y:.1f}" r="{rad:.2f}"/>')
    out = []
    for b in sorted(groups):
        inner = "".join(f'<g fill="{c}">{"".join(cs)}</g>' for c, cs in groups[b].items())
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{0.15+b*0.07:.2f}s" dur="0.6s" fill="freeze"/>{inner}</g>')
    return "".join(out), len(dots)


# ===========================================================================
#  CONTENT -- edit here, then rebuild. Nothing below this block hard-codes copy.
# ===========================================================================
CW = 760                                  # content column width (hero is wider)
ROLE = ("FULL-STACK DEVELOPER", "BACKEND & APPLIED AI")  # line 1 = what I am, line 2 = where I focus
TAGLINE = ("Reliable backends and offline-first AI", "for real-world problems in Ethiopia.")

CREDENTIALS = [  # (big, line 1, line 2, colour)
    ("MSc", "Artificial Intelligence — in progress", "AASTU", GOLD),
    ("BSc", "Computer Science", "Samara University · CGPA 3.95 / 4.00", GREEN),
    ("87%", "National Exit Examination", "Computer Science", GREEN),
]

# Stack tiers. Only list a technology under PRIMARY if you can defend it in an interview.
# (label, colour, chip font size, chip height, items)
TIERS = [
    ("PRIMARY",     GOLD,  16, 40, ["Go", "Python", "SQL", "PostgreSQL", "Gin", "Django"]),
    ("EXPERIENCED", GREEN, 14, 34, ["JavaScript", "TypeScript", "React", "React Native", "Node.js", "Express.js", "Tailwind CSS", "HTML / CSS"]),
    ("APPLIED AI",  RED,   14, 34, ["Computer Vision", "Machine Learning", "TensorFlow Lite", "TensorFlow.js"]),
    ("ALSO USED",   MUTED, 12.5, 28, ["PHP", "MySQL", "SQLite", "Git & GitHub", "Postman"]),
]

# Two *independent* areas of work (deliberately not drawn as one system).
BACKEND = ("BACKEND ENGINEERING", GOLD, [
    ("REST APIs", "Endpoints, validation, authentication"),
    ("Services", "Go · Gin   |   Python · Django"),
    ("PostgreSQL", "Relational data and migrations"),
])
APPLIED_AI = ("APPLIED AI", RED, [
    ("Input data", "Leaf photos for computer vision"),
    ("ML inference", "On-device, no cloud round-trip"),
    ("Offline app", "Works without connectivity"),
])

PROJECTS = [  # (file, number, title, description, colour, tags, icon)
    ("project-pm", "01", "Project Management Tool",
     "Go backend application with PostgreSQL, authentication, and project management.",
     GREEN, ["Go", "PostgreSQL", "Auth"], "kanban"),
    ("project-tomatodx", "02", "TomatoDx",
     "Offline-first mobile app that diagnoses tomato leaf diseases on-device, with Amharic localization for low-literacy farmers.",
     RED, ["React Native", "TypeScript", "TF Lite"], "tomato"),
    ("project-shop", "03", "E-commerce Store",
     "Django e-commerce application with authentication, cart, checkout, and order management.",
     GOLD, ["Django", "Cart", "Orders"], "cart"),
    ("project-yene", "04", "Yene Exit",
     "Computer Science exit examination preparation platform.",
     GREEN, ["Education", "CS", "Exam prep"], "cap"),
]
SECTIONS = [("who", "01", "Who I am", "Full-stack, with a backend & AI focus"),
            ("build", "02", "How I build", "Two areas of work"),
            ("stack", "03", "The stack", "Grouped by how I use it"),
            ("activity", "04", "Activity", "Public contributions"),
            ("work", "05", "Selected work", "Things I've built")]


# --------------------------------------------------------------------------- hero
def build_hero():
    W, H = 860, 456
    px, py, pw, ph = 24, 22, 372, 403
    dots, n = halftone(os.path.join(ROOT, "source-crop.png"), os.path.join(ROOT, "source-crop-mask.png"), px, py, pw, ph)
    cx, cy = px + pw / 2, py + ph * 0.46
    dash = 'stroke-dasharray="2 7"'
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{LINE}" stroke-width="1" '
                    f'{dash if i % 2 else ""} opacity="{0.9-i*0.2}"/>' for i, r in enumerate((150, 190, 232)))
    tx, maxw = 436, W - 436 - 34
    nm = "Haileamlak"
    size = min(76, maxw / POP_B.width(nm, 1.0))
    y1 = 214
    label = (T(POP_M, ROLE[0], 14, tx, 122, GOLD, tracking=0.16) +
             T(POP_M, ROLE[1], 14, tx, 144, CREAM, tracking=0.16))
    line1 = T(POP_B, nm, size, tx - 2, y1, CREAM)
    line2 = T(POP_B, "Gashaw", size, tx - 2, y1 + size * 0.98, "none", extra=f'stroke="{GOLD}" stroke-width="1.6" stroke-linejoin="round"')
    ty = y1 + size * 0.98 + 50
    tag = T(LORA_I, TAGLINE[0], 22, tx, ty, CREAM) + T(LORA_I, TAGLINE[1], 22, tx, ty + 31, GOLD)
    bx, by = W - 66, 62
    badge = (f'<g transform="translate({bx},{by})"><circle r="40" fill="{PANEL2}" stroke="{LINE}"/>'
             f'<circle r="46" fill="none" stroke="{GOLD}" stroke-width="1.2" stroke-dasharray="3 6">'
             f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="24s" repeatCount="indefinite"/></circle>'
             + T(GEEZ, "ሰላም", 24, 0, 8, GOLD, anchor="middle") + "</g>")
    clip, strip = tibeb(W - 48, 14, 24, "tibhero", 0.4)
    body = (f'<rect width="{W}" height="{H}" rx="18" fill="url(#hbg)"/>'
            f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="18" fill="none" stroke="{LINE}"/>'
            f"{rings}{dots}" + rise(label, 0.5) + rise(line1, 0.65, 14) + rise(line2, 0.8, 14) + rise(tag, 1.05) + rise(badge, 1.5, 6)
            + f'<g transform="translate(24,{H-30})">{strip}</g>')
    defs = (f'<radialGradient id="hbg" cx="24%" cy="46%" r="80%"><stop offset="0" stop-color="#173525"/>'
            f'<stop offset="1" stop-color="{BG}"/></radialGradient>' + clip)
    write("hero.svg", svg(W, H, body, defs))


# --------------------------------------------------------------------------- credentials strip (deliberately slim)
def build_stats():
    W, H = CW, 96
    colw = W / len(CREDENTIALS)
    out = [f'<rect width="{W}" height="{H}" rx="14" fill="{PANEL}" stroke="{LINE}"/>']
    for i, (big, l1, l2, col) in enumerate(CREDENTIALS):
        x = i * colw + colw / 2
        if i:
            out.append(f'<line x1="{i*colw:.1f}" y1="20" x2="{i*colw:.1f}" y2="{H-20}" stroke="{LINE}"/>')
        g = (T(POP_B, big, 30, x, 40, col, "middle") + T(POP_M, l1, 13, x, 62, CREAM, "middle")
             + T(POP_R, l2, 12, x, 80, MUTED, "middle"))
        out.append(rise(g, 0.2 + i * 0.15, 8))
    write("stats.svg", svg(W, H, "".join(out)))


# --------------------------------------------------------------------------- section headers
def build_sections():
    W, H = CW, 62
    for key, num, title, sub in SECTIONS:
        tw = POP_B.width(title, 28)
        x0 = 44
        body = (f'<polygon points="8,31 17,22 26,31 17,40" fill="{GOLD}"/>'
                + rise(T(POP_M, num, 12, 40, 22, GOLD, tracking=0.2) + T(POP_B, title, 28, x0, 46, CREAM), 0.1, 8)
                + rise(T(LORA_I, sub, 16, x0 + tw + 22, 46, MUTED), 0.35, 6))
        lx = x0 + tw + 22 + LORA_I.width(sub, 16) + 18
        clip = (f'<clipPath id="lc{key}"><rect x="{lx:.1f}" y="0" height="{H}" width="0"><animate attributeName="width" from="0" '
                f'to="{W-lx:.1f}" begin="0.4s" dur="1s" fill="freeze"/></rect></clipPath>')
        body += (f'<g clip-path="url(#lc{key})"><line x1="{lx:.1f}" y1="41" x2="{W-14}" y2="41" stroke="{LINE}" stroke-width="1.5"/>'
                 f'<polygon points="{W-14},41 {W-20},35 {W-26},41 {W-20},47" fill="{GOLD}"/></g>')
        write(f"sec-{key}.svg", svg(W, H, body, clip))


# --------------------------------------------------------------------------- how I build: two independent domains
def build_system():
    W = CW
    gap, colw = 28, (CW - 28) / 2
    nh, ng, top = 66, 28, 58
    ph = top + 3 * nh + 2 * ng + 22
    H = ph + 46
    out = []
    for ci, (title, col, nodes) in enumerate((BACKEND, APPLIED_AI)):
        x0 = ci * (colw + gap)
        out.append(f'<rect x="{x0:.1f}" y="0" width="{colw:.1f}" height="{ph}" rx="14" fill="{PANEL}" stroke="{LINE}"/>')
        out.append(f'<circle cx="{x0+24:.1f}" cy="30" r="4.5" fill="{col}"/>' + T(POP_M, title, 12.5, x0 + 38, 34.5, col, tracking=0.18))
        nx, nw = x0 + 22, colw - 44
        for ni, (nt, ns) in enumerate(nodes):
            ny = top + ni * (nh + ng)
            inner = (f'<rect x="{nx:.1f}" y="{ny}" width="{nw:.1f}" height="{nh}" rx="11" fill="{PANEL2}" stroke="{col}" stroke-opacity=".65"/>'
                     f'<rect x="{nx:.1f}" y="{ny+14}" width="3.5" height="{nh-28}" rx="1.7" fill="{col}"/>'
                     + T(POP_B, nt, 16, nx + 18, ny + 28, CREAM) + T(POP_R, ns, 12.5, nx + 18, ny + 49, MUTED))
            out.append(rise(inner, 0.2 + ni * 0.2 + ci * 0.1, 8))
            if ni < 2:
                ax, y1, y2 = x0 + colw / 2, ny + nh + 3, ny + nh + ng - 3
                out.append(f'<line x1="{ax:.1f}" y1="{y1}" x2="{ax:.1f}" y2="{y2}" stroke="{col}" stroke-opacity=".55" stroke-width="1.6" stroke-dasharray="4 5"/>'
                           f'<polygon points="{ax:.1f},{y2+1} {ax-4.5:.1f},{y2-6} {ax+4.5:.1f},{y2-6}" fill="{col}"/>')
                for k in range(2):
                    out.append(f'<circle r="3.4" fill="{col}"><animateMotion dur="1.8s" begin="{1+ni*0.3+k*0.9:.2f}s" repeatCount="indefinite" '
                               f'path="M{ax:.1f},{y1} L{ax:.1f},{y2-5}"/></circle>')
    out.append(T(POP_R, "Two areas of work, shown side by side. Illustrative, not a single deployed system.", 13, W / 2, H - 10, MUTED, "middle"))
    write("system.svg", svg(W, H, "".join(out)))


# --------------------------------------------------------------------------- stack, in tiers (replaces the orbit)
def build_stack():
    W = CW
    labw, pad = 150, 20
    areaw = W - labw - pad - 18
    rows, y = [], 0
    out = []
    for ri, (label, col, fs, ch, items) in enumerate(TIERS):
        font = POP_B if ri == 0 else POP_M
        # greedy wrap
        lines, cur, curw = [], [], 0
        for it in items:
            w = font.width(it, fs) + fs * 1.7
            if cur and curw + w + 8 > areaw:
                lines.append(cur); cur, curw = [], 0
            cur.append((it, w)); curw += w + 8
        lines.append(cur)
        rh = len(lines) * (ch + 10) + 22
        strong = ri == 0
        out.append(f'<rect x="0" y="{y}" width="{W}" height="{rh}" fill="{PANEL2 if ri % 2 == 0 else PANEL}"/>')
        if ri:
            out.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{LINE}"/>')
        grp = [f'<rect x="{pad}" y="{y+16}" width="3.5" height="{rh-32}" rx="1.7" fill="{col}"/>',
               T(POP_M, label, 12, pad + 16, y + rh / 2 + 4.2, col, tracking=0.18)]
        for li, line in enumerate(lines):
            cx = labw + pad
            cy = y + 11 + li * (ch + 10) + 5
            for it, w in line:
                filled = f'fill="{PANEL}" stroke="{col}" stroke-opacity="{".95" if strong else ".6"}"' if ri < 3 else f'fill="none" stroke="{LINE}"'
                grp.append(f'<rect x="{cx:.1f}" y="{cy}" width="{w:.1f}" height="{ch}" rx="{ch/2}" {filled}/>'
                           + T(font, it, fs, cx + w / 2, cy + ch / 2 + fs * 0.35, CREAM if ri < 3 else MUTED, "middle"))
                cx += w + 8
        out.append(rise("".join(grp), 0.15 + ri * 0.18, 8))
        y += rh
    body = (f'<clipPath id="sc"><rect width="{W}" height="{y}" rx="16"/></clipPath><g clip-path="url(#sc)">{"".join(out)}</g>'
            f'<rect x=".5" y=".5" width="{W-1}" height="{y-1}" rx="16" fill="none" stroke="{LINE}"/>')
    write("stack.svg", svg(W, y, body))


# --------------------------------------------------------------------------- project cards
def build_cards():
    W, H = 372, 188
    for key, num, title, desc, col, tags, icon in PROJECTS:
        ix, iy = W - 58, 22
        if icon == "kanban":
            ic = "".join(f'<rect x="{ix+i*14}" y="{iy}" width="11" height="{h}" rx="2.5" fill="none" stroke="{col}" stroke-width="1.6"/>'
                         for i, h in enumerate((30, 22, 14)))
        elif icon == "tomato":
            ic = (f'<circle cx="{ix+20}" cy="{iy+22}" r="14" fill="none" stroke="{col}" stroke-width="1.8"/>'
                  f'<path d="M{ix+20},{iy+8} l-6,-5 M{ix+20},{iy+8} l6,-5 M{ix+20},{iy+8} l0,-7" stroke="{GREEN}" stroke-width="2" stroke-linecap="round"/>')
        elif icon == "cart":
            ic = (f'<path d="M{ix+2},{iy+4} h7 l5,22 h18 l4,-15 h-24" fill="none" stroke="{col}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>'
                  f'<circle cx="{ix+17}" cy="{iy+32}" r="2.6" fill="{col}"/><circle cx="{ix+31}" cy="{iy+32}" r="2.6" fill="{col}"/>')
        else:
            ic = (f'<path d="M{ix+20},{iy+4} L{ix+40},{iy+14} L{ix+20},{iy+24} L{ix},{iy+14} Z" fill="none" stroke="{col}" stroke-width="1.8" stroke-linejoin="round"/>'
                  f'<path d="M{ix+9},{iy+20} v8 q11,7 22,0 v-8" fill="none" stroke="{col}" stroke-width="1.8"/>')
        lines = wrap(POP_R, desc, 13, W - 48)
        body = [f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{PANEL}" stroke="{LINE}"/>',
                f'<rect x="0" y="24" width="4" height="40" rx="2" fill="{col}"/>',
                T(POP_M, num, 12, 24, 36, col, tracking=0.2), T(POP_B, title, 19, 24, 62, CREAM), ic]
        for i, ln in enumerate(lines):
            body.append(T(POP_R, ln, 13, 24, 90 + i * 19, MUTED))
        tx = 24
        for t in tags:
            w = POP_M.width(t, 11.5) + 22
            body.append(f'<rect x="{tx}" y="{H-38}" width="{w:.1f}" height="24" rx="12" fill="{PANEL2}" stroke="{LINE}"/>'
                        + T(POP_M, t, 11.5, tx + 11, H - 21.5, CREAM))
            tx += w + 7
        body.append(T(POP_M, "REPO", 10.5, W - 22, H - 21.5, col, "end", 0.14))
        write(f"{key}.svg", svg(W, H, "".join(body)))


# --------------------------------------------------------------------------- activity (wraps the live heatmap)
def build_activity():
    import datetime
    src = open(os.path.join(ROOT, "contrib-heatmap.svg"), encoding="utf-8").read().strip()
    m = re.match(r"<svg[^>]*?width=\"(\d+)\"[^>]*?height=\"(\d+)\"[^>]*>", src)
    hw, hh = int(m.group(1)), int(m.group(2))
    fam = re.search(r'font-family="([^"]*)"', m.group(0))
    inner = src[m.end():src.rindex("</svg>")]
    W = CW
    s = (W - 56) / hw
    H = int(hh * s + 56)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    body = (f'<rect width="{W}" height="{H}" rx="16" fill="{PANEL}" stroke="{LINE}"/>'
            f'<g transform="translate(28,18) scale({s:.4f})" font-family="{fam.group(1) if fam else "sans-serif"}">{inner}</g>'
            f'<text x="{W-28}" y="{H-14}" text-anchor="end" font-size="11" fill="{MUTED}" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">updated {stamp} UTC</text>')
    write("activity.svg", svg(W, H, body))


def build_footer():
    W, H = CW, 96
    clip, strip = tibeb(W - 48, 14, 24, "tibfoot", 0.2)
    body = (f'<g transform="translate(24,10)">{strip}</g>'
            + rise(T(LORA_I, "Thanks for stopping by.", 22, W / 2, 66, CREAM, "middle") +
                   T(GEEZ, "አመሰግናለሁ", 15, W / 2, 88, GOLD, "middle"), 0.6, 6))
    write("footer.svg", svg(W, H, body, clip))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "activity":
        build_activity()
    else:
        build_hero()
        build_stats()
        build_sections()
        build_system()
        build_stack()
        build_cards()
        build_activity()
        build_footer()