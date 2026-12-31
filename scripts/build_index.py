"""Turn the file lists into a small map from module to packages, most downloaded first."""
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
NOISE = {"tests", "test", "docs", "doc", "examples", "example", "scripts", "benchmarks", "samples", "tools", "testing", "src", "build", "dist", "conftest", "setup", "bin", "ci", "etc", "integration_tests", "unit_tests"}


def modules(files):
    """Module path -> does it hold code itself."""
    out = {}
    for f in files:
        p = f.split("/")
        if p[0].endswith(".data"):
            if len(p) < 3 or p[1] not in ("purelib", "platlib"):
                continue
            p = p[2:]
        name = p[-1].split(".")[0]
        path = p[:-1] + ([] if name == "__init__" else [name])
        if not path or not all(re.fullmatch(r"[A-Za-z_]\w*", x) for x in path):
            continue
        for n in range(1, len(path)):
            out.setdefault(tuple(path[:n]), False)
        out[tuple(path)] = True
        if name != "__init__" and len(p) > 1:
            out[tuple(p[:-1])] = True                # a folder with code in it
    return out


def build(records, deepest=4):
    own = {r["name"]: modules(r["files"]) for r in records if r.get("files")}
    # Some packages have no wheel, so no list. Their module is assumed to have the package's own name.
    guessed = {r["name"]: r["name"].replace("-", "_").replace(".", "_") for r in records if not r.get("files") and "error" not in r and "status" not in r}
    own |= {name: {(top,): True} for name, top in guessed.items() if top.isidentifier()}
    order = {r["name"]: r["rank"] for r in records}
    owners = defaultdict(list)
    for name in sorted(own, key=order.get):
        for path in own[name]:
            if path[0] not in NOISE:
                owners[path].append(name)
    out, shared = {}, set()

    def walk(path, depth):
        who = owners[path]
        solid = [n for n in who if own[n][path]]
        if solid:
            out[".".join(path)] = solid[:4]
        if len(who) > 1 and depth < deepest or not solid:
            if depth == 1:
                shared.add(path[0])
            for child in children[path]:
                if len(owners[child]) < len(who) or not solid or depth == 1:
                    walk(child, depth + 1)

    children = defaultdict(list)
    for path in owners:
        if len(path) <= deepest and len(path) > 1:
            children[path[:-1]].append(path)
    for path in [p for p in owners if len(p) == 1]:
        walk(path, 1)
    # Drop entries that say the same as the shorter name above them.
    for k in sorted(out, key=lambda k: -k.count(".")):
        up = k.rpartition(".")[0]
        while up and up not in out:
            up = up.rpartition(".")[0]
        if up and out[up][0] == out[k][0]:
            del out[k]
    return {"modules": dict(sorted(out.items())), "shared": sorted(shared), "guessed": sorted(guessed)}


if __name__ == "__main__":
    R = [json.loads(line) for line in open(ROOT / "data/filelists.jsonl")]
    top = [r["project"] for r in json.loads((ROOT / "data/top.json").read_text())["rows"]]
    read = {r["name"] for r in R}
    ix = {"date": "2026-12-31", "packages": len(R)} | build(R) | {"names": sorted({re.sub(r"[-_.]+", "-", n).lower() for n in top if n not in read})}
    raw = json.dumps(ix, separators=(",", ":")).encode()
    (ROOT / "src/needpip/data/index.json.gz").write_bytes(gzip.compress(raw, 9, mtime=0))
    print(len(R), "packages,", len(ix["modules"]), "module names,", len(ix["shared"]), "shared tops,", len(raw) // 1000, "KB,", len(gzip.compress(raw, 9)) // 1000, "KB zipped", file=sys.stderr)
