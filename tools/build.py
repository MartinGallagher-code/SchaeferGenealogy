#!/usr/bin/env python3
"""Builds the website from the documents of this repository.

    python3 tools/build.py [OUT]        default OUT is _site

It needs nothing but Python 3.9 or later. GitHub runs it on every push to main and publishes the result."""
import html, json, math, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charts
import gedcom
import proof
from content import CHAPTER_LINE, CHILDREN, LINES, ROOT, Library, life, numbers, year
from facade import street

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "_site"))
SITE = "The Schaefers and the Basbagills"
REPO = "MartinGallagher-code/SchaeferGenealogy"
LAST = "Frank and Frances"
lib = Library()
esc = html.escape
MARK = {"Documented": ("doc", "Documented: a record of the time says so"), "Probable": ("prob", "Probable: several records fit together"), "Tradition": ("trad", "Tradition: handed down in the family"), "Open": ("open", "Open: a lead, or the records disagree")}
CHAPTERS = [(d["id"], re.sub(r"^\d-", "", d["id"]), d["title"]) for d in lib.story.values() if d["id"][0].isdigit()]
SHORT = {"1-introduction": "Introduction", "2-overview": "Overview", "3-adam-schaefer": "Adam", "4-elisabeth-schneider": "Elisabeth", "5-joseph-basbagill": "Joseph", "6-elizabeth-seberig": "Elizabeth", "7-columbus": "Columbus", "8-frank-and-frances": "Frank & Frances"}
mentioned = {}


def mark(word):
    cls, title = MARK[word]
    return f'<span class="mark {cls}" title="{title}"><span class="vh">({word.lower()})</span></span>'


class Text:
    """Turns the text of one page into HTML and remembers the records it uses."""

    def __init__(self, line=None, page=""):
        self.refs, self.line, self.page = [], line, page
        self.names = {}
        for p in lib.people.values():
            if numbers(p) and (p["line"] == line or line is None):
                for n in {p["name"], re.sub(r" \(.*?\)", "", p["name"]), re.sub(r" the (younger|elder)$", "", p["name"])}:
                    self.names.setdefault(n, []).append(p)
        for short, pid in {"Ludwig Schneider": "johann-ludwig-schneider-1827", "Philippina Zepp": "maria-philippina-zepp-1815", "Lazarus Wammes": "johann-lazarus-wammes-1736", "Maria Elisabetha Klug": "elisabetha-1722", "Johann Beringer": "johann-beringer-1745", "Urban Schneider": "johann-urban-schneider-1794"}.items():
            if pid in lib.people:
                self.names.setdefault(short, []).append(lib.people[pid])
        self.done = set()

    def number(self, code):
        if code not in self.refs:
            self.refs.append(code)
        return self.refs.index(code) + 1

    def person(self, name):
        found = self.names.get(name, [])
        if len(found) == 1:
            p = found[0]
            mentioned.setdefault(p["id"], [])
            if self.page and self.page not in mentioned[p["id"]]:
                mentioned[p["id"]].append(self.page)
            return f'<a class="name" href="people/{p["id"]}.html">{esc(name)}</a>'
        return f"<strong>{esc(name)}</strong>"

    def inline(self, t):
        out = ""
        for s in re.split(r"(\*\*.+?\*\*|\*.+?\*|\s?\[(?:Documented|Probable|Tradition|Open)\]|\s?\{[\w. -]+\})", t):
            if not s:
                continue
            bare = s.strip()
            if s.startswith("**"):
                out += self.person(s[2:-2])
            elif s.startswith("*") and len(s) > 2:
                out += f"<em>{esc(s[1:-1])}</em>"
            elif bare.startswith("[") and bare.endswith("]") and bare[1:-1] in MARK:
                word = bare[1:-1]
                spelled = not out or re.search(r"\b(is|are|was|were|only|all)$", out)
                out += ("\u00a0" if out else "") + (f"{word if not out else word.lower()}\u00a0" if spelled else "") + mark(word)
            elif bare.startswith("{"):
                ns = sorted((self.number(c), c) for c in bare[1:-1].split())
                out += '\u2060<sup class="ref">' + "".join(f'<a href="records/{lib.records[c]["book"]}.html#{c}" data-record="{c}">{n}</a>' for n, c in ns) + "</sup>"
            else:
                out += re.sub(r"&quot;(.+?)&quot;", "“\\1”", esc(s).replace("&#x27;", "’"))
        return out


