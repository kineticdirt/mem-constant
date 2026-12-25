"""Hermes adapter emit, lint, fingerprint, and template path."""

from __future__ import annotations

from pathlib import Path

from mem_constant.adapters.hermes import HermesAdapter, hermes_adapter


def test_hermes_emit_and_lint(tmp_path: Path) -> None:
    path = tmp_path / "CLAUDE.md"
    adapter = HermesAdapter()
    adapter.emit(path)
    assert path.is_file()
    assert adapter.lint(path) is True
    body = path.read_text(encoding="utf-8")
    assert "<!-- mem-constant:start -->" in body
    assert "<!-- mem-constant:end -->" in body
    adapter.register_hooks(path)
    assert "think-setup-context.py" in path.read_text(encoding="utf-8")


def test_hermes_fingerprint_stable() -> None:
    a = HermesAdapter().fingerprint()
    b = hermes_adapter.fingerprint()
    assert a == b
    assert len(a) == 40


def test_hermes_template_lives_in_package() -> None:
    template = Path(__file__).resolve().parents[1] / "src" / "mem_constant" / "templates" / "agents-md-anchor.md"
    assert template.is_file()
