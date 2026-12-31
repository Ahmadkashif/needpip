"""Download small pure Python packages from outside the index, to use as test projects. One at a time, and it can be resumed.

Packages ranked 4,001 to 15,000 are shuffled with a fixed seed. The first 100 that fit are for design, the next 250 are set aside.
"""
import json
import random
import re
import sys
import time
from pathlib import Path

sys.argv = [sys.argv[0], "0"]
exec(Path(__file__).with_name("fetch_index.py").read_text())     # its get, best and Refused; main(0) does nothing

names_ = [r["project"] for r in json.loads((DATA / "top.json").read_text())["rows"]][4000:]
random.Random(58).shuffle(names_)
OUT2 = DATA / "projects.jsonl"
seen = [json.loads(line) for line in OUT2.open()] if OUT2.exists() else []
kept, done = sum(r["kept"] for r in seen), {r["name"] for r in seen}
for part in ("design", "aside"):
    (DATA / "projects" / part).mkdir(parents=True, exist_ok=True)
with OUT2.open("a") as f:
    for name in names_:
        if kept >= 350:
            break
        if name in done:
            continue
        rec = {"name": name, "kept": False}
        try:
            status, body = get(f"https://pypi.org/pypi/{name}/json")
            if status == 200:
                d = json.loads(body)
                w = best(d["urls"])
                req = [r for r in d["info"]["requires_dist"] or [] if ";" not in r]
                if w and w["filename"].endswith("none-any.whl") and 5_000 < w["size"] < 300_000 and len(req) >= 2:
                    status, body = get(w["url"])
                    if status == 200:
                        part = "design" if kept < 100 else "aside"
                        (DATA / "projects" / part / (re.sub(r"[^\w-]", "_", name) + ".whl")).write_bytes(body)
                        rec |= {"kept": True, "part": part, "version": d["info"]["version"], "requires": d["info"]["requires_dist"]}
                        kept += 1
        except Refused as e:
            sys.exit(f"stopped: {e}")
        except (OSError, http.client.HTTPException, ValueError) as e:
            rec["error"] = type(e).__name__
        f.write(json.dumps(rec) + "\n")
        f.flush()
        time.sleep(0.05)
print("kept", kept)
