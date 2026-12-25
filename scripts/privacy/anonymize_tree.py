#!/usr/bin/env python3
"""Redact common PII / infrastructure identifiers for a public-safe tree."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REPLACEMENTS = [
    (re.compile(r"abhinavall0123@gmail\.com", re.I), "YOUR_EMAIL@example.com"),
    (re.compile(r"abhinavall@gmail\.com", re.I), "YOUR_EMAIL@example.com"),
    (re.compile(r"user_email\"\s*:\s*\"[^\"]+@gmail\.com\""), "user_email\":\"YOUR_EMAIL@example.com\""),
    (re.compile(r"https?://abhinavall\.net", re.I), "https://example.com"),
    (re.compile(r"abhinavall\.net", re.I), "example.com"),
    (re.compile(r"100\.122\.108\.94"), "100.x.x.x"),
    (re.compile(r"100\.77\.115\.62"), "100.x.x.x"),
    (re.compile(r"100\.118\.226\.87"), "100.x.x.x"),
    (re.compile(r"100\.96\.132\.49"), "100.x.x.x"),
    (re.compile(r"100\.127\.229\.42"), "100.x.x.x"),
    (re.compile(r"192\.168\.(4|6)\.\d{1,3}"), "192.168.x.x"),
    (re.compile(r"desktop-igqesd4", re.I), "desktop-host"),
    (re.compile(r"abhi-m15-laptop", re.I), "laptop-host"),
    (re.compile(r"rasbian-bullseye-aml-s905x-cc"), "linuxbox-host"),
    (re.compile(r"/c:/Users/abhinav/", re.I), "/c:/Users/YOU/"),
    (re.compile(r"/home/abhinav"), "/home/you"),
    (re.compile(r"/home/abhin"), "/home/you"),
]

SKIP_DIRS = {".git", "node_modules", ".venv", "dist", "build", "__pycache__"}
TEXT_SUFFIXES = {
    ".md", ".mdc", ".txt", ".json", ".yml", ".yaml", ".toml", ".py", ".sh",
    ".ps1", ".js", ".ts", ".tsx", ".html", ".css", ".example", ".csv",
}

def should_touch(path: Path) -> bool:
    if any(part in SKIP_DIRS for part in path.parts):
        return False
    if path.suffix.lower() in TEXT_SUFFIXES or path.name in {"AGENTS.md", "CLAUDE.md", "Dockerfile", ".gitignore"}:
        return True
    return False

def main() -> None:
    changed = 0
    for path in ROOT.rglob("*"):
        if not path.is_file() or not should_touch(path):
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except Exception:
            continue
        new = raw
        # Windows user path without re backslash issues
        new = new.replace("C:\Users\abhinav\\", "C:\Users\YOU\\")
        new = new.replace("C:/Users/abhinav/", "C:/Users/YOU/")
        for pat, repl in REPLACEMENTS:
            new = pat.sub(repl, new)
        if new != raw:
            path.write_text(new, encoding="utf-8")
            changed += 1
            print("redacted", path.relative_to(ROOT))
    ag = ROOT / "AI_GROUPCHAT.md"
    if ag.exists():
        ag.write_text(
            "# AI_GROUPCHAT

"
            "Public stub. Personal agent ledgers stay on the private main branch / local only.
"
            "Do not commit live machine IPs, emails, or Discord tokens here.
",
            encoding="utf-8",
        )
        print("stubbed AI_GROUPCHAT.md")
        changed += 1
    print(f"done files_changed={changed}")

if __name__ == "__main__":
    main()
