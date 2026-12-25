# Free (this repo) vs paid (private product)

The public repo is a **wedge**, not a stripped copy of the product. It is useful
on its own, but it deliberately cannot do the things customers pay for.

| Free — `OmniMigrate_Contract_Check`, MIT | Paid — private SaaS / Enterprise |
| --- | --- |
| Single-file, directory tree, changed-files git-ref and local-baseline contract check (free cap: 100 files, 256 KB/file) | Multi-repository orchestration, arbitrary repo size |
| Public top-level symbols + AST statement count | Full fingerprint: symbols, logic, undefined names, sandbox execution |
| Hard floor `min_line_ratio ≥ 0.75`, policy can only tighten | Pinned per-organization policy snapshots; a job cannot use a weaker policy |
| Markdown / JSON reports | Anchored append-only audit chain with `valid: true` verification |
| GitHub Action, stdlib, no network | Self-hosted Docker/Helm, offline org-bound licenses, SSO/SIEM, SLA |
| Reports for humans | Signed evidence for compliance and protected branches |
| No cross-file context, no self-healing | Cross-file migration context, self-healing loop, verified PR |

## Rules that keep the split intact

1. **No LLM calls, no API keys, no network** in this repo. The free gate is a
   deterministic local check. The migration engine and self-healing loop stay
   in the private product.
2. **No organization state**: no tenants, no users, no org policy store,
   no database, no license enforcement. Anything org-scoped is paid.
3. **No audit chain and no signing keys** here. The audit trail is the main
   thing regulated buyers pay for.
4. **No deployment tooling**: Docker images, Helm charts, SSO and SIEM
   connectors are paid and live in the private repos.
5. **Stdlib only**. A contributor PR that adds a third-party dependency is
   rejected unless it replaces one.
6. **Never copy code from `OmniMigrate_Prod` or `OmniMigrate_Enterprise` into
   this repo**, not even "a small helper". If a feature looks like it needs
   the paid list above, it does not belong here.

## What we happily accept from the community

- CI adapters (GitLab, Jenkins, pre-commit) that only call `checker.py`.
- Additional report formats (SARIF, JUnit XML) produced from local metrics.
- More deterministic Python 3 checks that need no network and no org state.
- Docs, translations, real-world examples and regression cases.

## What we will close with a pointer to the paid product

- Audit/signing, org policies, multi-tenancy, licenses.
- LLM-based migration, self-heal, sandbox execution.
- SSO/SIEM/Helm, dashboards, hosted runners.

## Why this does not hurt sales

The free gate proves the problem exists: it prints `1` when a public function
disappeared and tests still pass. The paid product proves it to an auditor:
signed, pinned, self-hosted, per organization. A person who only wants a lint
rule stays free; a team that must *prove* behaviour was preserved pays.

Try the free tier on a real before/after migration:
[OmniMigrate_Test_Django2](https://github.com/Mardon-programm/OmniMigrate_Test_Django2)
(Python 2.7 / Django 2.2 → Python 3.12 / Django 5.2, plus a deliberately
shrunk AI-style migration that the gate blocks).

Proof used in outreach: full Zope checkout — 365 files, 343 accepted,
2 silent top-level deletions caught, 14 self-heal repairs.
