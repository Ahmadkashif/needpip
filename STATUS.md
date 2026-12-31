# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `24 passed in 0.19s`.

**Demo:** `uv run needpip demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads without running, tells optional imports | `test_reads_code_without_running_it`, `test_optional_imports`, `test_notebooks` |
| 2. Leaves out own modules | `test_own_modules`, `test_a_folder_deep_inside_does_not_hide_a_real_package` |
| 3. Names, other choices, not known | `test_names`, `test_other_choices_are_shown`, `test_unknown_is_said` |
| 4. Command line | `test_against`, `test_plain_json_and_bad_paths` |
| 5. Offline demo | `test_demo`, page viewed at 1100 and 500 pixels wide |
| 6. One score on projects set aside | `src/needpip/data/result.json`, `study/frozen.sha256`, `test_readme_numbers_match_the_record` |

Hard case: `test_names` with `google` and `azure`, where many packages share a first name.

**Known gaps**

- Packages that are needed but never imported are not found.
- The authors' own lists are the right answer, and they leave out packages that come along with others. So "named packages the authors list" (75.4%) is lower than the share that is really right, and that share was not measured.
- Compared with the name list of pipreqs, not with the pipreqs program.
- No versions.
