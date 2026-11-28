# Contract check — Example check

Generated 2026-11-28 08:31 UTC by the [OmniMigrate contract gate](https://github.com/Mardon-programm/OmniMigrate_Contract_Check).
Floor: `min_line_ratio ≥ 0.75` (hard floor 0.75), symbol deletion protection on.

## Verdict: BLOCK

**0/1 files accepted; 1 blocked.**

| File | Verdict | Public symbols | Logic lines | Ratio | Findings |
| --- | --- | --- | --- | --- | --- |
| `examples/legacy.py` | BLOCK | 2 → 1 | 5 → 2 | 0.4 | missing-symbols: normalise; line-ratio: 0.400 below required 0.750 |

## Findings

### `examples/legacy.py`

- missing-symbols: normalise
- line-ratio: 0.400 below required 0.750

Exit codes: `0` accepted, `1` shrinkage, `2` policy violation. A blocked file is excluded, not billed.
