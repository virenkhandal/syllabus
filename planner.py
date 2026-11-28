#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["reportlab>=4"]
# ///
"""Generate a hyperlinked planner PDF for reMarkable tablets.

Month pages are big calendar grids. The date numeral in the corner of each box
is a link to that day's page; the rest of the box is left free for writing.
Each month has its own seasonal colour and motif.

Tasks, phases and the date range come from plan.json next to this script.
The date range is pinned there on purpose: pushing a regenerated PDF over the
one on the tablet only keeps handwriting aligned if the pages never move.

    ./planner.py                 # writes Planner.pdf from plan.json
"""
import argparse
import calendar
import datetime as dt
import json
import math
from pathlib import Path
from types import SimpleNamespace

from reportlab.lib.colors import Color, HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# Screen width px, height px, pixels per inch (portrait).
DEVICES = {
    "paper-pro": (1620, 2160, 229),
    "rm2": (1404, 1872, 226),
}

INK = Color(0.11, 0.11, 0.12)
SOFT = Color(0.36, 0.36, 0.38)
MUTED = Color(0.55, 0.55, 0.57)
PALE = Color(0.76, 0.76, 0.78)
WHITE = Color(1, 1, 1)

# macOS system fonts; falls back to the built-in PDF fonts elsewhere.
F = SimpleNamespace(serif="Times-Roman", italic="Times-Italic", sans="Helvetica",
                    medium="Helvetica", demi="Helvetica-Bold")
SYSTEM_FONTS = {
    "serif": ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 0),
    "italic": ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 2),
    "sans": ("/System/Library/Fonts/Avenir Next.ttc", 7),
    "medium": ("/System/Library/Fonts/Avenir Next.ttc", 5),
    "demi": ("/System/Library/Fonts/Avenir Next.ttc", 2),
}


def register_fonts():
    try:
        for role, (path, index) in SYSTEM_FONTS.items():
            pdfmetrics.registerFont(TTFont(f"planner-{role}", path, subfontIndex=index))
    except Exception:
        return
    for role in SYSTEM_FONTS:
        setattr(F, role, f"planner-{role}")


# ---------------------------------------------------------------- motifs
# Each motif is line art drawn inside a box spanning -1..1 on both axes.

def _leaf(p, x0, y0, x1, y1, bulge=0.35):
    dx, dy = x1 - x0, y1 - y0
    nx, ny = -dy * bulge, dx * bulge
    p.moveTo(x0, y0)
    p.curveTo(x0 + dx * .3 + nx, y0 + dy * .3 + ny, x0 + dx * .8 + nx * .6, y0 + dy * .8 + ny * .6, x1, y1)
    p.curveTo(x0 + dx * .8 - nx * .6, y0 + dy * .8 - ny * .6, x0 + dx * .3 - nx, y0 + dy * .3 - ny, x0, y0)


def snowflake(c):
    for k in range(6):
        c.saveState()
        c.rotate(60 * k)
        c.line(0, 0, 0, 1)
        c.line(0, .56, .27, .83)
        c.line(0, .56, -.27, .83)
        c.line(0, .28, .17, .45)
        c.line(0, .28, -.17, .45)
        c.restoreState()


def heart(c):
    p = c.beginPath()
    p.moveTo(0, -.85)
    p.curveTo(-1.3, .05, -.75, 1.0, 0, .4)
    p.curveTo(.75, 1.0, 1.3, .05, 0, -.85)
    c.drawPath(p)


def sprout(c):
    p = c.beginPath()
    p.moveTo(.05, -1)
    p.curveTo(.08, -.6, 0, -.4, 0, -.1)
    _leaf(p, 0, -.1, -.85, .7, .4)
    _leaf(p, 0, -.1, .7, .95, .4)
    c.drawPath(p)


def raindrop(c):
    p = c.beginPath()
    p.moveTo(0, 1)
    p.curveTo(-.1, .4, -.62, .05, -.62, -.38)
    p.curveTo(-.62, -.82, -.3, -1, 0, -1)
    p.curveTo(.3, -1, .62, -.82, .62, -.38)
    p.curveTo(.62, .05, .1, .4, 0, 1)
    c.drawPath(p)