def sign(place, tag="h2", note=""):
    """A heading as the town sign of its country."""
    extra = [x for x in (place.get("municipality"), place.get("district")) if x]
    if place["country"] == "us":
        body = f"<b>{esc(place['name'])}</b><small>Corp. Limit</small>"
    elif place["country"] == "de":
        body = f"<b>{esc(place['name'])}</b>" + "".join(f"<small>{esc(x)}</small>" for x in extra)
    else:
        body = f"<b>{esc(place['name'])}</b>"
    return f'<{tag} class="sign {place["country"]}" id="{place["id"]}">{body}</{tag}>{note}'


def heading(t):
    exact = lib.place(t) or (lib.place("Zell am Main") if t == "Zell" else None)
    if exact:
        return sign(exact)
    found = [p for p in lib.places.values() if re.search(rf"\b{re.escape(p['name'])}\b", t)]
    found.sort(key=lambda p: t.index(p["name"]))
    if found and not re.search(r"family|ancestors|crossing", t):
        rest = t
        signs = ""
        for p in found:
            signs += sign(p, "span").replace(f' id="{p["id"]}"', "")
            rest = rest.replace(p["name"], "", 1)
        return f'<h2 class="signs" id="{anchor(t)}"><span class="vh">{esc(t)}</span><span aria-hidden="true">{signs}</span></h2>'
    return f'<h2 class="beam" id="{anchor(t)}"><span>{esc(t)}</span></h2>'


def anchor(t):
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Č", "C"), ("ř", "r"), ("á", "a"), ("ě", "e")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def size(name):
    """Width and height of a JPEG, read from its header."""
    d = open(os.path.join(ROOT, "pictures", name + ".jpg"), "rb").read()
    i = 2
    while i < len(d):
        kind, length = d[i + 1], int.from_bytes(d[i + 2:i + 4], "big")
        if kind in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(d[i + 7:i + 9], "big"), int.from_bytes(d[i + 5:i + 7], "big")
        i += 2 + length


def credit(name):
    by, licence, url = lib.credits[name]
    words = esc(by) + (f", {esc(licence)}" if licence and licence not in by and "family" not in licence else "")
    return f'<a href="{esc(url, True)}">{words}</a>' if url else words


def photo(name, caption="", cls="", text=None):
    w, h = size(name)
    shape = "tall" if h > 1.15 * w else "wide" if w > 2.1 * h else ""
    shape = "small" if w < 500 else shape
    cap = (text.inline(caption) if text else esc(caption)) + f' <span class="credit">{credit(name)}</span>'
    return f'<figure class="photo {shape} {cls}"><a class="zoom" href="pictures/{name}.jpg"><img src="pictures/{name}.jpg" width="{w}" height="{h}" alt="{esc(re.sub(r"[*{}]", "", caption), True)}" loading="lazy"></a><figcaption>{cap}</figcaption></figure>'


def render(body, tx, chapter=""):
    out = []
    for b in re.split(r"\n\s*\n", body):
        b = b.strip()
        if not b:
            continue
        if b.startswith("### "):
            out.append(f'<h3 id="{anchor(b[4:])}">{esc(b[4:])}</h3>')
        elif b.startswith("## "):
            out.append(heading(b[3:]))
        elif b.startswith("@photo:"):
            name, cap = b[7:].split("|", 1)
            out.append(photo(name, cap, text=tx))
        elif b.startswith("@pair:"):
            out.append('<div class="pair">' + "".join(photo(*x.split("|", 1), text=tx) for x in b[6:].split("||")) + "</div>")
        elif b.startswith("@chart:"):
            name, cap = b[7:].split("|", 1)
            out.append(f'<figure class="plate {name}"><div class="scroll" tabindex="0">{charts.draw(lib, name, lambda: street(lib))}</div><figcaption>{tx.inline(cap)}</figcaption></figure>')
        elif b.startswith("@grid"):
            rows = [[c.strip() for c in r.split("|")] for r in b.split("\n")[1:]]
            cell = lambda t, c: f"<{t}>{tx.inline(c)}</{t}>"
            out.append('<div class="scroll" tabindex="0"><table><thead><tr>' + "".join(cell("th", c) for c in rows[0]) + "</tr></thead><tbody>" + "".join("<tr>" + cell("th", r[0]) + "".join(cell("td", c) for c in r[1:]) + "</tr>" for r in rows[1:]) + "</tbody></table></div>")
        elif b.startswith("@links"):
            rows = [[c.strip() for c in r.split("|")] for r in b.split("\n")[1:]]
            out.append('<div class="arms">' + "".join(f'<div><a class="arm right" href="{esc(u, True)}">{esc(n)}</a><p>{esc(t)}</p></div>' for n, u, t in rows) + "</div>")
        elif b.startswith("- "):
            out.append("<ul>" + "".join(f"<li>{tx.inline(x[2:])}</li>" for x in b.split("\n")) + "</ul>")
        else:
            out.append(f"<p>{tx.inline(b)}</p>")
    return "\n".join(out)


