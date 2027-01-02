"""Reads the documents of this repository: story, people, families, places and records."""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHILDREN = "columbus"  # the line of Frank and Frances themselves
LINES = {"schaefer": "Adam Schaefer", "schneider": "Elisabeth Schneider", "basbagill": "Joseph Basbagill", "seberig": "Elizabeth Seberig"}
CHAPTER_LINE = {"3-adam-schaefer": "schaefer", "4-elisabeth-schneider": "schneider", "5-joseph-basbagill": "basbagill", "6-elizabeth-seberig": "seberig", "8-frank-and-frances": "columbus"}


def read(path):
    """A document is a few `key: value` lines between two `---`, then a title, then text."""
    text = open(path, encoding="utf-8").read()
    head = {}
    if text.startswith("---\n"):
        top, text = text[4:].split("\n---\n", 1)
        for line in top.split("\n"):
            key, _, value = line.partition(": ")
            head[key.rstrip(":")] = value.strip()
    title, _, body = text.strip().partition("\n")
    head["id"] = os.path.splitext(os.path.basename(path))[0]
    head.setdefault("title", title.lstrip("# ").strip())
    head["body"] = body.strip()
    return head


def folder(pattern):
    found = sorted(glob.glob(os.path.join(ROOT, pattern), recursive=True))
    return {d["id"]: d for d in map(read, found) if d["id"] != "README"}


def year(text):
    m = re.search(r"\d{4}", text or "")
    return int(m[0]) if m else None


def numbers(person):
    return [int(n) for n in person.get("number", "").split(" = ") if n]


def life(person):
    """1821–1876, or as much of it as is known."""
    def one(text):
        if (text or "").startswith("perhaps"):
            return ""
        text = re.sub(r"^.*, (?=before)", "", text or "")
        text = re.sub(r", .*", "", text).replace("buried ", "")
        m = re.search(r"\d{4}", text)
        if not m:
            return ""
        for word in ("before", "after", "about"):
            if text.startswith(word):
                return f"{word} {m[0]}"
        return m[0]
    born, died = one(person.get("born")), one(person.get("died"))
    if born and born == died:
        return born
    if born and died:
        return f"{born}–{died}" if born.isdigit() and died.isdigit() else f"{born} – {died}"
    return f"born {born}" if born else f"died {died}" if died else ""


class Library:
    def __init__(self):
        self.story = folder("story/*.md")
        self.people = folder("people/**/*.md")
        self.families = folder("families/*.md")
        self.places = folder("places/*.md")
        self.proof, self.arguments, self.leads = folder("proof/*.md"), folder("proof/arguments/*.md"), folder("leads/*.md")
        self.books = folder("records/**/*.md")
        self.records = {}
        for book in self.books.values():
            for part in re.split(r"(?m)^## ", book["body"])[1:]:
                code, _, rest = part.partition("\n")
                chunks = [c.strip() for c in rest.strip().split("\n\n")]
                self.records[code.strip()] = dict(
                    id=code.strip(), book=book["id"], where=chunks[0],
                    says=" ".join(c[2:] for c in chunks if c.startswith("> ")),
                    url=next((c[1:-1] for c in chunks if c.startswith("<http")), ""))
        self.by_number = {(p["line"], n): p for p in self.people.values() for n in numbers(p)}
        for p in self.people.values():
            p["marriages"] = []
        for f in self.families.values():
            for side, other in (("husband", "wife"), ("wife", "husband")):
                if f.get(side) in self.people:
                    self.people[f[side]]["marriages"].append((f, self.people.get(f.get(other))))
            for child in f.get("children", "").split():
                for key, side in (("father", "husband"), ("mother", "wife")):
                    if child in self.people and f.get(side):
                        self.people[child].setdefault(key, f[side])
        self.credits = {}
        for row in open(os.path.join(ROOT, "pictures/README.md"), encoding="utf-8"):
            cells = [c.strip() for c in row.strip().strip("|").split(" | ")]
            if cells[0].startswith("`"):
                self.credits[cells[0].strip("`")[:-4]] = (cells[1], cells[2], cells[3].strip("<>|  ") if len(cells) > 3 else "")

    def parents(self, person):
        return [self.people.get(person.get(k)) for k in ("father", "mother")]

    def siblings(self, person):
        """Brothers and sisters, and then those who share only one parent, each in order of birth."""
        mine, whole, half = {person.get("father"), person.get("mother")} - {None}, [], []
        for f in self.families.values():
            children, others = f.get("children", "").split(), f.get("half", "").split()
            if person["id"] in children:
                whole += children
                half += others
            elif person["id"] in others:
                half += children
        for p in self.people.values():
            if p["id"] not in whole and mine & {p.get("father"), p.get("mother")}:
                same = len(mine) == 2 and mine == {p.get("father"), p.get("mother")}
                (whole if same or person.get("half") and p.get("half") and person.get("sibling_of") == p.get("sibling_of") else half).append(p["id"])
        age = lambda p: year(p.get("born")) or 9999
        pick = lambda ids: sorted((self.people[i] for i in dict.fromkeys(ids) if i in self.people and i != person["id"]), key=age)
        whole = pick(whole)
        return whole, [p for p in pick(half) if p not in whole]

    def place(self, name):
        name = re.sub(r"^(probably|near) ", "", name or "").replace("Columbus, Ohio", "Columbus")
        return next((p for p in self.places.values() if p["name"] == name), None)
