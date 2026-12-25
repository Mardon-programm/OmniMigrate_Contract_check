#!/usr/bin/env python3
"""Free project-level contract gate for Python migrations.

Point it at your own project, branch or PR — no install, stdlib only, no network.

    # Two trees (before / after)
    python3 scan.py --source legacy/ --output modern/ --out report.md

    # Two git refs in your local repo (e.g. a migration branch)
    python3 scan.py --git-base main --git-head HEAD --out report.md

    # Save a local baseline, then check the current tree against it
    python3 scan.py --fingerprint . --out .omnimigrate-baseline.json
    python3 scan.py --baseline .omnimigrate-baseline.json --source .

Exit codes match the product gate:
  0  accepted — no public symbol deleted, no logic shrinkage
  1  shrinkage — at least one file blocked; see report
  2  policy violation / free-tier limit / input error

Free-tier limits are deliberate: up to FREE_MAX_FILES Python files and
FREE_MAX_FILE_BYTES per file, single-file AST comparison only. Larger repos,
cross-file context, self-healing and signed audit evidence live in the paid
product (https://omnimigrate-landing.vercel.app/demand/).
"""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from checker import MIN_RATIO_FLOOR, check, load_policy  # noqa: E402

FREE_MAX_FILES = 100
FREE_MAX_FILE_BYTES = 256 * 1024
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist", ".mypy_cache", ".pytest_cache"}


class LimitError(ValueError):
    """Free-tier cap exceeded — actionable error, exit 2."""


@dataclass(frozen=True)
class Pair:
    label: str
    source: str | None
    output: str | None


def _validate_size(label: str, text: str) -> None:
    if len(text.encode("utf-8")) > FREE_MAX_FILE_BYTES:
        raise LimitError(
            f"{label} exceeds free limit {FREE_MAX_FILE_BYTES} bytes; "
            "use the paid product for large files"
        )


def _py_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        yield path


def pairs_from_paths(source: Path, output: Path) -> tuple[list[Pair], list[str]]:
    """Build before/after pairs from a file or directory pair."""
    notes: list[str] = []
    if source.is_file():
        if not output.is_file():
            return [], [f"missing-file: {output}"]
        pairs = [Pair(str(source), source.read_text(encoding="utf-8"), output.read_text(encoding="utf-8"))]
    elif source.is_dir() and output.is_dir():
        originals = list(_py_files(source))
        pairs = []
        for original in originals:
            rel = original.relative_to(source)
            migrated = output / rel
            text = migrated.read_text(encoding="utf-8") if migrated.is_file() else None
            pairs.append(Pair(str(rel), original.read_text(encoding="utf-8"), text))
        output_files = {str(p.relative_to(output)) for p in _py_files(output)}
        source_files = {str(p.relative_to(source)) for p in originals}
        new_count = len(output_files - source_files)
        if new_count:
            notes.append(f"{new_count} new file(s) in output had no source contract and were skipped")
    else:
        raise ValueError("--source and --output must both be files or both be directories")
    return pairs, notes