def slips(tx):
    """The records used on a page: a list at its foot, and the data for the slips that open on a number."""
    if not tx.refs:
        return ""
    book = lambda r: lib.books[r["book"]]
    full = lambda r: ", ".join(x for x in (book(r)["title"], book(r).get("volume") and "no. " + book(r)["volume"], book(r).get("holds")) if x)
    items = "".join(f'<li id="r{i}"><a href="records/{lib.records[c]["book"]}.html#{c}">{esc(full(lib.records[c]))}</a>. {esc(lib.records[c]["where"])}</li>' for i, c in enumerate(tx.refs, 1))
    info = {c: [full(lib.records[c]), lib.records[c]["where"], lib.records[c]["says"], lib.records[c]["url"]] for c in tx.refs}
    return f'<details class="used"><summary>The {len(tx.refs)} records used on this page</summary><ol>{items}</ol></details><script type="application/json" id="records">{json.dumps(info, ensure_ascii=False).replace("</", "<&#47;")}</script>' if len(tx.refs) > 1 else f'<details class="used"><summary>The record used on this page</summary><ol>{items}</ol></details><script type="application/json" id="records">{json.dumps(info, ensure_ascii=False)}</script>'


NAV = "".join(f'<a href="{s}.html">{esc(SHORT[i])}</a>' for i, s, t in CHAPTERS if i > "2") + '<span class="gap"></span><a href="people.html">People</a><a href="places.html">Places</a><a href="records.html">Records</a>' + ('<a href="arguments.html">Proof</a><a href="leads.html">Leads</a>' if lib.leads else '')
LEGEND = '<p class="key"><b>Key</b> ' + " ".join(f"<span>{mark(w)} {w}</span>" for w in MARK) + ' <a href="' + ('proof.html' if lib.leads else 'introduction.html#how-sure-we-are') + '">What the marks mean</a></p>'
RULES = '<a href="proof.html">How a step is proved</a> <a href="arguments.html">The arguments</a> <a href="leads.html">Help with the research</a>' if lib.leads else '<a href="introduction.html#how-sure-we-are">How sure we are</a>'


