# CLAUDE.md: rules and style for this repo

Supply chain & operations playbook + analytics toolkit (`scops`). Public, MIT. Read this before changing anything.

## Project memory
Decisions, glossary and open work live in `.claude/memory/`. Read them at the start of a task; update them when a
decision is made or something is learned. Keep them public-safe (see Security).
@.claude/memory/decisions.md
@.claude/memory/glossary.md
@.claude/memory/roadmap.md

## Commands
```bash
python scripts/generate_data.py          # regenerate data/*.csv (seed 42, deterministic)
python -m pytest -q                      # maths + security checks, must pass before every commit
python scripts/build_notebooks.py [NN]   # rebuild and execute notebooks (all, or those starting with NN)
python scripts/check_secrets.py          # secret / personal-data scan of every tracked file
git config core.hooksPath .githooks      # once per clone: pre-commit secret scan
```

## Layout
`src/scops/` package · `scripts/` generators and builders · `notebooks/` are **generated** by
`scripts/build_notebooks.py`: edit the cells there, never the `.ipynb` by hand · `playbooks/` guides ·
`skills/` Agent Skills (also the Claude Code plugin via `.claude-plugin/`) · `data/` synthetic inputs · `outputs/` notebook results.

## Code rules
- Smallest change that fully solves the task. No new dependency for a few lines; use numpy/pandas/scipy/statsmodels/sklearn/pulp/torch already in use.
- New maths gets a test in `tests/test_core.py` with a known answer (e.g. Monte Carlo ROP equals the formula when inputs are normal).
- A known limit gets a comment `shortcut: <limit>, <when to upgrade>`.
- Keep functions pure and data-frame in / data-frame out; notebooks only orchestrate and explain.
- After changing `datagen.py` or a notebook cell: regenerate data, rebuild the affected notebooks, and update any README or playbook number that changed. Never leave stale results in the docs.
- Report results honestly: compare with a baseline, say when something is in-sample, and keep findings that go against the story.

## Writing style (playbooks, README, notebook markdown)
- Practitioner voice: short sentences, tables for comparisons, numbers with units (INR, cases, days).
- Lead with the decision or the action, then the why.
- India context first (GST, e-way bill, FSSAI, quick commerce, GT/MT), stated as of a date and with a "verify with the current notification" note for anything regulatory.
- No marketing language, no filler.

## Security and privacy (non-negotiable)
- **Synthetic data only.** Never add real company, employer, client, customer or supplier data, or real product names tied to made-up numbers.
- **No personal data.** No emails (except GitHub noreply), phone numbers, addresses, IDs, or absolute home-directory paths in any file, notebook output or commit.
- **No secrets.** Never read, print or commit `.env`, keys, tokens or cloud credentials; `.claude/settings.json` denies reading them.
- Run `python scripts/check_secrets.py` before every commit (the pre-commit hook does this) and before making anything public.
- Personal notes go in `CLAUDE.local.md` (git-ignored), never in this file or `.claude/memory/`.
- Skills must work on the user's local files only and never send their data to an external service.
