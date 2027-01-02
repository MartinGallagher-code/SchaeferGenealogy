"""The pages on proof and on open research: how a step is proved, the argument for each step that no record states,
and the leads that somebody could follow.

proof/how.md            the rules, with examples
proof/arguments/*.md    one document for each step from a child to its parents that is argued and not stated
leads/*.md              one document for each thing that could be done next"""
import html, re
from urllib.parse import quote

from content import CHILDREN, LINES, numbers

esc = html.escape
STRENGTH = {"strong": "Strong", "fair": "Fair", "weak": "Weak"}
KINDS = {"online": "Look it up online", "order": "Order a copy", "archive": "Ask an archive", "family": "Look in the family", "dna": "Take a DNA test"}


def part(d, name):
    """One section of a document, or nothing."""
    m = re.search(rf"(?ms)^## {name}\n(.*?)(?=^## |\Z)", d["body"])
    return m[1].strip() if m else ""


def opening(d):
    return d["body"].split("\n## ")[0].strip() if not d["body"].startswith("## ") else ""


def chain(lib, p):
    """The argued steps between an ancestor and the person whose family it is, nearest first."""
    found = []
    for n in sorted(numbers(p))[:1]:
        while n > 1:
            child = lib.by_number.get((p["line"], n // 2))
            me = lib.by_number.get((p["line"], n))
            for a in lib.arguments.values():
                if child and me and a["child"] == child["id"] and me["id"] in a["parents"].split():
                    found.append(a)
            n //= 2
    return found[::-1]


def leads_for(lib, pid):
    return [d for d in lib.leads.values() if pid in d.get("about", "").split()]


def for_person(b, p, tx):
    """What a person's own page says about proof and about open leads."""
    lib, out = b.lib, ""
    own = [a for a in lib.arguments.values() if a["child"] == p["id"] or p["id"] in a["parents"].split()]
    for a in own:
        what = "The argument for the parents" if a["child"] == p["id"] else "The argument for this step"
        out += f'<h3>{what}</h3><p>{esc(STRENGTH[a["strength"]])}. {tx.inline(first(opening(a)))} <a href="arguments.html#{a["id"]}">For, against and missing</a></p>'
    rest = [a for a in chain(lib, p) if a not in own]
    if p["standing"] != "Documented" and rest:
        out += "<h3>What else this place rests on</h3><p>Between this page and " + esc(LINES[p["line"]]) + (" there is one more step" if len(rest) == 1 and own else " there is one step" if len(rest) == 1 else f" there are {len(rest)} {'more ' if own else ''}steps") + (" that is" if len(rest) == 1 else " that are") + " only probable. This place can be no surer than the weakest of them.</p><ul>" + "".join(f'<li><a href="arguments.html#{a["id"]}">{esc(a["title"])}</a>, {STRENGTH[a["strength"]].lower()}</li>' for a in rest) + "</ul>"
    mine = leads_for(lib, p["id"])
    if mine:
        out += "<h3>What could be done next</h3><ul>" + "".join(f'<li><a href="leads.html#{d["id"]}">{esc(d["title"])}</a></li>' for d in mine) + "</ul>"
    return out


def first(text):
    """The first paragraph, without its records: they are on the page of arguments."""
    return re.sub(r"\s?\{[^}]*\}", "", text.split("\n\n")[0])


def person(lib, pid):
    p = lib.people[pid]
    return f'<a href="people/{pid}.html">{esc(p["name"])}</a>'


def order(lib, ids):
    """Near ancestors before far ones."""
    return min([min(numbers(lib.people[i]) or [999]) for i in ids if i in lib.people] or [999])


def how_page(b):
    tx = b.Text()
    tx.names = {}
    body = b.links(b.render(b.lib.proof["how"]["body"], tx))
    toc = '<nav class="here" aria-label="On this page"><b>On this page</b>' + "".join(f'<a href="#{b.anchor(t)}">{esc(t)}</a>' for t in re.findall(r"(?m)^## (.+)$", b.lib.proof["how"]["body"])) + "</nav>"
    b.write("proof.html", f"How a step is proved · {b.SITE}", f'<header class="lintel plain"><h1>How a step is proved</h1></header>{toc}<div class="text">{body}<p class="go"><a class="arm right" href="arguments.html"><small>on to</small>The arguments</a></p></div>', tx, "index", "What it takes to call a step in this family history documented, and what is not enough.")


def argument_page(b):
    lib, tx = b.lib, b.Text()
    tx.names = {}
    main = '<header class="lintel plain"><h1>The arguments</h1></header><p class="text lone">These are the steps from a child to its parents that are called probable and not documented. The family of Adam Schaefer comes first, and the other three will follow. Each step is set out with what speaks for it, what speaks against it, and what is missing before it could be called documented. <a href="proof.html">How a step is proved</a> explains the rules, and <a href="leads.html">the research leads</a> say what could be done next.</p>'
    groups = [(k, sorted((a for a in lib.arguments.values() if lib.people[a["child"]]["line"] == k), key=lambda a: order(lib, [a["child"]]))) for k in LINES]
    for key, mine in groups:
        if not mine:
            continue
        rows = "".join(f'<tr><th><a href="#{a["id"]}">{esc(a["title"])}</a></th><td>{STRENGTH[a["strength"]]}</td><td>{tx.inline(a["needs"])}</td></tr>' for a in mine)
        main += f'<h2 class="beam" id="{key}"><span>The family of {esc(LINES[key])}</span></h2><div class="scroll" tabindex="0"><table class="steps"><thead><tr><th>Step</th><th>The case</th><th>What would make it documented</th></tr></thead><tbody>{rows}</tbody></table></div>'
        for a in mine:
            main += f'<article class="argument {key}" id="{a["id"]}"><h3>{esc(a["title"])}</h3><p class="case {a["strength"]}">{STRENGTH[a["strength"]]} case · {person(lib, a["child"])} and ' + " and ".join(person(lib, x) for x in a["parents"].split()) + f"</p>{b.render(opening(a), tx)}<div class=\"scales\">"
            for name, words in (("For", "What speaks for it"), ("Against", "What speaks against it")):
                main += f'<section><h4>{words}</h4>{b.render(part(a, name), tx) or "<p>Nothing that has been found.</p>"}</section>'
            main += f'</div><h4>What is missing</h4>{b.render(part(a, "Missing"), tx)}'
            todo = [lib.leads[x] for x in a.get("leads", "").split()]
            if todo:
                main += '<p class="todo"><b>To do</b> ' + " ".join(f'<a href="leads.html#{d["id"]}">{esc(d["title"])}</a>' for d in todo) + "</p>"
            main += "</article>"
    b.write("arguments.html", f"The arguments · {b.SITE}", main, tx, "index", "The steps that are only probable, with what speaks for and against each, and what is missing.")


def lead_page(b):
    lib, tx = b.lib, b.Text()
    tx.names = {}
    repo = b.REPO
    intro = lib.proof["help"]
    main = f'<header class="lintel plain"><h1>{esc(intro["title"])}</h1></header><div class="text">{b.links(b.render(intro["body"], tx))}</div>'
    used = [k for k in KINDS if any(d["kind"] == k for d in lib.leads.values())]
    main += '<div class="kinds" role="group" aria-label="Show"><button type="button" data-kind="" aria-pressed="true">All ' + str(len(lib.leads)) + "</button>" + "".join(f'<button type="button" data-kind="{k}" aria-pressed="false">{KINDS[k]} <small>{sum(d["kind"] == k for d in lib.leads.values())}</small></button>' for k in used) + "</div>"
    for key, who in [*LINES.items(), (CHILDREN, "")]:
        mine = sorted((d for d in lib.leads.values() if d["line"] == key), key=lambda d: (d.get("first") != "yes", order(lib, d["about"].split()), d["title"]))
        if not mine:
            continue
        main += f'<section class="leads"><h2 class="beam" id="{key}"><span>{"The family of " + esc(who) if who else b.LAST}</span></h2>'
        for d in mine:
            facts = "".join(b.fact(a, tx.inline(d[k])) for a, k in (("Where", "where"), ("Cost", "cost"), ("It would settle", "settles")) if d.get(k))
            ask = f"https://github.com/{repo}/issues/new?title=" + quote("Lead: " + d["title"]) + "&body=" + quote("What I found:\n\nWhere I found it (archive, book, page or image, link):\n\nWhat the record says, word for word:\n")
            main += f'<article class="lead-card {key}" id="{d["id"]}" data-kind="{d["kind"]}"><p class="kind">{KINDS[d["kind"]]}{" · a good place to begin" if d.get("first") == "yes" else ""}</p><h3>{esc(d["title"])}</h3><dl class="facts">{b.fact("About", ", ".join(person(lib, x) for x in d["about"].split()))}{facts}</dl>{b.links(b.render(d["body"], tx))}<p class="tell"><a href="{esc(ask, True)}">Tell us what you found</a></p></article>'
        main += "</section>"
    b.write("leads.html", f"{intro['title']} · {b.SITE}", main, tx, "index", "Open questions in this family history, and what anybody could do to answer them.")


def pages(b):
    how_page(b), argument_page(b), lead_page(b)


def check(lib, say):
    """Every ancestor who is not documented must rest on an argument, and every lead must lead somewhere. A family without any argument has not been written yet."""
    begun = {lib.people[a["child"]]["line"] for a in lib.arguments.values() if a.get("child") in lib.people}
    for a in lib.arguments.values():
        for who in [a.get("child"), *a.get("parents", "").split()]:
            if who not in lib.people:
                say(f"argument {a['id']}: {who} has no page")
        child = lib.people.get(a.get("child"), {})
        for who in a.get("parents", "").split():
            if who not in (child.get("father"), child.get("mother")):
                say(f"argument {a['id']}: {who} is no parent of {a.get('child')}")
        if a.get("strength") not in STRENGTH:
            say(f"argument {a['id']}: strength must be strong, fair or weak")
        for name in ("For", "Missing"):
            if not part(a, name):
                say(f"argument {a['id']}: nothing under {name}")
        if not a.get("needs") or not opening(a):
            say(f"argument {a['id']}: needs: or the opening is empty")
        for x in a.get("leads", "").split():
            if x not in lib.leads:
                say(f"argument {a['id']}: no lead {x}")
    for d in lib.leads.values():
        if d.get("kind") not in KINDS or d.get("line") not in {*LINES, CHILDREN}:
            say(f"lead {d['id']}: kind or line is wrong")
        for k in ("where", "cost", "settles"):
            if not d.get(k):
                say(f"lead {d['id']}: {k} is empty")
        for who in d.get("about", "").split() or [""]:
            if who not in lib.people:
                say(f"lead {d['id']}: {who or 'nobody'} has no page")
    for p in lib.people.values():
        if p["line"] in begun and numbers(p) and p["standing"] != "Documented" and not chain(lib, p):
            say(f"{p['id']}: {p['standing'].lower()}, but no argument says why")