def write(path, title, main, tx=None, cls="", about=""):
    up = "../" * path.count("/")
    here = os.path.basename(path)
    nav = NAV.replace(f'href="{here}"', f'href="{here}" aria-current="page"') if not up else NAV
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(about or 'The families of Adam Schaefer, Elisabeth Schneider, Joseph Basbagill and Elizabeth Seberig of Columbus, Ohio.', True)}">
<link rel="stylesheet" href="site/style.css">
<link rel="icon" href="site/icon.svg" type="image/svg+xml">
</head>
<body class="{cls}">
<a class="skip" href="#main">Skip to the text</a>
<header class="top"><a class="brand" href="index.html">{esc(SITE)}</a><button class="menu" aria-expanded="false" aria-controls="nav">Contents</button><nav id="nav">{nav}</nav></header>
<main id="main">
{main}
{slips(tx) if tx else ""}
</main>
<footer><p class="by">Researched and compiled by <a href="about.html">Martin J. Gallagher</a></p><p><a href="about.html">About, and the family trees</a> <a href="documents.html">Documents to print</a> {RULES} <a href="pictures.html">Pictures and credits</a> <a href="https://github.com/MartinGallagher-code/SchaeferGenealogy">The files behind this site</a></p></footer>
<div id="slip" role="dialog" aria-label="Record" hidden></div>
<script src="site/site.js" defer></script>
</body>
</html>
"""
    if up:
        page = re.sub(r'((?:href|src)=")(?!https?:|#|mailto:|\.\./|data:)', rf"\1{up}", page)
    target = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    open(target, "w", encoding="utf-8").write(page)


# ---------------------------------------------------------------- pages
def signpost(i):
    """The way on: two arms of a yellow signpost."""
    arm = lambda c, side: f'<a class="arm {side}" href="{c[1]}.html"><small>{"back to" if side == "left" else "on to"}</small>{esc(c[2])}</a>'
    return '<nav class="post" aria-label="Chapters">' + (arm(CHAPTERS[i - 1], "left") if i else "") + (arm(CHAPTERS[i + 1], "right") if i + 1 < len(CHAPTERS) else "") + "</nav>"


PORTRAIT = {"3-adam-schaefer": "adam-schaefer", "4-elisabeth-schneider": "elisabeth-schneider", "5-joseph-basbagill": "joseph-basbagill", "6-elizabeth-seberig": "elizabeth-seberig"}
BORN_AT = {"3-adam-schaefer": "Kirchheim", "4-elisabeth-schneider": "Katzenbach", "5-joseph-basbagill": "Vescheim", "6-elizabeth-seberig": "Miltenberg", "7-columbus": "Columbus"}


def story_pages():
    for i, (cid, slug, title) in enumerate(CHAPTERS):
        line = CHAPTER_LINE.get(cid)
        tx = Text(line, slug)
        body = render(lib.story[cid]["body"].replace("**How sure we are.**", "### How sure we are\n\n"), tx, cid)
        places = re.findall(r'<(?:h2|span) class="(?:sign \w\w|beam|signs)"', body)
        contents = [(anchor(t), t) for t in re.findall(r"(?m)^## (.+)$", lib.story[cid]["body"])]
        contents = [((lib.place("Zell am Main" if t == "Zell" else t) or {}).get("id", a), t) for a, t in contents]
        toc = '<nav class="here" aria-label="In this chapter"><b>In this chapter</b>' + "".join(f'<a href="#{a}">{esc(t)}</a>' for a, t in contents) + "</nav>" if len(contents) > 2 else ""
        if line in LINES:
            p = lib.by_number[line, 1]
            head = f'<header class="lintel {line}"><div class="casement"><img src="pictures/{PORTRAIT[cid]}.jpg" alt="{esc(title, True)}"></div><div><h1>{esc(title)}</h1><p class="years">{esc(life(p))}</p>{sign(lib.place(BORN_AT[cid]), "p").replace(chr(32) + "id=" + chr(34) + lib.place(BORN_AT[cid])["id"] + chr(34), "")}</div></header>'
        elif cid == "8-frank-and-frances":
            pane = lambda f, n: f'<div class="casement"><img src="pictures/{f}.jpg" alt="{n}"></div>'
            head = f'<header class="lintel plain"><h1>{esc(title)}</h1><div class="two">{pane("frank-schaefer", "Frank Schaefer as a young man")}{pane("frances-basbagill", "Frances Basbagill on her wedding day")}</div></header>'
        elif cid == "7-columbus":
            head = f'<header class="lintel plain">{sign(lib.place("Columbus"), "h1")}</header>'
        else:
            head = f'<header class="lintel plain"><h1>{esc(title)}</h1></header>'
        write(slug + ".html", f"{title} · {SITE}" if title not in ("Introduction",) else f"Introduction · {SITE}", head + toc + (LEGEND if cid[0] in "345678" else "") + f'<div class="text">{body}</div>' + signpost(i), tx, "chapter " + (line or ""))


def front():
    n = sum(1 for p in lib.people.values() if numbers(p))
    kin = sum(1 for p in lib.people.values() if p.get("sibling_of") and p["line"] != CHILDREN)
    main = f"""<div class="front">
