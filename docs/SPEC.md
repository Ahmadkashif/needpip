# needpip: what it must do

**User:** someone who has a Python project without a good list of what to install.

1. It reads Python files and notebooks without running them, and tells needed imports from optional ones.
2. It leaves out the standard library and the project's own modules.
3. It names the package from what published packages really hold, also when many packages share a first name such as `google`. It shows the other choices, and says "not known" when it doesn't know.
4. The command line prints an install line, plain names or JSON, and can compare with a requirements file.
5. `needpip demo` runs offline in under a minute on a made-up project and writes one page with no outside parts.
6. It is scored once on real packages whose files were not used to build its list, next to two simple ways, and the README shows the numbers.

**Out of scope:** versions, installing anything, checking whether a package is safe, packages outside its list.
