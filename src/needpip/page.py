"""The demo: a phrase book from import names to package names, for one made-up project."""
import argparse
import json
from html import escape
from importlib.resources import files
from pathlib import Path

from .cli import line, modules, split
from .imports import scan
from .names import index, resolve

CSS = """
:root{--blue:#1f3fbf;--yellow:#ffd43b;--paper:#fffdf5;--ink:#161a2b;--dim:#5b5f73;--rule:#e2dcc6}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.5 Optima,Candara,"Noto Sans",sans-serif}
header{background:var(--yellow);border-bottom:10px solid var(--blue);padding:40px 20px 30px}header>div,main{max-width:900px;margin:auto}main{padding:8px 20px 70px}
h1{font-size:60px;line-height:1;margin:0;color:var(--blue);letter-spacing:-.03em}header p{font-size:21px;max-width:560px;margin:14px 0 0}h2{font-size:27px;margin:44px 0 8px;color:var(--blue)}p{max-width:680px;margin:8px 0}.dim{color:var(--dim);font-size:15px}
.book{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:30px}.book>*{padding:10px 0;border-bottom:1px solid var(--rule);margin:0}.book .h{font-size:15px;color:var(--dim)}
.say{font-size:21px;overflow-wrap:anywhere}.get{font-size:21px;font-weight:700;color:var(--blue);overflow-wrap:anywhere}.get.same{color:var(--ink);font-weight:400}.get small,.say small{display:block;font-size:14px;font-weight:400;color:var(--dim)}
pre{background:var(--blue);color:#fff;padding:16px 18px;border-radius:4px;white-space:pre-wrap;overflow-wrap:anywhere;font:15px/1.5 ui-monospace,Menlo,Consolas,monospace}
table{border-collapse:collapse;width:100%;font-size:16px}td,th{text-align:left;padding:9px 12px 9px 0;border-bottom:1px solid var(--rule);vertical-align:bottom}td:nth-child(n+2),th:nth-child(n+2){text-align:right}.me{font-weight:700;color:var(--blue)}
@media(max-width:560px){.book{column-gap:16px}.say,.get{font-size:17px}h1{font-size:46px}table{font-size:14px}}
"""
WAYS = {"needpip": "needpip", "pipreqs_list": "The name list that pipreqs ships, then the same name", "same_name": "The same name as the import"}


def entry(a):
    f, n = a.needs[0].places[0]
    name = modules(a)[0]
    if not a.package:
        got = '<div class="get same">not known<small>check before you install anything with this name</small></div>'
    else:
        extra = ("or " + escape(", ".join(a.others))) if a.others else ""
        got = f'<div class="get{" same" if a.package == name else ""}">{escape(a.package)}{f"<small>{extra}</small>" if extra else ""}</div>'
    return f'<div class="say">{escape(name)}<small>{escape(f)}, line {n}{", optional" if a.package and a.optional else ""}</small></div>{got}'


def build(sure, soft, unknown, r):
    first = sorted(sure + soft, key=lambda a: (a.package == modules(a)[0], a.package))
    n = r["about"]["projects"]
    rows = "".join(f'<tr class="{"me" if w == "needpip" else ""}"><td>{t}</td><td>{r[w]["found"]}%</td><td>{r[w]["right"]}%</td><td>{r[w]["projects_with_no_wrong_name"]}%</td></tr>' for w, t in WAYS.items())
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>needpip</title><style>{CSS}</style></head><body>
<header><div><h1>needpip</h1><p>You write <b>import cv2</b>, but <b>pip install cv2</b> is not what you need. This reads a Python project and tells you what is.</p></div></header><main>
<h2>A phrase book for one made-up project</h2><p class="dim">The project is only read, never run. Its own modules and the standard library are left out.</p>
<div class="book"><div class="h">The code says</div><div class="h">You install</div>{"".join(map(entry, first + unknown))}</div>
<pre>pip install {escape(" ".join(a.package for a in sure))}</pre>
<h2>Checked on {n} real packages</h2>
<p>Each one is a small published package whose files were not used to build needpip's list. needpip read its code, and the result was compared with the packages its authors say it needs.</p>
<table><tr><th>Way of naming packages</th><th>Needed packages found</th><th>Named packages the authors list</th><th>Projects where all names are listed</th></tr>{rows}</table>
<p class="dim">"Needed packages found" counts only packages that at least one of the three ways can see in the code. The last two columns can't reach 100%: many projects import a package that they don't list, because another package brings it along.</p>
<p class="dim">The answers come from the file lists of {index()["packages"]:,} much-downloaded packages on PyPI, read on {index()["date"]}. For {len(index()["names"]):,} more packages only the name is known, and the module is assumed to have the same name. No package code is included.</p>
</main></body></html>"""


def demo(argv=()):
    ap = argparse.ArgumentParser(prog="needpip demo")
    ap.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    data = files("needpip").joinpath("data")
    found, own, _ = scan(str(data.joinpath("made-up")))
    sure, soft, unknown = split(resolve(found, own))
    r = json.loads(data.joinpath("result.json").read_text())
    print("A made-up project\n\npip install " + " ".join(x.package for x in sure) + "\n")
    width = max(len(x.package) for x in sure + soft)
    for x in sure + soft + unknown:
        print(line(x, width))
    print(f"\nRecorded on {r['about']['projects']} real packages set aside, needed packages found:")
    for w, t in WAYS.items():
        print(f"  {t:<54}{r[w]['found']}%")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(sure, soft, unknown, r))
    print(f"\nPage: {out}")
    return 0