<h1>{esc(SITE)}</h1>
<p class="lead">Frank Schaefer and Frances Basbagill were married in Columbus, Ohio, on 11 July 1928. These are the families of their four parents, who came from a Bavarian farm, a village in the Palatinate, a village in Lorraine and a boatmen’s town on the Main.</p>
<p class="by">Researched and compiled by <a href="about.html">Martin J. Gallagher</a></p>
</div>
{street(lib)}
<p class="caption">Frank and Frances live on the ground floor, their parents at the windows, their grandparents above. Each tile is an ancestor further back. Dark red is documented, pale red is probable, and the grey tiles are still blank. Every part of the houses can be opened.</p>
<div class="text front-text">
<p>{n} ancestors are known by now, and {kin} of their brothers and sisters. The oldest date is 1567, when a boy named Georg Schellenberger was baptised at Lohr on the Main. Most of them were farmers, weavers, boatmen, labourers and craftsmen, and what is known about them comes from the priests who baptised, married and buried them.</p>
<p class="go"><a class="arm right" href="introduction.html"><small>begin with</small>The introduction</a></p>
</div>
<section class="doors">
""" + "".join(f'<a class="door {CHAPTER_LINE[c]}" href="{s}.html">{sign(lib.place(BORN_AT[c]), "span").replace(chr(32) + "id=" + chr(34) + lib.place(BORN_AT[c])["id"] + chr(34), "")}<strong>{esc(t)}</strong><span>{w}</span></a>' for (c, s, t), w in zip(CHAPTERS[2:6], ("Farmers of Untererthal, and two brothers who sold meat in Columbus", "Weavers and labourers, and a house with thirteen children", "Weavers of Vescheim, and a grandfather from Bohemia", "Shipwrights, boatmen and town councillors on the Main"))) + "\n</section>"
    write("index.html", SITE, main, None, "home")


def chips(people):
    return '<div class="bells">' + "".join(bell(p) for p in people) + "</div>"


def bell(p):
    n = f'<i>{numbers(p)[0]}</i>' if numbers(p) else ""
    return f'<a class="bell {p["line"]}" href="people/{p["id"]}.html">{n}<span>{esc(p["name"])}<small>{esc(life(p))}</small></span></a>'


def people_page():
    main = '<header class="lintel plain"><h1>People</h1></header><p class="text lone">The names are set out like the bells of four houses. The blue number is a person’s place in the family: number 1 is the one whose family it is, a father has twice his child’s number, and a mother one more. Below each house are the brothers and sisters of the people in it, who have no number.</p><p class="find"><label for="q">Find a name</label><input id="q" type="search" autocomplete="off"><output id="found"></output></p>'
    for key, who in [(CHILDREN, "Frank and Frances")] + list(LINES.items()):
        mine = [p for p in lib.people.values() if p["line"] == key]
        near = {}
        for p in mine:
            if p.get("sibling_of"):
                near.setdefault(p["sibling_of"], []).append(p)
        age = lambda p: year(p.get("born")) or year(p.get("died")) or 9999
        if key == CHILDREN:
            couple = [lib.people[i] for i in ("frank-schaefer-1893", "frances-basbagill-1901")]
            main += f'<section class="panel-of-bells"><h2 class="beam" id="{key}"><span>{who}</span></h2>{chips(couple)}<h3>Their children</h3>' + chips(sorted((p for p in mine if p.get("father") == couple[0]["id"]), key=age))
            main += "".join(f"<h3>{esc(q['name'].split()[0])}’s brothers and sisters</h3>{chips(sorted(near[q['id']], key=age))}" for q in couple) + "</section>"
            continue
        first = sorted((p for p in mine if numbers(p)), key=lambda p: numbers(p)[0])
        main += f'<section class="panel-of-bells {key}"><h2 class="beam" id="{key}"><span>{esc(who)}</span></h2>{chips(first)}<h3>Brothers and sisters</h3><dl class="kin">' + "".join(f'<div><dt><a href="people/{q["id"]}.html">{esc(q["name"])}</a> <small>{esc(life(q))}</small></dt><dd>{chips(sorted(near[q["id"]], key=age))}</dd></div>' for q in first if q["id"] in near) + "</dl></section>"
    write("people.html", f"People · {SITE}", main, None, "index")


def small_tree(p):
    """Parents and grandparents of one person."""
    father, mother = lib.parents(p)
    if not (father or mother):
        return ""
    cells = lambda q: "".join(bell(x) if x else '<span class="bell none">not known</span>' for x in (lib.parents(q) if q else (None, None)))
    cols = "".join(f'<div class="couple"><div class="up">{cells(q)}</div>{bell(q) if q else "<span class=&quot;bell none&quot;>not known</span>".replace("&quot;", chr(34))}</div>' for q in (father, mother))
    return f'<h2 class="beam"><span>Parents and grandparents</span></h2><div class="small-tree">{cols}</div>'


def fact(label, value):
    return f"<dt>{label}</dt><dd>{value}</dd>" if value else ""


def with_place(t):
    """Turns the place at the end of a date into a link."""
    m = re.match(r"(.*?)(?:, |^)((?:probably )?[A-ZČ][^,\d]*(?:, Ohio)?)$", t or "")
    p = m and lib.place(m[2])
    return esc(t[:m.start(2)]) + f'<a href="places/{p["id"]}.html">{esc(m[2])}</a>' if p else esc(t or "")


def wedding(family):
    """What a family's document says beyond the date, the place and the list of children."""
    words = family["body"].split("## Children")[0].strip()
    return "\n\n".join(w for w in words.split("\n\n") if not re.fullmatch(r"Married [^.{]*(?:\. ?[^.{]*)?\.", w)).strip()


