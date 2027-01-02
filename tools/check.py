#!/usr/bin/env python3
"""Checks the documents, and the built site when its folder is given.

    python3 tools/check.py          the documents agree with one another
    python3 tools/check.py _site    every link inside the site leads somewhere"""
import html, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proof
from content import CHILDREN, LINES, ROOT, Library, numbers, year

problems = []


def documents():
    lib = Library()
    say = problems.append
    for d in [*lib.story.values(), *lib.people.values(), *lib.families.values(), *lib.places.values(), *lib.proof.values(), *lib.arguments.values(), *lib.leads.values()]:
        for group in re.findall(r"\{([\w. -]+)\}", d["body"] + d.get("needs", "") + d.get("settles", "")):
            for code in group.split():
                if code not in lib.records:
                    say(f"{d['id']}: no record {code}")
        for name in re.findall(r"@(?:photo|pair):(.*)", d["body"]):
            for x in name.split("||"):
                if x.split("|")[0] not in lib.credits:
                    say(f"{d['id']}: no credit for picture {x.split('|')[0]}")
    for p in lib.people.values():
        if p["line"] not in {*LINES, CHILDREN}:
            say(f"{p['id']}: unknown family {p['line']}")
        for side in ("father", "mother"):
            q = lib.people.get(p.get(side))
            if p.get(side) and not q:
                say(f"{p['id']}: {side} {p[side]} has no page")
            born, older = year(p.get("born")), q and year(q.get("born"))
            if born and older and not 13 <= born - older <= 75:
                say(f"{p['id']}: born {born}, {side} born {older}")
        for n in numbers(p):
            child = lib.by_number.get((p["line"], n // 2))
            if n > 1 and child and child.get("father" if n % 2 == 0 else "mother") != p["id"]:
                say(f"{p['id']}: number {n} does not fit {child['id']}")
        died = year(p.get("died"))
        if (year(p.get("born")) or 0) > (died or 9999):
            say(f"{p['id']}: died before birth")
        if not died and (year(p.get("born")) or 0) > 1910:
            say(f"{p['id']}: may be living, and has a page")
        if not numbers(p) and "{" not in p["body"]:
            say(f"{p['id']}: no record is cited")
        of = lib.people.get(p.get("sibling_of"))
        if p.get("sibling_of") and not of:
            say(f"{p['id']}: {p['sibling_of']} has no page")
        elif of and of not in sum(lib.siblings(p), []):
            say(f"{p['id']}: is in no family with {of['id']}")
    if lib.leads:
        proof.check(lib, say)
    for f in lib.families.values():
        for who in [f.get("husband"), f.get("wife"), *f.get("children", "").split(), *f.get("half", "").split()]:
            if who and who not in lib.people:
                say(f"{f['id']}: {who} has no page")
    for b in lib.books.values():
        if int(b["entries"]) != sum(r["book"] == b["id"] for r in lib.records.values()):
            say(f"{b['id']}: the number of entries is wrong")
    for name in os.listdir(os.path.join(ROOT, "pictures")):
        if name.endswith(".jpg") and name[:-4] not in lib.credits:
            say(f"pictures/{name}: no credit")
    return f"{len(lib.people)} people, {len(lib.families)} families, {len(lib.places)} places, {len(lib.records)} records, {len(lib.arguments)} arguments, {len(lib.leads)} leads"


def site(folder):
    pages = {}
    for base, _, files in os.walk(folder):
        for f in files:
            path = os.path.relpath(os.path.join(base, f), folder)
            pages[path] = set()
            if f.endswith(".html"):
                text = open(os.path.join(base, f), encoding="utf-8").read()
                pages[path] = set(re.findall(r'\sid="([^"]+)"', text))
    count = 0
    for path in [p for p in pages if p.endswith(".html")]:
        text = open(os.path.join(folder, path), encoding="utf-8").read()
        for link in re.findall(r'(?:href|src)="([^"]+)"', text):
            link = html.unescape(link)
            if re.match(r"https?:|data:|mailto:", link):
                continue
            count += 1
            target, _, spot = link.partition("#")
            target = os.path.normpath(os.path.join(os.path.dirname(path), target)) if target else path
            if target not in pages:
                problems.append(f"{path}: {link} leads nowhere")
            elif spot and spot not in pages[target]:
                problems.append(f"{path}: {link} has no such place")
    return f"{len(pages)} files, {count} links inside the site"


if __name__ == "__main__":
    done = site(sys.argv[1]) if len(sys.argv) > 1 else documents()
    for p in problems:
        print("  " + p)
    print("PROBLEMS: " + str(len(problems)) if problems else "OK  " + done)
    sys.exit(bool(problems))
