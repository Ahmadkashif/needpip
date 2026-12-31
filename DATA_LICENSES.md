# Data sources and licences

## Package names

- Source: Top PyPI Packages, https://zenodo.org/records/24709135 (the list is from 2026-12-01).
- Licence: the Zenodo record's licence field says "cc-by-4.0".
- Fetched: 2026-12-31, one download.
- In this repository: the 15,000 package names, inside `src/needpip/data/index.json.gz`.

## PyPI file lists

- Source: https://pypi.org. For each of the 4,000 most downloaded packages: the JSON page, and the last part of one wheel, which holds its list of files.
- Terms: https://policies.python.org/pypi.org/Terms-of-Service/ limits the use of its API to download data only "for spamming purposes, including for the purposes of selling PyPI users' personal information", and warns about "excessively frequent requests".
- Fetched: 2026-12-31, one request after another, with a short pause between packages and a generic client name. No request was refused.
- In this repository: which module names belong to which package names, in `src/needpip/data/index.json.gz`. No package file and no code from any package.

## Test projects

- Source: 350 small pure Python packages from https://pypi.org, picked at random from ranks 4,001 to 15,000 of the name list (wheels of 5 to 300 KB, with at least two needed packages). Each has its own licence.
- Fetched: 2026-12-31, one at a time.
- In this repository: none of them, only total scores in `src/needpip/data/result.json`.

## pipreqs name list

- Source: the `mapping` file of pipreqs, https://github.com/bndr/pipreqs, Apache License 2.0. Used only as a way to compare with.
- In this repository: no.

## Made-up project

`src/needpip/data/made-up/` was written for the demo.
