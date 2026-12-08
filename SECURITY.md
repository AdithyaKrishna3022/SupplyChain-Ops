# Security and privacy

## What this project does with your data
- The skills and the `scops` package run **locally**, on files you point them at. Nothing is uploaded, logged or sent to any external service, and no telemetry is collected.
- The plugin contains only instructions (`SKILL.md`) and no executable hooks. It **grants no permissions**, so your own Claude Code permission settings decide what an assistant may run or read.
- The repository's `.claude/settings.json` applies only when you work *inside this repo*. It allows the project's own test and build scripts, asks before installs, commits, pushes and web access, and denies reading `.env` files, keys and cloud or CLI credential folders (`~/.ssh`, `~/.aws`, `~/.azure`, `~/.kube`, `~/.config/gh`).
- All data in `data/` is synthetic. No real person, employer, customer or supplier appears in it.

## When you use the skills on your own data
- Keep real data out of this repo: work in your own folder or a private fork.
- Don't paste credentials or customer personal data into a chat; the analyses never need them.
- Treat outputs (supplier scores, asset flags) as decision support. Confirm them with the people involved before acting.

## Checks that run here
- `python scripts/check_secrets.py`: scans every tracked file and notebook output for private keys, AWS/GitHub/Slack/Google/LLM API tokens, credential assignments, email addresses, Indian mobile numbers and home-directory paths.
- The same scan runs as a **pre-commit hook** (`git config core.hooksPath .githooks`), as a **test** (`pytest`), and in **CI** on Linux, Windows and macOS.
- GitHub secret scanning and push protection are enabled on the repository.

## Reporting a problem
If you find a secret or personal data in this repo, or a skill instruction that could leak data, please open a GitHub
security advisory (Security → Report a vulnerability) rather than a public issue.
