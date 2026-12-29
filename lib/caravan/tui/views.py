"""Draws the shop. Reads the state from app.py and changes nothing but the places a mouse can press (app.spots)."""
import json
from functools import lru_cache

from ..places import ROOT
from . import scene, words
from .screen import Canvas, mix

# the colours of Mosslight's Old realms, each with the number that comes closest where there are only sixteen
BG, PANEL, RAISED = "#12100d", "#1c1813", ("#33291d", 0)
EDGE, TEXT, DIM = ("#8c6a38", 3), ("#f5e9cd", 7), ("#ab9a7a", 7)
GOLD, GREEN, RED = ("#edb54a", 11), ("#8fc06a", 10), ("#ef6a54", 9)
SELECTED = ("#4a3719", 4)
PAINT = ("#12100f", RED, GREEN, GOLD, EDGE, "#c08bff", "#6fd3d6", TEXT, DIM, RED, GREEN, GOLD, EDGE, "#d2abff", "#9ae8e8", TEXT)  # a sample's 0-15


@lru_cache(64)
def sample(pkg):
    """What a tool puts on the screen (tools/samples.py)"""
    try:
        with open(f"{ROOT}/catalogue/samples/{pkg}.json") as f:
            rows = json.load(f)["rows"]
    except (OSError, ValueError, KeyError):
        return []
    while rows and not "".join(p[0] for p in rows[-1]).strip():
        rows.pop()
    return rows


def picture(app):
    wide, high = app.size
    c = Canvas(wide, high, TEXT, BG)
    app.spots = []
    if wide < 40 or high < 12:
        c.put(1, 1, "A little more room, please.", GOLD)
        return c
    y = banner(app, c)
    y = header(app, c, y)
    road(app, c, high - 2)
    shelf(app, c, y, high - 2 - y)
    if app.popup:
        c.shade(BG, .55)
        app.spots = []  # only the popup can be pressed now
        box(app, c)
    foot(app, c, high - 1)
    return c


def banner(app, c):
    """The wagon, for as long as there is room for it. Gives the first free row."""
    app.scene_rows = 0
    if c.high < 22 or c.wide < 60:
        c.put(2, 0, "Caravan", GOLD, bold=True)
        c.put(11, 0, "good wares for your terminal", DIM, most=c.wide - 13)
        return 1
    high = app.scene_rows = scene.TALL + (1 if c.high >= 34 else 0)
    top = high - scene.TALL
    big = c.wide >= 57 + scene.WIDE
    said = scene.GREETINGS[app.hour]
    scene.draw(c, high, app.hour, app.clock, app.rolled, quiet=58 if big else 0)
    if big:
        scene.title(c, 3, top, "#d99a35", "#ffe2a0")
        c.put(4, top + 5, said, TEXT)
    else:
        room = c.wide - scene.WIDE - 5
        c.put(3, top + 1, "C A R A V A N", GOLD, BG, True)
        c.put(3, top + 2, "=-=-=-=-=-=-=", EDGE, BG)
        for j, line in enumerate(words.wrap(said, room)):
            c.put(3, top + 3 + j, line.ljust(room), TEXT, BG)
    return high


def header(app, c, y):
    """Shop, pack and search. Gives the first free row."""
    x = 2
    for page, name in (("shop", "Shop"), ("pack", f"Your pack {len(app.pack)}" if app.pack else "Your pack")):
        on = app.page == page and not app.query and not app.typing
        app.spots.append((x, y, len(name) + 2, 1, lambda p=page: app.turn(p)))
        x = c.put(x, y, f" {name} ", GOLD if on else DIM, SELECTED if on else None, on) + 1
    room = min(40, c.wide - x - 2)
    if room > 14:
        at = c.wide - room - 2
        app.spots.append((at, y, room, 1, app.search))
        c.fill(at, y, room, 1, RAISED if app.typing else PANEL)
        c.put(at + 1, y, "/", GOLD if app.typing else EDGE, bold=True)
        if app.query or app.typing:
            shown = app.query[-(room - 5):]
            end = c.put(at + 3, y, shown, TEXT)
            if app.typing:
                c.put(end, y, "_", GOLD, bold=True)
        else:
            c.put(at + 3, y, "Search all of Arch", DIM, most=room - 4)
    c.put(0, y + 1, "─" * c.wide, mix(BG, EDGE, .6))
    return y + 2


