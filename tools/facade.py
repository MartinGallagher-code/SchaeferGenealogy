"""The two half-timbered houses on the front page: a family tree drawn as a street front.

Ground floor: Frank and Frances. First floor: their parents at the windows. Second floor: the grandparents.
Every roof tile is one ancestor further back."""
import html

from charts import BEAM, COLOUR, INK, PLASTER, SOFT, line, link, rect, split, text
from content import life, numbers

esc = html.escape
W, TIMBER = 560, 13
TILE = {"Documented": "#a8351f", "Probable": "#cf7a55", "Open": "#8d6e63"}


def post(x, y, h, w=TIMBER):
    return rect(x, y, w, h, BEAM)


def brace(x1, y1, x2, y2):
    return line([(x1, y1), (x2, y2)], BEAM, TIMBER)


def cross(x, y, w, h):
    """An Andreaskreuz, the crossed braces of a timbered wall."""
    return brace(x, y, x + w, y + h) + brace(x + w, y, x, y + h)


def pegs(y, xs):
    return "".join(f'<circle cx="{x}" cy="{y}" r="2" fill="#2f0d0a"/>' for x in xs)


def number_plate(x, y, n):
    return f'<rect x="{x}" y="{y}" width="26" height="19" rx="3" fill="#1b3f94" stroke="#fff" stroke-width="1.4"/>' + text(x + 13, y + 14.5, str(n), 13, "middle", "#fff", "din")


def roof(lib, lines, top):
    """Courses of flat tiles. The eaves hold the great-grandparents, the ridge the oldest ancestors found."""
    half, rows, body = 11, 10, rect(0, top, W, 216, "#6d4034")
    tw, th = W / 22, 27
    for side, key in enumerate(lines):
        people = {}
        for p in lib.people.values():
            if p["line"] == key and numbers(p) and min(numbers(p)) > 7:
                people[min(numbers(p))] = p
        people = [people[n] for n in sorted(people)]
        for row in range(rows):
            for col in range(half):
                i = row * half + col
                x = (side * half + col) * tw + (tw / 2 if row % 2 else 0)
                y = top + 216 - 21 * (row + 1)
                p = people[i] if i < len(people) else None
                shape = f'<path d="M{x + .8:.1f},{y:.1f} h{tw - 1.6:.1f} v{th - 9} a{tw / 2 - .8:.1f},9 0 0 1 -{tw - 1.6:.1f},0z" fill="{TILE[p["standing"]] if p else "#9aa09c"}" stroke="#4a241b" stroke-width=".8"/>'
                if x + tw > W + 1:  # the last tile of an odd course also closes the gap at its start
                    body += f'<path d="M{.8 - tw / 2:.1f},{y:.1f} h{tw - 1.6:.1f} v{th - 9} a{tw / 2 - .8:.1f},9 0 0 1 -{tw - 1.6:.1f},0z" fill="#9aa09c" stroke="#4a241b" stroke-width=".8"/>'
                body = body + (link(p, f'<g class="tile">{shape}</g>') if p else shape)
    return f'<clipPath id="roof-{lines[0]}"><rect x="0" y="{top}" width="{W}" height="216"/></clipPath><g clip-path="url(#roof-{lines[0]})">{body}</g>'


def window(x, y, person, picture, colour, chapter):
    """A window with shutters, a portrait, a flower box and the name on the sill."""
    w, h = 118, 142
    slats = lambda sx: rect(sx, y, 40, h, colour, ' stroke="#1d1b19" stroke-width="1.5"') + "".join(line([(sx + 6, y + 12 + i * 11), (sx + 34, y + 12 + i * 11)], "rgba(0,0,0,.35)", 2) for i in range(11))
    body = slats(x - 44) + slats(x + w + 4)
    body += rect(x - 5, y - 5, w + 10, h + 10, "#fff", ' stroke="#1d1b19" stroke-width="1.5"')
    body += f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><image href="pictures/{picture}.jpg" width="{w}" height="{h}" preserveAspectRatio="xMidYMin slice"/></svg>'
    body += rect(x - 12, y + h + 5, w + 24, 13, "#8a5a3b", ' stroke="#1d1b19" stroke-width="1"')
    for i in range(11):
        fx = x - 6 + i * (w + 12) / 10
        body += f'<circle cx="{fx:.0f}" cy="{y + h + (1 if i % 2 else 4)}" r="5.5" fill="#3d7d3a"/><circle cx="{fx:.0f}" cy="{y + h - (3 if i % 2 else 0)}" r="3.6" fill="#c8102e"/>'
    first, last = person["name"].rsplit(" ", 1)
    body += text(x + w / 2, y + h + 37, person["name"], 17, "middle", INK, "b") + text(x + w / 2, y + h + 54, life(person), 13, "middle", SOFT)
    return f'<a href="{chapter}" class="window"><title>{esc(person["name"])}: the chapter</title>{body}</a>'


