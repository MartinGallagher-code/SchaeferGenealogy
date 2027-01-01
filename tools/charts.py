"""The charts and maps, drawn as SVG. Every function returns a string that is set straight into a page."""
import html, json, math, os, re

from content import LINES, ROOT, life

INK, SOFT, BEAM, PLASTER, WATER = "#1d1b19", "#5c5a55", "#5e1c17", "#fbfcfa", "#8db9d6"
COLOUR = {"schaefer": "#9b2018", "schneider": "#a56300", "basbagill": "#1f6b3a", "seberig": "#1b4593"}
CHAPTER = {"adam": "schaefer", "elisabeth": "schneider", "joseph": "basbagill", "elizabeth": "seberig"}
esc = html.escape


def data(name):
    return json.load(open(os.path.join(ROOT, "tools/maps", name + ".json"), encoding="utf-8"))


def svg(w, h, body, label, cls=""):
    return f'<svg class="chart {cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label, True)}" style="--w:{w}px">{body}</svg>'


def text(x, y, s, size=13, anchor="start", fill=INK, cls="", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" class="{cls}"{extra}>{esc(s)}</text>'


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"{extra}/>'


def line(points, colour, width, extra=""):
    return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="none" stroke="{colour}" stroke-width="{width}"{extra}/>'


def link(person, body):
    return f'<a href="people/{person["id"]}.html"><title>{esc(person["name"])}, {esc(life(person))}</title>{body}</a>'


def split(name, limit):
    """A name on one or two lines."""
    name = re.sub(r" \((?!name).*?\)|, (?:first )?wife of.*|, daughter of.*| the (?:younger|elder)$", "", name)
    if len(name) <= limit:
        return [name]
    words = name.split(" ")
    return [" ".join(words[:-1]), words[-1]]


def panel(x, y, w, h, person, number=None, size=13.5):
    """One person as a plastered panel between the beams. A solid frame is documented, a broken one probable, a dotted one open."""
    dash = {"Documented": "", "Probable": ' stroke-dasharray="7 4"'}.get(person["standing"], ' stroke-dasharray="2 4"')
    names = split(person["name"], int(w / size * 1.85))
    top = y + h / 2 - (len(names) - 1) * size * .55 - 2
    body = rect(x, y, w, h, PLASTER, f' stroke="{BEAM}" stroke-width="2"{dash}')
    for i, n in enumerate(names):
        body += text(x + w / 2, top + i * size * 1.08, n, size, "middle", cls="b")
    body += text(x + w / 2, y + h - 7, life(person), size - 2.5, "middle", SOFT)
    return link(person, f'<g class="panel">{body}</g>')


def pedigree(lib, who):
    """Five generations, left to right, held together by beams."""
    key, W, H, bw, gap = CHAPTER[who], 1126, 1000, 190, 42
    place, body, beams = {}, "", ""
    for g in range(5):
        for i in range(2 ** g):
            n = 2 ** g + i
            if (key, n) in lib.by_number:
                place[n] = (g * (bw + gap) + 4, (i + .5) * H / 2 ** g + 4)
    for n, (x, y) in place.items():
        if n > 1:
            px, py = place[n // 2]
            mid = x - gap / 2
            beams += line([(px + bw, py), (mid, py), (mid, y), (x, y)], BEAM, 5, ' stroke-linejoin="miter"')
    for n, (x, y) in place.items():
        h = 54 if n > 7 else 62
        body += panel(x, y - h / 2, bw, h, lib.by_number[key, n], n, 13.5 if n > 7 else 15)
    return svg(W, H + 10, beams + body, f"Family tree of {LINES[key]}, five generations", "wide")


def bars(who):
    rows, x0, x1 = data("families")[who], 210, 900
    lo = math.floor((min(a for _, a, _ in rows)) / 50) * 50
    hi, step = 1950, 24
    sx = lambda y: x0 + (y - lo) * (x1 - x0) / (hi - lo)
    H, body = len(rows) * step + 44, ""
    for y in range(lo, hi + 1, 50):
        body += line([(sx(y), 4), (sx(y), H - 32)], "#d4d8d2", 1) + text(sx(y), H - 12, str(y), 12, "middle", SOFT)
    for i, (name, a, b) in enumerate(rows):
        y = 8 + i * step
        body += rect(sx(a), y, max(4, sx(b) - sx(a)), 15, COLOUR[CHAPTER[who]], ' opacity=".88"')
        body += text(sx(a) - 8, y + 12, f"{name}, {a}", 13, "end")
    return svg(920, H, body, "Families and the years in which they are found")


# ---------------------------------------------------------------- maps
REGION = {
    "adam": [((9.79, 10.005), (50.085, 50.195), ["Untererthal", "Diebach", "Hammelburg", "Machtilshausen"], {"Obererthal": (50.164, 9.898), "Thulba": (50.177, 9.921)}, 2),
             ((9.60, 10.20), (49.62, 50.20), ["Untererthal", "Hammelburg", "Zell am Main", "Kirchheim"], {"Würzburg": (49.794, 9.932)}, 10)],
    "elisabeth": [((7.62, 8.09), (49.545, 49.755), ["Katzenbach", "Würzweiler", "Rockenhausen", "Bayerfeld", "Dielkirchen", "Falkenstein", "Winnweiler", "Gundersweiler", "Obermoschel", "Göllheim"], {}, 5),
                  ((6.45, 8.65), (49.12, 50.12), ["Katzenbach", "Homburg"], {"Trier": (49.757, 6.641), "Kusel": (49.539, 7.404), "Mainz": (49.999, 8.274), "Speyer": (49.317, 8.441)}, 25)],
    "joseph": [((7.02, 7.33), (48.700, 48.826), ["Vescheim", "Mittelbronn", "Lutzelbourg", "Henridorff", "Hangviller", "Berling", "Brouviller"], {"Phalsbourg": (48.766, 7.259), "Dannelbourg": (48.742, 7.236), "Sarrebourg": (48.735, 7.053)}, 2),
               ((4.9, 17.4), (47.9, 50.9), ["Vescheim", "Sankt Wendel", "Česká Třebová", "Grassendorf"], {"Metz": (49.119, 6.176), "Strasbourg": (48.573, 7.752), "Prague": (50.087, 14.42)}, 100)],
    "elizabeth": [((9.03, 9.66), (49.555, 50.03), ["Miltenberg", "Mönchberg", "Röllbach", "Erlenbach am Main", "Schippach", "Rück", "Weilbach", "Walldürn", "Lohr am Main"], {"Wertheim": (49.760, 9.517), "Aschaffenburg": (49.974, 9.145), "Eichenbühl": (49.703, 9.331), "Wintersbach": (49.862, 9.311)}, 10)],
}
NUDGE = {("Vescheim", True): (-1, 16), ("Sankt Wendel", True): (-1, -14), ("Grassendorf", True): (1, 14), "Strasbourg": (1, 14), ("Česká Třebová", True): (-1, 24), "Speyer": (-1, 0), ("Katzenbach", False): (-1, 2), "Diebach": (-1, 0), "Schippach": (-1, -14), "Erlenbach am Main": (1, 8), "Miltenberg": (1, 24), "Brouviller": (-1, 0), "Rück": (1, -4), "Obermoschel": (-1, 0), "Bayerfeld": (-1, -6), "Dielkirchen": (-1, 8), "Katzenbach": (-1, 2), "Henridorff": (-1, 10), "Dannelbourg": (-1, -4), "Vescheim": (-1, 0), "Hangviller": (1, -6), "Berling": (1, 8), "Mittelbronn": (1, 0), "Lohr am Main": (-1, 0), "Machtilshausen": (1, 8), "Weilbach": (-1, 0), "Winnweiler": (-1, 0), "Kirchheim": (-1, 0), "Zell am Main": (-1, 0), "Röllbach": (-1, 8), "Göllheim": (-1, -4)}


def mercator(lo, la, w):
    k = math.cos(math.radians(sum(la) / 2))
    scale = w / ((lo[1] - lo[0]) * k)
    h = (la[1] - la[0]) * scale
    return lambda lat, lon: ((lon - lo[0]) * k * scale, (la[1] - lat) * scale), h, scale / 111.32


def town_sign(x, y, place, side=1, dy=0, size=14):
    """A small town sign on the map, in the colours of its country."""
    look = {"de": ("#ffce00", "#111", "#111"), "fr": ("#fff", "#c8102e", "#111"), "cz": ("#fff", "#111", "#111"), "us": ("#0c6b3f", "#fff", "#fff")}[place["country"]]
    w = len(place["name"]) * size * .56 + 16
    bx, by = (x + 9 if side > 0 else x - 9 - w), y - 11 + dy
    body = line([(x, y), (bx if side > 0 else bx + w, by + 11)], INK, 1.4)
    body += f'<rect x="{bx:.1f}" y="{by:.1f}" width="{w:.1f}" height="22" rx="4" fill="{look[0]}" stroke="{look[1]}" stroke-width="2"/>'
    body += text(bx + w / 2, by + 16, place["name"], size, "middle", look[2], "din")
    return f'<a href="places/{place["id"]}.html"><circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{INK}"/>{body}</a>'


def region(lib, who):
    return '<div class="maps">' + "".join(region_map(lib, who, *view) for view in REGION[who]) + "</div>"


def region_map(lib, who, lo, la, names, other, km):
    W, far = 760, lo[1] - lo[0] > 5
    at, H, per_km = mercator(lo, la, W)
    body = rect(0, 0, W, H, "#e9eee6")
    margin = (la[1] - la[0]) * .1
    for river in data(who)["rivers"]:
        kind, name, pts = river if len(river) == 3 else ("", *river)
        if kind and (kind == "far") != far:
            continue
        if far and name not in ("Main", "Rhein", "Neckar", "Elbe", "Vltava"):
            continue
        inside = [at(*p) for p in pts if la[0] - margin < p[0] < la[1] + margin and lo[0] - margin < p[1] < lo[1] + margin]
        if len(inside) > 1:
            body += line(inside, WATER, 4.5 if name in ("Main", "Fränkische Saale", "Rhein") else 2.5, ' stroke-linecap="round" stroke-linejoin="round"')
    for name, (lat, lon) in other.items():
        x, y = at(lat, lon)
        side, dy = NUDGE.get(name, (1, 0))
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{SOFT}"/>' + text(x + 9 * side, y + 5 + dy, name, 15, "start" if side > 0 else "end", SOFT)
    for name in names:
        p = lib.place(name)
        x, y = at(*map(float, p["at"].split(", ")))
        side, dy = NUDGE.get((name, far), NUDGE.get(name, (1, 0)))
        body += town_sign(x, y, p, side, dy, 16)
    body += line([(20, H - 20), (20 + km * per_km, H - 20)], INK, 4) + text(20, H - 30, f"{km} km", 14)
    return svg(W, round(H), body, "Map of " + ", ".join(names), "map")


def europe(lib):
    lo, la, W = (2.6, 17.6), (47.6, 54.0), 1000
    at, H, per_km = mercator(lo, la, W)
    m, body = data("europe"), rect(0, 0, W, H, "#e9eee6")
    clip = lambda pts: [at(*p) for p in pts if la[0] - 1 < p[0] < la[1] + 1 and lo[0] - 1.5 < p[1] < lo[1] + 1.5]
    for b in m["borders"]:
        body += line(clip(b), "#a9b0a3", 1.6)
    for n, r in m["rivers"]:
        if n in ("Rhine", "Rhein", "Elbe", "Danube", "Waal", "Lek", "Nederrijn"):
            body += line(clip(r), WATER, 2.6)
    for kind, n, r in data("joseph")["rivers"]:
        if kind == "far" and n == "Main":
            body += line(clip(r), WATER, 2.2)
    def arc(a, b, colour, bend):
        (x1, y1), (x2, y2) = at(*a), at(*b)
        cx, cy = (x1 + x2) / 2 - (y2 - y1) * bend, (y1 + y2) / 2 + (x2 - x1) * bend
        return f'<path d="M{x1:.0f},{y1:.0f} Q{cx:.0f},{cy:.0f} {x2:.0f},{y2:.0f}" fill="none" stroke="{colour}" stroke-width="2.6" stroke-dasharray="9 7" marker-end="url(#tip)"/>'
    body += f'<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10z" fill="{INK}"/></marker></defs>'
    body += arc((49.637, 7.797), (51.16, 4.46), COLOUR["schneider"], -.12) + arc((49.702, 9.256), (53.0, 8.8), COLOUR["seberig"], .12) + arc((49.902, 16.447), (48.77, 7.42), COLOUR["basbagill"], .18)
    for name, lat, lon, side in (("Antwerp", 51.22, 4.40, 1), ("Bremen", 53.08, 8.80, 1), ("Prague", 50.087, 14.42, -1)):
        x, y = at(lat, lon)
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{INK}"/>' + text(x + 10 * side, y + 5, name, 16, "start" if side > 0 else "end")
    for who, name, label, side, dy in (("schaefer", "Kirchheim", "Adam", 1, 12), ("schneider", "Katzenbach", "Elisabeth", -1, -10), ("basbagill", "Vescheim", "Joseph", -1, 10), ("seberig", "Miltenberg", "Elizabeth", 1, -26), (None, "Česká Třebová", "", -1, 24)):
        p = lib.place(name)
        x, y = at(*map(float, p["at"].split(", ")))
        body += town_sign(x, y, p, side, dy, 16)
        if who:
            w = len(name) * 16 * .56 + 16
            tx = x + 9 + w + 8 if side > 0 else x - 9 - w - 8
            body += text(tx, y + dy + 6, label, 17, "start" if side > 0 else "end", COLOUR[who], "b")
    for t, lat, lon in (("FRANCE", 48.35, 4.9), ("GERMANY", 51.7, 11.3), ("BELGIUM", 50.45, 4.9), ("CZECH REPUBLIC", 49.25, 15.2), ("NORTH SEA", 53.4, 4.6)):
        x, y = at(lat, lon)
        body += text(x, y, t, 13, "middle", "#7d8577", extra=' letter-spacing="2"')
    body += line([(W - 40 - 200 * per_km, H - 24), (W - 40, H - 24)], INK, 4) + text(W - 40, H - 34, "200 km", 14, "end")
    return svg(W, round(H), body, "Map of the four birthplaces in Europe", "map")


def columbus():
    lo, la, W = (-83.0205, -82.9665), (39.9365, 39.9655), 1000
    at, H, per_km = mercator(lo, la, W)
    m, body = data("columbus"), rect(0, 0, W, H, "#edf0ea")
    inside = lambda pts: [at(*p) for p in pts if la[0] - .004 < p[0] < la[1] + .004 and lo[0] - .004 < p[1] < lo[1] + .004]
    for kind, pts in m["other"]:
        pts = inside(pts)
        if len(pts) > 1:
            body += line(pts, WATER if kind == "water" else "#fff", 9 if kind == "water" else 4)
    for name, pts in m["streets"]:
        hot, pts = name in ("Mohawk Street", "Jaeger Street"), inside(pts)
        if len(pts) > 1:
            body += line(pts, COLOUR["basbagill"] if hot else "#fff", 8 if hot else 5, ' stroke-linecap="round"' + (' opacity=".7"' if hot else ""))
    red, green, both = COLOUR["schaefer"], COLOUR["basbagill"], COLOUR["schneider"]
    spots = [(39.95514, -82.9947, red, ["Adam’s meat market", "346 South Fourth, 1888–94"], 1, -8), (39.95236, -82.99238, red, ["Joseph Schaefer’s meat market", "458 South Fifth, 1888–1931"], 1, 0),
             (39.94106, -82.97581, red, ["Adam and Elisabeth", "757 Germania, now Stewart", "Avenue, from 1898"], -1, 40), (39.95356, -83.00455, green, ["Joseph and Elizabeth", "397 Short Avenue, 1900"], -1, 0),
             (39.95039, -82.99266, green, ["Martin Basbagill", "601 South Fifth, 1934"], -1, 8), (39.94206, -82.97806, both, ["Joseph Anton Seberig and", "Mary Basbagill, 691 Siebert", "Street, by 1923"], -1, -46), (39.95885, -82.9935, INK, ["Holy Cross Church"], 1, 2)]
    for lat, lon, colour, words, side, dy in spots:
        x, y = at(lat, lon)
        w = max(map(len, words)) * 7.4 + 16
        bx, by = x + 14 if side > 0 else x - 14 - w, y + dy - len(words) * 9 - 4
        body += line([(x, y), (bx if side > 0 else bx + w, by + len(words) * 9 + 4)], colour, 2)
        body += rect(bx, by, w, len(words) * 18 + 8, "#fff", f' stroke="{colour}" stroke-width="2" rx="3"') + f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{colour}" stroke="#fff" stroke-width="2"/>'
        for i, t in enumerate(words):
            body += text(bx + 8, by + 18 + i * 18, t, 14, fill=INK, cls="b" if i == 0 else "")
    for t, lat, lon, turn in (("Mohawk Street, 1887", 39.9445, -82.9962, 86), ("Jaeger Street, 1920", 39.9476, -82.9886, 88)):
        x, y = at(lat, lon)
        body += text(x, y, t, 14, "middle", green, extra=f' transform="rotate({turn} {x:.0f} {y:.0f})"')
    x, y = at(39.9618, -83.0098)
    body += text(x, y, "Scioto River", 14, "middle", "#3d7ca6") + line([(24, H - 24), (24 + .5 * per_km, H - 24)], INK, 4) + text(24, H - 34, "500 m", 13)
    return svg(W, round(H), body, "Map of the South Side of Columbus", "map")


# ---------------------------------------------------------------- charts of their own
def boxes(items, links, w, h, label, notes=()):
    """items: key -> (x, y, lines, colour); links: lists of points."""
    body = "".join(line(p, BEAM, 4) for p in links)
    for x, y, lines, colour, bw in items.values():
        bh = 18 * len(lines) + 14
        body += rect(x - bw / 2, y - bh / 2, bw, bh, PLASTER, f' stroke="{colour}" stroke-width="2.5"')
        for i, t in enumerate(lines):
            body += text(x, y - bh / 2 + 22 + i * 18, t, 14 if i == 0 else 12.5, "middle", INK if i == 0 else SOFT, "b" if i == 0 else "")
    for x, y, t, anchor in notes:
        body += text(x, y, t, 13.5, anchor, SOFT, "i")
    return svg(w, h, body, label)


def adam_cousins():
    r = COLOUR["schaefer"]
    at = {"top": (400, 34, ["Peter Nübling and Anna Scholl", "married 1701"], SOFT, 250), "pet": (230, 124, ["Peter Nübling", "1705–1785"], SOFT, 170), "joh": (600, 124, ["Johannes Nübling", "born 1711"], SOFT, 170),
          "am": (230, 214, ["Anna Maria Nübling", "and Johannes Fischer"], SOFT, 190), "ca": (600, 214, ["Catharina Nübling", "and Elias Scholl"], SOFT, 190),
          "bar": (110, 304, ["Barbara Fischer", "and Johann Schäfer"], SOFT, 180), "fa": (350, 304, ["Franz Adam Fischer", "1790–1875"], SOFT, 180), "cs": (600, 304, ["Catharina Scholl", "1797–1852"], SOFT, 180),
          "gf": (110, 404, ["Georg Franz Schäfer", "1821–1876"], r, 190), "ka": (475, 404, ["Katharina Fischer", "born 1822"], r, 190)}
    links = [[(400, 60), (400, 79), (230, 79), (230, 100)], [(400, 60), (400, 79), (600, 79), (600, 100)], [(230, 148), (230, 190)], [(600, 148), (600, 190)], [(230, 238), (230, 259), (110, 259), (110, 280)], [(230, 238), (230, 259), (350, 259), (350, 280)], [(600, 238), (600, 280)], [(110, 328), (110, 380)], [(440, 304), (510, 304)], [(475, 304), (475, 380)], [(205, 404), (380, 404)]]
    return boxes(at, links, 860, 450, "How Adam's parents were cousins", [(700, 128, "brothers", "start"), (710, 218, "first cousins", "start"), (700, 308, "second cousins, married 1817", "start"), (292, 396, "first cousins, married 1849", "middle")])


def adam_schaefer(lib):
    people = [lib.by_number["schaefer", n] for n in (256, 128, 64, 32, 16, 8, 4, 2, 1)]
    job = {0: "member of the village court", 4: "juror", 5: "juror", 6: "juror, then mayor", 7: "tenant farmer", 8: "butcher"}
    body = line([(40, 20), (40, 8 * 56 + 40)], BEAM, 9)
    for i, p in enumerate(people):
        y = 30 + i * 56
        wife = next((w for _, w in p["marriages"] if w), None)
        when = next((f.get("married", "") for f, w in p["marriages"] if w), "")
        body += f'<circle cx="40" cy="{y}" r="9" fill="{PLASTER}" stroke="{INK}" stroke-width="2.5"/>'
        body += link(p, text(66, y + 1, p["name"], 17, cls="b") + text(66, y + 19, ", ".join(t for t in (life(p), job.get(i)) if t), 13.5, fill=SOFT))
        if i == 8:
            body += text(440, y + 1, "married Elisabeth Schneider", 15) + text(440, y + 19, "9 May 1888", 13.5, fill=SOFT)
        elif wife:
            body += link(wife, text(440, y + 1, "married " + wife["name"], 15) + text(440, y + 19, when, 13.5, fill=SOFT))
        else:
            body += text(440, y + 1, "his wife in 1624 was named Barbara", 14, fill=SOFT)
    return svg(820, 520, body, "The Schäfers, father to son")


def adam_shops():
    rows = [("Joseph", [(1885, 1888, "307 South Fifth"), (1888, 1931, "458, later 466 South Fifth")], [(1894, "North Market, stall 31"), (1914, "North Market, stall 39")]),
            ("Adam", [(1886, 1887, "blacksmith"), (1887, 1888, "waiter"), (1888, 1895, "346 South Fourth"), (1898, 1901, "West Maple"), (1902, 1915, "butcher for others")], [(1897, "Central Market, stall 57")]),
            ("John", [(1887, 1889, "Neil House hotel"), (1889, 1890, "290 East Mound")], [(1894, "North Market, stall 27")])]
    sx, body = (lambda y: 90 + (y - 1884) * 17.4), ""
    for y in range(1885, 1932, 5):
        body += line([(sx(y), 10), (sx(y), 372)], "#d4d8d2", 1) + text(sx(y), 392, str(y), 12.5, "middle", SOFT)
    for i, (who, spans, stalls) in enumerate(rows):
        y = 60 + i * 122
        body += text(76, y + 17, who, 18, "end", cls="b")
        for k, (a, b, t) in enumerate(spans):
            shop = any(c.isdigit() for c in t) or "Maple" in t
            body += rect(sx(a), y, sx(b) - sx(a) - 2, 24, COLOUR["schaefer"] if shop else "#a9b0a3")
            if b - a > 5:
                body += text((sx(a) + sx(b)) / 2, y + 17, t, 13, "middle", "#fff" if shop else INK)
            else:
                dy = 40 + 17 * (k % 3)
                body += line([(sx(a) + 8, y + 24), (sx(a) + 8, y + dy - 11)], SOFT, 1) + text(sx(a) + 4, y + dy, t, 13)
        for a, t in stalls:
            body += f'<path d="M{sx(a)},{y - 24} l8,8 -8,8 -8,-8z" fill="#a56300"/>' + text(sx(a) + 13, y - 11, t, 13)
    return svg(940, 404, body, "Where the three butchers named Schaefer worked")


def elisabeth_children(lib):
    kids = [("Philipp", 1856, 0, "married 1882"), ("Ludwig", 1858, 0, ""), ("Jakob", 1860, 0, "probably to America, 1883"), ("Elisabeth", 1862, 1919, "to America 1883, died in Columbus 1919"), ("Johannes", 1864, 0, ""), ("Franz", 1865, 0, ""), ("Barbara", 1867, 0, "probably married 1890"),
            ("Christian", 1870, 1870, "lived eleven days"), ("Christian", 1871, 0, ""), ("Catharina", 1874, 1874, "lived eight days"), ("Maria", 1875, 0, "married a Kaiser, of Wendelsheim"), ("Georg", 1877, 0, ""), ("Catharina", 1879, 1884, "died aged four")]
    sx, body = (lambda y: 150 + (y - 1855) * 16), ""
    for y in range(1855, 1896, 5):
        body += line([(sx(y), 6), (sx(y), 408)], "#d4d8d2", 1) + text(sx(y), 428, str(y), 12.5, "middle", SOFT)
    for i, (n, a, d, t) in enumerate(kids):
        y, me = 22 + i * 30.5, n == "Elisabeth"
        colour = COLOUR["schneider"] if me else INK
        body += text(136, y + 5, f"{i + 1}.  {n}", 15, "end", colour, "b" if me else "")
        if d:
            body += rect(sx(a), y - 5, max(3, sx(min(d, 1896)) - sx(a)), 10, colour, ' opacity=".45"' if not me else "")
        body += f'<circle cx="{sx(a)}" cy="{y}" r="6.5" fill="{colour}"/>'
        body += text(sx(a) + 12 if not (d and d - a > 1) or me else sx(d) + 10, y - 9 if me else y + 5, f"{a}" + (f", {t}" if t else ""), 13.5, fill=INK)
    return svg(840, 440, body, "The thirteen children of Ludwig Schneider and Maria Anna Wammes")


def elisabeth_ship():
    rows = [(324, "Broschardt, Christian", "42", "m", 1), (325, "Elisabeth", "37", "f", 1), (326, "Jacob", "12", "m", 1), (327, "Georg", "9", "m", 1), (328, "Ludwig", "5", "m", 1), (329, "Carl", "2", "m", 1), (330, "Peter", "2 months", "m", 1),
            (331, "Gober, Ludwig", "", "m", 0), (332, "Catherine", "", "f", 0), (333, "Scheier, Philipp", "", "m", 0), (334, "Schneider, Jacob", "23", "m", 2), (335, "Elisabeth", "20", "f", 2)]
    body = rect(0, 0, 560, 30 + 31 * 12, "#fdfdf8", ' stroke="#9a9a90"')
    for x, t in ((14, "No."), (90, "Name"), (350, "Age"), (480, "Sex")):
        body += text(x, 21, t, 12.5, fill=SOFT)
    for i, (n, name, age, sex, kind) in enumerate(rows):
        y = 30 + i * 31
        body += rect(1, y, 558, 31, {0: "none", 1: "#dbe6ee", 2: "#f3dcae"}[kind]) + line([(0, y), (560, y)], "#a8bccb", 1)
        for x, t in ((14, str(n)), (90 if "," in name else 200, name), (350, age), (480, sex)):
            body += text(x, y + 21, t, 15, fill=INK if kind else SOFT, cls="i" + (" b" if kind == 2 else ""))
    for x in (76, 336, 466):
        body += line([(x, 0), (x, 402)], "#d79a93", 1.2)
    for i, t in enumerate(("Elisabetha Wammes, the sister of", "Elisabeth’s mother and Elisabeth’s", "godmother, with her husband", "and five sons")):
        body += text(580, 110 + i * 19, t, 14)
    for i, t in enumerate(("Elisabeth and", "her brother Jakob")):
        body += text(580, 364 + i * 19, t, 14, cls="b")
    return svg(830, 404, body, "Part of the list of the Belgenland")


def joseph_names():
    rows = [("1704–1787", "Pospischil, Bospischil, Bospissil", "Česká Třebová, in Latin and Czech", 0), ("1797", "Bosbischel", "Vescheim, in French", 1), ("1798", "Basbischel", "in German", 1), ("1800", "Basbachil", "in French", 1), ("1801", "Basbaschill", "in German", 1), ("1818", "Baspachil", "in French", 1), ("1821", "Bassagill", "the birth of Joseph’s father", 1), ("1849, 1850", "Basbagil", "the wedding, and Joseph’s birth", 1), ("1854", "Baspagil", "his father’s death", 1),
            ("1883", "Basbagill", "Columbus, Ohio: Joseph’s wedding", 2), ("1887", "Basbaschell", "the city directory", 2), ("1889", "Barbershill", "the birth of a daughter", 2), ("1900", "Basbaschiel", "the census", 2), ("1920", "Basbagill", "the census", 2), ("1922", "Basbigill", "the state’s index of deaths", 2)]
    body = ""
    for i, (y, name, where, land) in enumerate(rows):
        top = 6 + i * 33
        fill, edge, ink = (("#fff", "#111", "#111"), ("#fff", "#c8102e", "#111"), ("#0c6b3f", "#fff", "#fff"))[land]
        w = len(name) * 9.6 + 28
        body += text(112, top + 20, y, 14, "end", SOFT) + f'<rect x="128" y="{top}" width="{w}" height="28" rx="4" fill="{fill}" stroke="{edge}" stroke-width="2.4"/>' + text(128 + w / 2, top + 20, name, 17, "middle", ink, "din") + text(484, top + 20, where, 14, fill=SOFT)
    return svg(820, 506, body, "The spellings of the surname Basbagill")


def joseph_cousins():
    r = COLOUR["basbagill"]
    at = {"top": (370, 34, ["André Klein and Marie Heitz", "of Dannelbourg"], SOFT, 250), "a": (170, 134, ["Marguerite Klein", "wife of Jean Lhuillier"], SOFT, 220), "b": (570, 134, ["Anne Marie Klein", "wife of Adrien Beauve"], SOFT, 220), "c": (170, 234, ["Marie Lhuillier", "wife of Jean Baptiste Claudon"], SOFT, 240), "d": (570, 234, ["Anne Marie Beauve", "wife of Jean Nicolas Dulas"], SOFT, 240), "e": (170, 330, ["Dominique Claudon"], r, 200), "f": (570, 330, ["Marguerite Dulac"], r, 200)}
    links = [[(370, 60), (370, 84), (170, 84), (170, 330), (570, 330)], [(370, 84), (570, 84), (570, 330)]]
    return boxes(at, links, 740, 366, "How Dominique Claudon and Marguerite Dulac were related", [(370, 139, "sisters", "middle"), (370, 239, "first cousins", "middle"), (370, 318, "married 1762", "middle")])


def elizabeth_trades():
    ship, boat, council = COLOUR["schaefer"], COLOUR["seberig"], COLOUR["schneider"]
    col = lambda x, top, people: {f"{x}{i}": (x, top + i * 84, [n, t], c, 210) for i, (n, t, c) in enumerate(people)}
    at = {**col(120, 210, [("Matthaeus Seberich", "shipwright and boatman", ship), ("Franz Anton Seberich", "shipwright", ship), ("Franz Anton Seberich", "shipwright", ship), ("Philipp Joseph Seberich", "shipwright", ship), ("Martin Joseph Seberich", "boatman", boat), ("Elizabeth Seberig", "1858–1934", INK)]),
          **col(400, 294, [("Andreas Speth", "boatman", boat), ("Franz Nikolaus Späth", "boatman", boat)]), **col(680, 42, [("Stephan Klug", "councillor and treasurer", council), ("Jacob Klug", "boatman", boat), ("Johann Michael Klug", "boatman", boat)])}
    links = [[(120, 210), (120, 630)], [(680, 42), (680, 252), (400, 252), (400, 420), (120, 420)]]
    return boxes(at, links, 800, 668, "The river trades, father to son", [(590, 272, "his daughter Maria Elisabetha", "middle"), (270, 440, "his daughter Maria Juliana", "middle")])


def elizabeth_klug(lib):
    key = "seberig"
    spots = {21: (4, 480), 42: (236, 715 / 2), 43: (236, 780), 84: (468, 230), 85: (468, 470), 86: (468, 690), 87: (468, 890), 168: (700, 150), 169: (700, 290), 170: (700, 395), 171: (700, 520), 172: (700, 640), 173: (700, 720), 174: (700, 830), 175: (700, 945),
             336: (932, 105), 337: (932, 190), 342: (932, 480), 343: (932, 565), 348: (932, 760), 349: (932, 835), 350: (932, 910), 351: (932, 985)}
    job = {168: "councillor, treasurer", 170: "councillor", 174: "councillor", 350: "councillor", 84: "boatman", 42: "boatman"}
    body = beams = ""
    for n, (x, y) in spots.items():
        if n != 21:
            px, py = spots[n // 2]
            beams += line([(px + 190, py), (x - 21, py), (x - 21, y), (x, y)], BEAM, 5)
    for n, (x, y) in spots.items():
        p = dict(lib.by_number[key, n])
        if n == 21:
            p["name"], p["standing"] = "Maria Elisabetha Klug", "Probable"
        body += panel(x, y - 29, 190, 58, p, n)
        if n in job:
            w = len(job[n]) * 7 + 12
            body += rect(x + 190 - w - 4, y - 39, w, 18, COLOUR["schneider"] if "counc" in job[n] else COLOUR["seberig"], ' rx="2"') + text(x + 186 - w / 2, y - 26, job[n], 12, "middle", "#fff")
    return svg(1130, 1030, beams + body, "The ancestors of Maria Elisabetha Klug", "wide")


def lives():
    rows = [("Joseph Basbagill", "basbagill", 1850.2, 1868.5, 1922.1, "Vescheim", 40), ("Elizabeth Seberig", "seberig", 1858.3, 1881.4, 1934.05, "Miltenberg", 112), ("Elisabeth Schneider", "schneider", 1862.5, 1883.3, 1919.95, "Katzenbach", 212), ("Adam Schaefer", "schaefer", 1865.98, 1881.5, 1915.97, "Hof Sellenberg", 284)]
    sx, body = (lambda y: 175 + (y - 1849) * 9.1), ""
    for y in range(1850, 1940, 10):
        body += text(sx(y), 372, str(y), 12.5, "middle", SOFT) + line([(sx(y), 346), (sx(y), 354)], SOFT, 1)
    for x, words in ((1893.3, ("Frank", "born 1893")), (1901.98, ("Frances", "born 1901")), (1928.5, ("they marry", "1928"))):
        body += line([(sx(x), 22), (sx(x), 388)], SOFT, 1, ' stroke-dasharray="3 5"')
        for i, t in enumerate(words):
            body += text(sx(x), 404 + i * 17, t, 13.5, "middle")
    for name, key, a, b, c, home, y in rows:
        body += text(164, y + 20, name, 15.5, "end", cls="b") + rect(sx(a), y, sx(b) - sx(a), 30, COLOUR[key], ' opacity=".3"') + rect(sx(b), y, sx(c) - sx(b), 30, COLOUR[key])
        body += text((sx(a) + sx(b)) / 2, y + 20, home, 13, "middle") + text(sx(c) - 8, y + 20, str(int(c)), 13, "end", "#fff") + text(sx(a), y - 5, str(int(a)), 12.5, fill=SOFT) + text(sx(b), y - 5, ("about " if key == "basbagill" else "") + str(int(b)), 12.5, "middle", SOFT)
    for x, y1, y2, t in ((1883.05, 55, 127, "married January 1883"), (1888.35, 227, 299, "married May 1888")):
        body += line([(sx(x), y1), (sx(x), y2)], INK, 4) + f'<circle cx="{sx(x)}" cy="{y1}" r="6" fill="{INK}"/><circle cx="{sx(x)}" cy="{y2}" r="6" fill="{INK}"/>' + rect(sx(x) + 10, (y1 + y2) / 2 - 10, len(t) * 7.2 + 6, 20, "var(--wall)") + text(sx(x) + 13, (y1 + y2) / 2 + 5, t, 13.5)
    return svg(980, 430, body, "The four lives side by side")


def draw(lib, name, facade=None):
    who, _, what = name.partition("-")
    if what == "pedigree":
        return pedigree(lib, who)
    if what == "families":
        return bars(who)
    if what == "region":
        return region(lib, who)
    return {"adam-cousins": adam_cousins, "adam-schaefer": lambda: adam_schaefer(lib), "adam-shops": adam_shops, "elisabeth-children": lambda: elisabeth_children(lib), "elisabeth-ship": elisabeth_ship,
            "joseph-names": joseph_names, "joseph-cousins": joseph_cousins, "elizabeth-trades": elizabeth_trades, "elizabeth-klug": lambda: elizabeth_klug(lib), "europe": lambda: europe(lib), "columbus": columbus, "lives": lives, "tree": facade}[name]()
