---
name: Bug report
about: A shrinking migration passed, or a safe one was blocked
---

**What happened**
<!-- Include the exit code and the JSON output of scan.py / checker.py. -->

**Reproduction**

```bash
python3 scan.py --source ... --output ... --format markdown --out report.md
# or single-file: python3 checker.py --source ... --output ...
# or git mode:    python3 scan.py --git-base ... --git-head ...
```

**Expected exit code** 0 / 1 / 2

**Actual exit code**

**Python version**

**Files**
<!-- Attach minimal source/output files, or a link to a public repo. -->
