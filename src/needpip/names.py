"""Which package has a module. The answer comes from the file lists of published packages, not from similar names."""
import gzip
import json
import re
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files

from .imports import Need


# Modules that their package installs in an unusual way, so the file list does not show them at the top.
ODD = {"pkg_resources": "setuptools", "_distutils_hack": "setuptools"} | dict.fromkeys(
    ["win32api", "win32con", "win32gui", "win32file", "win32event", "win32process", "win32service", "win32serviceutil", "win32clipboard", "win32print", "win32pipe",
     "win32security", "win32pdh", "win32ui", "winerror", "pywintypes", "pythoncom", "servicemanager"], "pywin32")


@cache
def index():
    """{"date": ..., "modules": {dotted name: [packages, most downloaded first]}, "guessed": [packages without a file list], "names": [more package names, plain]}"""
    return json.loads(gzip.decompress(files("needpip").joinpath("data/index.json.gz").read_bytes()))


def plain(name):
    return re.sub(r"[-_.]+", "-", name).lower()


@dataclass
class Answer:
    package: str | None                      # None when nothing is known
    how: str                                 # "listed": the package has the module. "same name": a known package with that name. "unknown"
    others: list = field(default_factory=list)
    needs: list[Need] = field(default_factory=list)

    @property
    def optional(self):
        return all(n.optional for n in self.needs)


@cache
def more():
    return frozenset(index()["names"])


def look(module, ix=None):
    """The package for one dotted module name."""
    ix, given = ix or index(), ix
    parts = module.split(".")
    if parts[0] in ODD:
        return Answer(ODD[parts[0]], "listed")
    names = more() if given is None else frozenset(ix.get("names", ()))
    for n in range(len(parts), 0, -1):
        # A much-downloaded package without a known file list, such as azure.mgmt.x and azure-mgmt-x.
        joined = plain("-".join(parts[:n]))
        if joined in names and (n == 1 or parts[0] in ix["shared"]) and ".".join(parts[:n]) not in ix["modules"]:
            return Answer(joined, "same name")
        got = ix["modules"].get(".".join(parts[:n]))
        if got:
            return Answer(got[0], "same name" if got[0] in ix["guessed"] else "listed", [o for o in got[1:] if o not in ix["guessed"]])
    return Answer(None, "unknown")


def resolve(found, own):
    """Packages for a whole scan: a list of Answers, one per package, and the unknown modules."""
    out = {}
    for name, need in sorted(found.items()):
        top = name.split(".")[0]
        if top in own and not (top in index()["shared"] and look(name).package):
            continue
        a = look(name)
        key = a.package or f"?{top}"
        out.setdefault(key, a).needs.append(need)
    return list(out.values())
