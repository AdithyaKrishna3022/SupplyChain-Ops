"""Scan the repository for secrets and personal data before anything is committed or published.

Checks every git-tracked file (or the paths given) for private keys, cloud and API tokens, credential assignments,
personal email addresses, Indian mobile numbers and absolute home-directory paths. Notebook images are skipped
(base64 noise), notebook code and text outputs are scanned.

Run:  python scripts/check_secrets.py            exit 1 if anything is found
      python scripts/check_secrets.py --staged   only files staged for commit (used by the pre-commit hook)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PATTERNS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "AWS access key id": r"\b(AKIA|ASIA)[0-9A-Z]{16}\b",
    "AWS secret key assignment": r"(?i)aws_secret_access_key\s*[=:]\s*\S+",
    "GitHub token": r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}",
    "Anthropic / OpenAI key": r"\bsk-(ant-)?[A-Za-z0-9_-]{24,}",
    "Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "credential assignment": r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token)\b\s*[=:]\s*['\"][^'\"\s]{6,}['\"]",
    "email address": r"\b[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com|noreply\.|example\.)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "Indian mobile number": r"(?<![\d.])(\+91[\s-]?)?[6-9]\d{9}(?![\d.])",
    "home directory path": r"(?i)\b[A-Z]:[\\/]+Users[\\/]+[^\\/\s\"']+|/home/[a-z][a-z0-9_-]+/|/Users/[A-Za-z][^/\s\"']+/",
}
# Allowed on purpose: the Anthropic co-author trailer and the GitHub noreply address.
ALLOW = [r"noreply@anthropic\.com", r"users\.noreply\.github\.com"]
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ico", ".zip"}
NO_PHONE_CHECK = {".csv"}  # numeric data columns would trip the phone pattern; still checked for everything else


def _notebook_text(path: Path) -> str:
    nb = json.loads(path.read_text(encoding="utf-8"))
    parts = []
    for cell in nb.get("cells", []):
        parts.append("".join(cell.get("source", "")))
        for out in cell.get("outputs", []):
            parts.append("".join(out.get("text", "")))
            data = out.get("data", {})
            for mime in ("text/plain", "text/html", "text/markdown"):
                parts.append("".join(data.get(mime, "")))
            parts.extend(out.get("traceback", []))
    return "\n".join(parts)


def scan_text(text: str, suffix: str = "") -> list[tuple[str, str]]:
    found = []
    for name, pat in PATTERNS.items():
        if name == "Indian mobile number" and suffix in NO_PHONE_CHECK:
            continue
        for m in re.finditer(pat, text):
            hit = m.group(0)
            if not any(re.search(a, hit) for a in ALLOW):
                found.append((name, hit))
    return found


def tracked_files(staged: bool) -> list[Path]:
    cmd = ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"] if staged else ["git", "ls-files"]
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [ROOT / p for p in out.splitlines() if p]


def main(argv: list[str]) -> int:
    staged = "--staged" in argv
    paths = [Path(a) for a in argv if not a.startswith("--")] or tracked_files(staged)
    problems = 0
    for p in paths:
        if p.suffix.lower() in SKIP_SUFFIXES or not p.is_file() or p.name == "check_secrets.py":
            continue
        try:
            text = _notebook_text(p) if p.suffix == ".ipynb" else p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        for name, hit in scan_text(text, p.suffix.lower()):
            problems += 1
            masked = hit[:4] + "..." + hit[-2:] if len(hit) > 8 else "..."
            print(f"{p.relative_to(ROOT) if p.is_absolute() else p}: {name}: {masked}")
    print(f"secret scan: {problems} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
