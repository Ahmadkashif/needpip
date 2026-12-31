"""Read the file list (not the files) of the most downloaded packages on PyPI. One request at a time, and it can be stopped and resumed.

Usage: python scripts/fetch_index.py 4000
A wheel is a zip, and a zip keeps its list of files at the end, so only the last part is requested.
"""
import http.client
import io
import json
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(__file__).parent.parent / "data"
OUT = DATA / "filelists.jsonl"
HEAD = {"User-Agent": "generic-client"}
conns = {}


class Refused(Exception):
    pass


def get(url, extra=None):
    u = urlsplit(url)
    for attempt in (0, 1):
        c = conns.get(u.netloc) or conns.setdefault(u.netloc, http.client.HTTPSConnection(u.netloc, timeout=30))
        try:
            c.request("GET", u.path, headers=HEAD | (extra or {}))
            r = c.getresponse()
            body = r.read()
            break
        except (http.client.HTTPException, OSError):
            conns.pop(u.netloc).close()
            if attempt:
                raise
    if r.status in (403, 429):
        raise Refused(f"{r.status} from {u.netloc}")
    return r.status, body


class Tail(io.RawIOBase):
    """The end of a remote file, with the part before it treated as missing."""

    def __init__(self, size, tail):
        self.size, self.tail, self.at = size, tail, 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, n, how=0):
        self.at = n if how == 0 else self.at + n if how == 1 else self.size + n
        return self.at

    def read(self, n=-1):
        start = self.at - (self.size - len(self.tail))
        if start < 0:
            raise EOFError
        out = self.tail[start:] if n < 0 else self.tail[start:start + n]
        self.at += len(out)
        return out


def names(url, size):
    for span in (65536, 1 << 20):
        span = min(span, size)
        status, tail = get(url, {"Range": f"bytes={size - span}-{size - 1}"})
        if status not in (200, 206):
            return None
        try:
            return zipfile.ZipFile(Tail(size, tail[-span:])).namelist()
        except (EOFError, zipfile.BadZipFile):
            continue
    return None


def best(files):
    """The smallest file list to read: a pure Python wheel if there is one, else a Linux or any other wheel."""
    wheels = [f for f in files if f["filename"].endswith(".whl") and not f.get("yanked")]
    return min(wheels, key=lambda f: (not f["filename"].endswith("none-any.whl"), "x86_64" not in f["filename"], f["size"]), default=None)


def main(count):
    rows = [r["project"] for r in json.loads((DATA / "top.json").read_text())["rows"]][:count]
    done = {json.loads(l)["name"] for l in OUT.open()} if OUT.exists() else set()
    with OUT.open("a") as f:
        for n, name in enumerate(rows):
            if name in done:
                continue
            try:
                status, body = get(f"https://pypi.org/pypi/{name}/json")
                rec = {"name": name, "rank": n}
                if status == 200:
                    d = json.loads(body)
                    w = best(d["urls"])
                    rec |= {"version": d["info"]["version"], "requires": d["info"]["requires_dist"], "wheel": w and w["filename"]}
                    if w:
                        rec["files"] = [x for x in names(w["url"], w["size"]) or [] if x.endswith((".py", ".so", ".pyd", ".pyi")) and ".dist-info/" not in x]
                else:
                    rec["status"] = status
            except Refused as e:
                sys.exit(f"stopped: {e}")
            except (OSError, http.client.HTTPException, ValueError) as e:
                rec = {"name": name, "rank": n, "error": type(e).__name__}
            f.write(json.dumps(rec) + "\n")
            f.flush()
            time.sleep(0.05)


main(int(sys.argv[1]))
