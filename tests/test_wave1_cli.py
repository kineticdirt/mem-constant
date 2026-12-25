"""Wave 1 CLI extras: module entry, POSIX hooks, doctor hook detection."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from mem_constant.init_scaffold import build_hooks_carryover, default_python_cmd

_REPO = Path(__file__).resolve().parents[1]
_SRC = str(_REPO / "src")


def _env() -> dict[str, str]:
    e = os.environ.copy()
    e["PYTHONPATH"] = _SRC + os.pathsep + e.get("PYTHONPATH", "")
    return e


def test_python_dash_m_mem_constant_version() -> None:
    out = subprocess.run(
        [sys.executable, "-m", "mem_constant", "--version"],
        check=True,
        capture_output=True,
        text=True,
        env=_env(),
    )
    assert "0.4.0" in (out.stdout + out.stderr)


def test_default_python_cmd_matches_os() -> None:
    cmd = default_python_cmd()
    if os.name == "nt":
        assert cmd == "python"
    else:
        assert cmd == "python3"


def test_hooks_use_python_cmd_override() -> None:
    hooks = build_hooks_carryover("python3")
    session = hooks["sessionEnd"][0]["command"]
    assert str(session).startswith("python3 ")
    win = build_hooks_carryover("python")
    assert str(win["sessionEnd"][0]["command"]).startswith("python ")


def test_init_hooks_use_posix_python3(tmp_path: Path) -> None:
    if os.name == "nt":
        return
    subprocess.run(
        [
            sys.executable,
            "-m",
            "mem_constant.cli",
            "init",
            "--path",
            str(tmp_path),
            "--yes",
            "--skip-specs",
            "--with-cursor-rules",
        ],
        check=True,
        capture_output=True,
        text=True,
        env=_env(),
    )
    data = json.loads((tmp_path / ".cursor" / "hooks.json").read_text(encoding="utf-8"))
    cmds = [h.get("command", "") for h in data["hooks"]["sessionEnd"]]
    assert any(c.startswith("python3 ") for c in cmds)
    assert not any(c.startswith("py -3 ") for c in cmds)


def test_doctor_detects_precompact_hook(tmp_path: Path) -> None:
    subprocess.run(
        [
            sys.executable,
            "-m",
            "mem_constant.cli",
            "init",
            "--path",
            str(tmp_path),
            "--yes",
            "--skip-specs",
        ],
        check=True,
        capture_output=True,
        text=True,
        env=_env(),
    )
    hooks_dir = tmp_path / ".cursor" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    (hooks_dir / "precompact_carryover.py").write_text("# hook\n", encoding="utf-8")
    (tmp_path / ".cursor" / "hooks.json").write_text(
        json.dumps({"version": 1, "hooks": {"sessionEnd": [{"command": "python3 .cursor/hooks/precompact_carryover.py"}]}}),
        encoding="utf-8",
    )
    out = subprocess.run(
        [sys.executable, "-m", "mem_constant.cli", "doctor", "--path", str(tmp_path)],
        check=True,
        capture_output=True,
        text=True,
        env=_env(),
    )
    body = out.stdout + out.stderr
    assert "cursor.workspace_hooks.mem_constant: detected" in body


def test_doctor_detects_thedotmack_mcp(tmp_path: Path, monkeypatch) -> None:
    fake_home = tmp_path / "home"
    cursor = fake_home / ".cursor"
    cursor.mkdir(parents=True)
    (cursor / "mcp.json").write_text(
        json.dumps({"mcpServers": {"mem": {"command": "node", "args": ["thedotmack/worker-service.cjs"]}}}),
        encoding="utf-8",
    )
    env = _env()
    env["HOME"] = str(fake_home)
    env["USERPROFILE"] = str(fake_home)
    out = subprocess.run(
        [sys.executable, "-m", "mem_constant.cli", "doctor", "--path", str(tmp_path)],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    body = out.stdout + out.stderr
    assert "claude-mem.mcp: detected" in body
