"""volinit-style HUD primitives for the animated profile assets.

Palette and mechanics are lifted from volinit's terminal UI (src/theme.rs,
src/ui.rs, src/wire/shapes.rs) and re-skinned to the blueprint tokens
(scripts/drawset.py): blueprint blue accent, ink-white text, pink redline
highlights on obsidian-blue paper. 5x7 dot-matrix wordmark, thin frames,
wireframe meshes, barcodes.
Rendered at 2x and downsampled for crisp hairlines; frames become GIFs.
"""

from __future__ import annotations

import io
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SS = 2  # supersample factor

# Blueprint tokens (scripts/drawset.py): paper, ink, hair, cons blue, mark pink
BG = (11, 16, 22)
FG = (234, 242, 250)
MID = (151, 163, 180)
DIM = (124, 136, 153)
LINE = (38, 49, 63)
ACCENT = (95, 176, 208)
ON_ACCENT = (11, 16, 22)
ERROR = (255, 61, 142)
SURFACE = (22, 32, 45)


def blend(a, b, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def ease_io(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def phase(t, t0, t1):
    return clamp((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)


def typed(s, t, dur=0.5, ease=ease_out):
    if t <= 0:
        return ""
    p = ease(clamp(t / dur))
    return s[: int(round(len(s) * p))]


# ---------------------------------------------------------------- fonts ----
_FONT_SRC = ROOT / "assets" / "fonts" / "jetbrains-mono-400.woff2"


@lru_cache(maxsize=None)
def _font_bytes(weight):
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    f = TTFont(_FONT_SRC)
    f = instancer.instantiateVariableFont(f, {"wght": weight}, inplace=False)
    buf = io.BytesIO()
    f.save(buf)
    return buf.getvalue()


@lru_cache(maxsize=None)
def get_font(weight, size):
    return ImageFont.truetype(io.BytesIO(_font_bytes(weight)), int(round(size * SS)))


def text_width(s, size=12, weight=400, tracking=0.0):
    if not s:
        return 0.0
    f = get_font(weight, size)
    if tracking == 0:
        return f.getlength(s) / SS
    adv = f.getlength("M") + tracking * SS
    return (len(s) * adv - tracking * SS) / SS


def line_height(size):
    return round(size * 1.5, 2)


# --------------------------------------------------------------- canvas ----
class Canvas:
    def __init__(self, w, h, bg=BG):
        self.w, self.h = w, h
        self.bg = bg
        self.img = Image.new("RGB", (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.img)

    def rect(self, x, y, w, h, outline=None, fill=None, width=1):
        x0 = int(round(x * SS))
        y0 = int(round(y * SS))
        x1 = int(round((x + w) * SS)) - 1
        y1 = int(round((y + h) * SS)) - 1
        if x1 < x0 or y1 < y0:
            return
        self.d.rectangle(
            [x0, y0, x1, y1],
            outline=outline,
            fill=fill,
            width=max(1, int(round(width * SS))),
        )

    def line(self, x1, y1, x2, y2, color, width=1):
        self.d.line(
            [(x1 * SS, y1 * SS), (x2 * SS, y2 * SS)],
            fill=color,
            width=max(1, int(round(width * SS))),
        )

    def poly(self, pts, fill=None, outline=None, width=1):
        sp = [(x * SS, y * SS) for x, y in pts]
        self.d.polygon(sp, fill=fill)
        if outline is not None:
            self.d.line(sp + [sp[0]], fill=outline, width=max(1, int(round(width * SS))))

    def circle(self, cx, cy, r, outline=None, fill=None, width=1):
        x0 = int(round((cx - r) * SS))
        y0 = int(round((cy - r) * SS))
        x1 = int(round((cx + r) * SS))
        y1 = int(round((cy + r) * SS))
        self.d.ellipse(
            [x0, y0, x1, y1],
            outline=outline,
            fill=fill,
            width=max(1, int(round(width * SS))),
        )

    def text(self, x, y, s, size=12, weight=400, color=FG, tracking=0.0, anchor="l"):
        if not s:
            return 0.0
        f = get_font(weight, size)
        if tracking == 0:
            an = {"l": "la", "c": "ma", "r": "ra"}[anchor]
            self.d.text((x * SS, y * SS), s, font=f, fill=color, anchor=an)
            return f.getlength(s) / SS
        adv = f.getlength("M") + tracking * SS
        total = len(s) * adv - tracking * SS
        if anchor == "c":
            x -= total / (2 * SS)
        elif anchor == "r":
            x -= total / SS
        cx = x * SS
        for ch in s:
            if ch != " ":
                self.d.text((cx, y * SS), ch, font=f, fill=color, anchor="la")
            cx += adv
        return total / SS

    def chip(self, x, y, s, size=10, weight=700, tracking=1.0,
             bg=ACCENT, fg=ON_ACCENT, padx=4):
        w = text_width(s, size, weight, tracking)
        h = line_height(size)
        self.rect(x, y, w + 2 * padx, h, fill=bg)
        self.text(x + padx, y, s, size=size, weight=weight, color=fg, tracking=tracking)
        return w + 2 * padx

    def finish(self):
        return self.img.resize((self.w, self.h), Image.Resampling.LANCZOS)


# --------------------------------------------------------- drawing atoms ----
def wire_color(b):
    b = clamp(b)
    return blend(BG, FG, 0.08 + 0.92 * b)


def tint_wire(b, tint):
    b = clamp(b)
    return blend(BG, tint, 0.08 + 0.92 * b)


def hline(cv, x1, x2, y, color=LINE, width=1):
    cv.line(x1, y, x2, y, color, width)


def vline(cv, x, y1, y2, color=LINE, width=1):
    cv.line(x, y1, x, y2, color, width)


def dashed(cv, x1, y1, x2, y2, color=DIM, dash=4, gap=3, width=1, phase_off=0.0):
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist <= 0:
        return
    ux, uy = dx / dist, dy / dist
    s = -(phase_off % (dash + gap))
    while s < dist:
        a = max(0.0, s)
        b = min(dist, s + dash)
        if b > a:
            cv.line(x1 + ux * a, y1 + uy * a, x1 + ux * b, y1 + uy * b, color, width)
        s += dash + gap


def frame(cv, x, y, w, h, color=LINE, width=1):
    cv.rect(x, y, w, h, outline=color, width=width)


def frame2(cv, x, y, w, h, color=ACCENT, inset=4, width=1):
    frame(cv, x, y, w, h, color, width)
    frame(cv, x + inset, y + inset, w - 2 * inset, h - 2 * inset, color, width)


def bracket(cv, x, y, w, h, arm=9, color=DIM, width=1, inset=0):
    x0, y0, x1, y1 = x + inset, y + inset, x + w - inset, y + h - inset
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        cv.line(cx, cy, cx + sx * arm, cy, color, width)
        cv.line(cx, cy, cx, cy + sy * arm, color, width)


def ruler(cv, x1, x2, y, color=LINE, tick_color=DIM, step=12, tick=3, major=5):
    hline(cv, x1, x2, y, color, 1)
    i = 0
    x = x1
    while x <= x2:
        h = tick + 2 if i % major == 0 else tick
        vline(cv, x, y, y + h, tick_color, 1)
        x += step
        i += 1


def corner_marks(cv, x, y, w, h, arm=7, color=LINE, width=1):
    bracket(cv, x, y, w, h, arm=arm, color=color, width=width)


def fnv(s):
    h = 2166136261
    for b in s.encode():
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def barcode(cv, x, y, w, h, seed, color=DIM, gap=1):
    rnd = random.Random(fnv(seed))
    cx = x
    while cx < x + w:
        bw = rnd.choice([1, 1, 2, 2, 3])
        bw = min(bw, x + w - cx)
        cv.rect(cx, y, bw, h, fill=color)
        cx += bw + gap


def perimeter_point(x, y, w, h, u):
    """Point at fraction u (0..1) clockwise around a rect from top-left."""
    u = u % 1.0
    total = 2 * (w + h)
    d = u * total
    if d <= w:
        return x + d, y, 0
    d -= w
    if d <= h:
        return x + w, y + d, 1
    d -= h
    if d <= w:
        return x + w - d, y + h, 2
    d -= w
    return x, y + h - d, 3


def ignite(cv, x, y, w, h, progress, color=ACCENT, width=1):
    """Sweep the perimeter clockwise, drawing the travelled part plus a head."""
    if progress <= 0:
        return
    progress = clamp(progress)
    perim = 2 * (w + h)
    steps = max(2, int(progress * perim / 3))
    prev = perimeter_point(x, y, w, h, 0)[:2]
    for i in range(1, steps + 1):
        u = progress * i / steps
        p = perimeter_point(x, y, w, h, u)[:2]
        cv.line(prev[0], prev[1], p[0], p[1], color, width)
        prev = p
    hx, hy = prev
    cv.rect(hx - 1.5, hy - 1.5, 3, 3, fill=blend(color, FG, 0.45))


# ------------------------------------------------ dot-matrix wordmark ----
# Ported verbatim from volinit src/gfx/font.rs (5x7 face).
GLYPHS = {
    "A": [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "B": ["#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "],
    "C": [" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"],
    "D": ["#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "],
    "E": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
    "F": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "],
    "G": [" ####", "#    ", "#    ", "#  ##", "#   #", "#   #", " ####"],
    "H": ["#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "I": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"],
    "J": ["  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "],
    "K": ["#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"],
    "L": ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
    "M": ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
    "N": ["#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"],
    "O": [" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "P": ["#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "],
    "Q": [" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"],
    "R": ["#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"],
    "S": [" ####", "#    ", "#    ", "#    ", " ### ", "    #", "#### "],
    "T": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "],
    "U": ["#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "V": ["#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "],
    "W": ["#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"],
    "X": ["#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"],
    "Y": ["#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "],
    "Z": ["#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"],
    "0": [" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "],
    "1": ["  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    "2": [" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"],
    "3": ["#####", "   # ", "  #  ", "   # ", "    #", "#   #", " ### "],
    "4": ["   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "],
    "5": ["#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "],
    "6": ["  ## ", " #   ", "#    ", "#### ", "#   #", "#   #", " ### "],
    "7": ["#####", "    #", "   # ", "  #  ", " #   ", " #   ", " #   "],
    "8": [" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "],
    "9": [" ### ", "#   #", "#   #", " ####", "    #", "   # ", " ##  "],
    "/": ["    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "],
    ".": ["     ", "     ", "     ", "     ", "     ", " ##  ", " ##  "],
    "-": ["     ", "     ", "     ", "#####", "     ", "     ", "     "],
    ":": ["     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", "     "],
    ">": ["#    ", " #   ", "  #  ", "   # ", "  #  ", " #   ", "#    "],
    "_": ["     ", "     ", "     ", "     ", "     ", "     ", "#####"],
    "+": ["     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "],
    "%": ["##   ", "##  #", "   # ", "  #  ", " #   ", "#  ##", "   ##"],
    " ": ["     "] * 7,
}


def bitmap(text):
    rows = [[] for _ in range(7)]
    for i, c in enumerate(text.upper()):
        g = GLYPHS.get(c, ["     "] * 7)
        for r in range(7):
            if i > 0:
                rows[r].append(False)
            rows[r].extend(ch == "#" for ch in g[r] if ch in "# ")
    return rows


def draw_bitmap(cv, x, y, text, s=2, color=FG):
    bm = bitmap(text)
    for r, row in enumerate(bm):
        for c, on in enumerate(row):
            if on:
                cv.rect(x + c * s, y + r * s, s, s, fill=color)


# ----------------------------------------------------- wireframe meshes ----
class Mesh:
    def __init__(self, verts, edges):
        self.v = np.asarray(verts, dtype=np.float64)
        self.e = np.asarray(edges, dtype=np.int32).reshape(-1, 2)


def _normalize(verts, edges):
    if len(verts) == 0:
        return Mesh(np.zeros((0, 3)), [])
    v = np.asarray(verts, dtype=np.float64)
    mn = v.min(axis=0)
    mx = v.max(axis=0)
    v = v - (mn + mx) / 2
    r = float(np.max(np.linalg.norm(v, axis=1)))
    if r > 0:
        v = v / r
    return Mesh(v, edges)


def _closed(n, fn):
    return [fn(2 * math.pi * j / n) for j in range(n)]


def shape_globe():
    SEG = 48
    verts, edges = [], []
    for i in range(7):
        lat = -math.pi / 2 + math.pi * (i + 1) / 8.0
        r, y = math.cos(lat), math.sin(lat)
        pts = [(r * math.cos(2 * math.pi * j / SEG), y, r * math.sin(2 * math.pi * j / SEG)) for j in range(SEG)]
        base = len(verts)
        verts.extend(pts)
        edges.extend((base + j, base + (j + 1) % SEG) for j in range(SEG))
    for k in range(12):
        lon = 2 * math.pi * k / 12.0
        cl, sl = math.cos(lon), math.sin(lon)
        pts = [(math.cos(2 * math.pi * j / SEG) * cl, math.sin(2 * math.pi * j / SEG), math.cos(2 * math.pi * j / SEG) * sl) for j in range(SEG)]
        base = len(verts)
        verts.extend(pts)
        edges.extend((base + j, base + (j + 1) % SEG) for j in range(SEG))
    tilt = math.radians(23.0)
    ct, st = math.cos(tilt), math.sin(tilt)
    pts = [(1.25 * math.cos(2 * math.pi * j / SEG), 1.25 * math.sin(2 * math.pi * j / SEG) * ct, 1.25 * math.sin(2 * math.pi * j / SEG) * st) for j in range(SEG)]
    base = len(verts)
    verts.extend(pts)
    edges.extend((base + j, base + (j + 1) % SEG) for j in range(SEG))
    return _normalize(verts, edges)


def shape_torus():
    R, RR = 1.0, 0.38
    verts, edges = [], []

    def add_loop(pts):
        base = len(verts)
        n = len(pts)
        verts.extend(pts)
        edges.extend((base + j, base + (j + 1) % n) for j in range(n))

    for i in range(24):
        u = 2 * math.pi * i / 24.0
        cu, su = math.cos(u), math.sin(u)
        pts = []
        for j in range(24):
            v = 2 * math.pi * j / 24.0
            rad = R + RR * math.cos(v)
            pts.append((rad * cu, RR * math.sin(v), rad * su))
        add_loop(pts)
    for k in range(8):
        v = 2 * math.pi * k / 8.0
        rad = R + RR * math.cos(v)
        y = RR * math.sin(v)
        pts = []
        for j in range(36):
            u = 2 * math.pi * j / 36.0
            pts.append((rad * math.cos(u), y, rad * math.sin(u)))
        add_loop(pts)
    return _normalize(verts, edges)


def shape_nested_cubes():
    scales = [1.0, 0.66, 0.33]
    CUBE_EDGES = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    verts, edges, layers = [], [], []
    for s in scales:
        h = s * 0.5
        corners = [(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h), (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)]
        idx = list(range(len(verts), len(verts) + 8))
        verts.extend(corners)
        edges.extend((idx[a], idx[b]) for a, b in CUBE_EDGES)
        layers.append(idx)
    for w in range(len(layers) - 1):
        for k in range(8):
            edges.append((layers[w][k], layers[w + 1][k]))
    h = 0.5
    step = 2 * h / 3.0
    for face in range(6):
        grid = [[0] * 4 for _ in range(4)]
        for j in range(4):
            for k in range(4):
                u, v = -h + j * step, -h + k * step
                p = {
                    0: (h, u, v), 1: (-h, u, v), 2: (u, h, v),
                    3: (u, -h, v), 4: (u, v, h), 5: (u, v, -h),
                }[face]
                grid[j][k] = len(verts)
                verts.append(p)
        for j in range(4):
            for k in range(3):
                edges.append((grid[j][k], grid[j][k + 1]))
                edges.append((grid[k][j], grid[k + 1][j]))
    return _normalize(verts, edges)


def shape_icosphere():
    t = (1 + math.sqrt(5)) / 2
    verts = [
        (-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
        (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
        (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1),
    ]
    varr = np.array(verts, dtype=float)
    varr /= np.linalg.norm(varr, axis=1, keepdims=True)
    verts = [tuple(p) for p in varr]
    faces = [
        [0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11],
        [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
        [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
        [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1],
    ]
    cache = {}

    def mid(a, b):
        key = (a, b) if a < b else (b, a)
        if key in cache:
            return cache[key]
        p = np.array(verts[a])
        q = np.array(verts[b])
        w = (p + q) / 2
        w /= np.linalg.norm(w)
        idx = len(verts)
        verts.append(tuple(w))
        cache[key] = idx
        return idx

    nxt = []
    for a, b, c in faces:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        nxt.extend([[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]])
    edges = []
    for a, b, c in nxt:
        edges.extend([(a, b), (b, c), (c, a)])
    return _normalize(verts, edges)


def shape_hyperboloid():
    SEG = 48
    verts, edges = [], []
    top, bot, waist = [], [], []
    for j in range(SEG):
        t = 2 * math.pi * j / SEG
        top.append(len(verts)); verts.append((math.cos(t), 1.0, math.sin(t)))
    for j in range(SEG):
        t = 2 * math.pi * j / SEG
        bot.append(len(verts)); verts.append((math.cos(t), -1.0, math.sin(t)))
    for j in range(SEG):
        t = 2 * math.pi * j / SEG
        waist.append(len(verts)); verts.append((0.45 * math.cos(t), 0.0, 0.45 * math.sin(t)))
    for j in range(SEG):
        edges.append((top[j], top[(j + 1) % SEG]))
        edges.append((bot[j], bot[(j + 1) % SEG]))
        edges.append((waist[j], waist[(j + 1) % SEG]))
    for i in range(0, SEG, 3):
        edges.append((top[i], bot[(i + 16) % SEG]))
        edges.append((top[i], bot[(i + SEG - 16) % SEG]))
    return _normalize(verts, edges)


def shape_hex_lattice():
    h = 0.6
    verts, edges = [], []
    tc = len(verts); verts.append((0, h, 0))
    bc = len(verts); verts.append((0, -h, 0))

    def ring(y, r):
        out = []
        for j in range(6):
            t = 2 * math.pi * j / 6.0
            out.append(len(verts))
            verts.append((r * math.cos(t), y, r * math.sin(t)))
        return out

    ot, ob, it, ib = ring(h, 1.0), ring(-h, 1.0), ring(h, 0.5), ring(-h, 0.5)
    for j in range(6):
        k = (j + 1) % 6
        edges += [
            (ot[j], ot[k]), (ob[j], ob[k]), (it[j], it[k]), (ib[j], ib[k]),
            (ot[j], ob[j]), (it[j], ib[j]),
            (tc, ot[j]), (tc, it[j]), (bc, ob[j]), (bc, ib[j]),
        ]
    return _normalize(verts, edges)


SHAPES = {
    "globe": shape_globe(),
    "torus": shape_torus(),
    "nested_cubes": shape_nested_cubes(),
    "icosphere": shape_icosphere(),
    "hyperboloid": shape_hyperboloid(),
    "hex_lattice": shape_hex_lattice(),
}


def _rot(v, yaw, pitch):
    sy, cy = math.sin(yaw), math.cos(yaw)
    sp, cp = math.sin(pitch), math.cos(pitch)
    x = v[:, 0] * cy + v[:, 2] * sy
    z = -v[:, 0] * sy + v[:, 2] * cy
    y = v[:, 1] * cp - z * sp
    z = v[:, 1] * sp + z * cp
    return x, y, z


def project_mesh(mesh, cx, cy, radius, yaw, pitch, dist=5.0):
    x, y, z = _rot(mesh.v, yaw, pitch)
    f = dist / (dist + z)
    near = np.clip(1.0 - (z + 1.0) / 2.0, 0.0, 1.0)
    b = 0.07 + 0.93 * near ** 1.8
    return cx + x * radius * f, cy - y * radius * f, b


def draw_mesh(cv, mesh, cx, cy, radius, yaw, pitch, gain=1.0, tint=None, width=1.0):
    if gain <= 0.005:
        return
    px, py, b = project_mesh(mesh, cx, cy, radius, yaw, pitch)
    col_fn = (lambda bb: tint_wire(bb, tint)) if tint else wire_color
    for a0, a1 in mesh.e:
        bb = 0.5 * (b[a0] + b[a1]) * gain
        cv.line(px[a0], py[a0], px[a1], py[a1], col_fn(bb), width)
