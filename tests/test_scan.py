"""Tests for the free project-level scanner."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN = ROOT / "scan.py"


def run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAN), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


class ScanTests(unittest.TestCase):
    def test_directory_tree_detects_deleted_symbol_and_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before, after = root / "before", root / "after"
            before.mkdir()
            after.mkdir()
            (before / "a.py").write_text(
                "def pub():\n    x=1\n    y=2\n    z=3\n    return x+y+z\n", encoding="utf-8"
            )
            (before / "gone.py").write_text("def vanished():\n    return 42\n", encoding="utf-8")
            (after / "a.py").write_text("def other():\n    return 1\n", encoding="utf-8")
            (after / "new.py").write_text("def fresh():\n    return 1\n", encoding="utf-8")

            result = run(
                "--source", str(before), "--output", str(after),
                "--format", "markdown", "--out", str(root / "report.md"),
            )
            self.assertEqual(result.returncode, 1)
            text = (root / "report.md").read_text(encoding="utf-8")
            self.assertIn("Verdict: BLOCK", text)
            self.assertIn("missing-symbols: pub", text)
            self.assertIn("missing-file", text)
            self.assertIn("new file(s)", result.stderr)

    def test_git_ref_comparison(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    ["git", *args], cwd=root, check=True, capture_output=True, text=True
                )

            git("init", "-q")
            git("config", "user.email", "test@example.com")
            git("config", "user.name", "Test")
            (root / "app.py").write_text("def keep():\n    return 1\n", encoding="utf-8")
            (root / "lib.py").write_text("def gone():\n    return 2\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "legacy")
            base = git("rev-parse", "HEAD").stdout.strip()
            (root / "app.py").write_text("# migrated\ndef keep():\n    return 1\n", encoding="utf-8")
            (root / "lib.py").unlink()
            git("add", "-A")
            git("commit", "-qm", "migrated")

            result = run("--git-base", base, "--git-head", "HEAD", cwd=root)
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["accepted"], 1)
            self.assertEqual(payload["blocked"], 1)
            by_file = {item["file"]: item for item in payload["results"]}
            self.assertEqual(by_file["app.py"]["verdict"], "PASS")
            self.assertTrue(
                any(p.startswith("missing-file") for p in by_file["lib.py"]["problems"])
            )

    def test_baseline_fingerprint_and_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before, after = root / "before", root / "after"
            before.mkdir()
            after.mkdir()
            (before / "a.py").write_text(
                "def pub():\n    x=1\n    y=2\n    z=3\n    return x+y+z\n", encoding="utf-8"
            )
            (after / "a.py").write_text("def other():\n    return 1\n", encoding="utf-8")
            fp = run("--fingerprint", str(before), "--out", str(root / "base.json"))
            self.assertEqual(fp.returncode, 0)
            result = run(
                "--baseline", str(root / "base.json"), "--source", str(after)
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertIn("missing-symbols: pub", payload["results"][0]["problems"])

    def test_free_limit_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "big.py").write_text("# padding\n" + "x=1\n" * 100_000, encoding="utf-8")
            (root / "out.py").write_text("x=1\n", encoding="utf-8")
            result = run("--source", str(root / "big.py"), "--output", str(root / "out.py"))
            self.assertEqual(result.returncode, 2)
            self.assertIn("free limit", result.stderr)

    def test_policy_can_only_tighten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            policy = root / "policy.json"
            policy.write_text(json.dumps({"min_line_ratio": 0.5}), encoding="utf-8")
            result = run(
                "--source", str(ROOT / "examples" / "legacy.py"),
                "--output", str(ROOT / "examples" / "safe.py"),
                "--policy", str(policy),
            )
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
