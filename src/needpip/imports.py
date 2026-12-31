"""Find what a project imports, by reading the code. Nothing is run."""
import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

SKIP = {".git", ".venv", "venv", "env", "node_modules", "__pycache__", "site-packages", ".tox", ".nox", "build", "dist", ".eggs"}
OLD = {"distutils", "imp", "asyncore", "asynchat", "smtpd", "cgi", "cgitb", "pipes", "crypt", "telnetlib", "nntplib", "imghdr", "sndhdr", "audioop", "aifc", "chunk", "msilib", "nis",
       "ossaudiodev", "spwd", "sunau", "uu", "xdrlib", "lib2to3", "formatter", "parser", "symbol", "binhex", "dummy_threading", "_dummy_threading", "macpath", "macurl2path",
       # names from Python 2
       "ConfigParser", "Queue", "StringIO", "cStringIO", "urllib2", "urlparse", "httplib", "cPickle", "Tkinter", "tkMessageBox", "tkFileDialog", "ttk", "HTMLParser", "__builtin__",
       "commands", "cookielib", "Cookie", "SocketServer", "BaseHTTPServer", "SimpleHTTPServer", "xmlrpclib", "copy_reg", "htmlentitydefs", "thread", "md5", "sha", "sets", "exceptions", "UserDict", "anydbm", "dbhash", "whichdb", "robotparser", "dummy_thread", "itertools_"}
BUILT_IN = set(sys.stdlib_module_names) | OLD | {"__main__", "__future__"}


@dataclass
class Need:
    module: str                                         # the longest dotted name seen, such as google.cloud.storage
    places: list = field(default_factory=list)          # (file, line)
    optional: bool = True                               # only imported where the code copes without it


def guarded(node, soft, out):
    """Collect (dotted name, line, optional) from a tree. A try that catches a failed import, and a type-check-only block, make an import optional."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.Import):
            out += [(a.name, child.lineno, soft) for a in child.names]
        elif isinstance(child, ast.ImportFrom):
            if child.level == 0 and child.module:
                out += [(f"{child.module}.{a.name}" if a.name != "*" else child.module, child.lineno, soft) for a in child.names]
        elif isinstance(child, ast.Try) and any(catches(h) for h in child.handlers):
            for part in child.body:
                guarded(ast.Module([part], []), True, out)
            for part in [*child.handlers, *child.orelse, *child.finalbody]:
                guarded(ast.Module([part], []) if isinstance(part, ast.stmt) else part, soft or isinstance(part, ast.ExceptHandler), out)
        elif isinstance(child, ast.If) and "TYPE_CHECKING" in ast.dump(child.test):
            for part in child.body:
                guarded(ast.Module([part], []), True, out)
            for part in child.orelse:
                guarded(ast.Module([part], []), soft, out)
        else:
            guarded(child, soft, out)
    return out


def catches(handler):
    t = handler.type
    names = [t] if not isinstance(t, ast.Tuple) else t.elts
    return t is None or any(getattr(n, "id", getattr(n, "attr", "")) in ("ImportError", "ModuleNotFoundError", "Exception", "BaseException") for n in names)


def cells(text):
    """The code of a notebook as one Python text."""
    import json
    lines = []
    for c in json.loads(text).get("cells", []):
        if c.get("cell_type") == "code":
            s = c.get("source", "")
            lines += [re.sub(r"^(\s*)[%!].*", r"\1pass", x) for x in (s if isinstance(s, str) else "".join(s)).split("\n")]
    return "\n".join(lines)


def own_modules(files, base):
    """Modules of the project itself: what sits in the main folder, in a src folder, or next to a project file."""
    code = [f for f in files if f.suffix == ".py"]
    homes = {base} | {p for f in code for p in f.parents if base in p.parents and (p.name in ("src", "lib") or (p / "pyproject.toml").exists() or (p / "setup.py").exists())}
    out = {f.stem for f in code if f.parent in homes}
    for f in code:
        for p in f.parents:
            if p.parent in homes:
                out.add(p.name)
    return out


def scan(root):
    """The outside modules a project imports: {top name: Need}. Also the files that could not be read."""
    root = Path(root)
    files = [root] if root.is_file() else sorted(f for f in root.rglob("*") if f.suffix in (".py", ".ipynb") and f.is_file() and not SKIP & set(f.relative_to(root).parts[:-1]))
    base = root.parent if root.is_file() else root
    own = own_modules(files, base) if root.is_dir() else {f.stem for f in base.glob("*.py")} | {d.name for d in base.iterdir() if (d / "__init__.py").exists()}
    found, bad = {}, []
    for f in files:
        try:
            text = f.read_bytes()
            tree = ast.parse(cells(text) if f.suffix == ".ipynb" else text)
        except (SyntaxError, ValueError, RecursionError, AttributeError):
            bad.append(str(f.relative_to(base)))
            continue
        for name, line, soft in guarded(tree, False, []):
            top = name.split(".")[0]
            # A script can also import the file next to it.
            if top not in BUILT_IN and not ((f.with_name(top + ".py").exists() or f.with_name(top).is_dir()) and not f.with_name("__init__.py").exists() and f.parent != base):
                n = found.setdefault(name, Need(name))
                n.places.append((str(f.relative_to(base)), line))
                n.optional = n.optional and soft
    return found, own, bad