def _git_text(ref: str, path: str, cwd: Path) -> str | None:
    result = subprocess.run(
        ["git", "show", f"{ref}:{path}"],
        cwd=cwd,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace")


def _git_allowed(name: str, prefix: str) -> bool:
    return (
        name.endswith(".py")
        and not any(part in SKIP_DIRS for part in name.split("/")[:-1])
        and (not prefix or name.startswith(prefix))
    )


def pairs_from_git(base: str, head: str, cwd: Path, prefix: str = "") -> tuple[list[Pair], list[str]]:
    """Compare changed Python files between two local git refs; no network access.

    Only files changed between base and head are checked, so a small PR in a
    large repository still fits the free tier. Deleted files are kept as BLOCK
    (their public contract disappeared); added files have no source contract.
    """
    result = subprocess.run(
        ["git", "diff", "--name-status", "-z", base, head],
        cwd=cwd,
        capture_output=True,
        check=True,
    )
    tokens = [t.decode("utf-8", errors="replace") for t in result.stdout.split(b"\0") if t]
    pairs: list[Pair] = []
    added = 0
    i = 0
    while i < len(tokens):
        status = tokens[i]
        i += 1
        if status.startswith("R") or status.startswith("C"):
            old, new = tokens[i], tokens[i + 1]
            i += 2
            if status.startswith("R") and _git_allowed(old, prefix) and _git_allowed(new, prefix):
                before = _git_text(base, old, cwd)
                after = _git_text(head, new, cwd)
                if before is not None:
                    pairs.append(Pair(new, before, after))
            continue
        path = tokens[i]
        i += 1
        if not _git_allowed(path, prefix):
            continue
        if status.startswith("A"):
            added += 1
            continue
        if status.startswith("D"):
            before = _git_text(base, path, cwd)
            pairs.append(Pair(path, before, None))
        elif status.startswith("M") or status.startswith("T"):
            before = _git_text(base, path, cwd)
            after = _git_text(head, path, cwd)
            if before is not None:
                pairs.append(Pair(path, before, after))
    notes = [f"{added} new file(s) had no source contract and were skipped"] if added else []
    return pairs, notes


def fingerprint(root: Path, prefix: str = "") -> dict[str, Any]:
    """Save a local baseline of public symbols and AST logic counts."""
    entries: dict[str, Any] = {}
    files = [p for p in _py_files(root) if not prefix or str(p.relative_to(root)).startswith(prefix)]
    if len(files) > FREE_MAX_FILES:
        raise LimitError(f"found {len(files)} Python files; free limit is {FREE_MAX_FILES}")
    for path in files:
        text = path.read_text(encoding="utf-8")
        _validate_size(str(path), text)
        tree = ast.parse(text)
        symbols = sorted(
            node.name
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and not node.name.startswith("_")
        )
        from checker import logic_lines

        entries[str(path.relative_to(root))] = {"symbols": symbols, "logic_lines": logic_lines(text)}
    return {"version": 1, "free_tier": True, "files": entries}


def pairs_from_baseline(baseline_path: Path, source: Path) -> tuple[list[Pair], dict[str, Any]]:
    raw = json.loads(baseline_path.read_text(encoding="utf-8"))
    if raw.get("version") != 1 or not isinstance(raw.get("files"), dict):
        raise ValueError("invalid baseline file")
    entries: dict[str, Any] = raw["files"]
    if len(entries) > FREE_MAX_FILES:
        raise LimitError(f"baseline has {len(entries)} files; free limit is {FREE_MAX_FILES}")
    pairs: list[Pair] = []
    for name in sorted(entries):
        target = source / name if source.is_dir() else (source if len(entries) == 1 else source / name)
        text = target.read_text(encoding="utf-8") if target.is_file() else None
        pairs.append(Pair(name, None, text))
    return pairs, entries


def evaluate_pairs(
    pairs: Iterable[Pair],
    policy: dict[str, Any],
    baseline_entries: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], bool]:
    pairs = list(pairs)
    if len(pairs) > FREE_MAX_FILES:
        raise LimitError(
            f"{len(pairs)} Python files exceed the free limit of {FREE_MAX_FILES}; "
            "use the paid product for larger repositories"
        )
    min_ratio = float(policy["min_line_ratio"])
    forbid = bool(policy["forbid_symbol_deletion"])
    results: list[dict[str, Any]] = []
    blocked = 0
    for pair in pairs:
        for label, text in ((pair.label + " (before)", pair.source), (pair.label + " (after)", pair.output)):
            if text is not None:
                _validate_size(label, text)
        if pair.output is None:
            problems = ["missing-file: no migrated counterpart"]
            metrics: dict[str, Any] = {}
            ok = False
        elif baseline_entries is not None and pair.label in baseline_entries:
            entry = baseline_entries[pair.label]
            src_symbols = set(entry.get("symbols", []))
            src_lines = int(entry.get("logic_lines", 0))
            from checker import logic_lines, public_symbols

            try:
                out_symbols = public_symbols(pair.output)
                out_lines = logic_lines(pair.output)
            except SyntaxError as exc:
                results.append(
                    {"file": pair.label, "verdict": "BLOCK", "problems": [f"syntax-error: {exc}"], "metrics": {}}
                )
                blocked += 1
                continue
            ratio = (out_lines / src_lines) if src_lines else 1.0
            problems = []
            if forbid:
                missing = sorted(src_symbols - out_symbols)
                if missing:
                    problems.append("missing-symbols: " + ", ".join(missing))
            if ratio < min_ratio:
                problems.append(f"line-ratio: {ratio:.3f} below required {min_ratio:.3f}")
            metrics = {
                "source_symbols": sorted(src_symbols),
                "output_symbols": sorted(out_symbols),
                "source_logic_lines": src_lines,
                "output_logic_lines": out_lines,
                "line_ratio": round(ratio, 4),
            }
            ok = not problems
        elif pair.source is None:
            problems, metrics, ok = [], {}, True  # new file, no contract
        else:
            try:
                ok, problems, metrics = check(
                    pair.source,
                    pair.output,
                    min_line_ratio=min_ratio,
                    forbid_symbol_deletion=forbid,
                )
            except SyntaxError as exc:
                ok, problems, metrics = False, [f"syntax-error: {exc}"], {}
        if not ok:
            blocked += 1
        results.append(
            {
                "file": pair.label,
                "verdict": "PASS" if ok else "BLOCK",
                "problems": problems,
                "metrics": metrics,
            }
        )
    summary = {
        "free_tier": {
            "max_files": FREE_MAX_FILES,
            "max_file_bytes": FREE_MAX_FILE_BYTES,
            "limitations": "single-file AST only; no cross-file context, no self-heal, no signed audit chain",
        },
        "floor": {"min_line_ratio": min_ratio, "hard_floor": MIN_RATIO_FLOOR},
        "total": len(results),
        "accepted": len(results) - blocked,
        "blocked": blocked,
        "verdict": "BLOCK" if blocked else "PASS",
        "results": results,
    }
    return summary, blocked > 0


