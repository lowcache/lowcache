#!/usr/bin/env python3
"""Build the animated LOWCACHE admin-panel profile assets (assets/hud/*.gif).

    nix-shell -p 'python3.withPackages(p:[p.pillow p.numpy p.fonttools p.brotli])' \
      --run 'python3 scripts/build_hud.py'

Visual language and motion are ported from volinit (the volnix terminal admin
panel) and re-skinned to the blueprint palette: deep paper ground, ink-white
text, blueprint-blue accent, pink redline highlights, 5x7 dot-matrix wordmark,
wireframe meshes, barcodes, thin HUD frames.

GitHub strips SMIL/CSS animation from <img>-embedded SVGs, so every animated
panel ships as a GIF. Content is read from assets/stats.json and the same
repository facts as scripts/build_sheets.py.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hud_core import (  # noqa: E402
    ACCENT, BG, DIM, ERROR, FG, LINE, MID, ON_ACCENT, ROOT, SHAPES, SURFACE,
    Canvas, barcode, blend, bracket, clamp, corner_marks, dashed, draw_bitmap,
    draw_mesh, ease_in, ease_io, ease_out, frame, frame2, hline, ignite,
    line_height, perimeter_point, phase, ruler, text_width, typed, vline,
    wire_color,
)

OUT = ROOT / "assets" / "hud"
W = 880
L = 24
R = W - 24
REV = "2026-12-17"

STATS = json.loads((ROOT / "assets" / "stats.json").read_text(encoding="utf-8"))
LANGS = STATS["languages"]

REPOS = [
    ("LC-101", "volnixos", "NixOS workstation — tmpfs root, impermanence, secure boot", "nix", "globe"),
    ("LC-102", "mcp-box", "Isolated Linux containers built for MCP servers", "shell", "nested_cubes"),
    ("LC-103", "memd", "Project memory for coding agents", "python", "icosphere"),
    ("LC-104", "rubberbandbox", "Applied physics within an Agent Security Sandbox.", "python", "hyperboloid"),
    ("LC-105", "noctalia-claude-plugin", "Claude Code plugin for the Noctalia desktop shell", "ts", "torus"),
]

LINKS = [
    ("MAIN", "lowcache.co"),
    ("BLOG", "volatilecache.tech"),
    ("WIKI", "wiki.volatilecache.tech"),
    ("APPS", "volatilecache.app"),
    ("CODE", "github.com/lowcache"),
    ("TIPS", "buymeacoffee.com/lowcache"),
]

TOOLING_NOTE = (
    "Generative AI is in the loop here and I don't pretend otherwise. I hold the "
    "judgement; it holds the work. Nothing ships that I can't explain line by line — "
    "which is why the reasoning is committed alongside the code."
)

GENERAL_NOTES = (
    "Self-taught. Fifteen-plus years on Linux, currently freelance. The assembly "
    "below is drawn as the machine actually runs: a NixOS workstation whose root "
    "filesystem lives in RAM and is destroyed on every boot. Everything durable is "
    "mapped by name; everything else is re-derived from a flake — including the "
    "tooling I build for agents."
)

LAYERS = [
    # document order (top of stack first): number, name, category, note, world y
    ("01", "Agents", "TOOLING", "Isolated containers for MCP servers; project memory that outlives context.", 1.10),
    ("02", "Nix", "DECLARATIVE", "Flakes, derivations, home-manager. The tree rebuilds from one command.", 0.55),
    ("03", "tmpfs root", "VOLATILE ROOT", "The root filesystem lives in RAM and is destroyed on every boot.", 0.00),
    ("04", "/persist", "DURABLE STATE", "The only writes that survive a reboot. Mapped here by name.", -0.55),
    ("05", "Hardware", "CHASSIS", "ASUS TUF A16 — AMD iGPU + NVIDIA RTX 4050, switched per workload.", -1.10),
]


def wrap(s, width_px, size=12, weight=400, tracking=0.0):
    """Greedy word wrap against measured text width."""
    words = s.split(" ")
    lines, cur = [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, size, weight, tracking) <= width_px or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------- shared chrome ----
def header(cv, breadcrumb, pos, sheet, right1=None, right2=None):
    draw_bitmap(cv, L, 12, "LOWCACHE", s=2, color=FG)
    bw = 47 * 2
    cv.text(L + bw + 9, 16, "// ADMIN.PANEL", size=10.5, weight=700, color=MID, tracking=1.7)
    right1 = right1 or "lowcache · freelance · available"
    right2 = right2 or f"{sheet} · rev {REV} · units nominal"
    cv.text(R, 12, right1, size=10, weight=400, color=MID, tracking=0.4, anchor="r")
    cv.text(R, 26, right2, size=9.5, weight=400, color=DIM, tracking=0.4, anchor="r")
    ruler(cv, L, R, 44, color=LINE, tick_color=DIM, step=12, tick=3, major=5)
    # breadcrumb + position
    cv.text(L, 54, breadcrumb, size=11, weight=700, color=MID, tracking=1.8)
    cv.text(R, 54, pos, size=10.5, weight=400, color=DIM, tracking=0.8, anchor="r")


def key_glyph(cv, x, y, key, size=10.5):
    if key == "< >":
        w = cv.text(x, y, "[", size=size, weight=700, color=FG)
        cx = x + w + 2
        cy = y + 8
        cv.line(cx + 7, cy, cx, cy, FG, 1.4)
        cv.line(cx, cy, cx + 3, cy - 3, FG, 1.4)
        cv.line(cx, cy, cx + 3, cy + 3, FG, 1.4)
        cx += 11
        cv.line(cx, cy, cx + 7, cy, FG, 1.4)
        cv.line(cx + 7, cy, cx + 4, cy - 3, FG, 1.4)
        cv.line(cx + 7, cy, cx + 4, cy + 3, FG, 1.4)
        cx += 9
        w2 = cv.text(cx, y, "]", size=size, weight=700, color=FG)
        return cx + w2 - x
    return cv.text(x, y, f"[{key}]", size=size, weight=700, color=FG, tracking=0.8)


def footer(cv, H, hints=None, tag="LOWCACHE 0.4.0"):
    y = H - 46
    hline(cv, L, R, y, LINE, 1)
    hints = hints or [("< >", "SELECT"), ("ENTER", "ENGAGE"), ("UP", "BACK"), ("ESC", "ABORT -> SHELL")]
    x = L
    yt = y + 12
    for key, label in hints:
        tw = key_glyph(cv, x, yt, key)
        x += tw + 7
        tw = cv.text(x, yt, label, size=10.5, weight=400, color=DIM, tracking=0.8)
        x += tw + 24
    t = text_width(tag, 9.5, 400, 0.8)
    cv.text(R - t, yt + 0.5, tag, size=9.5, weight=400, color=DIM, tracking=0.8)
    barcode(cv, R - t - 14 - 46, yt + 2, 46, 7, "lowcache", color=DIM)


def micro(cv, x, y, s, size=9.5, color=DIM, tracking=1.8, anchor="l", weight=400):
    cv.text(x, y, s, size=size, weight=weight, color=color, tracking=tracking, anchor=anchor)


def cursor_block(cv, x, y, color=ACCENT, size=12):
    blink = int(y * 0)  # placeholder to keep signature simple
    cv.rect(x, y + 1, max(6, size * 0.55), size * 1.05, fill=color)


# ----------------------------------------------------------- 00 loader ----
BOOT_H = 380
BOOT_T = 5.4


def scene_boot(t, T=BOOT_T):
    cv = Canvas(W, BOOT_H)
    # corner registration
    bracket(cv, 20, 20, W - 40, BOOT_H - 40, arm=10, color=blend(BG, LINE, 0.9), width=1)
    micro(cv, 36, 28, "LOWCACHE // ADMIN", size=9, color=DIM, tracking=2.4)
    micro(cv, W - 36, 28, f"VOLNIX 7.3.1 · REV {REV}", size=9, color=DIM, tracking=1.8, anchor="r")
    micro(cv, 36, BOOT_H - 36, "BOOT SEQUENCE", size=9, color=DIM, tracking=2.4)
    micro(cv, W - 36, BOOT_H - 36, "SHEET ADM-00 / 06", size=9, color=DIM, tracking=1.8, anchor="r")

    logo = "LOWCACHE"
    bm = metrics = None
    rows = []  # built via core helper
    from hud_core import bitmap
    bm = bitmap(logo)
    cols = len(bm[0])
    rows = len(bm)
    s = 15
    x0 = (W - cols * s) / 2.0
    y0 = 150.0

    # noise field / reveal / death
    death_start, death_span = 4.25, 0.90
    glint_a, glint_b = 2.45, 3.45
    for c in range(cols):
        for r in range(rows):
            if not bm[r][c]:
                continue
            seed = (c * 37 + r * 71 + c * r * 13) % 97
            x_frac = (c + 0.5) / cols
            age = t - 0.78 * x_frac - 0.0015 * seed
            death_t = death_start + death_span * x_frac + 0.0012 * seed
            bx = x0 + c * s
            by = y0 + r * s

            if age < 0 or t >= death_t:
                # sparse dim speckle waiting to be lit (or dissolved back into)
                tw = 0.5 + 0.5 * math.sin(2 * math.pi * (t / T * 3.0) + seed)
                if seed % 3 == 0:
                    continue
                if seed % 7 == 0:
                    col = blend(BG, ERROR, 0.24 + 0.34 * tw)
                else:
                    col = blend(BG, DIM, 0.22 + 0.30 * tw)
                if seed % 4 == 0:
                    cv.line(bx + 3, by + 2, bx + s - 4, by + s - 3, col, 1)
                else:
                    sz = 2 + seed % 2
                    ox = 2 + (seed * 5) % (s - sz - 4)
                    oy = 2 + (seed * 7) % (s - sz - 4)
                    cv.rect(bx + ox, by + oy, sz, sz, fill=col)
                continue

            base = blend(FG, ACCENT, r / (rows - 1))
            if age < 0.15:
                col = blend(ACCENT, FG, age / 0.15)
            else:
                col = blend(FG, base, ease_out((age - 0.15) / 0.42))
            # specular glint sweep during hold
            if glint_a <= t <= glint_b:
                sweep = (t - glint_a) / (glint_b - glint_a)
                d = x_frac - sweep
                g = math.exp(-(d / 0.07) ** 2)
                gp = math.exp(-((d + 0.11) / 0.045) ** 2)
                col = blend(col, FG, 0.62 * g)
                col = blend(col, ERROR, 0.42 * gp)
            if glint_b < t:
                # flicker at the death edge
                if t >= death_t:
                    continue
            cv.rect(bx, by, s, s, fill=col)

    # tag line typing
    tag = "L O W C A C H E   /   A D M I N"
    n = int(round(len(tag) * ease_out((t - 0.45) / 0.7)))
    n = max(0, min(len(tag), n))
    ty = y0 - 34
    cv.text(W / 2, ty, tag[:n], size=11, weight=500, color=MID, tracking=0.8, anchor="c")
    if 0 < n < len(tag):
        cv.rect(W / 2 - 2, ty + 2, 7, 12, fill=MID)

    # prompt
    prompt = "[ PRESS ANY KEY ]"
    p_start = 1.25
    fade = 1.0 - phase(t, death_start, death_start + 0.55)
    if t > p_start and fade > 0.01:
        pulse = 0.62 + 0.38 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.8 * t))
        cv.text(W / 2, y0 + rows * s + 34, prompt, size=11.5, weight=700, color=blend(BG, ERROR, pulse * fade), tracking=2.2, anchor="c")
        # blinking cursor beside the prompt
        if int(t * 2.0) % 2 == 0:
            pw = text_width(prompt, 11.5, 700, 2.2)
            cv.rect(W / 2 + pw / 2 + 8, y0 + rows * s + 35, 8, 13, fill=blend(BG, FG, 0.9 * fade))
    return cv


# ------------------------------------------------------------- 01 root ----
ROOT_H = 480
ROOT_T = 10.0
ROOT_CYC = 2.5
ROOT_HOLD = 2.12
ROOT_TRANS = 0.38

ROOT_TILES = [
    ("IDENTITY", "globe", "lowcache — self-taught · 15+ yrs on Linux · freelance",
     "a+ linux+ · available for work · accepting offers"),
    ("REPOS", "nested_cubes", "five source repos — volnixos · mcp-box · memd · rubberbandbox · noctalia-claude-plugin",
     "nixos workstation · containers · agent memory · security sandbox · desktop shell"),
    ("SURVEY", "icosphere",
     f"{STATS['repos']} source repos · {STATS['stars']} stars · {len(LANGS)} languages · on GitHub since {STATS['since']}",
     " · ".join(f"{l['name'].lower()} {l['pct']:.1f}%" for l in LANGS)),
    ("LINKS", "hyperboloid", "lowcache.co · volatilecache.tech · wiki.volatilecache.tech",
     "volatilecache.app · github.com/lowcache · buymeacoffee.com/lowcache"),
]


def root_sel(t):
    k = int(t // ROOT_CYC) % len(ROOT_TILES)
    frac = t - (t // ROOT_CYC) * ROOT_CYC
    if frac < ROOT_HOLD:
        return k, 0.0, frac
    f = ease_io((frac - ROOT_HOLD) / ROOT_TRANS)
    return k, f, frac - ROOT_HOLD


def scene_root(t, T=ROOT_T):
    cv = Canvas(W, ROOT_H)
    cur, f, since = root_sel(t)
    nxt = (cur + 1) % len(ROOT_TILES)
    weights = [0.0] * len(ROOT_TILES)
    weights[cur] += 1.0 - f
    weights[nxt] += f

    header(cv, "ROOT", f"{nxt + 1 if f > 0.5 else cur + 1:02d} / {len(ROOT_TILES):02d}", "ADM-01")

    gap = 16
    tw = (R - L - gap * (len(ROOT_TILES) - 1)) / len(ROOT_TILES)
    y0, th = 116, 228
    frac = t - (t // ROOT_CYC) * ROOT_CYC
    arrival = frac  # seconds since the newly-arrived tile became selected

    for i, (label, shape, _, _) in enumerate(ROOT_TILES):
        w = weights[i]
        x = L + i * (tw + gap)
        selected = w > 0.5

        # faint interior lift on the selected tile
        if w > 0.01:
            cv.rect(x, y0, tw, th, fill=blend(BG, SURFACE, 0.42 * w))
        # frames
        fc = blend(LINE, ACCENT, w)
        frame2(cv, x, y0, tw, th, color=fc, inset=4, width=1) if w > 0.5 else frame(cv, x, y0, tw, th, color=fc, width=1)
        if w > 0.02 and w < 0.5:
            frame(cv, x + 4, y0 + 4, tw - 8, th - 8, color=blend(BG, ACCENT, w * 0.5), width=1)

        # ignite sweep when the arriving tile takes over
        if i == cur and frac < 0.36:
            ignite(cv, x, y0, tw, th, ease_out(frac / 0.36), color=ACCENT, width=1)

        # index chip above top-left corner
        idx = f"{i + 1:02d}"
        if selected:
            cv.chip(x + 10, y0 - 16, idx, size=10, weight=700, tracking=1.2, bg=ACCENT, fg=ON_ACCENT, padx=4)
        else:
            cv.text(x + 10, y0 - 15, idx, size=10, weight=700, color=blend(DIM, LINE, 0.35), tracking=1.2)

        # wireframe
        pulse = 0.03 * math.sin(2 * math.pi * (t / T * 3.0) + i * 1.7)
        gain = 0.22 + 0.98 * w + pulse
        radius = 66 * (0.82 + 0.18 * w)
        yaw = 2 * math.pi * (t / T) + i * 0.9 + 0.15 * w
        pitch = 0.42 + 0.06 * math.sin(2 * math.pi * (t / T * 2.0) + i) + 0.05 * w
        draw_mesh(cv, SHAPES[shape], x + tw / 2, y0 + th / 2 - 3, radius, yaw, pitch, gain=gain, width=1)
        # little barcode in the tile's lower-left
        barcode(cv, x + 14, y0 + th - 24, 54, 7, f"tile-{i}", color=blend(LINE, DIM, 0.35 + 0.65 * w))
        # tiny coordinate ticks in lower-right
        micro(cv, x + tw - 14, y0 + th - 27, f"{i + 1:02d}/{len(ROOT_TILES):02d}", size=8.5,
              color=blend(BG, DIM, 0.35 + 0.45 * w), tracking=1.2, anchor="r")

        # label under tile
        lc = blend(blend(DIM, LINE, 0.2), FG, w)
        # marker triangle
        mx, my = x + 3, y0 + th + 20
        tri_col = blend(BG, ACCENT, w)
        if w > 0.01:
            cv.poly([(mx, my - 4), (mx + 7, my), (mx, my + 4)], fill=tri_col)
        cv.text(x + 14, y0 + th + 12, label, size=11.5, weight=700, color=lc, tracking=2.2)

    # detail block for the current selection
    _, _, main, sub = ROOT_TILES[nxt if f > 0.5 else cur]
    main = typed(main, frac - 0.04, 0.48)
    sub = typed(sub, frac - 0.22, 0.48)
    mx, my = L + 2, 384
    cv.poly([(mx, my + 1), (mx + 8, my + 7), (mx, my + 13)], fill=ACCENT)
    mw = cv.text(L + 18, 378, main, size=12, weight=500, color=FG, tracking=0.3)
    if int(t * 2.2) % 2 == 0:
        cv.rect(L + 18 + mw + 4, 379, 8, 14, fill=ERROR)
    cv.text(L + 18, 400, sub, size=10.5, weight=400, color=DIM, tracking=0.5)

    footer(cv, ROOT_H, hints=[("< >", "SELECT"), ("ENTER", "ENGAGE"), ("UP", "BACK"), ("ESC", "ABORT -> SHELL")])
    return cv


# --------------------------------------------------------- 02 identity ----
ID_H = 650
ID_T = 9.0
ID_CYC = 1.8
ID_HOLD = 1.46
ID_TRANS = 0.34


def id_sel(t):
    k = int(t // ID_CYC) % len(LAYERS)
    frac = t - (t // ID_CYC) * ID_CYC
    if frac < ID_HOLD:
        return k, 0.0, frac
    return k, ease_io((frac - ID_HOLD) / ID_TRANS), frac - ID_HOLD


def _rot1(p, yaw, pitch):
    sy, cy = math.sin(yaw), math.cos(yaw)
    sp, cp = math.sin(pitch), math.cos(pitch)
    x, y, z = p
    x1 = x * cy + z * sy
    z1 = -x * sy + z * cy
    y1 = y * cp - z1 * sp
    z2 = y * sp + z1 * cp
    return x1, y1, z2


def _proj1(p, cx, cy, radius, yaw, pitch, dist=5.0):
    x, y, z = _rot1(p, yaw, pitch)
    f = dist / (dist + z)
    near = clamp(1.0 - (z + 1.0) / 2.0)
    b = 0.07 + 0.93 * near ** 1.8
    return cx + x * radius * f, cy - y * radius * f, b


def slab_geometry(wx, wz, th, sub_x=4, sub_z=3):
    """Box wireframe with a top-face grid. Local origin at slab centre."""
    pts = []
    def add(p):
        pts.append(p)
        return len(pts) - 1
    # 0..3 top, 4..7 bottom
    top = [add((-wx, th / 2, -wz)), add((wx, th / 2, -wz)), add((wx, th / 2, wz)), add((-wx, th / 2, wz))]
    bot = [add((-wx, -th / 2, -wz)), add((wx, -th / 2, -wz)), add((wx, -th / 2, wz)), add((-wx, -th / 2, wz))]
    edges = []
    for k in range(4):
        edges.append((top[k], top[(k + 1) % 4]))
        edges.append((bot[k], bot[(k + 1) % 4]))
        edges.append((top[k], bot[k]))
    grid = []
    for j in range(1, sub_x):
        x = -wx + 2 * wx * j / sub_x
        a = add((x, th / 2, -wz)); b = add((x, th / 2, wz))
        edges.append((a, b)); grid.append((a, b))
    for k in range(1, sub_z):
        z = -wz + 2 * wz * k / sub_z
        a = add((-wx, th / 2, z)); b = add((wx, th / 2, z))
        edges.append((a, b)); grid.append((a, b))
    return pts, edges, top, grid


def scene_identity(t, T=ID_T):
    cv = Canvas(W, ID_H)
    cur, f, _ = id_sel(t)
    nxt = (cur + 1) % len(LAYERS)
    weights = [0.0] * len(LAYERS)
    weights[cur] += 1.0 - f
    weights[nxt] += f
    frac = t - (t // ID_CYC) * ID_CYC

    header(cv, "ROOT / IDENTITY", "01 / 04", "ADM-02")

    # top identity block
    cv.text(L, 82, "IDENTITY", size=10, weight=700, color=ACCENT, tracking=2.4)
    hline(cv, L + 86, R, 88, LINE, 1)
    cv.text(L - 2, 98, "LOWCACHE", size=46, weight=700, color=FG, tracking=1.6)
    cv.text(L, 156, "SELF-TAUGHT  ·  15+ YRS LINUX  ·  FREELANCE", size=11, weight=500, color=MID, tracking=2.0)

    ident = [("HANDLE", "lowcache"), ("SPONSOR", "accepting offers"),
             ("STATUS", "freelance · available"), ("CERTS", "a+ linux+")]
    vline(cv, 560, 96, 178, LINE, 1)
    for i, (k, v) in enumerate(ident):
        yy = 98 + i * 21
        cv.text(580, yy, k, size=9, weight=500, color=DIM, tracking=1.7)
        cv.text(676, yy - 1.5, v, size=11.5, weight=500, color=FG if i == 2 else MID, tracking=0.2)

    # general notes
    cv.text(L, 196, "GENERAL NOTES", size=9.5, weight=700, color=MID, tracking=2.0)
    hline(cv, L + 128, R, 202, LINE, 1)
    notes = wrap(GENERAL_NOTES, R - L, 12, 400, 0.2)
    for i, ln in enumerate(notes):
        cv.text(L, 214 + i * 18, ln, size=12, weight=400, color=MID, tracking=0.2)

    # viewport
    vx, vy, vw, vh = L, 288, 428, 296
    cv.rect(vx, vy, vw, vh, fill=blend(BG, SURFACE, 0.16))
    frame(cv, vx, vy, vw, vh, LINE, 1)
    bracket(cv, vx, vy, vw, vh, arm=9, color=LINE, inset=7)

    # scanning hairline in the viewport
    scan_y = vy + 30 + (vh - 58) * ((t / T * 2.0) % 1.0)
    hline(cv, vx + 14, vx + vw - 14, scan_y, blend(BG, DIM, 0.18), 1)

    yaw = 0.62 + 0.38 * math.sin(2 * math.pi * t / T)
    pitch = 0.52 + 0.05 * math.sin(4 * math.pi * t / T)
    cx, cy, radius = vx + 186, vy + vh / 2 + 8, 98
    lift = 0.05

    # Z axis ticks on the left of the viewport
    zx = vx + 28
    vline(cv, zx, vy + 42, vy + vh - 42, blend(BG, LINE, 0.9), 1)
    for k in range(9):
        yy = vy + 42 + (vh - 84) * k / 8
        cv.line(zx, yy, zx + (5 if k % 2 == 0 else 3), yy, blend(BG, DIM, 0.45), 1)

    # datum line through the volatile slab (index 2)
    wx, wz, th = 0.80, 0.36, 0.075
    vol_y = LAYERS[2][4]
    vw_vol = weights[2]
    _, datum_y, _ = _proj1((0, vol_y + lift * vw_vol, 0), cx, cy, radius, yaw, pitch)
    pulse = 0.55 + 0.25 * math.sin(4 * math.pi * t / T)
    dashed(cv, vx + 14, datum_y, vx + vw - 14, datum_y, blend(BG, ERROR, pulse), dash=5, gap=4, width=1,
           phase_off=(t / T) * 18.0)

    # draw slabs bottom -> top
    order = sorted(range(len(LAYERS)), key=lambda i: LAYERS[i][4])
    for i in order:
        w = weights[i]
        wy = LAYERS[i][4] + lift * w
        sc = 1.0 + 0.035 * w
        pts, edges, top_idx, grid = slab_geometry(wx * sc, wz * sc, th)
        is_vol = i == 2
        tint = ERROR if is_vol else FG
        pp = [_proj1((px, py + wy, pz), cx, cy, radius, yaw, pitch) for px, py, pz in pts]
        face = [(pp[k][0], pp[k][1]) for k in top_idx]
        if is_vol:
            fill = blend(BG, ERROR, 0.10 + 0.10 * w)
        else:
            fill = blend(blend(BG, SURFACE, 0.55), ACCENT, 0.16 * w)
        cv.poly(face, fill=fill)
        gain = 0.44 + 0.86 * w
        for a, b in edges:
            bb = 0.5 * (pp[a][2] + pp[b][2]) * gain
            col = blend(BG, tint, 0.08 + 0.92 * clamp(bb))
            cv.line(pp[a][0], pp[a][1], pp[b][0], pp[b][1], col, 1)
        if is_vol:
            for a, b in grid:
                bb = 0.5 * (pp[a][2] + pp[b][2]) * (0.22 + 0.58 * w)
                col = blend(BG, ERROR, 0.08 + 0.92 * clamp(bb))
                cv.line(pp[a][0], pp[a][1], pp[b][0], pp[b][1], col, 1)

    # leader lines + numbered markers
    marker_x = vx + vw - 30
    my0, mstep = 350, 48
    for i in range(len(LAYERS)):
        w = weights[i]
        wy = LAYERS[i][4] + lift * w
        sx, sy, _ = _proj1((wx * 1.06, wy, 0), cx, cy, radius, yaw, pitch)
        my = my0 + i * mstep
        lc = blend(LINE, ACCENT, w)
        dashed(cv, sx, sy, marker_x - 12, my, lc, dash=4, gap=3, width=1, phase_off=(t / T) * 14.0)
        cv.circle(sx, sy, 1.6, fill=blend(DIM, ACCENT, w))
        if w >= 0.5:
            cv.circle(marker_x, my, 10, fill=ACCENT)
            cv.text(marker_x, my - 7, f"{i + 1:02d}", size=9.5, weight=700, color=ON_ACCENT,
                    tracking=0.8, anchor="c")
        else:
            cv.circle(marker_x, my, 10, outline=blend(LINE, DIM, 0.55), width=1)
            cv.text(marker_x, my - 7, f"{i + 1:02d}", size=9.5, weight=500, color=DIM,
                    tracking=0.8, anchor="c")

    # viewport labels (over the drawing)
    cv.text(vx + 16, vy + 12, "ASSEMBLY — EXPLODED, NTS", size=9, weight=500, color=DIM, tracking=1.7)
    cv.text(vx + vw - 16, vy + 12, "Z / 05", size=9, weight=500, color=DIM, tracking=1.7, anchor="r")
    cv.text(vx + 16, vy + vh - 17, "VOLATILE ABOVE — RE-DERIVED EVERY BOOT", size=8.5, weight=500,
            color=blend(BG, ERROR, 0.82), tracking=1.3)

    # parts list (right)
    px0, px1 = 472, R
    cv.text(px0, 288, "PARTS LIST", size=9.5, weight=700, color=MID, tracking=2.0)
    hline(cv, px0 + 92, px1, 294, LINE, 1)
    row_y0, row_h = 306, 55
    for i, (num, name, cat, note, _) in enumerate(LAYERS):
        w = weights[i]
        yy = row_y0 + i * row_h
        if w > 0.01:
            cv.rect(px0, yy, px1 - px0, row_h - 2, fill=blend(BG, SURFACE, 0.48 * w))
            cv.rect(px0, yy, 2.5, row_h - 2, fill=blend(BG, ACCENT, w))
        hline(cv, px0, px1, yy + row_h - 1, blend(BG, LINE, 0.75), 1)
        # index marker
        if w >= 0.5:
            cv.circle(px0 + 16, yy + 18, 10, fill=ACCENT)
            cv.text(px0 + 16, yy + 11, num, size=9.5, weight=700, color=ON_ACCENT, tracking=0.4, anchor="c")
        else:
            cv.circle(px0 + 16, yy + 18, 10, outline=blend(LINE, DIM, 0.6), width=1)
            cv.text(px0 + 16, yy + 11, num, size=9.5, weight=500, color=DIM, tracking=0.4, anchor="c")
        nx = px0 + 36
        nw = cv.text(nx, yy + 4, name, size=14, weight=700, color=blend(MID, FG, 0.25 + 0.75 * w), tracking=0.3)
        cv.text(nx + nw + 10, yy + 8, cat, size=8.5, weight=500,
                color=blend(LINE, ACCENT, 0.15 + 0.85 * w), tracking=1.4)
        for j, ln in enumerate(wrap(note, px1 - nx - 6, 11, 400, 0.2)):
            cv.text(nx, yy + 23 + j * 13.5, ln, size=11, weight=400,
                    color=blend(DIM, MID, 0.25 + 0.75 * w), tracking=0.2)

    footer(cv, ID_H, hints=[("UP", "BACK"), ("ESC", "ABORT -> SHELL")])
    return cv


# ------------------------------------------------------------ 03 repos ----
RP_H = 560
RP_T = 9.0
RP_CYC = 1.8
RP_HOLD = 1.46
RP_TRANS = 0.34


def rp_sel(t):
    k = int(t // RP_CYC) % len(REPOS)
    frac = t - (t // RP_CYC) * RP_CYC
    if frac < RP_HOLD:
        return k, 0.0, frac
    return k, ease_io((frac - RP_HOLD) / RP_TRANS), frac - RP_HOLD


def scene_repos(t, T=RP_T):
    cv = Canvas(W, RP_H)
    cur, f, _ = rp_sel(t)
    nxt = (cur + 1) % len(REPOS)
    weights = [0.0] * len(REPOS)
    weights[cur] += 1.0 - f
    weights[nxt] += f
    frac = t - (t // RP_CYC) * RP_CYC
    active = nxt if f > 0.5 else cur

    header(cv, "ROOT / CODE / REPO", f"{active + 1:02d} / {len(REPOS):02d}", "ADM-03")

    # left viewport
    vx, vy, vw, vh = L, 96, 316, 328
    cv.rect(vx, vy, vw, vh, fill=blend(BG, SURFACE, 0.16))
    frame(cv, vx, vy, vw, vh, LINE, 1)
    bracket(cv, vx, vy, vw, vh, arm=9, color=LINE, inset=7)
    cv.text(vx + 16, vy + 12, "CODE / REPO", size=9, weight=500, color=DIM, tracking=1.7)
    code = REPOS[active][0]
    cv.text(vx + vw - 16, vy + 12, code, size=9.5, weight=700, color=ACCENT, tracking=1.5, anchor="r")

    cx, cy, radius = vx + vw / 2, vy + 150, 86
    for i, (_, name, _, _, shape) in enumerate(REPOS):
        w = weights[i]
        if w <= 0.01:
            continue
        yaw = 2 * math.pi * (t / T) + i * 0.8
        pitch = 0.42 + 0.06 * math.sin(4 * math.pi * t / T + i)
        gain = 0.25 + 0.98 * w
        r = radius * (0.84 + 0.16 * w)
        draw_mesh(cv, SHAPES[shape], cx, cy, r, yaw, pitch, gain=gain, width=1)
    # crosshair ticks around viewport center
    for dx, dy in ((1, 0), (0, 1)):
        cv.line(cx - 108 * dx, cy - 108 * dy, cx - 100 * dx, cy - 100 * dy, blend(BG, DIM, 0.35), 1)
        cv.line(cx + 108 * dx, cy + 108 * dy, cx + 100 * dx, cy + 100 * dy, blend(BG, DIM, 0.35), 1)

    # selected repo caption inside the viewport
    _, sel_name, sel_desc, sel_stack, _ = REPOS[active]
    cv.text(vx + 16, vy + vh - 62, sel_name, size=15.5, weight=700, color=FG, tracking=0.4)
    cv.text(vx + 16, vy + vh - 38, f"PRIMARY STACK  {sel_stack.upper()}", size=9, weight=500,
            color=ACCENT, tracking=1.6)
    barcode(cv, vx + vw - 16 - 44, vy + vh - 30, 44, 7, sel_name, color=DIM)
    cv.text(vx + 16, vy + vh - 20, "SOURCE REPOSITORIES", size=8.5, weight=500, color=blend(BG, DIM, 0.75),
            tracking=1.3)

    # repository list (right)
    lx0, lx1 = 364, R
    cv.text(lx0 + 2, 100, "SHEET", size=9, weight=500, color=DIM, tracking=1.7)
    cv.text(lx0 + 66, 100, "REPOSITORY", size=9, weight=500, color=DIM, tracking=1.7)
    cv.text(lx1 - 2, 100, "STACK", size=9, weight=500, color=DIM, tracking=1.7, anchor="r")
    hline(cv, lx0, lx1, 116, LINE, 1)
    row_y0, row_h = 124, 59
    for i, (code_i, name, desc, stack, _) in enumerate(REPOS):
        w = weights[i]
        yy = row_y0 + i * row_h
        rhs = row_h - 3
        if w > 0.01:
            cv.rect(lx0, yy, lx1 - lx0, rhs, fill=blend(BG, SURFACE, 0.55 * w))
        if w > 0.5:
            frame2(cv, lx0, yy, lx1 - lx0, rhs, color=blend(LINE, ACCENT, w), inset=4, width=1)
        if i == cur and frac < 0.36:
            ignite(cv, lx0, yy, lx1 - lx0, rhs, ease_out(frac / 0.36), color=ACCENT, width=1)
        if w <= 0.5:
            hline(cv, lx0, lx1, yy + rhs, blend(BG, LINE, 0.6), 1)
        cv.text(lx0 + 12, yy + 16, code_i, size=10, weight=700,
                color=blend(DIM, ACCENT, 0.25 + 0.75 * w), tracking=1.2)
        cv.text(lx0 + 80, yy + 8, name, size=15, weight=700, color=blend(MID, FG, 0.25 + 0.75 * w), tracking=0.3)
        cv.text(lx1 - 12, yy + 12, stack.upper(), size=9.5, weight=500,
                color=blend(LINE, ACCENT, 0.2 + 0.8 * w), tracking=1.6, anchor="r")
        cv.text(lx0 + 80, yy + 30, desc, size=11.5, weight=400, color=blend(DIM, MID, 0.25 + 0.75 * w), tracking=0.2)

    # tooling note
    nx, ny, nw = L, 432, R - L
    lines = wrap(TOOLING_NOTE, nw - 24, 11, 400, 0.2)
    box_h = 12 + 17 + len(lines) * 15 + 8
    cv.rect(nx, ny, nw, box_h, fill=blend(BG, SURFACE, 0.26))
    frame(cv, nx, ny, nw, box_h, LINE, 1)
    cv.rect(nx, ny, 2.5, box_h, fill=ERROR)
    cv.chip(nx + 12, ny + 8, "GENERAL NOTE — ON TOOLING", size=9, weight=700, tracking=1.4,
            bg=ERROR, fg=ON_ACCENT, padx=5)
    for j, ln in enumerate(lines):
        cv.text(nx + 12, ny + 28 + j * 15, ln, size=11, weight=400, color=MID, tracking=0.2)

    footer(cv, RP_H, hints=[("< >", "SELECT"), ("ENTER", "ENGAGE"), ("UP", "BACK"), ("ESC", "ABORT -> SHELL")])
    return cv


# ----------------------------------------------------------- 04 survey ----
SV_H = 520
SV_T = 10.0
SV_CYC = SV_T / 6.0
SV_HOLD = SV_CYC - 0.30
SV_TRANS = 0.30


def sv_sel(t):
    k = int(t // SV_CYC) % len(LANGS)
    frac = t - (t // SV_CYC) * SV_CYC
    if frac < SV_HOLD:
        return k, 0.0
    return k, ease_io((frac - SV_HOLD) / SV_TRANS)


def scene_survey(t, T=SV_T):
    cv = Canvas(W, SV_H)
    header(cv, "ROOT / SYSTEM / SURVEY", "01 / 01", "ADM-04",
           right2=f"ADM-04 · surveyed {STATS['generated']} · units nominal")

    cur, f = sv_sel(t)
    nxt = (cur + 1) % len(LANGS)
    weights = [0.0] * len(LANGS)
    weights[cur] += 1.0 - f
    weights[nxt] += f

    # metric tiles
    tiles = [("SOURCE REPOS", STATS["repos"], False), ("STARS", STATS["stars"], False),
             ("LANGUAGES", len(LANGS), False), ("ON GITHUB SINCE", STATS["since"], True)]
    gap = 16
    tw = (R - L - gap * 3) / 4
    ty, th = 96, 92
    for i, (label, val, is_str) in enumerate(tiles):
        x = L + i * (tw + gap)
        cv.rect(x, ty, tw, th, fill=blend(BG, SURFACE, 0.22))
        frame(cv, x, ty, tw, th, LINE, 1)
        bracket(cv, x, ty, tw, th, arm=6, color=LINE, inset=5)
        cv.text(x + 14, ty + 12, label, size=9, weight=500, color=DIM, tracking=1.6)
        p = ease_out((t - 0.15 - i * 0.08) / 1.05)
        if is_str:
            txt = str(val)[: int(round(len(str(val)) * p))]
        else:
            txt = str(int(round(val * p)))
        cv.text(x + 14, ty + 30, txt, size=38, weight=700, color=FG, tracking=1.0)
        # accent tick after the value
        w = text_width(txt, 38, 700, 1.0)
        cv.rect(x + 14 + w + 8, ty + 66, 10, 3, fill=blend(BG, ACCENT, p))
        cv.text(x + tw - 14, ty + 68, f"{i + 1:02d}", size=8.5, weight=500, color=blend(BG, DIM, 0.7),
                tracking=1.2, anchor="r")

    # bars section
    bx0, bx1 = 152, 496
    bx = L
    cv.text(L, 208, "LANGUAGE DISTRIBUTION — BY WEIGHT, ALL PUBLIC REPOS", size=9.5, weight=700, color=MID, tracking=1.6)
    hline(cv, L, 560, 216, LINE, 1)
    row_y0, pitch, bar_h = 234, 31, 11
    grow = ease_out((t - 0.12) / 1.1)
    retract = 1.0 - phase(t, T - 0.36, T - 0.06)
    for i, ln in enumerate(LANGS):
        w = weights[i]
        yy = row_y0 + i * pitch
        name = ln["name"].lower()
        if w > 0.01:
            cv.rect(L, yy - 4, 560 - L, 21, fill=blend(BG, SURFACE, 0.30 * w))
            cv.rect(L, yy + 1, 2, 12, fill=blend(BG, ACCENT, w))
        cv.text(L + 10, yy - 1, name, size=12, weight=500,
                color=blend(DIM, FG, 0.25 + 0.75 * w), tracking=0.3)
        # track
        cv.rect(bx0, yy + 1, bx1 - bx0, bar_h, fill=blend(BG, SURFACE, 0.9))
        p = clamp(ln["pct"] / 100.0) * ease_out((t - 0.12 - i * 0.07) / 1.0) * retract
        bw = max(2.0, (bx1 - bx0) * p)
        bar_col = blend(blend(BG, ACCENT, 0.45), ACCENT, 0.2 + 0.8 * w)
        cv.rect(bx0, yy + 1, bw, bar_h, fill=bar_col)
        # bright leading cap
        if bw > 5:
            cv.rect(bx0 + bw - 2.5, yy + 1, 2.5, bar_h, fill=blend(ACCENT, FG, 0.35 + 0.45 * w))
        cv.text(560, yy - 1, f"{ln['pct']:.1f}%", size=11.5, weight=500,
                color=blend(DIM, FG, 0.25 + 0.75 * w), tracking=0.4, anchor="r")
    # axis
    ay = row_y0 + len(LANGS) * pitch - 4
    hline(cv, bx0, bx1, ay, LINE, 1)
    for k in (0, 25, 50, 75, 100):
        ax = bx0 + (bx1 - bx0) * k / 100
        vline(cv, ax, ay, ay + 4, DIM, 1)
        cv.text(ax, ay + 7, str(k), size=8.5, weight=400, color=DIM, tracking=0.8,
                anchor="l" if k == 0 else "r" if k == 100 else "c")
    cv.text(560, ay + 7, "PERCENT", size=8.5, weight=500, color=DIM, tracking=1.5, anchor="r")
    cv.text(L, 448, "Language distribution by weight across all public repositories. Source: GitHub API, refreshed daily.",
            size=9.5, weight=400, color=DIM, tracking=0.5)

    # right radar viewport
    vx, vy, vw, vh = 584, 200, 272, 248
    cv.rect(vx, vy, vw, vh, fill=blend(BG, SURFACE, 0.16))
    frame(cv, vx, vy, vw, vh, LINE, 1)
    bracket(cv, vx, vy, vw, vh, arm=9, color=LINE, inset=7)
    cv.text(vx + 14, vy + 12, "SURVEY / LIVE", size=9, weight=500, color=DIM, tracking=1.7)
    cv.text(vx + vw - 14, vy + 12, STATS["generated"], size=9, weight=500, color=ACCENT, tracking=1.5, anchor="r")

    cx, cy = vx + vw / 2, vy + vh / 2 - 4
    radius = 62
    # crosshair
    cv.line(cx - 88, cy, cx + 88, cy, blend(BG, LINE, 0.75), 1)
    cv.line(cx, cy - 88, cx, cy + 88, blend(BG, LINE, 0.75), 1)
    # tick rings
    for rr in (84, 92):
        cv.circle(cx, cy, rr, outline=blend(LINE, DIM, 0.35), width=1)
    for k in range(24):
        ang = 2 * math.pi * k / 24
        r0 = 94 if k % 2 == 0 else 96
        cv.line(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                cx + math.cos(ang) * 101, cy + math.sin(ang) * 101, blend(BG, DIM, 0.55), 1)
    # radar sweep + trail
    ang = 2 * math.pi * (2.0 * t / T)
    for k in range(10):
        a = ang - k * 0.07
        alpha = 0.50 * (1 - k / 10.0) ** 1.5
        cv.line(cx, cy, cx + math.cos(a) * 90, cy + math.sin(a) * 90, blend(BG, ACCENT, alpha), 1)
    # blips
    for k in range(5):
        a = 2 * math.pi * (k / 5.0) + 0.4
        rad = 34 + 12 * (k % 3)
        bx, by = cx + math.cos(a) * rad, cy + math.sin(a) * rad
        tw = 0.5 + 0.5 * math.sin(2 * math.pi * (t / T * 2.0 + k / 5.0))
        cv.circle(bx, by, 2.0, fill=blend(BG, ERROR, 0.30 + 0.62 * tw))
    # icosphere
    yaw = 2 * math.pi * (t / T)
    draw_mesh(cv, SHAPES["icosphere"], cx, cy, radius, yaw, 0.36 + 0.05 * math.sin(4 * math.pi * t / T),
              gain=0.62 + 0.06 * math.sin(6 * math.pi * t / T), width=1)
    cv.text(vx + 14, vy + vh - 22, "AUTO-REFRESH 06:17 UTC", size=8.5, weight=500,
            color=blend(BG, DIM, 0.8), tracking=1.3)

    footer(cv, SV_H, hints=[("UP", "BACK"), ("ESC", "ABORT -> SHELL")])
    return cv


# ------------------------------------------------------------ 05 title ----
TT_H = 400
TT_T = 8.0


def scene_title(t, T=TT_T):
    cv = Canvas(W, TT_H)
    header(cv, "ROOT / TITLE", "06 / 06", "ADM-05")

    # title block frame
    bx, by, bw, bh = L, 90, R - L, 174
    cv.rect(bx, by, bw, bh, fill=blend(BG, SURFACE, 0.2))
    frame(cv, bx, by, bw, bh, LINE, 1)
    bracket(cv, bx, by, bw, bh, arm=9, color=LINE, inset=7)

    fields = [
        ("TITLE", "LOWCACHE — GENERAL ARRANGEMENT"),
        ("DRAWN", "lowcache"),
        ("SHEETS", "ADM-00 THRU ADM-05"),
        ("REV", REV),
        ("SCALE", "NTS"),
        ("NOTES", "VOLATILE BY DESIGN"),
    ]
    for i, (k, v) in enumerate(fields):
        yy = 106 + i * 21
        cv.text(bx + 20, yy, k, size=9, weight=500, color=DIM, tracking=1.7)
        if i == 0:
            cv.text(bx + 96, yy - 2, v, size=13.5, weight=700, color=FG, tracking=0.5)
        else:
            cv.text(bx + 96, yy - 1, v, size=12, weight=500, color=MID, tracking=0.3)

    vline(cv, 492, 104, 252, LINE, 1)
    cv.text(516, 106, "REFERENCE", size=9.5, weight=700, color=ACCENT, tracking=2.0)
    for i, (k, v) in enumerate(LINKS):
        yy = 126 + i * 20
        cv.text(516, yy, k, size=9, weight=500, color=DIM, tracking=1.7)
        cv.text(580, yy - 1, v, size=11.5, weight=500, color=MID, tracking=0.2)

    # subtle scanning hairline across the title block
    sy = by + 12 + (bh - 24) * ((t / T * 1.0) % 1.0)
    hline(cv, bx + 12, bx + bw - 12, sy, blend(BG, DIM, 0.16), 1)

    # terminal prompt
    prompt = "lowcache@volnix ~ %"
    cmd = "./volinit --exit"
    py = 286
    pw = cv.text(L + 4, py, prompt, size=12.5, weight=700, color=ACCENT, tracking=0.3)
    type_t0, type_t1 = 0.55, 1.5
    del_t0, del_t1 = 6.3, 7.25
    ncmd = int(round(len(cmd) * phase(t, type_t0, type_t1)))
    if t > del_t0:
        ncmd = int(round(len(cmd) * (1.0 - phase(t, del_t0, del_t1))))
    shown = cmd[: max(0, min(len(cmd), ncmd))]
    cw = cv.text(L + 4 + pw + 9, py, shown, size=12.5, weight=500, color=FG, tracking=0.3)
    # cursor sits after typed text; blinks at 2Hz
    if int(t * 2.2) % 2 == 0:
        cv.rect(L + 4 + pw + 9 + cw + 3, py + 1, 8, 15, fill=ERROR)

    # executed output
    out_a, out_b = 1.72, 2.9
    if out_a <= t < del_t0:
        out = "// END OF TRANSMISSION — THANK YOU FOR VISITING"
        typed_out = typed(out, t - out_a, out_b - out_a)
        cv.text(L + 4, 312, typed_out, size=10.5, weight=500, color=MID, tracking=1.5)
        if t > out_b + 0.15:
            pulse = 0.62 + 0.38 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.8 * t))
            cv.text(R, 312, "[ PRESS ANY KEY ]", size=10.5, weight=700, color=blend(BG, ERROR, pulse),
                    tracking=1.8, anchor="r")
    elif t < out_a or t >= del_t0:
        pass

    # delete sweep flash
    if del_t0 <= t < del_t1:
        p = phase(t, del_t0, del_t1)
        x = L + 4 + (R - L - 8) * p
        vline(cv, x, py - 4, py + 22, blend(BG, ERROR, 0.55 * (1 - p)), 1)

    footer(cv, TT_H, hints=[("ESC", "ABORT -> SHELL")])
    return cv


# --------------------------------------------------------------- scenes ----
SCENES = {
    "boot": dict(fn=scene_boot, T=BOOT_T, fps=15, H=BOOT_H),
    "root": dict(fn=scene_root, T=ROOT_T, fps=12, H=ROOT_H),
    "identity": dict(fn=scene_identity, T=ID_T, fps=12, H=ID_H),
    "repos": dict(fn=scene_repos, T=RP_T, fps=12, H=RP_H),
    "survey": dict(fn=scene_survey, T=SV_T, fps=12, H=SV_H),
    "title": dict(fn=scene_title, T=TT_T, fps=12, H=TT_H),
}


def encode_gif(scene_name, spec, out_dir, only_fps=None, colors=128, dither="bayer:bayer_scale=5"):
    fn, T = spec["fn"], spec["T"]
    fps = only_fps or spec["fps"]
    n = int(round(T * fps))
    out = out_dir / f"{scene_name}.gif"
    with tempfile.TemporaryDirectory(prefix=f"hud-{scene_name}-") as td:
        tdp = Path(td)
        for i in range(n):
            t = i * T / n
            img = fn(t, T).finish()
            img.save(tdp / f"f_{i:04d}.png", compress_level=1)
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", str(tdp / "f_%04d.png"),
            "-filter_complex",
            f"[0:v]split[a][b];[a]palettegen=max_colors={colors}:reserve_transparent=0:stats_mode=diff[p];"
            f"[b][p]paletteuse=dither={dither}:diff_mode=rectangle",
            "-loop", "0", str(out),
        ]
        subprocess.run(cmd, check=True)
    print(f"{out.relative_to(ROOT)}  {out.stat().st_size/1024:.0f} KB  ({n} frames @ {fps}fps)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated scene names")
    ap.add_argument("--still", help="render one frame of a scene to --out")
    ap.add_argument("--t", type=float, default=0.0)
    ap.add_argument("--out", default="")
    ap.add_argument("--fps", type=int, default=0)
    ap.add_argument("--colors", type=int, default=128)
    ap.add_argument("--dither", default="bayer:bayer_scale=5")
    args = ap.parse_args()

    names = list(SCENES) if not args.only else [n.strip() for n in args.only.split(",") if n.strip()]
    if args.still:
        spec = SCENES[args.still]
        out = Path(args.out or f"/tmp/hud-{args.still}.png")
        spec["fn"](args.t, spec["T"]).finish().save(out)
        print(out)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        encode_gif(name, SCENES[name], OUT, only_fps=args.fps or None, colors=args.colors, dither=args.dither)


if __name__ == "__main__":
    main()
