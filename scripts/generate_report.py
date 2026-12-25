#!/usr/bin/env python3
"""Generate a ready-to-send Markdown contract report for one file or a tree.

    python3 scripts/generate_report.py \
        --source examples/legacy.py --output examples/shrunk.py \
        --name "Example check" --out report.md

A report is produced even when the gate blocks — that is the point: you can
send a finished artifact instead of asking a stranger for a meeting.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checker import MIN_RATIO_FLOOR, check, load_policy  # noqa: E402


def collect_pairs(source: Path, output: Path) -> Iterable[tuple[Path, Path, Path | None]]:
    if source.is_file():
        yield source, output, output if output.is_file() else None
        return
    for original in sorted(source.rglob("*.py")):
        target = output / original.relative_to(source)
        yield original, target, target if target.is_file() else None


def build_report(
    name: str,
    source: Path,
    output: Path,
    policy: dict[str, Any],
    label: str | None = None,
) -> tuple[str, int, int]:
    rows: list[str] = []
    details: list[str] = []
    accepted = 0
    total = 0

    for original, expected, migrated in collect_pairs(source, output):
        total += 1
        row_label = label or str(original)
        if migrated is None:
            ok, problems, metrics = False, ["missing-file: " + str(expected)], {}
        else:
            ok, problems, metrics = check(
                original.read_text(encoding="utf-8"),
                migrated.read_text(encoding="utf-8"),
                min_line_ratio=float(policy["min_line_ratio"]),
                forbid_symbol_deletion=bool(policy["forbid_symbol_deletion"]),
            )
        accepted += int(ok)
        verdict = "PASS" if ok else "BLOCK"
        ratio = metrics.get("line_ratio", 0.0)
        rows.append(
            f"| `{row_label}` | {verdict} | {len(metrics.get('source_symbols', []))} "
            f"→ {len(metrics.get('output_symbols', []))} | "
            f"{metrics.get('source_logic_lines', '-')} → "
            f"{metrics.get('output_logic_lines', '-')} | {ratio} | "
            f"{'; '.join(problems) or '—'} |"
        )
        if not ok:
            details.append(f"### `{row_label}`\n\n" + "\n".join(f"- {p}" for p in problems))

    blocked = total - accepted
    headline = "PASS" if blocked == 0 and total else "BLOCK"
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts = [
        f"# Contract check — {name}",
        "",
        f"Generated {stamp} by the [OmniMigrate contract gate]"
        "(https://github.com/Mardon-programm/OmniMigrate_Contract_Check).",
        f"Floor: `min_line_ratio ≥ {policy['min_line_ratio']}` "
        f"(hard floor {MIN_RATIO_FLOOR}), symbol deletion protection "
        f"{'on' if policy['forbid_symbol_deletion'] else 'off'}.",
        "",
        f"## Verdict: {headline}",
        "",
        f"**{accepted}/{total} files accepted; {blocked} blocked.**",
        "",
        "| File | Verdict | Public symbols | Logic lines | Ratio | Findings |",
        "| --- | --- | --- | --- | --- | --- |",
        *rows,
    ]
    if details:
        parts += ["", "## Findings", "", *details]
    parts += [
        "",
        "Exit codes: `0` accepted, `1` shrinkage, `2` policy violation. "
        "A blocked file is excluded, not billed.",
    ]
    return "\n".join(parts) + "\n", accepted, total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--name", default="Contract check")
    parser.add_argument("--policy")
    parser.add_argument("--out", help="Write Markdown here (default: stdout)")
    parser.add_argument("--label", help="File label to show in the report instead of a local path")
    args = parser.parse_args(argv)

    try:
        policy = load_policy(args.policy)
        report, accepted, total = build_report(
            args.name, Path(args.source), Path(args.output), policy, args.label
        )
        if args.out:
            Path(args.out).write_text(report, encoding="utf-8")
        else:
            print(report)
    except (ValueError, OSError, SyntaxError) as exc:
        print(f"report error: {exc}", file=sys.stderr)
        return 2

    print(f"accepted={accepted} blocked={total - accepted}", file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
