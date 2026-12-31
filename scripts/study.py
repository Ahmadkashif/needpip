"""Compare the packages found from the code with the packages each project says it needs. "design" uses the design projects.

A project is the code inside one published package. Its own list of needed packages is the right answer.
"""
import json
import random
import re
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from needpip.imports import scan
from needpip.names import index, plain, resolve

PIPREQS = dict(line.strip().split(":", 1) for line in open(ROOT / "data/pipreqs_mapping") if ":" in line)


def declared(reqs):
    """Needed for everybody, and needed only with an extra or on some systems."""
    must, may = set(), set()
    for r in reqs:
        name, _, rest = r.partition(";")
        m = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", name)
        (may if rest.strip() else must).add(plain(m[0]))
    return must, may - must


def guesses(found, own):
    """Each way of naming the packages: {way: (needed, optional)}"""
    out = {}
    ours = {n.package: n.optional for n in resolve(found, own) if n.package}
    out["needpip"] = ({plain(p) for p, o in ours.items() if not o}, {plain(p) for p, o in ours.items() if o})
    tops = {}
    for name, need in found.items():
        t = name.split(".")[0]
        if t not in own:
            tops[t] = tops.get(t, True) and need.optional
    for way, f in (("same_name", lambda t: t), ("pipreqs_list", lambda t: PIPREQS.get(t, t))):
        out[way] = ({plain(f(t)) for t, o in tops.items() if not o}, {plain(f(t)) for t, o in tops.items() if o})
    return out


def run(part):
    rows = [r for r in map(json.loads, open(ROOT / "data/projects.jsonl")) if r.get("part") == part]
    out = []
    for r in rows:
        whl = ROOT / "data/projects" / part / (re.sub(r"[^\w-]", "_", r["name"]) + ".whl")
        with TemporaryDirectory() as d:
            z = zipfile.ZipFile(whl)
            z.extractall(d, [n for n in z.namelist() if n.endswith(".py") and ".." not in n and not n.startswith("/")])
            found, own, bad = scan(d)
        must, may = declared(r["requires"])
        me = plain(r["name"])
        out.append({"name": r["name"], "must": sorted(must), "may": sorted(may), "unread": len(bad), "modules": sorted(found), "unknown": sorted({n.needs[0].module for n in resolve(found, own) if not n.package}),
                    "got": {w: [sorted(a - {me}), sorted(b - {me})] for w, (a, b) in guesses(found, own).items()}})
    return out


def tell(rows):
    ways, out = list(rows[0]["got"]), {}
    known = {p for v in index()["modules"].values() for p in v}
    known = {plain(p) for p in known}
    for w in ways:
        named = right = need = hit = perfect = need_k = hit_k = 0
        for r in rows:
            must, may = set(r["must"]), set(r["may"])
            sure, soft = map(set, r["got"][w])
            named += len(sure)
            right += len(sure & (must | may))
            # Only packages that the code imports in some way can be found, by any way of naming them.
            can = {p for p in must if any(p in set(a) | set(b) for a, b in r["got"].values())}
            need += len(can)
            hit += len(can & (sure | soft))
            perfect += sure <= must | may and can <= sure | soft
        out[w] = {"named": named, "right": round(100 * right / named, 1), "imported_needs": need, "found": round(100 * hit / need, 1), "all_correct_projects": round(100 * perfect / len(rows), 1)}
    all_must = sum(len(r["must"]) for r in rows)
    out["about"] = {"projects": len(rows), "declared": all_must, "declared_and_in_index": sum(p in known for r in rows for p in r["must"]), "never_imported_as_far_as_any_way_can_tell": all_must - out[ways[0]]["imported_needs"]}
    rnd, lead = random.Random(0), []
    f = lambda rs, w: sum(set(r["got"][w][0]) <= set(r["must"]) | set(r["may"]) for r in rs) / len(rs)
    for _ in range(1000):
        s = rnd.choices(rows, k=len(rows))
        lead.append(100 * (f(s, "needpip") - f(s, "pipreqs_list")))
    out["about"]["lead_in_projects_with_no_wrong_name"] = [round(sorted(lead)[n], 1) for n in (25, 974)]
    for w in ways:
        out[w]["projects_with_no_wrong_name"] = round(100 * f(rows, w), 1)
    return out


if __name__ == "__main__":
    part = "design" if "design" in sys.argv else "aside"
    R = run(part)
    T = tell(R)
    if part == "aside":
        (ROOT / "src/needpip/data/result.json").write_text(json.dumps(T, indent=1) + "\n")
    print(json.dumps(T, indent=1))
    if "wrong" in sys.argv:
        for r in R:
            ok = set(r["must"]) | set(r["may"])
            sure, soft = map(set, r["got"]["needpip"])
            if sure - ok or set(r["must"]) - sure - soft or r["unknown"]:
                print(r["name"], "| EXTRA", sorted(sure - ok), "| NOT SEEN", sorted(set(r["must"]) - sure - soft), "| UNKNOWN", r["unknown"][:6])