def render_markdown(summary: dict[str, Any], name: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ft = summary["free_tier"]
    rows = []
    details = []
    for item in summary["results"]:
        m = item["metrics"]
        ratio = m.get("line_ratio", 0.0)
        rows.append(
            f"| `{item['file']}` | {item['verdict']} | "
            f"{len(m.get('source_symbols', []))} → {len(m.get('output_symbols', []))} | "
            f"{m.get('source_logic_lines', '-')} → {m.get('output_logic_lines', '-')} | "
            f"{ratio} | {'; '.join(item['problems']) or '—'} |"
        )
        if item["problems"]:
            details.append(
                f"### `{item['file']}`\n\n" + "\n".join(f"- {p}" for p in item["problems"])
            )
    parts = [
        f"# Contract check — {name}",
        "",
        f"Generated {stamp} by the [OmniMigrate free contract gate]"
        "(https://github.com/Mardon-programm/OmniMigrate_Contract_check).",
        f"Floor: `min_line_ratio ≥ {summary['floor']['min_line_ratio']}` "
        f"(hard floor {summary['floor']['hard_floor']}), symbol deletion protection on.",
        f"Free tier: up to {ft['max_files']} Python files, {ft['max_file_bytes']} bytes/file. "
        f"{ft['limitations']}.",
        "",
        f"## Verdict: {summary['verdict']}",
        "",
        f"**{summary['accepted']}/{summary['total']} files accepted; {summary['blocked']} blocked.**",
        "",
        "| File | Verdict | Public symbols | Logic lines | Ratio | Findings |",
        "| --- | --- | --- | --- | --- | --- |",
        *rows,
    ]
    if details:
        parts += ["", "## Findings", "", *details]
    parts += [
        "",
        "Exit codes: `0` accepted, `1` shrinkage, `2` policy violation or free-tier limit. "
        "For cross-file analysis, self-healing and signed audit evidence: "
        "https://omnimigrate-landing.vercel.app/demand/",
    ]
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", help="Before path: file or directory")
    parser.add_argument("--output", help="After path: file or directory")
    parser.add_argument("--git-base", help="Base git ref (local repo)")
    parser.add_argument("--git-head", help="Head git ref (default: HEAD)")
    parser.add_argument("--git-path", default="", help="Limit git mode to a path prefix")
    parser.add_argument("--fingerprint", help="Create a local baseline JSON for a directory")
    parser.add_argument("--baseline", help="Compare a local baseline JSON against --source")
    parser.add_argument("--policy", help="Optional policy JSON (can only tighten)")
    parser.add_argument("--name", default="Contract check", help="Report title")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--out", help="Write JSON or Markdown report to this file")
    args = parser.parse_args(argv)

    try:
        policy = load_policy(args.policy)
        notes: list[str] = []
        baseline_entries: dict[str, Any] | None = None
        if args.fingerprint:
            if args.out is None:
                raise ValueError("--fingerprint requires --out <baseline.json>")
            baseline = fingerprint(Path(args.fingerprint), args.git_path)
            Path(args.out).write_text(json.dumps(baseline, indent=2) + "\n", encoding="utf-8")
            print(f"baseline={args.out} files={len(baseline['files'])}", file=sys.stderr)
            return 0
        if args.baseline:
            if not args.source:
                raise ValueError("--baseline requires --source <dir|file>")
            pairs, baseline_entries = pairs_from_baseline(Path(args.baseline), Path(args.source))
        elif args.git_base:
            pairs, notes = pairs_from_git(
                args.git_base, args.git_head or "HEAD", Path.cwd(), args.git_path
            )
        elif args.source and args.output:
            pairs, notes = pairs_from_paths(Path(args.source), Path(args.output))
        else:
            raise ValueError(
                "use --source/--output, --git-base, or --fingerprint/--baseline"
            )
        summary, blocked = evaluate_pairs(pairs, policy, baseline_entries)
    except (ValueError, OSError, SyntaxError, LimitError, subprocess.CalledProcessError) as exc:
        print(f"contract/limit error: {exc}", file=sys.stderr)
        return 2

    if args.format == "markdown" or (args.out and args.out.endswith(".md")):
        text = render_markdown(summary, args.name)
    else:
        text = json.dumps(summary, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    for note in notes:
        print(f"note: {note}", file=sys.stderr)
    print(
        f"accepted={summary['accepted']} blocked={summary['blocked']} verdict={summary['verdict']}",
        file=sys.stderr,
    )
    return 1 if blocked else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