def shelf(app, c, y, high):
    """The wares on the left, and what there is to know about the chosen one on the right."""
    both = c.wide >= 72
    wide = (66 if c.wide >= 140 else 30) if both else c.wide - 1
    rows = app.rows
    app.page_rows = max(1, high - 1)
    if not app.wares:
        nothing = app.trouble or ("Unpacking..." if app.loading else "Looking around..." if app.seeking else "Nobody on this road sells that." if app.query else "Your pack is empty. The shop is one Tab away.")
        for j, line in enumerate(words.wrap(nothing, c.wide - 6)):
            c.put(3, y + 1 + j, line, RED if app.trouble else DIM)
        return
    here = next(i for i, r in enumerate(rows) if r[0] == "ware" and r[1] is app.ware)
    # the chosen one stays in sight, with the name of its shelf when that is just above
    first = here - 1 if here and rows[here - 1][0] == "head" else here
    app.top = max(0, min(max(min(app.top, first), here - high + 1), len(rows) - high))
    n = len(rows[:app.top]) and sum(r[0] == "ware" for r in rows[:app.top])
    for j, (kind, what) in enumerate(rows[app.top:app.top + high]):
        if kind == "head":
            x = c.put(2, y + j, what, EDGE, bold=True)
            c.put(x + 1, y + j, "─" * (wide - x - 3), mix(BG, EDGE, .4))
        else:
            ware(app, c, y + j, wide, what, n)
            n += 1
    if len(rows) > high:  # how far down we are
        size = max(1, high * high // len(rows))
        at = (high - size) * app.top // max(1, len(rows) - high)
        for j in range(high):
            c.put(wide - 1, y + j, "┃" if at <= j < at + size else "│", EDGE if at <= j < at + size else mix(BG, EDGE, .3))
    if both:
        about(app, c, wide + 2, y, c.wide - wide - 4, high)


def ware(app, c, y, wide, w, n):
    chosen = w is app.ware
    app.spots.append((0, y, wide - 1, 1, lambda: app.press(n)))
    if chosen:
        c.fill(1, y, wide - 3, 1, SELECTED)
    rank = words.rank(w)
    c.put(2, y, "◆" if rank else "·", rank[1] if rank else DIM)
    job = app.job(w)
    mark, ink = (words.saying(job).split()[-1][:4] if job["part"] else "...", GOLD) if job else ("✓", GREEN) if w.get("here") else ("", DIM)
    c.put(4, y, w["name"], GOLD if chosen else TEXT, bold=chosen, most=14 if wide > 38 else wide - 9)
    if wide > 38:  # what it is for stands on the right already, unless there is no right side or plenty of room
        c.put(19, y, w["hint"], DIM, most=wide - 24 - len(mark))
    c.put(wide - 3 - len(mark), y, mark, ink, bold=True)


def about(app, c, x, y, wide, high):
    """One ware: the words first, and as much of its picture as fits below them."""
    w, end = app.ware, y + high
    rank = words.rank(w)
    known = f"{rank[0]}, {'fewer than 1' if w['users'] < 1 else round(w['users'])} in 100" if rank else "From Arch" if w["kind"] == "wild" else ""
    c.put(x, y, w["name"], GOLD, bold=True, most=wide - len(known) - 3)
    c.put(x + wide - len(known), y, known, rank[1] if rank else DIM)
    y += 1
    for text, ink, mark in ((w["hint"], TEXT, ""), (w.get("why"), DIM, ""), (w.get("mind"), DIM, "! ")):
        lines = words.wrap(text, wide - len(mark))
        if mark or text == w.get("why") and high > 14:
            y += 1 if high > 14 and lines else 0
        for j, t in enumerate(lines):
            if y < end:
                c.put(x, y, mark if j == 0 else "", RED)
                c.put(x + len(mark), y, t, ink)
                y += 1
    y += high > 14
    weight = app.weight(w)
    load = "" if w.get("here") else words.size(weight["load"]) + (f", {len(weight['with'])} helper{'s' if len(weight['with']) > 1 else ''}" if weight["with"] else "") if weight and weight.get("ok") else words.size(w.get("load"))
    facts = [f"type {w['word']}" if w.get("word") else w["pkg"], load and f"{load} to fetch", w.get("here") and f"{words.size(w.get('room'))} on disk", "closed source" if w.get("closed") else high > 14 and w.get("licence")]
    if y < end:
        px = x
        for i, f in enumerate(f for f in facts if f):
            if px + len(f) + 3 > x + wide:
                break
            px = c.put(px + (3 if i else 0), y, f, GREEN if i == 0 else DIM)
            if i:
                c.put(px - len(f) - 2, y, "·", EDGE)
        y += 1
    hook = w.get("hook")
    if hook and y < end and app.can_hook(w):
        on = w["pkg"] in app.hooked
        text = f"In your shell: {hook['about']}" if on or not w.get("here") else f"Not in your shell yet: {hook['about']}"
        c.put(x, y, text, GREEN if on else DIM, most=wide)
        y += 1
    y += high > 14
    rows = sample(w["pkg"]) if w["kind"] == "tools" else []
    tall = min(len(rows), end - y - 2)
    if tall >= 3:
        broad = min(wide, 54)
        c.frame(x, y, broad, tall + 2, mix(BG, EDGE, .7), "#0b0a08")
        for j, row in enumerate(rows[:tall]):
            px = x + 2
            for text, ink, ground, bold in row:
                room = x + broad - 2 - px
                if room > 0:
                    px = c.put(px, y + 1 + j, text[:room], PAINT[ink] if isinstance(ink, int) else ink, PAINT[ground] if isinstance(ground, int) else ground, bool(bold))


def road(app, c, y):
    """What is being done: a small cart on its way from here to there. Otherwise the last thing that happened."""
    j = app.busy
    if not j:
        if app.news:
            c.put(2, y, app.news[0], GREEN if app.news[1] else RED, most=c.wide - 4)
        return
    said, more = words.saying(j), len([o for o in app.jobs if o["stage"] == "waiting"])
    x = c.put(2, y, (j["name"] or "Everything"), GOLD, bold=True, most=20) + 2
    x = c.put(x, y, said + (f", {more} in line" if more and j["stage"] != "waiting" else ""), TEXT) + 2
    off = "c call off" if j["stage"] in ("waiting", "asking", "fetching") else ""
    end = c.wide - 2 - (len(off) + 2 if off else 0)
    if off:
        c.put(end + 1, y, "c", GOLD, bold=True)
        c.put(end + 3, y, off[2:], DIM)
        app.spots.append((end + 1, y, len(off), 1, app.call_off))
    cart = "[##]o"
    if end - x > 12:
        # fetching is the first half of the way, and working the second
        way = (j["part"] / 2 if j["stage"] == "fetching" else .5 + j["part"] / 2 if j["stage"] == "working" else 0) * (end - x - len(cart))
        c.put(x, y, "_" * (end - x), mix(BG, EDGE, .5))
        c.put(x, y, "=" * int(way), EDGE)
        c.put(x + int(way), y, cart, GOLD, bold=True)


def foot(app, c, y):
    """The keys that do something right now"""
    w = app.ware
    if app.popup:
        keys = app.popup.keys
    elif app.typing:
        keys = (("Enter", "to the wares"), ("Esc", "never mind"))
    else:
        main = "look" if w and app.job(w) else "try, remove..." if w and w.get("here") else "install"
        keys = (("↑↓", "choose"), ("←→", "shelf"), *((("Enter", main),) if w else ()), ("/", "search"), ("Tab", "shop" if app.page == "pack" else "pack"), ("u", "update"), ("?", "help"), ("q", "leave"))
    c.fill(0, y, c.wide, 1, PANEL)
    x = 2
    for key, what in keys:
        if x + len(key) + len(what) + 1 > c.wide - 1:
            break
        x = c.put(x, y, key, GOLD, bold=True)
        x = c.put(x + 1, y, what, DIM) + 3


def box(app, c):
    """A question in front of everything else"""
    p = app.popup
    wide = min(c.wide - 4, max(46, min(64, max([len(p.title) + 6, *(len(o[0]) + len(o[1]) + 10 for o in p.options)]))))
    body = [(t, ink) for text, ink in p.lines() for t in (words.wrap(text, wide - 6) or [""])]
    high = len(body) + len(p.options) + 4 + bool(body and p.options) + (2 if p.asks else 0)
    body = body[:max(0, len(body) - max(0, high - c.high + 1))]
    high = min(high, c.high - 1)
    x, y = (c.wide - wide) // 2, max(0, (c.high - high) // 2)
    c.frame(x, y, wide, high, GOLD if p.asks else EDGE, PANEL)
    c.put(x + 3, y, f" {p.title} ", GOLD, PANEL, True)
    y += 2
    for text, ink in body:
        c.put(x + 3, y, text, ink)
        y += 1
    y += bool(body and p.options)
    if p.asks:
        c.fill(x + 3, y + 1, wide - 6, 1, RAISED)
        c.put(x + 4, y + 1, "•" * min(len(p.typed), wide - 9), TEXT)
        c.put(x + 4 + min(len(p.typed), wide - 9), y + 1, "_", GOLD, bold=True)
    for i, (name, note, _) in enumerate(p.options):
        app.spots.append((x + 2, y, wide - 4, 1, lambda n=i: app.choose(n)))
        on = i == p.at
        if on:
            c.fill(x + 2, y, wide - 4, 1, SELECTED)
        c.put(x + 3, y, "›" if on else " ", GOLD, bold=True)
        end = c.put(x + 5, y, name, GOLD if on else TEXT, bold=on)
        c.put(end + 2, y, note, DIM, most=x + wide - 4 - end - 2)
        y += 1
