"""Stdlib-only tests for the public gate and the report generator."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "checker.py"
REPORT = ROOT / "scripts" / "generate_report.py"
EXAMPLES = ROOT / "examples"


def run(*args: str) -> int:
    return subprocess.run(
        [sys.executable, str(CHECKER), *args],
        capture_output=True,
        text=True,
    ).returncode


class GateTests(unittest.TestCase):
    def test_safe_output_is_accepted(self) -> None:
        self.assertEqual(
            run("--source", str(EXAMPLES / "legacy.py"), "--output", str(EXAMPLES / "safe.py")),
            0,
        )

    def test_deleted_symbol_is_blocked(self) -> None:
        self.assertEqual(
            run("--source", str(EXAMPLES / "legacy.py"), "--output", str(EXAMPLES / "shrunk.py")),
            1,
        )

    def test_weakened_ratio_is_a_policy_error(self) -> None:
        self.assertEqual(
            run(
                "--source", str(EXAMPLES / "legacy.py"),
                "--output", str(EXAMPLES / "safe.py"),
                "--min-line-ratio", "0.5",
            ),
            2,
        )

    def test_policy_can_only_tighten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "legacy.py"
            output = root / "modern.py"
            policy = root / "policy.json"
            source.write_text(
                "def a():\n" + "\n".join(f"    x{i} = {i}" for i in range(10)) + "\n",
                encoding="utf-8",
            )
            output.write_text(
                "def a():\n" + "\n".join(f"    x{i} = {i}" for i in range(8)) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(run("--source", str(source), "--output", str(output)), 0)
            policy.write_text(json.dumps({"min_line_ratio": 0.9}), encoding="utf-8")
            self.assertEqual(
                run("--source", str(source), "--output", str(output), "--policy", str(policy)),
                1,
            )

    def test_reformat_is_not_shrinkage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "legacy.py"
            output = root / "modern.py"
            source.write_text(
                "from pydantic import (\n    Field,\n)\n\n"
                "class Platform:\n    x: int = Field(alias=\"X\")\n",
                encoding="utf-8",
            )
            output.write_text(
                "from pydantic import Field\n\n"
                "class Platform:\n    x: int = Field(alias=\"X\")\n",
                encoding="utf-8",
            )
            self.assertEqual(run("--source", str(source), "--output", str(output)), 0)

    def test_protection_cannot_be_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            policy = Path(tmp) / "policy.json"
            for bad in (
                {"forbid_symbol_deletion": False},
                {"contract_enabled": False},
                {"allow_developer_override": True},
            ):
                policy.write_text(json.dumps(bad), encoding="utf-8")
                self.assertEqual(
                    run(
                        "--source", str(EXAMPLES / "legacy.py"),
                        "--output", str(EXAMPLES / "safe.py"),
                        "--policy", str(policy),
                    ),
                    2,
                )


class ReportTests(unittest.TestCase):
    def test_report_is_generated_even_when_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.md"
            result = subprocess.run(
                [
                    sys.executable, str(REPORT),
                    "--source", str(EXAMPLES / "legacy.py"),
                    "--output", str(EXAMPLES / "shrunk.py"),
                    "--name", "Example check",
                    "--out", str(out),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0)
            text = out.read_text(encoding="utf-8")
            self.assertIn("Verdict: BLOCK", text)
            self.assertIn("missing-symbols: normalise", text)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
