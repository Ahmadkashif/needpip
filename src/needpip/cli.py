"""needpip: find out what to pip install for a Python project."""
import argparse
import json
import re
import sys
import tomllib
import warnings
from pathlib import Path

from .imports import scan
from .names import index, plain, resolve


def modules(a):
    return sorted({short(n.module, a.package) for n in a.needs})


def short(module, package=None):
    """The part of a dotted name worth showing: all of it for shared names such as google.cloud, otherwise the first word."""
    parts = module.split(".")
    if parts[0] not in index()["shared"] or not package:
        return parts[0]
    known = index()["modules"]
    return next((".".join(parts[:n]) for n in range(len(parts), 0, -1) if ".".join(parts[:n]) in known), parts[0])


def listed(path):
    """Package names in a requirements file or a pyproject.toml."""
    text = Path(path).read_text(encoding="utf-8")
    if str(path).endswith(".toml"):
        d = tomllib.loads(text)
        rows = list(d.get("project", {}).get("dependencies", []))
        for group in d.get("project", {}).get("optional-dependencies", {}).values():
            rows += group
        rows += [k for k in d.get("tool", {}).get("poetry", {}).get("dependencies", {}) if k != "python"]
    else:
        rows = text.splitlines()
    return {plain(m[0]) for r in rows if (m := re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", r.strip()))}


def split(answers):
    sure = sorted((a for a in answers if a.package and not a.optional), key=lambda a: a.package.lower())
    soft = sorted((a for a in answers if a.package and a.optional), key=lambda a: a.package.lower())
    return sure, soft, [a for a in answers if not a.package]


def line(a, width):
    notes = []
    if a.others:
        notes.append("or " + ", ".join(a.others))
    if a.how == "same name":
        notes.append("guessed from the name")
    f, n = a.needs[0].places[0]
    return f"  {a.package or '?':<{width}}  {', '.join(modules(a))}  ({f}:{n}{'; ' + '; '.join(notes) if notes else ''})"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["demo"]:
        from .page import demo
        return demo(argv[1:])
    ap = argparse.ArgumentParser(prog="needpip", description=__doc__, epilog="'needpip demo' runs on a made-up project. It never runs your code and never goes online.")
    ap.add_argument("path", help="a project folder, a Python file or a notebook")
    ap.add_argument("--plain", action="store_true", help="only the package names, one per line, for a requirements file")
    ap.add_argument("--against", metavar="FILE", help="compare with a requirements.txt or pyproject.toml. Exit code 1 if something is missing there")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if not Path(a.path).exists():
            raise FileNotFoundError(f"{a.path}: no such file or folder")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")          # the scanned code may hold old spellings that Python complains about
            found, own, bad = scan(a.path)
        have = listed(a.against) if a.against else None
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        print(e, file=sys.stderr)
        return 2
    for f in bad:
        print(f"{f}: not readable as Python 3, skipped", file=sys.stderr)
    answers = resolve(found, own)
    sure, soft, unknown = split(answers)
    if a.json:
        print(json.dumps([{"package": x.package, "how": x.how, "optional": x.optional, "modules": modules(x), "others": x.others, "places": [f"{f}:{n}" for q in x.needs for f, n in q.places]} for x in sure + soft + unknown], indent=1))
        return 0
    if have is not None:
        ok = lambda x: plain(x.package) in have or any(plain(o) in have for o in x.others)
        missing = [x for x in sure if not ok(x)]
        used = {plain(p) for x in sure + soft for p in [x.package, *x.others]}
        print(f"imported but not in {a.against}: {len(missing)}")
        for x in missing:
            print(line(x, max(len(y.package) for y in missing)))
        idle = sorted(have - used)
        print(f"in {a.against} but no import seen: {', '.join(idle) or 'none'}")
        if idle:
            print("  (plugins, tools and typing packages are often needed without an import)")
        show_unknown(unknown)
        return int(bool(missing))
    if a.plain:
        print("\n".join(x.package for x in sure))
        for x in unknown:
            print(f"unknown module: {modules(x)[0]}", file=sys.stderr)
        return 0
    if sure:
        print("pip install " + " ".join(x.package for x in sure) + "\n")
    else:
        print("nothing to install was found\n")
    width = max((len(x.package) for x in sure + soft), default=0)
    for x in sure:
        print(line(x, width))
    if soft:
        print("\noptional, the code copes without them:")
        for x in soft:
            print(line(x, width))
    show_unknown(unknown)
    return 0


def show_unknown(unknown):
    if unknown:
        print("\nnot in the list of known packages. They may be private, rare or part of another project, so check before you install one by name:")
        for x in unknown:
            print(line(x, 1))


if __name__ == "__main__":
    sys.exit(main())