def flower(c):
    for k in range(5):
        c.saveState()
        c.rotate(72 * k)
        c.ellipse(-.25, .24, .25, 1)
        c.restoreState()
    c.circle(0, 0, .2)


def sun(c):
    c.circle(0, 0, .45)
    for k in range(12):
        c.saveState()
        c.rotate(30 * k)
        c.line(0, .66, 0, 1 if k % 2 == 0 else .84)
        c.restoreState()


def waves(c):
    for y in (.5, 0, -.5):
        p = c.beginPath()
        p.moveTo(-1, y)
        for i in range(3):
            x = -1 + i * 2 / 3
            s = .42 if i % 2 == 0 else -.42
            p.curveTo(x + .22, y + s, x + .44, y + s, x + 2 / 3, y)
        c.drawPath(p)


def citrus(c):
    c.circle(0, 0, 1)
    c.circle(0, 0, .8)
    for k in range(8):
        c.saveState()
        c.rotate(45 * k)
        c.line(0, .12, 0, .7)
        c.restoreState()


def autumn_leaf(c):
    p = c.beginPath()
    _leaf(p, 0, -.6, 0, 1, .42)
    c.drawPath(p)
    c.line(0, -1, 0, .78)
    for y, w in ((-.2, .32), (.15, .28), (.47, .18)):
        c.line(0, y, w, y + .2)
        c.line(0, y, -w, y + .2)


def pumpkin(c):
    for half in (1, .6, .22):
        c.ellipse(-half, -.8, half, .55)
    p = c.beginPath()
    p.moveTo(0, .55)
    p.curveTo(0, .8, .1, .9, .28, 1)
    c.drawPath(p)


def acorn(c):
    p = c.beginPath()
    p.moveTo(-.64, .15)
    p.curveTo(-.64, .78, .64, .78, .64, .15)
    p.close()
    p.moveTo(-.54, .15)
    p.curveTo(-.58, -.55, -.18, -.92, 0, -1)
    p.curveTo(.18, -.92, .58, -.55, .54, .15)
    p.moveTo(0, .62)
    p.lineTo(.12, 1)
    c.drawPath(p)


def evergreen(c):
    pts = [(0, 1), (.4, .42), (.2, .42), (.6, -.14), (.3, -.14), (.76, -.7),
           (-.76, -.7), (-.3, -.14), (-.6, -.14), (-.2, .42), (-.4, .42)]
    p = c.beginPath()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    p.moveTo(-.12, -.7)
    p.lineTo(-.12, -1)
    p.lineTo(.12, -1)
    p.lineTo(.12, -.7)
    c.drawPath(p)


# month -> (accent colour, motif, how much of the scatter rotation to apply)
THEMES = {
    1: (Color(.22, .43, .64), snowflake, 1),
    2: (Color(.76, .27, .40), heart, .5),
    3: (Color(.33, .55, .27), sprout, .5),
    4: (Color(.18, .52, .60), raindrop, None),  # None: fixed slant, like rain
    5: (Color(.78, .34, .52), flower, 1),
    6: (Color(.80, .52, .05), sun, 1),
    7: (Color(.12, .40, .68), waves, 0),
    8: (Color(.87, .45, .10), citrus, 1),
    9: (Color(.68, .31, .14), autumn_leaf, 1.6),
    10: (Color(.80, .40, .08), pumpkin, .3),
    11: (Color(.50, .33, .20), acorn, 1.2),
    12: (Color(.12, .42, .30), evergreen, 0),
}
# (x fraction, y fraction, size, rotation) of each motif in the month header.
SCATTER = [(.05, .34, 15, -12), (.24, .74, 21, 18), (.42, .26, 12, 40),
           (.59, .60, 27, -8), (.79, .22, 16, 25), (.94, .70, 20, -28)]