def person_pages():
    for p in lib.people.values():
        tx = Text(p["line"])
        tx.names = {}
        ns = numbers(p)
        of = lib.people.get(p.get("sibling_of"))
        face = f'<img class="face" src="pictures/{p["portrait"]}.jpg" alt="{esc(p["name"], True)}">' if p.get("portrait") else ""
        head = f'<header class="card {p["line"]}">{face}' + (f'<span class="plate" title="Number {ns[0]} in the family of {esc(LINES[p["line"]])}">{ns[0]}</span>' if ns else "") + f"<div><h1>{esc(p['name'])}</h1><p>{esc(life(p))}</p></div></header>"
        facts = fact("Born", with_place(p.get("born"))) + fact("Died", with_place(p.get("died")))
        for f, other in p["marriages"]:
            words = with_place(", ".join(x for x in (f.get("married"), f.get("place")) if x))
            facts += fact("Married", (f'<a href="people/{other["id"]}.html">{esc(other["name"])}</a>' if other else "") + (f"<br>{words}" if words else ""))
        if of:
            facts += fact("Half-brother or half-sister of" if p.get("half") else "Brother or sister of", f'<a href="people/{of["id"]}.html">{esc(of["name"])}</a>')
        facts += fact("Family", f'<a href="{next(s for c, s, t in CHAPTERS if CHAPTER_LINE.get(c) == p["line"])}.html">{esc(LINES.get(p["line"], "Frank and Frances"))}{"’s" if p["line"] in LINES else ""}</a>' + (f", number {' and '.join(map(str, ns))}" if len(ns) > 1 else ""))
        facts += fact("Place in the family", mark(p["standing"]) + " " + p["standing"])
        body, _, dates = p["body"].partition("\n## Dates\n")
        main = head + f'<dl class="facts">{facts}</dl><div class="text"><h2 class="beam"><span>What the records say</span></h2>{render(body, tx)}'
        if dates.strip():
            main += "<h3>Dates and their records</h3>" + render(dates, tx)
        for f, other in p["marriages"]:
            words = wedding(f)
            if words:
                main += f"<h3>{'The marriage with ' + esc(other['name']) if other else 'The marriage'}</h3>" + render(words, tx)
        main += proof.for_person(sys.modules[__name__], p, tx)
        if p["id"] in mentioned:
            main += "<h3>In the story</h3><p>" + ", ".join(f'<a href="{s}.html">{esc(next(t for c, x, t in CHAPTERS if x == s))}</a>' for s in mentioned[p["id"]]) + "</p>"
        main += "</div>" + small_tree(p)
        kids = [lib.people[c] for f, _ in p["marriages"] for c in f.get("children", "").split() if c in lib.people]
        if kids:
            main += f'<h2 class="beam"><span>{"Children" if len(kids) > 1 else "Child"}</span></h2>{chips(dict((k["id"], k) for k in kids).values())}'
        for f, _ in p["marriages"]:
            if f.get("also"):
                main += f'<p class="text lone">{esc(f["also"])}</p>'
        for title, group in zip(("Brothers and sisters", "Half-brothers and half-sisters"), lib.siblings(p)):
            if group:
                main += f'<h2 class="beam"><span>{title}</span></h2>{chips(group)}'
        write(f"people/{p['id']}.html", f"{p['name']} · {SITE}", main, tx, "entry", f"{p['name']}, {life(p)}")


REGIONS = {"lower-franconia": "Lower Franconia", "palatinate": "The Palatinate", "saar": "The Saar", "lorraine": "Lorraine and Alsace", "bohemia": "Bohemia", "ohio": "Ohio"}


def in_story(p):
    """The heading in the story under which a place is told, or the chapter when it has none of its own."""
    page = p["chapter"][2:] + ".html"
    for t in re.findall(r"(?m)^## (.+)$", lib.story[p["chapter"]]["body"]):
        if lib.place("Zell am Main" if t == "Zell" else t) is p:
            return f"{page}#{p['id']}"
        if re.search(rf"\b{re.escape(p['name'].split(' am ')[0])}\b", t):
            return f"{page}#{anchor(t)}"
    return page


