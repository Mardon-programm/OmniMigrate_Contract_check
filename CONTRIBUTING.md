# Contributing

Thanks. This repo is the free, standalone contract gate. Keep it small.

## quick start

```bash
python3 -m unittest discover -s tests -v
python3 scan.py --source legacy/ --output modern/ --format markdown --out report.md
python3 checker.py --source examples/legacy.py --output examples/safe.py   # 0
python3 checker.py --source examples/legacy.py --output examples/shrunk.py  # 1
```

Python 3.10+, standard library only. No install step, no API keys, no network.

## Before opening a PR

- Read [docs/FREE_VS_PAID.md](docs/FREE_VS_PAID.md). If your change needs an
  organization, a database, an audit chain, a license or an LLM call, it does
  not belong in this repo — open an issue to discuss instead.
- Add a test for every behaviour change. The floor (`0.75`), symbol protection
  and the `0/1/2` exit codes must not change.
- Do not add third-party dependencies without a strong reason.
- Do not copy code from the private Prod or Enterprise repos.

## Good first issues

Look for the `good first issue` label: report formats, CI examples,
documentation, translations, regression cases from real pull requests.

## Security bugs

Do not open a public issue. See [SECURITY.md](SECURITY.md).
