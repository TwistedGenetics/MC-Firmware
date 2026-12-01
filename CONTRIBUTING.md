# Contributing

1. Read `ENGINEERING_CHARTER.md` and `CLAUDE.md`. They apply to humans too.
2. Never add Roland firmware, dumps, keys, decrypted images, personal samples/projects or credentials.
   Reviewers check every PR for binary additions.
3. Every new source file starts with the MPL-2.0 notice (`docs/LICENSING_REVIEW.md` §1).
4. Before opening a PR: `python -m unittest discover -s tests -t .` and, for patch work,
   `python tools/firmware-analysis/mc1p_check.py --strict …`.
5. Addresses/symbols need evidence records (`docs/reverse-engineering/EVIDENCE_STANDARD.md`).
6. PR description: what changed, evidence class of each claim, tests run, hardware tests needed,
   issue IDs. Mark anything not tested as **untested**.
7. Branches: `feature/<issue-id>-<slug>`, `research/<topic>`. `main` must always pass CI.
