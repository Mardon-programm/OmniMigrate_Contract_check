# OmniMigrate contract gate (public wedge)

[![test](https://github.com/Mardon-programm/OmniMigrate_Contract_Check/actions/workflows/test.yml/badge.svg)](https://github.com/Mardon-programm/OmniMigrate_Contract_Check/actions/workflows/test.yml)

A stdlib-only free tier of the OmniMigrate contract gate that catches **silent
shrinkage** in AI-driven migrations: the output compiles and tests pass, but a
public function is gone. Point it at **your own project** — no install, no
dependencies, no network.

## Check your own project (free tier)

```bash
# 1. Before / after directories (your legacy tree vs migrated tree)
python3 scan.py --source legacy/ --output modern/ --format markdown --out report.md

# 2. Two local git refs — e.g. main vs your migration branch / PR
python3 scan.py --git-base main --git-head HEAD --out report.md

# 3. Save a local baseline once, then check future migrations against it
python3 scan.py --fingerprint . --out .omnimigrate-baseline.json
python3 scan.py --baseline .omnimigrate-baseline.json --source . --out report.md
```

You get a Markdown or JSON report: every Python file with `PASS`/`BLOCK`,
public symbols before → after, AST logic lines, ratio and exact findings
(`missing-symbols`, `line-ratio`, `missing-file`, `syntax-error`). New files
without a source contract are skipped and counted in the notes.

**Free-tier limits:** up to 100 Python files per run, 256 KB per file,
single-file AST comparison only (no cross-file context, no self-heal, no
signed audit chain). Exceeding a limit exits `2` with an actionable message.

Single-file mode (same core gate):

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
    source: legacy/              # file OR directory
    output: modern/              # file OR directory
    policy: .omnimigrate/policy.json   # optional
    report: contract-report.md        # optional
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

## RU — как пользоваться на своём проекте

Это не демо, а бесплатная урезанная версия продукта: заходишь, указываешь
**свой** проект (две папки до/после, две git-ветки или локальный baseline) и
получаешь готовый отчёт по своим файлам — какие публичные символы пропали,
где сжалась логика, какие файлы исчезли. Ограничения честные: до 100 файлов,
256 КБ на файл, только single-file AST-сравнение (без cross-file контекста,
автофиксов и подписанного аудита). Три кода (`0/1/2`) ставятся в CI защищённой
ветки. Готовые отчёты для демонстрации: `examples/zope_report.md` и
`examples/report_example.md`. Граница бесплатного и платного —
[docs/FREE_VS_PAID.md](docs/FREE_VS_PAID.md).
Вопросы и платный пилот: [@mari_programm в Telegram](https://t.me/mari_programm).

## Community

Contributions are welcome: [CONTRIBUTING.md](CONTRIBUTING.md),
[ROADMAP.md](ROADMAP.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md),
[SECURITY.md](SECURITY.md), [CHANGELOG.md](CHANGELOG.md).
Please read the free/paid boundary before opening a PR.

## License

MIT — see `LICENSE`.