def place_pages():
    main = '<header class="lintel plain"><h1>Places</h1></header><p class="text lone">Every place where an ancestor was born, married or died, with the sign that stands at its edge.</p>'
    for key, name in REGIONS.items():
        mine = sorted((p for p in lib.places.values() if p["region"] == key), key=lambda p: p["name"])
        main += f'<h2 class="beam" id="{key}"><span>{name}</span></h2><div class="sign-wall">' + "".join(f'<a href="places/{p["id"]}.html">{sign(p, "span").replace(chr(32) + "id=" + chr(34) + p["id"] + chr(34), "")}</a>' for p in mine) + "</div>"
    write("places.html", f"Places · {SITE}", main, None, "index")
    for p in lib.places.values():
        at = lambda t: lib.place((re.search(r"(?:, |^)((?:probably )?[A-ZČ][^,\d]*(?:, Ohio)?)$", t or "") or [None, ""])[1]) is p
        born = [x for x in lib.people.values() if at(x.get("born"))]
        died = [x for x in lib.people.values() if at(x.get("died"))]
        wed = [f for f in lib.families.values() if lib.place(f.get("place")) is p]
        tx = Text()
        tx.names = {}
        main = f'<header class="lintel plain">{sign(p, "h1")}</header><div class="text">{render(p["body"], tx)}<p><a href="{in_story(p)}">Read about {esc(p["name"])} in the story</a>' + (f' · <a href="https://www.openstreetmap.org/?mlat={p["at"].split(", ")[0]}&amp;mlon={p["at"].split(", ")[1]}#map=13/{p["at"].split(", ")[0]}/{p["at"].split(", ")[1]}">See it on a map</a>' if p.get("at") else "") + "</p></div>"
        if p.get("picture"):
            main += photo(p["picture"])
        order = lambda key: lambda x: year(x.get(key)) or 9999
        for title, group, key in (("Born here", born, "born"), ("Died here", died, "died")):
            if group:
                main += f'<h2 class="beam"><span>{title}</span></h2>{chips(sorted(group, key=order(key)))}'
        if wed:
            main += '<h2 class="beam"><span>Married here</span></h2><ul class="weddings">' + "".join(f"<li><b>{esc(f['married'])}</b> " + " and ".join(f'<a href="people/{f[s]}.html">{esc(lib.people[f[s]]["name"])}</a>' for s in ("husband", "wife") if f.get(s) in lib.people) + "</li>" for f in sorted(wed, key=lambda f: year(f.get("married")) or 0)) + "</ul>"
        books = [b for b in lib.books.values() if re.search(rf"\b{re.escape(p['name'])}\b", b["title"])]
        if books:
            main += '<h2 class="beam"><span>Books of this place</span></h2><ul class="books">' + "".join(book_line(b) for b in books) + "</ul>"
        write(f"places/{p['id']}.html", f"{p['name']} · {SITE}", main, tx, "entry")


def book_line(b):
    words = ", ".join(x for x in (b.get("volume") and ("no. " if b["volume"].isdigit() else "") + b["volume"], b.get("holds")) if x)
    return f'<li><a href="records/{b["id"]}.html">{esc(b["title"])}</a>{", " + esc(words) if words else ""} <small>{b["entries"]} {"entry" if b["entries"] == "1" else "entries"} used</small></li>'


def record_pages():
    users = {}
    for p in lib.people.values():
        for g in re.findall(r"\{([\w. -]+)\}", p["body"] + "".join(wedding(f) for f, _ in p["marriages"])):
            for c in g.split():
                if p not in users.setdefault(c, []):
                    users[c].append(p)
    main = f'<header class="lintel plain"><h1>Records</h1></header><p class="text lone">{len(lib.records)} entries in {len(lib.books)} books, lists and papers. Each has its page or image number and, where there is one, a link to the page itself. The summaries are in English. The entries are mostly in Latin, German, French and Czech.</p>'
    for key, name in list(REGIONS.items()) + [("general", "Newspapers, maps, reading, and papers in the family")]:
        mine = [b for b in lib.books.values() if b["region"] == key]
        if mine:
            main += f'<h2 class="beam" id="{key}"><span>{name}</span></h2><ul class="books">' + "".join(book_line(b) for b in sorted(mine, key=lambda b: (b["title"], b.get("volume", "")))) + "</ul>"
    write("records.html", f"Records · {SITE}", main, None, "index")
    for b in lib.books.values():
        words = ", ".join(x for x in (b.get("volume") and ("no. " if b["volume"].isdigit() else "") + b["volume"], b.get("holds")) if x)
        main = f'<header class="lintel plain"><h1>{esc(b["title"])}</h1><p class="years">{esc(words)}</p></header><p class="text lone">Kept by {esc(b["kept_by"])}</p><div class="register">'
        for r in (r for r in lib.records.values() if r["book"] == b["id"]):
            people = users.get(r["id"], [])
            main += f'<article id="{r["id"]}"><p class="margin">{"<br>".join(esc(n) for n in dict.fromkeys(re.sub(r" (?:the younger|the elder)|[(].*?[)]", "", p["name"]).strip().split(" ")[-1] for p in people[:4]))}</p><div><p class="where">{esc(r["where"])}</p><p>{esc(r["says"])}</p><p class="tools">' + (f'<a href="{esc(r["url"], True)}">Open the source</a> ' if r["url"] else "") + ("For " + ", ".join(f'<a href="people/{p["id"]}.html">{esc(p["name"])}</a>' for p in people) if people else "") + "</p></div></article>"
        write(f"records/{b['id']}.html", f"{b['title']} · {SITE}", main + "</div>", None, "entry")


