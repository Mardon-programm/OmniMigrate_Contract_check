# Changelog

## 0.2.0 (2026-12-25)

- Free tier is now a usable project-level scanner (`scan.py`), not just a
  single-file demo: three modes — before/after directories, two local git refs
  (changed `.py` files only), and a saved local baseline (`--fingerprint` /
  `--baseline`).
- Markdown/JSON reports per file with public symbols before → after, AST logic
  lines, ratio, `missing-symbols`, `line-ratio`, `missing-file`, `syntax-error`.
- Explicit free caps (100 files per run, 256 KB per file) with actionable
  exit `2`; hard floor `0.75` and symbol-deletion protection unchanged.
- GitHub Action now accepts a file or directory and an optional `report` path.
- Added `tests/test_scan.py`, project scan CI smoke, and a real Python 2.7 /
  Django 2.2 test project:
  [OmniMigrate_Test_Django2](https://github.com/Mardon-programm/OmniMigrate_Test_Django2).

## 0.1.0 (2026-11-28)

- Stdlib-only contract gate with exit codes `0` (accepted), `1` (shrinkage),
  `2` (policy/input error).
- Hard floor `min_line_ratio ≥ 0.75`, symbol-deletion protection cannot be
  disabled, developer override rejected. Policy files can only tighten.
- Formatting-invariant logic metric based on executable AST statements
  (raw-line counting falsely blocked a multi-line import reformat).
- GitHub Action wrapper and example workflow.
- Markdown report generator, including a `--label` option, with real reports
  generated from the base/head of two open-source pull requests.
- Community files: contributing, security, code of conduct, issue templates,
  test matrix for Python 3.10–3.13.
