"""Writes the people and families as a GEDCOM 5.5.1 file."""
import re

MONTHS = "January February March April May June July August September October November December".split()


def date(text):
    """A date as GEDCOM wants it, or None when the words cannot be turned into one."""
    text = re.sub(r"^probably |^perhaps |^buried ", "", text or "")
    m = re.fullmatch(r"(about |before |after )?(?:(\d{1,2}) )?(?:([A-Z][a-z]+) )?(\d{4})", text)
    if not m or (m[3] and m[3] not in MONTHS):
        return None
    word = {"about ": "ABT ", "before ": "BEF ", "after ": "AFT "}.get(m[1], "")
    return word + " ".join(x for x in (m[2], m[3] and m[3][:3].upper(), m[4]) if x)


def event(tag, text):
    if not text:
        return []
    m = re.match(r"(.*?\d{4}|^)(?:, |^)((?:probably )?[A-ZČ][^\d]*)$", text)
    when, where = (m[1], m[2]) if m else (text, "")
    out = [f"1 {tag}"]
    if date(when):
        out.append(f"2 DATE {date(when)}")
    elif when:
        out.append(f"2 DATE ({when})")
    return out + ([f"2 PLAC {where}"] if where else [])


def write(lib, path):
    people = [p for p in lib.people.values() if p["standing"] != "Open"]
    who = {p["id"]: f"@I{i}@" for i, p in enumerate(people, 1)}
    families = [f for f in lib.families.values() if any(f.get(s) in who for s in ("husband", "wife")) or any(c in who for c in f.get("children", "").split())]
    # Half-brothers and half-sisters hang on a family that has only the parent they share.
    for p in people:
        shared = [p[s] for s in ("father", "mother") if p.get(s) in who]
        if p.get("half") and shared:
            one = next((f for f in families if f["id"] == "other " + shared[0]), None)
            if not one:
                side = "husband" if p.get("father") == shared[0] else "wife"
                one = {"id": "other " + shared[0], side: shared[0], "children": ""}
                families.append(one)
                lib.people[shared[0]]["marriages"].append((one, None))
            one["children"] += " " + p["id"]
    fam = {f["id"]: f"@F{i}@" for i, f in enumerate(families, 1)}
    child_of = {c: f["id"] for f in families for c in f.get("children", "").split()}
    out = ["0 HEAD", "1 SOUR SchaeferGenealogy", "1 GEDC", "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8", "1 SUBM @S1@", "0 @S1@ SUBM", "1 NAME SchaeferGenealogy"]
    for p in people:
        name = re.sub(r" [(].*?[)]|, (?:first )?wife of.*|, daughter of.*| the (?:younger|elder)$", "", p["name"])
        first, _, last = name.rpartition(" ")
        out += [f"0 {who[p['id']]} INDI", f"1 NAME {first or last} /{last if first else ''}/"] + ([f"1 SEX {p['sex'].upper()}"] if p.get("sex") else [])
        out += event("BIRT", p.get("born")) + event("DEAT", p.get("died"))
        out += [f"1 FAMS {fam[f['id']]}" for f, _ in p["marriages"] if f["id"] in fam] + ([f"1 FAMC {fam[child_of[p['id']]]}"] if p["id"] in child_of else [])
        out.append(f"1 NOTE Place in the family: {p['standing'].lower()}.")
    for f in families:
        out.append(f"0 {fam[f['id']]} FAM")
        out += [f"1 {t} {who[f[s]]}" for t, s in (("HUSB", "husband"), ("WIFE", "wife")) if f.get(s) in who]
        out += [f"1 CHIL {who[c]}" for c in f.get("children", "").split() if c in who]
        out += event("MARR", ", ".join(x for x in (f.get("married"), f.get("place")) if x))
    open(path, "w", encoding="utf-8").write("\n".join(out + ["0 TRLR"]) + "\n")
