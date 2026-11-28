# Changelog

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
