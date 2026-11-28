# OmniMigrate contract gate (public wedge)

[![test](https://github.com/Mardon-programm/OmniMigrate_Contract_Check/actions/workflows/test.yml/badge.svg)](https://github.com/Mardon-programm/OmniMigrate_Contract_Check/actions/workflows/test.yml)

A 150-line, stdlib-only gate that catches **silent shrinkage** in AI-driven
migrations: the output compiles and tests pass, but a public function is gone.

Three commands, no install, no dependencies:

```bash
python3 checker.py --source examples/legacy.py --output examples/safe.py; echo $?   # 0
python3 checker.py --source examples/legacy.py --output examples/shrunk.py; echo $?  # 1
python3 checker.py --source examples/legacy.py --output examples/safe.py --min-line-ratio 0.5; echo $?  # 2
```

| Exit | Meaning |
| --- | --- |
| `0` | accepted — every public symbol survived, logic ratio within policy |
| `1` | shrinkage — deleted public symbol or too much logic lost; block the merge |
| `2` | policy/input error — someone tried to disable protection or lower the floor |

The floor is **hard-coded**: `min_line_ratio >= 0.75`, symbol deletion
protection cannot be switched off, developer override is rejected. A policy
file may only make the gate stricter. This matches the Enterprise gate — an
organization's policy can tighten, never weaken.

## In a GitHub Actions workflow

```yaml
- uses: actions/checkout@v4
- uses: Mardon-programm/OmniMigrate_Contract_Check@v1
  with:
    source: legacy/parser.py
    output: modern/parser.py
    policy: .omnimigrate/policy.json   # optional
```

Or call `checker.py` directly from GitLab CI / Jenkins / pre-commit — it needs
only Python 3.10+ and no dependencies.

## Policy file

```json
{
  "contract_enabled": true,
  "forbid_symbol_deletion": true,
  "allow_developer_override": false,
  "min_line_ratio": 0.9
}
```

Lowering `min_line_ratio` below `0.75`, setting `forbid_symbol_deletion: false`,
or enabling an override exits `2` instead of producing a passing build.

## What the full product adds

- pinned per-organization policy snapshots (a job cannot silently use a weaker policy);
- an anchored, append-only audit chain with verification (`valid: true`);
- sandbox verification, undefined-name checks, and up to three self-heal attempts;
- self-hosted Enterprise delivery, offline org-bound licenses, SBOM.

The boundary is explicit in [docs/FREE_VS_PAID.md](docs/FREE_VS_PAID.md): this
repo has no LLM, no network, no organization state, no audit chain and no
licenses. Those stay in the private product, so the free gate cannot replace it.

Proof on a real repository: the full Zope checkout — 365 files processed,
343 accepted, 0 contract violations after independent re-validation,
2 silent top-level deletions caught, 14 self-heal repairs.

## Free report

Generate a ready-to-send Markdown report for one file or a whole before/after
tree — useful when you want to show a result instead of asking for a meeting:

```bash
python3 scripts/generate_report.py \
  --source examples/legacy.py --output examples/shrunk.py \
  --name "Example check" --out report.md
```

See `examples/report_example.md` for the output.

## RU — зачем это

Публичный гейт: им можно проверить один файл чужой миграции и **прислать готовый
отчёт** без просьбы о созвоне. Три кода (`0/1/2`) ставятся в CI защищённой ветки.
Готовые отчёты для демонстрации: `examples/zope_report.md` (PASS по реальному
файлу Zope) и `examples/report_example.md` (BLOCK с удалённым символом).
Граница бесплатного и платного — [docs/FREE_VS_PAID.md](docs/FREE_VS_PAID.md).
Вопросы и платный пилот: [@mari_programm в Telegram](https://t.me/mari_programm).

## Community

Contributions are welcome: [CONTRIBUTING.md](CONTRIBUTING.md),
[ROADMAP.md](ROADMAP.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md),
[SECURITY.md](SECURITY.md), [CHANGELOG.md](CHANGELOG.md).
Please read the free/paid boundary before opening a PR.

## License

MIT — see `LICENSE`.