# Phase bands deliberately avoid red / magenta / blue / green, which are
# reserved for task categories and pen colours.
PHASE_COLORS = [Color(.10, .52, .55), Color(.78, .56, .10), Color(.45, .30, .65), Color(.35, .42, .50),
                Color(.88, .47, .13), Color(.52, .36, .24), Color(.50, .55, .20)]


def accent(m):
    return THEMES[m][0]


def phase_of(L, d):
    for ph in L.phases:
        if ph.start <= d <= ph.end:
            return ph
    return None


def fit(c, s, font, size, width):
    """Truncate a string with an ellipsis so it fits the given width."""
    if c.stringWidth(s, font, size) <= width:
        return s
    while s and c.stringWidth(s + "\u2026", font, size) > width:
        s = s[:-1]
    return s.rstrip() + "\u2026" if s else ""


def tint(color, amount):
    return Color(*(v + (1 - v) * amount for v in color.rgb()))


def draw_motif(c, m, x, y, size, rot=0.0, lw=0.9):
    color, fn, spin = THEMES[m]
    c.saveState()
    c.translate(x, y)
    c.rotate(-14 if spin is None else rot * spin)
    c.scale(size / 2, size / 2)
    c.setLineWidth(lw / (size / 2))
    c.setStrokeColor(color)
    c.setLineCap(1)
    c.setLineJoin(1)
    fn(c)
    c.restoreState()


# ---------------------------------------------------------------- helpers

def month_dest(y, m):
    return f"m-{y}-{m:02d}"


def day_dest(d):
    return f"d-{d.isoformat()}"


def link(c, dest, x, y, w, h):
    c.linkRect("", dest, (x, y, x + w, y + h), relative=0, thickness=0)


def text(c, s, x, y, font, size, color=INK, track=0.0, align="l"):
    """Draw a string with optional letter-spacing; returns its width."""
    w = c.stringWidth(s, font, size) + track * (len(s) - 1)
    if align == "c":
        x -= w / 2
    elif align == "r":
        x -= w
    t = c.beginText(x, y)
    t.setFont(font, size)
    t.setFillColor(color)
    t.setCharSpace(track)
    t.textOut(s)
    t.setCharSpace(0)
    c.drawText(t)
    return w


def rule(c, x0, x1, y, color=PALE, width=0.45):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.line(x0, y, x1, y)


def draw_nav(c, L, current):
    """Quiet index row across the top of every page: Year + one entry per month."""
    u = L.u
    items = [("YEAR", None, None, "year")] + [
        (calendar.month_abbr[m].upper(), y, m, month_dest(y, m)) for y, m in L.months
    ]
    tw = L.cw / len(items)
    y0 = L.h - L.mt - L.navh
    rule(c, L.ml, L.ml + L.cw, y0)
    seen_years = set()
    for i, (label, y, m, dest) in enumerate(items):
        cx = L.ml + (i + 0.5) * tw
        active = dest == current
        color = (accent(m) if m else INK) if active else MUTED
        w = text(c, label, cx, y0 + 7 * u, F.demi if active else F.medium, 6.3 * u, color, 0.9 * u, "c")
        if y and y not in seen_years:
            seen_years.add(y)
            text(c, str(y), cx, y0 + 16.5 * u, F.medium, 5 * u, PALE, 0.6 * u, "c")
        if active:
            rule(c, cx - w / 2 - 2 * u, cx + w / 2 + 2 * u, y0, color, 1.5 * u)
        link(c, dest, cx - tw / 2, y0, tw, L.navh)
    return y0  # bottom edge of the nav row


# ---------------------------------------------------------------- pages

