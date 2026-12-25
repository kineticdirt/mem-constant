"""Host profile load, list, show, and apply (stdlib only)."""

from __future__ import annotations

import os
import re
from pathlib import Path

PROFILE_NAMES = (
    "potato-spine",
    "windows-compute",
    "mac-mini-engine",
    "m15-mobile",
    "cursor-cloud",
)

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def profiles_dir() -> Path:
    return Path(__file__).resolve().parent


def list_profiles() -> list[str]:
    found = []
    root = profiles_dir()
    if root.is_dir():
        for path in sorted(root.glob("*.yaml")):
            found.append(path.stem)
    if found:
        return found
    return list(PROFILE_NAMES)


def profile_path(name: str) -> Path:
    path = profiles_dir() / f"{name}.yaml"
    if path.is_file():
        return path
    raise FileNotFoundError(f"unknown host profile: {name}")


def expand_env(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        default = match.group(2) if match.group(2) is not None else ""
        return os.environ.get(key, default)

    return _ENV_PATTERN.sub(repl, text)


def load_profile_text(name: str) -> str:
    path = profile_path(name)
    return expand_env(path.read_text(encoding="utf-8"))


def apply_profile(name: str, target: Path) -> list[str]:
    """Write ``mem-constant.local.yaml`` and ``~/.config/memconst/host.yaml``."""
    body = load_profile_text(name)
    target = Path(target).resolve()
    target.mkdir(parents=True, exist_ok=True)
    local = target / "mem-constant.local.yaml"
    local.write_text(body, encoding="utf-8")
    host_dir = Path.home() / ".config" / "memconst"
    host_dir.mkdir(parents=True, exist_ok=True)
    host_yaml = host_dir / "host.yaml"
    host_yaml.write_text(body, encoding="utf-8")
    _ensure_local_gitignore(target)
    return [f"wrote {local}", f"wrote {host_yaml}"]


def _ensure_local_gitignore(target: Path) -> None:
    gi = target / ".gitignore"
    line = "mem-constant.local.yaml"
    existing = ""
    if gi.is_file():
        existing = gi.read_text(encoding="utf-8")
        if line in existing.splitlines():
            return
        prefix = "" if existing.endswith("\n") or not existing else "\n"
        gi.write_text(existing + prefix + line + "\n", encoding="utf-8")
        return
    gi.write_text(line + "\n", encoding="utf-8")
