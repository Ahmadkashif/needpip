import json
import re
from pathlib import Path

import pytest

from needpip.cli import listed, main
from needpip.imports import scan
from needpip.names import look, plain, resolve

ROOT = Path(__file__).parent.parent
MADE_UP = ROOT / "src/needpip/data/made-up"


def packages(root):
    found, own, _ = scan(root)
    return {a.package: a.optional for a in resolve(found, own)}


# C1: imports are read, never run
def test_reads_code_without_running_it(tmp_path):
    (tmp_path / "a.py").write_text("raise SystemExit('ran')\nimport os, yaml\ndef f():\n    from PIL import Image\n")
    assert packages(tmp_path) == {"pyyaml": False, "pillow": False}


def test_optional_imports(tmp_path):
    (tmp_path / "a.py").write_text("""
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    import pandas
try:
    import yaml
except ImportError:
    yaml = None
try:
    import requests
finally:
    pass
try:
    import numpy
except ModuleNotFoundError:
    pass
import numpy
""")
    assert packages(tmp_path) == {"pandas": True, "pyyaml": True, "requests": False, "numpy": False}


def test_notebooks(tmp_path):
    (tmp_path / "n.ipynb").write_text(json.dumps({"cells": [{"cell_type": "code", "source": ["%matplotlib inline\n", "import sklearn"]}, {"cell_type": "markdown", "source": "import yaml"}]}))
    assert packages(tmp_path) == {"scikit-learn": False}


# C2: the project's own modules are left out
def test_own_modules(tmp_path):
    for p, t in {"src/mine/__init__.py": "", "src/mine/a.py": "from mine.b import x\nimport helper", "helper.py": "", "tools/run.py": "import near\nimport yaml", "tools/near.py": ""}.items():
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / p).write_text(t)
    assert packages(tmp_path) == {"pyyaml": False}


def test_a_folder_deep_inside_does_not_hide_a_real_package(tmp_path):
    p = tmp_path / "mine/plugins/requests"
    p.mkdir(parents=True)
    for d in (tmp_path / "mine", tmp_path / "mine/plugins", p):
        (d / "__init__.py").write_text("")
    (p / "x.py").write_text("import requests")
    assert packages(tmp_path) == {"requests": False}


# C3: names come from what packages really hold. Hard case: many packages share one first name.
@pytest.mark.parametrize("module,package", [
    ("yaml", "pyyaml"), ("sklearn.svm", "scikit-learn"), ("bs4", "beautifulsoup4"), ("dateutil", "python-dateutil"), ("jwt", "pyjwt"),
    ("google.cloud.storage", "google-cloud-storage"), ("google.cloud.bigquery.Client", "google-cloud-bigquery"), ("google.protobuf.message", "protobuf"), ("google.auth.default", "google-auth"),
    ("azure.identity", "azure-identity"), ("azure.storage.blob", "azure-storage-blob"), ("opentelemetry.sdk.trace", "opentelemetry-sdk"), ("win32api", "pywin32")])
def test_names(module, package):
    assert plain(look(module).package) == package


def test_other_choices_are_shown():
    a = look("cv2")
    assert {"opencv-python", "opencv-python-headless"} <= {a.package, *a.others}


def test_unknown_is_said(tmp_path, capsys):
    (tmp_path / "a.py").write_text("import my_private_thing")
    assert main([str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "not in the list" in out and "pip install" not in out


# C4: command line
def test_against(tmp_path, capsys):
    (tmp_path / "a.py").write_text("import yaml, cv2")
    req = tmp_path / "requirements.txt"
    req.write_text("# x\n-r other.txt\nPyYAML>=6 ; python_version > '3'\nopencv_python[x]\nblack\n")
    assert listed(req) == {"pyyaml", "opencv-python", "black"}
    assert main([str(tmp_path), "--against", str(req)]) == 0
    assert "black" in capsys.readouterr().out
    req.write_text("black")
    assert main([str(tmp_path), "--against", str(req)]) == 1


def test_plain_json_and_bad_paths(tmp_path, capsys):
    (tmp_path / "a.py").write_text("import yaml")
    (tmp_path / "old.py").write_text("print 'x'")
    assert main([str(tmp_path), "--plain"]) == 0
    got = capsys.readouterr()
    assert got.out == "pyyaml\n" and "old.py" in got.err
    assert main([str(tmp_path / "a.py"), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["places"] == ["a.py:1"]
    assert main([str(tmp_path / "gone")]) == 2


# C5 and C6: the demo and the written numbers
def test_demo(tmp_path):
    assert main(["demo", "--out", str(tmp_path / "p.html")]) == 0
    page = (tmp_path / "p.html").read_text()
    assert "made-up project" in page and not re.search(r'(?:src|href)="|https?://|@import', page)


def test_readme_numbers_match_the_record():
    readme = (ROOT / "README.md").read_text()
    r = json.loads((ROOT / "src/needpip/data/result.json").read_text())
    for w in ("needpip", "pipreqs_list", "same_name"):
        assert f"| {r[w]['found']}% | {r[w]['right']}% | {r[w]['projects_with_no_wrong_name']}% |" in readme, w