def draw_overview(c, L):
    u = L.u
    c.bookmarkPage("year")
    top = draw_nav(c, L, "year") - 44 * u
    y_first, y_last = L.months[0][0], L.months[-1][0]
    title = str(y_first) if y_first == y_last else f"{y_first} – {y_last}"
    text(c, title, L.ml, top, F.serif, 34 * u)

    cols = 3
    rows = math.ceil(len(L.months) / cols)
    gap_x, gap_y = 22 * u, 12 * u
    area_top = top - 24 * u
    bw = (L.cw - (cols - 1) * gap_x) / cols
    bh = (area_top - L.mb - (rows - 1) * gap_y) / rows
    head, wk = 19 * u, 11 * u
    cw, ch = bw / 7, (bh - head - wk) / 6

    for i, (y, m) in enumerate(L.months):
        bx = L.ml + (i % cols) * (bw + gap_x)
        by = area_top - (i // cols) * (bh + gap_y)  # top edge of this block
        w = text(c, calendar.month_name[m], bx, by - 12 * u, F.serif, 13 * u)
        text(c, str(y), bx + w + 5 * u, by - 12 * u, F.medium, 5.5 * u, MUTED, 0.6 * u)
        draw_motif(c, m, bx + bw - 6 * u, by - 8 * u, 10 * u, lw=0.7)
        rule(c, bx, bx + bw, by - head + 2 * u, accent(m), 0.7)
        link(c, month_dest(y, m), bx, by - head, bw, head)
        for k, wd in enumerate(L.cal.iterweekdays()):
            text(c, calendar.day_abbr[wd][0], bx + (k + 0.5) * cw, by - head - 7.5 * u,
                 F.medium, 5.2 * u, MUTED, align="c")
        for r, week in enumerate(L.cal.monthdatescalendar(y, m)):
            for k, d in enumerate(week):
                if d.month != m:
                    continue
                cx, cy = bx + k * cw, by - head - wk - (r + 1) * ch
                color = accent(m) if d.weekday() == 6 else INK
                text(c, str(d.day), cx + cw / 2, cy + ch / 2 - 2.7 * u, F.sans, 7.6 * u, color, align="c")
                ph = phase_of(L, d)
                if ph:
                    x0 = cx + (2 * u if d == ph.start else 0)
                    x1 = cx + cw - (2 * u if d == ph.end else 0)
                    rule(c, x0, x1, cy + 1.6 * u, ph.color, 1.5 * u)
                link(c, day_dest(d), cx, cy, cw, ch)

    # Phase legend in the unused slot(s) of the last row.
    used = len(L.months) % cols
    if L.phases and used:
        lx = L.ml + used * (bw + gap_x)
        lw = L.ml + L.cw - lx
        ly = area_top - (rows - 1) * (bh + gap_y)
        text(c, "PHASES", lx, ly - 11 * u, F.demi, 6.3 * u, SOFT, 1.3 * u)
        rule(c, lx, lx + lw, ly - head + 2 * u, MUTED, 0.45)
        for i, ph in enumerate(L.phases):
            py = ly - head - 9 * u - i * 11.5 * u
            rule(c, lx, lx + 9 * u, py + 2.4 * u, ph.color, 2.4 * u)
            text(c, str(ph.n), lx + 13 * u, py, F.demi, 6.6 * u, INK)
            text(c, fit(c, ph.title, F.sans, 6.6 * u, lw - 22 * u), lx + 21 * u, py, F.sans, 6.6 * u, INK)
    c.showPage()


def draw_month(c, L, y, m):
    u = L.u
    c.bookmarkPage(month_dest(y, m))
    nav_bottom = draw_nav(c, L, month_dest(y, m))
    base = nav_bottom - 50 * u
    w = text(c, calendar.month_name[m], L.ml, base, F.serif, 42 * u)
    text(c, str(y), L.ml + w + 10 * u, base, F.medium, 9 * u, accent(m), 2 * u)

    # Seasonal motifs scattered across the right of the header.
    rx0, rx1 = L.ml + L.cw * 0.57, L.ml + L.cw - 12 * u
    ry0, ry1 = base - 6 * u, nav_bottom - 12 * u
    for fx, fy, size, rot in SCATTER:
        draw_motif(c, m, rx0 + fx * (rx1 - rx0), ry0 + fy * (ry1 - ry0), size * u, rot, lw=0.9 * u)

    weeks = L.cal.monthdatescalendar(y, m)
    colw = L.cw / 7
    head_y = base - 27 * u
    for k, wd in enumerate(L.cal.iterweekdays()):
        text(c, calendar.day_abbr[wd].upper(), L.ml + k * colw + 6 * u, head_y, F.demi, 6.3 * u,
             accent(m) if wd == 6 else SOFT, 1.3 * u)

    grid_top = head_y - 8 * u
    rh = (grid_top - L.mb) / len(weeks)
    for k in range(1, 7):
        c.setStrokeColor(PALE)
        c.setLineWidth(0.4)
        c.line(L.ml + k * colw, grid_top, L.ml + k * colw, L.mb)
    rule(c, L.ml, L.ml + L.cw, grid_top, INK, 1.0)
    for r in range(1, len(weeks) + 1):
        rule(c, L.ml, L.ml + L.cw, grid_top - r * rh, MUTED, 0.45)

    # Phase bands along the bottom of each week row, labelled where they begin.
    for r, week in enumerate(weeks):
        labelled = set()
        for k, d in enumerate(week):
            ph = phase_of(L, d)
            if not ph:
                continue
            x, cell_bottom = L.ml + k * colw, grid_top - (r + 1) * rh
            x0 = x + (4 * u if d == ph.start else 0)
            x1 = x + colw - (4 * u if d == ph.end else 0)
            rule(c, x0, x1, cell_bottom + 2.6 * u, ph.color, 2.6 * u)
            if ph.n not in labelled and (d == ph.start or r == 0):
                labelled.add(ph.n)
                room = min((ph.end - d).days + 1, 7 - k) * colw - 10 * u
                label = fit(c, f"PHASE {ph.n} \u00b7 {ph.title.upper()}", F.demi, 5.4 * u, room / 1.12)
                text(c, label, x0 + 2 * u, cell_bottom + 7 * u, F.demi, 5.4 * u, ph.color, 0.5 * u)

    for r, week in enumerate(weeks):
        for k, d in enumerate(week):
            if d not in L.days:
                continue
            x, cell_top = L.ml + k * colw, grid_top - r * rh
            if d.month != m:
                color = PALE  # days spilling in from neighbouring months
            else:
                color = accent(m) if d.weekday() == 6 else INK
            text(c, str(d.day), x + 6 * u, cell_top - 18 * u, F.serif, 16 * u, color)
            if L.link_whole_box:
                link(c, day_dest(d), x, cell_top - rh, colw, rh)
            else:
                link(c, day_dest(d), x, cell_top - 28 * u, 32 * u, 28 * u)
    c.showPage()


def define_body(c, L, style, top):
    """Writing-area background, drawn once as a reusable form."""
    u = L.u
    step = L.step
    c.beginForm("body")
    if style == "dots":
        c.setLineCap(1)
        c.setLineWidth(1.0 * u)
        c.setStrokeColor(MUTED)
        y = top
        while y >= L.mb:
            for i in range(L.dot_cols + 1):
                c.line(L.dot_x0 + i * step, y, L.dot_x0 + i * step, y)
            y -= step
    elif style == "lines":
        y = top - step
        while y >= L.mb:
            rule(c, L.ml, L.ml + L.cw, y)
            y -= step * 1.5
    c.endForm()


def chevron(c, x, y, size, direction, color):
    c.setStrokeColor(color)
    c.setLineWidth(size * 0.22)
    c.setLineCap(1)
    c.setLineJoin(1)
    p = c.beginPath()
    p.moveTo(x - direction * size * 0.3, y + size * 0.6)
    p.lineTo(x + direction * size * 0.3, y)
    p.lineTo(x - direction * size * 0.3, y - size * 0.6)
    c.drawPath(p)


def draw_day(c, L, d):
    u = L.u
    acc = accent(d.month)
    c.bookmarkPage(day_dest(d))
    nav_bottom = draw_nav(c, L, month_dest(d.year, d.month))
    base = nav_bottom - 54 * u

    # Big day numeral, weekday, and a link back to the month.
    w = text(c, str(d.day), L.ml, base, F.serif, 56 * u)
    tx = L.ml + w + 13 * u
    text(c, f"{d:%A}".upper(), tx, base + 25 * u, F.demi, 7.5 * u, acc, 2 * u)
    mw = text(c, f"{calendar.month_name[d.month]} {d.year}", tx, base + 5 * u, F.italic, 15 * u, SOFT)
    link(c, month_dest(d.year, d.month), tx, base - 2 * u, mw, 22 * u)

    # Week strip with previous / next day chevrons, top right.
    week = next(wk for wk in L.cal.monthdatescalendar(d.year, d.month) if d in wk)
    sw, arrow = 25 * u, 20 * u
    sx = L.ml + L.cw - arrow - 7 * sw
    num_y = base + 7 * u
    for k, wd in enumerate(week):
        cx = sx + (k + 0.5) * sw
        active = wd == d
        text(c, calendar.day_abbr[wd.weekday()][0], cx, base + 29 * u, F.medium, 5.8 * u, MUTED, align="c")
        if active:
            c.setFillColor(acc)
            c.circle(cx, num_y + 3.6 * u, 9.5 * u, fill=1, stroke=0)
        color = WHITE if active else (INK if wd in L.days else PALE)
        text(c, str(wd.day), cx, num_y, F.demi if active else F.medium, 10 * u, color, align="c")
        if wd in L.days:
            link(c, day_dest(wd), cx - sw / 2, base - 6 * u, sw, 44 * u)
    for direction, other, ax in ((-1, d - dt.timedelta(days=1), sx - arrow / 2),
                                 (1, d + dt.timedelta(days=1), sx + 7 * sw + arrow / 2)):
        if other in L.days:
            chevron(c, ax, num_y + 3.6 * u, 8 * u, direction, SOFT)
            link(c, day_dest(other), ax - arrow / 2, base - 6 * u, arrow, 44 * u)

    rule_y = base - 17 * u
    rule(c, L.ml, L.ml + L.cw, rule_y, MUTED, 0.45)
    rule(c, L.ml, L.ml + 30 * u, rule_y, acc, 1.5 * u)

    body_top = rule_y - 18 * u
    if not L.body_defined:
        define_body(c, L, L.day_style, body_top)
        L.body_defined = True
    c.doForm("body")

    entry = L.plan_days.get(d.isoformat(), {})
    ph = phase_of(L, d)
    tag = []
    if ph:
        tag.append(f"PHASE {ph.n} \u00b7 WEEK {(d - ph.start).days // 7 + 1}")
    if entry.get("note"):
        tag.append(entry["note"].upper())
    if tag:
        text(c, " \u00b7 ".join(tag), L.ml + L.cw, rule_y - 10.5 * u, F.demi, 5.6 * u,
             ph.color if ph else SOFT, 1.1 * u, "r")
    draw_tasks(c, L, entry.get("tasks", []), body_top)
    c.showPage()


def draw_tasks(c, L, tasks, body_top):
    """Checklist printed on the dot grid, one grid row per text line, coloured by category."""
    u, step = L.u, L.step
    size = 9 * u
    box = 7.6 * u
    tx = L.dot_x0 + step + 2 * u
    row = 0
    for t in tasks:
        color = L.categories.get(t.get("cat"), INK)
        if t.get("optional"):
            color = tint(color, 0.35)
        tag = t.get("tag", "")
        tag_w = c.stringWidth(tag, F.demi, size) + 6 * u if tag else 0
        lines = simpleSplit(t["text"], F.medium, size, L.ml + L.cw - tx - tag_w)
        if body_top - (row + len(lines)) * step < L.mb:
            break
        y_top = body_top - row * step
        c.setStrokeColor(color)
        c.setLineWidth(0.9 * u)
        c.setDash([1.6 * u, 1.6 * u] if t.get("optional") else [])
        c.roundRect(L.dot_x0 + (step - box) / 2, y_top - (step + box) / 2, box, box, 1.4 * u, fill=0, stroke=1)
        c.setDash([])
        for i, line in enumerate(lines):
            base = y_top - (i + 1) * step + (step - size * 0.72) / 2
            if i == 0 and tag:
                text(c, tag, tx, base, F.demi, size, color)
            text(c, line, tx + tag_w, base, F.medium, size, color)
        if t.get("ref"):
            # Names of the documents to open, printed on the spacer row so nothing else moves.
            base = y_top - (len(lines) + 1) * step + step * 0.48
            label = fit(c, "\u203a  " + "  \u00b7  ".join(t["ref"]), F.medium, 7 * u, L.ml + L.cw - tx - tag_w)
            text(c, label, tx + tag_w, base, F.medium, 7 * u, SOFT)
        row += len(lines) + 1


def main():
    here = Path(__file__).parent
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--plan", default=str(here / "plan.json"))
    p.add_argument("--day-style", choices=["dots", "lines", "blank"], default="dots")
    p.add_argument("--link", choices=["date", "box"], default="date",
                   help="tap target on month pages: just the date numeral, or the whole box")
    p.add_argument("-o", "--output", default=str(here / "Planner.pdf"))
    a = p.parse_args()

    plan = json.loads(Path(a.plan).read_text())
    cfg = plan["settings"]
    a.device, a.week_start = cfg.get("device", "paper-pro"), cfg.get("week_start", "sun")
    y, m = map(int, cfg["start"].split("-"))
    months = [((y * 12 + m - 1 + i) // 12, (y * 12 + m - 1 + i) % 12 + 1) for i in range(cfg["months"])]
    days = [
        dt.date(yy, mm, dd)
        for yy, mm in months
        for dd in range(1, calendar.monthrange(yy, mm)[1] + 1)
    ]
    phases = [
        SimpleNamespace(n=ph["n"], title=ph["title"], start=dt.date.fromisoformat(ph["start"]),
                        end=dt.date.fromisoformat(ph["end"]), color=PHASE_COLORS[i % len(PHASE_COLORS)])
        for i, ph in enumerate(plan.get("phases", []))
    ]
    categories = {k: HexColor(v["color"]) for k, v in plan.get("categories", {}).items()}
    unknown = {t.get("cat") for e in plan.get("days", {}).values() for t in e.get("tasks", [])} - set(categories)
    if unknown:
        raise SystemExit(f"plan.json uses undefined categories: {sorted(map(str, unknown))}")
    outside = sorted(set(plan.get("days", {})) - {d.isoformat() for d in days})
    if outside:
        raise SystemExit(f"plan.json has tasks outside the planner's date range: {outside[:5]}")

    register_fonts()
    px_w, px_h, ppi = DEVICES[a.device]
    w, h = px_w / ppi * 72, px_h / ppi * 72
    u = w / 509.35  # layout unit: 1pt on a Paper Pro, scaled for other screens
    ml, cw, step = 38 * u, w - 38 * u - 22 * u, 14.2 * u  # dot pitch ~5 mm
    dot_cols = int(cw // step)
    L = SimpleNamespace(
        w=w, h=h, u=u,
        ml=ml, mt=14 * u, mb=20 * u, cw=cw, navh=24 * u,
        step=step, dot_cols=dot_cols, dot_x0=ml + (cw - dot_cols * step) / 2,
        phases=phases, categories=categories, plan_days=plan.get("days", {}),
        months=months, days=set(days),
        cal=calendar.Calendar(6 if a.week_start == "sun" else 0),
        link_whole_box=a.link == "box", day_style=a.day_style, body_defined=False,
    )

    out = Path(a.output)
    c = canvas.Canvas(str(out), pagesize=(w, h), pageCompression=1)
    c.setTitle(f"Planner {calendar.month_abbr[months[0][1]]} {months[0][0]} – "
               f"{calendar.month_abbr[months[-1][1]]} {months[-1][0]}")
    draw_overview(c, L)
    for yy, mm in months:
        draw_month(c, L, yy, mm)
    for d in days:
        draw_day(c, L, d)
    c.save()
    print(f"{out}  ({1 + len(months) + len(days)} pages, {out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