def picture_page():
    main = '<header class="lintel plain"><h1>Pictures</h1></header><p class="text lone">All the pictures on this site, with their makers and licences. Pictures under a Creative Commons licence may be used again on the terms of that licence.</p><div class="gallery">'
    captions = {"frank-schaefer": "Frank Schaefer as a young man.", "frances-basbagill": "Frances Basbagill on her wedding day, 1928.", "frances-1969": "Frances at Christmas 1969."}
    for d in lib.story.values():
        for m in re.finditer(r"(?m)^@(?:photo|pair):(.*)$", d["body"]):
            for x in m[1].split("||"):
                k, c = x.split("|", 1)
                captions.setdefault(k, re.sub(r"\s?[\[{].*?[\]}]", "", c).split(". ")[0].rstrip(".") + ".")
    main += "".join(photo(k, captions.get(k, "")) for k in sorted(lib.credits) if k in captions) + "</div>"
    write("pictures.html", f"Pictures · {SITE}", main, None, "index")


def links(t):
    """Turns [words](address) into a link."""
    return re.sub(r"\[([^\]]+)\]\(((?:https:|[\w-]+\.html)[^)\s]*)\)", r'<a href="\2">\1</a>', t)


def about_page():
    d = lib.story["about"]
    body = re.sub(r"\[([^\]]+)\]\((https:[^)]+)\)", lambda m: f"LINK{m[1]}LINK{m[2]}LINK", d["body"])
    body = re.sub(r"LINK(.+?)LINK(.+?)LINK", r'<a href="\2">\1</a>', render(body, Text()))
    write("about.html", f"{d['title']} · {SITE}", f'<header class="lintel plain"><h1>{esc(d["title"])}</h1></header><div class="text">{body}</div>', None, "index", "Who made this history, and the family trees that go with it.")


def document_page():
    docs = [("Parents-of-Frank-Schaefer-and-Frances-Basbagill.docx", "The whole history in one book"), ("Ancestry-of-Adam-Schaefer.docx", "Adam Schaefer"), ("Ancestry-of-Elisabeth-Schneider.docx", "Elisabeth Schneider"), ("Ancestry-of-Joseph-Basbagill.docx", "Joseph Basbagill"), ("Ancestry-of-Elizabeth-Seberig.docx", "Elizabeth Seberig")]
    li = "".join(f'<li><a href="documents/{f}">{esc(t)}</a> <small>Word, {os.path.getsize(os.path.join(ROOT, "documents", f)) / 1e6:.0f} MB</small></li>' for f, t in docs if os.path.exists(os.path.join(ROOT, "documents", f)))
    write("documents.html", f"Documents · {SITE}", f'<header class="lintel plain"><h1>Documents to print</h1></header><div class="text"><p>The same history as Word files, for printing or for reading without the internet.</p><ul class="books">{li}</ul><p>The four families are also here as a <a href="schaefer-basbagill.ged" download>GEDCOM file</a>, which family tree programs can read. Steps that are only probable say so in a note.</p></div>', None, "index")


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    for d in ("pictures", "site", "documents"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(OUT, d), ignore=shutil.ignore_patterns("README.md"))
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    story_pages(), front(), people_page(), person_pages(), place_pages(), record_pages(), picture_page(), document_page(), about_page()
    if lib.leads:
        proof.pages(sys.modules[__name__])
    gedcom.write(lib, os.path.join(OUT, "schaefer-basbagill.ged"))
    print(sum(len(f) for _, _, f in os.walk(OUT)), "files in", OUT)


if __name__ == "__main__":
    main()