def house(lib, lines, portraits, chapters, child, married, chapter_link):
    top, second, first, rail, ground, H = 26, 242, 372, 634, 694, 922
    body = rect(0, second, W, ground - second, PLASTER) + roof(lib, lines, top)
    body += rect(-4, top - 8, W + 8, 12, "#5a2a20", ' rx="5"') + rect(-6, second - 6, W + 12, 9, "#3b1a13")
    # second floor: four grandparents
    qw = (W - TIMBER) / 4
    for i, (key, n) in enumerate([(lines[0], 2), (lines[0], 3), (lines[1], 2), (lines[1], 3)] if lines[0] != "basbagill" else [("basbagill", 2), ("basbagill", 3), ("seberig", 2), ("seberig", 3)]):
        p, x = lib.by_number[key, n], i * qw + TIMBER
        cell = rect(x, second + 3, qw - TIMBER, 112, PLASTER)
        names = split(p["name"], 13)
        words = p["name"].split(" ")
        names = [" ".join(words[:-1]), words[-1]]
        for k, t in enumerate(names):
            cell += text(x + (qw - TIMBER) / 2, second + 46 + k * 18, t, 15, "middle", INK, "b")
        cell += text(x + (qw - TIMBER) / 2, second + 84, life(p).replace(" – after", "–after"), 12.5, "middle", SOFT)
        body += link(p, f'<g class="cell">{cell}</g>')
    for i in range(5):
        body += post(i * qw, second, first - second)
    # the beam with the inscription
    beam = lambda y, words: rect(-3, y, W + 6, 34, BEAM) + pegs(y + 17, (10, W - 10)) + line([(0, y + 5), (W, y + 5)], "rgba(255,255,255,.16)", 1) + line([(0, y + 28), (W, y + 28)], "rgba(0,0,0,.35)", 1.5) + text(W / 2, y + 25, words, 23, "middle", "#f3dfae", "fraktur")
    # first floor: two windows above a band of crossed braces
    step = (W - TIMBER) / 8
    for i in range(8):
        body += cross(i * step + TIMBER / 2, rail, step, ground - rail)
    body += "".join(post(i * step, rail, ground - rail) for i in range(9)) + rect(0, rail - 4, W, TIMBER, BEAM)
    body += post(0, first, ground - first) + post(W - TIMBER, first, ground - first) + post((W - TIMBER) / 2, first, ground - first)
    body += beam(first - 14, married)
    for i, key in enumerate(lines):
        body += window(81 + i * 280, first + 40, lib.by_number[key, 1], portraits[i], COLOUR[key], chapters[i])
    # ground floor
    wall = "".join(rect((i % 2) * -22 + j * 62, ground + 22 + i * 30, 60, 28, ["#d3ac92", "#cfa488", "#dcbca6", "#c99d82"][(i * 3 + j) % 4]) for i in range(7) for j in range(10) if (i % 2) * -22 + j * 62 < W)
    body += f'<clipPath id="wall-{lines[0]}"><rect x="0" y="{ground}" width="{W}" height="{H - ground}"/></clipPath><g clip-path="url(#wall-{lines[0]})">{rect(0, ground, W, H - ground, "#d9b9a3")}{wall}</g>'
    body += beam(ground - 12, child["inscription"])
    dx, dy = W / 2 - 74, ground + 58
    door = f'<path d="M{dx - 14},{H} V{dy + 58} A88,88 0 0 1 {dx + 162},{dy + 58} V{H}z" fill="#b98468" stroke="#1d1b19" stroke-width="1.5"/>'
    door += f'<path d="M{dx},{H} V{dy + 60} A74,74 0 0 1 {dx + 148},{dy + 60} V{H}z" fill="#24502f" stroke="#1d1b19" stroke-width="2"/>'
    door += line([(dx + 74, dy - 14), (dx + 74, H)], "#173820", 3) + "".join(rect(dx + 14 + k * 66, dy + 118, 54, 46, "none", ' stroke="#173820" stroke-width="3"') for k in range(2)) + f'<circle cx="{dx + 84}" cy="{dy + 108}" r="4.5" fill="#f3c64a"/>'
    door += f'<rect x="{dx + 8}" y="{dy + 34}" width="132" height="58" rx="5" fill="#1b3f94" stroke="#fff" stroke-width="2.5"/>' + text(dx + 74, dy + 59, child["name"], 16, "middle", "#fff", "din") + text(dx + 74, dy + 80, child["life"], 14, "middle", "#fff", "din")
    body += f'<a href="{chapter_link}" class="door"><title>{esc(child["name"])}: the chapter</title>{door}</a>'
    for x, picture in zip((36, W - 140), child["pictures"]):
        pane = rect(x, ground + 56, 104, 118, "#fff", ' stroke="#1d1b19" stroke-width="1.5"')
        pane += f'<svg x="{x + 6}" y="{ground + 62}" width="92" height="106" viewBox="0 0 92 106"><image href="pictures/{picture}.jpg" width="92" height="106" preserveAspectRatio="xMidYMin slice"/></svg>'
        body += f'<a href="{chapter_link}"><title>{esc(child["name"])}</title>{pane}</a>' + rect(x - 8, ground + 174, 120, 11, "#b98468", ' stroke="#1d1b19" stroke-width="1"')
    return f'<svg class="house" viewBox="-8 14 {W + 16} {H - 14}" role="img" aria-label="{esc(child["name"])}, with parents, grandparents and older ancestors, drawn as a house">{body}</svg>'


def street(lib, root=""):
    frank = dict(name="Frank Schaefer", life="1893 – 1987", inscription="Frank Schaefer · Columbus 1893", pictures=("frank-schaefer", "frank-schaefer-older"))
    frances = dict(name="Frances Basbagill", life="1901 – 1970", inscription="Frances Basbagill · Columbus 1901", pictures=("frances-basbagill", "frances-1969"))
    a = house(lib, ("schaefer", "schneider"), ("adam-schaefer", "elisabeth-schneider"), ("adam-schaefer.html", "elisabeth-schneider.html"), frank, "Adam & Elisabeth · married 1888", "frank-and-frances.html")
    b = house(lib, ("basbagill", "seberig"), ("joseph-basbagill", "elizabeth-seberig"), ("joseph-basbagill.html", "elizabeth-seberig.html"), frances, "Joseph & Elizabeth · married 1883", "frank-and-frances.html")
    return f'<div class="street"><div>{a}</div><div>{b}</div></div>'
