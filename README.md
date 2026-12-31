# needpip

Python code says `import cv2`, but the thing you install is called `opencv-python`. needpip reads a project and tells you which packages to install to run it.

![A phrase book: what the code of a made-up project says, and what to install](demo/screenshot.png)

## Quick start

```sh
uv run needpip demo                                   # a made-up project, writes demo/index.html
uv run needpip my_project/
uv run needpip my_project/ --plain > requirements.txt
uv run needpip my_project/ --against requirements.txt # exit code 1 when a package is missing from it
```

`--json` gives every package with the places that need it.

## How it works

1. **Read.** It reads Python files and notebooks without running them, and collects the imports. An import inside `try ... except ImportError` or `if TYPE_CHECKING` counts as optional.
2. **Leave out.** The standard library and the project's own modules are dropped.
3. **Look up.** The list was built from the file lists of the 4,000 most downloaded packages on PyPI, so it knows what each one really holds. Many packages share a first name such as `google` or `azure`, so it looks up to four levels deep there. When several packages hold the same module, the most downloaded one comes first and the others are shown.
4. **Say when it doesn't know.** For 11,000 more packages only the name is known, and it assumes that the module has the same name. Anything else is marked as not known.

It works offline, with no dependencies and no language model.

## Measured results

The test projects are small published packages whose files were not used to build the list. needpip read their code, and the packages it named were compared with the ones their authors list as needed. 100 projects were used for design and 250 were set aside. The code and the list were frozen (`study/frozen.sha256`) and the 250 were scored once.

| Way of naming packages | Needed packages found | Named packages the authors list | Projects where all names are listed |
|---|---|---|---|
| needpip | 99.2% | 75.4% | 47.2% |
| The name list that pipreqs ships, then the same name | 89.6% | 70.4% | 38.4% |
| The same name as the import | 80.8% | 63.4% | 26.0% |

- The lead over the pipreqs list in the last column is 8.8 points (95% range 5.2 to 12.8).
- "Needed packages found" counts the 919 needed packages that at least one of the three ways could see in the code. The authors list 186 more that none of them saw. Some are never imported, and some may be missed by all three.
- The last two columns can't reach 100%. In the design projects, most of the names that were "not listed" were packages the code does import, but that come along with another package.
- All three ways use needpip's own reading of the code, so this compares the names only. It is not a test of the pipreqs program.

## Limits

- It gives no versions, and it doesn't check whether a package is safe.
- When several packages hold the same module, download counts decide. For `cv2` it picks `opencv-python-headless`, which can't open windows.
- 187 of the 4,000 packages had no readable file list. They are assumed to hold a module with their own name.
- A package that is never imported, such as a plugin or a database driver named in a setting, is not found.
- Imports made from a text while the program runs are not found.
- The list is from 2026-12-31 and gets older.
- Similar tools exist, such as pipreqs.

## Data

Package names and file lists come from PyPI and Top PyPI Packages (CC BY 4.0). The repository holds names only, no package files. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Repeat the study

Put the `top.json` list from https://zenodo.org/records/24709135 and the `mapping` file of pipreqs (as `pipreqs_mapping`) in `data/`. Then:

```sh
python3 scripts/fetch_index.py 4000   # one request at a time, can be stopped and resumed
python3 scripts/fetch_projects.py
python3 scripts/build_index.py
python3 -I scripts/study.py           # add "design" for the design projects
```

PyPI changes every day, so a new download gives a slightly different list.

MIT licence for the code.
