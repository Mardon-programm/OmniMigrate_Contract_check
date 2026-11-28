#!/usr/bin/env python3
"""Standalone anti-shrinkage contract gate for AI-driven migrations.

Stdlib only, so it can run in any CI in under a second:

    python checker.py --source legacy.py --output modern.py
    echo $?   # 0 = accepted, 1 = shrinkage, 2 = policy violation

Exit codes match the OmniMigrate Enterprise gate:
  0  output preserves the source contract
  1  output deleted a public symbol or lost too much logic
  2  requested policy would weaken the organization floor / input error

This is the public wedge. The full product adds pinned org policy, an anchored
audit chain, sandbox verification and self-healing.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any

#: Absolute floor. A requested ratio below this is a policy violation (exit 2).
MIN_RATIO_FLOOR = 0.75


def public_symbols(source: str) -> set[str]:
    """Top-level public functions/classes, matching the product's fingerprint."""
    tree = ast.parse(source)
    return {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and not node.name.startswith("_")
    }


def logic_lines(source: str) -> int:
    """Count executable AST statements — invariant to formatting and imports.

    A pure reformat (collapsing a multi-line import to one line) must not be
    reported as shrinkage. Counting raw lines produced exactly that false
    positive on a real open PR (PySymGym/PySymGym#693), so use the syntax tree.
    """
    tree = ast.parse(source)
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass)):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            if isinstance(node.value.value, str):
                continue  # docstring
        if isinstance(node, ast.stmt):
            count += 1
    return count


def check(
    source: str,
    output: str,
    *,
    min_line_ratio: float,
    forbid_symbol_deletion: bool,
) -> tuple[bool, list[str], dict[str, Any]]:
    src_symbols = public_symbols(source)
    out_symbols = public_symbols(output)
    src_lines = logic_lines(source)
    out_lines = logic_lines(output)
    ratio = (out_lines / src_lines) if src_lines else 1.0

    problems: list[str] = []
    if forbid_symbol_deletion:
        missing = sorted(src_symbols - out_symbols)
        if missing:
            problems.append("missing-symbols: " + ", ".join(missing))
    if ratio < min_line_ratio:
        problems.append(
            f"line-ratio: {ratio:.3f} below required {min_line_ratio:.3f}"
        )

    metrics = {
        "source_symbols": sorted(src_symbols),
        "output_symbols": sorted(out_symbols),
        "source_logic_lines": src_lines,
        "output_logic_lines": out_lines,
        "line_ratio": round(ratio, 4),
    }
    return (not problems), problems, metrics


def load_policy(path: str | None) -> dict[str, Any]:
    policy: dict[str, Any] = {
        "contract_enabled": True,
        "min_line_ratio": MIN_RATIO_FLOOR,
        "forbid_symbol_deletion": True,
        "allow_developer_override": False,
    }
    if path:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        payload = raw.get("enterprise_policy", raw)
        if not isinstance(payload, dict):
            raise ValueError("policy must be a JSON object")
        policy.update(payload)
    if not policy.get("contract_enabled", True):
        raise ValueError("contract cannot be disabled")
    if not policy.get("forbid_symbol_deletion", True):
        raise ValueError("symbol deletion protection cannot be disabled")
    if policy.get("allow_developer_override"):
        raise ValueError("developer override is not allowed")
    ratio = float(policy.get("min_line_ratio", MIN_RATIO_FLOOR))
    if ratio < MIN_RATIO_FLOOR:
        raise ValueError(
            f"requested min_line_ratio {ratio} is below the floor {MIN_RATIO_FLOOR}"
        )
    policy["min_line_ratio"] = ratio
    return policy


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--policy")
    parser.add_argument("--min-line-ratio", type=float, default=None)
    args = parser.parse_args(argv)

    try:
        policy = load_policy(args.policy)
        min_ratio = policy["min_line_ratio"]
        if args.min_line_ratio is not None:
            if args.min_line_ratio < MIN_RATIO_FLOOR:
                raise ValueError(
                    f"requested ratio {args.min_line_ratio} is below the floor"
                )
            min_ratio = args.min_line_ratio
        result: tuple[bool, list[str], dict[str, Any]] = check(
            Path(args.source).read_text(encoding="utf-8"),
            Path(args.output).read_text(encoding="utf-8"),
            min_line_ratio=min_ratio,
            forbid_symbol_deletion=bool(policy["forbid_symbol_deletion"]),
        )
    except (ValueError, OSError, SyntaxError) as exc:
        print(f"policy/contract error: {exc}", file=sys.stderr)
        return 2

    ok, problems, metrics = result
    print(json.dumps({"ok": ok, "problems": problems, "metrics": metrics}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
