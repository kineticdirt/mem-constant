"""T5 — mem-constant lint CLI + fixtures (prose anti-slop, not code deslop)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from mem_constant.lint import lint_enabled, lint_text, load_catalogue

_REPO = Path(__file__).resolve().parents[1]
_SRC = str(_REPO / "src")
_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _env() -> dict[str, str]:
    e = os.environ.copy()
    e["PYTHONPATH"] = _SRC + os.pathsep + e.get("PYTHONPATH", "")
    return e


def _run_lint(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "mem_constant.cli", "lint", *args],
        capture_output=True,
        text=True,
        env=_env(),
        cwd=str(_REPO),
    )


def test_catalogue_loads_bundled() -> None:
    cat = load_catalogue()
    assert cat.get("version") == 1
    assert cat.get("banned_phrases")
    assert cat.get("regex_rules")


def test_lint_text_positive_fixture_hits_named_rules() -> None:
    text = (_FIXTURES / "slop_positive.md").read_text(encoding="utf-8")
    hits = lint_text(text)
    assert hits, "expected at least one hit on positive slop fixture"
    ids = {h.rule_id for h in hits}
    # Known tells from FORBIDDEN_AI_TELLS seed
    assert "throat_clear_heres_the_thing" in ids or "antithesis_thats_not_x_thats_y" in ids
    assert any(
        rid.startswith(("throat_", "self_clap_", "closer_", "antithesis_", "marketing_", "filler_"))
        or rid == "em_dash_cap"
        for rid in ids
    )


def test_lint_text_clean_fixture_zero_hits() -> None:
    text = (_FIXTURES / "slop_clean.md").read_text(encoding="utf-8")
    hits = lint_text(text)
    assert hits == []


def test_cli_positive_fixture_nonzero_named_rules() -> None:
    path = _FIXTURES / "slop_positive.md"
    out = _run_lint(str(path))
    assert out.returncode != 0, out.stdout + out.stderr
    body = out.stdout + out.stderr
    assert "throat_clear_heres_the_thing" in body or "antithesis_thats_not_x_thats_y" in body
    assert "rule=" in body or "rule_id" in body


def test_cli_clean_fixture_exit_zero() -> None:
    path = _FIXTURES / "slop_clean.md"
    out = _run_lint(str(path))
    assert out.returncode == 0, out.stdout + out.stderr


def test_cli_stdin_positive() -> None:
    text = (_FIXTURES / "slop_positive.md").read_text(encoding="utf-8")
    out = subprocess.run(
        [sys.executable, "-m", "mem_constant.cli", "lint", "-"],
        input=text,
        capture_output=True,
        text=True,
        env=_env(),
        cwd=str(_REPO),
    )
    assert out.returncode != 0


def test_cli_json_flag() -> None:
    path = _FIXTURES / "slop_positive.md"
    out = _run_lint("--json", str(path))
    assert out.returncode != 0
    data = json.loads(out.stdout)
    assert isinstance(data, list) and data
    assert "rule_id" in data[0]


def test_lint_disabled_skips(tmp_path: Path) -> None:
    (tmp_path / "mem-constant.yaml").write_text(
        "lint:\n  enabled: false\n",
        encoding="utf-8",
    )
    assert lint_enabled(tmp_path) is False
    # CLI with --path pointing at disabled tree should pass even on slop
    slop = _FIXTURES / "slop_positive.md"
    out = subprocess.run(
        [
            sys.executable,
            "-m",
            "mem_constant.cli",
            "lint",
            "--path",
            str(tmp_path),
            str(slop),
        ],
        capture_output=True,
        text=True,
        env=_env(),
    )
    assert out.returncode == 0, out.stdout + out.stderr
    assert "disabled" in (out.stdout + out.stderr).lower()


def test_boundary_no_ponytail_imports() -> None:
    """Lint module must not pull ponytail / janitor / complexity-check."""
    lint_src = (_REPO / "src" / "mem_constant" / "lint.py").read_text(encoding="utf-8")
    cli_src = (_REPO / "src" / "mem_constant" / "cli.py").read_text(encoding="utf-8")
    assert "BOUNDARY" in lint_src
    for forbidden_import in (
        "import ponytail",
        "from ponytail",
        "import janitor",
        "from janitor",
        "import complexity_check",
        "from complexity_check",
        "subprocess",  # lint engine itself must stay pure / no shell-out to checks
    ):
        assert forbidden_import not in lint_src
    for forbidden_import in (
        "import ponytail",
        "from ponytail",
        "import janitor",
        "from janitor",
        "import complexity_check",
        "from complexity_check",
    ):
        assert forbidden_import not in cli_src
    # cmd_lint must not invoke those tools (docstring BOUNDARY OK; no call/import).
    start = cli_src.find("def cmd_lint(")
    end = cli_src.find("\ndef cmd_specs(", start)
    body = cli_src[start:end]
    assert "subprocess" not in body
    assert "os.system" not in body
    assert "complexity_check" not in body
