"""Host profile list, show, and apply."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from mem_constant.profiles import PROFILE_NAMES, apply_profile, list_profiles, load_profile_text

_REPO = Path(__file__).resolve().parents[1]
_SRC = str(_REPO / "src")


def _env() -> dict[str, str]:
    e = os.environ.copy()
    e["PYTHONPATH"] = _SRC + os.pathsep + e.get("PYTHONPATH", "")
    return e


def test_five_profiles_present() -> None:
    names = set(list_profiles())
    assert set(PROFILE_NAMES) <= names
    assert len(PROFILE_NAMES) == 5


def test_profile_text_expands_default_spine_url(monkeypatch) -> None:
    monkeypatch.delenv("MEMCONST_SPINE_URL", raising=False)
    text = load_profile_text("potato-spine")
    assert "http://potato:8772" in text
    assert "potato-spine" in text


def test_profile_apply_writes_local_and_host_yaml(tmp_path: Path, monkeypatch) -> None:
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    project = tmp_path / "proj"
    project.mkdir()
    lines = apply_profile("mac-mini-engine", project)
    assert (project / "mem-constant.local.yaml").is_file()
    assert (fake_home / ".config" / "memconst" / "host.yaml").is_file()
    body = (project / "mem-constant.local.yaml").read_text(encoding="utf-8")
    assert "mac-mini-engine" in body
    assert any("mem-constant.local.yaml" in line for line in lines)
    gi = (project / ".gitignore").read_text(encoding="utf-8")
    assert "mem-constant.local.yaml" in gi


def test_cli_profile_list() -> None:
    out = subprocess.run(
        [sys.executable, "-m", "mem_constant.cli", "profile", "list"],
        check=True,
        capture_output=True,
        text=True,
        env=_env(),
        cwd=str(_REPO),
    )
    for name in PROFILE_NAMES:
        assert name in out.stdout
