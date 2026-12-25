"""Hermes host adapter for mem-constant."""

from __future__ import annotations

import hashlib
from pathlib import Path

from mem_constant import __version__


class HermesAdapter:
    """Adapter that integrates mem-constant with Hermes (think/chat)."""

    def __init__(self, name: str = "hermes") -> None:
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def emit(self, path: str | Path) -> None:
        """Ensure CLAUDE.md at `path` has the mem-constant anchor block.

        Reads the canonical anchor block from ``templates/agents-md-anchor.md``
        and wraps it with ``<!-- mem-constant:start -->`` and ``<!-- mem-constant:end -->``
        markers. If the markers already exist, replaces the block between them.
        """
        path = Path(path)
        if not path.is_file():
            anchor_block = self._read_anchor_block()
            wrapped = f"<!-- mem-constant:start -->\n{anchor_block}\n<!-- mem-constant:end -->"
            path.write_text(wrapped, encoding="utf-8")
            return

        content = path.read_text(encoding="utf-8")
        start_marker = "<!-- mem-constant:start -->"
        end_marker = "<!-- mem-constant:end -->"

        start_idx = content.find(start_marker)
        end_idx = content.find(end_marker)

        if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
            anchor_block = self._read_anchor_block()
            new_content = (
                content[: start_idx + len(start_marker)]
                + "\n"
                + anchor_block
                + "\n"
                + content[end_idx:]
            )
        else:
            anchor_block = self._read_anchor_block()
            wrapped = f"\n<!-- mem-constant:start -->\n{anchor_block}\n<!-- mem-constant:end -->"
            new_content = content + wrapped

        path.write_text(new_content, encoding="utf-8")

    def register_hooks(self, path: str | Path) -> None:
        """Add a note to CLAUDE.md about think-setup-context.py reading .mem-constant/.

        Appends a comment line if not already present.
        """
        path = Path(path)
        note = "# mem-constant: think-setup-context.py reads .mem-constant/ for carryover digest"
        if not path.is_file():
            path.write_text(note + "\n", encoding="utf-8")
            return

        file_content = path.read_text(encoding="utf-8")
        if note in file_content:
            return
        if not file_content.endswith("\n"):
            file_content += "\n"
        path.write_text(file_content + note + "\n", encoding="utf-8")

    def lint(self, path: str | Path) -> bool:
        """Check that CLAUDE.md contains the mem-constant anchor block.

        Returns True if both start and end markers are present and in correct order.
        """
        path = Path(path)
        if not path.is_file():
            return False
        file_content = path.read_text(encoding="utf-8")
        start_marker = "<!-- mem-constant:start -->"
        end_marker = "<!-- mem-constant:end -->"
        start_idx = file_content.find(start_marker)
        end_idx = file_content.find(end_marker)
        return start_idx != -1 and end_idx != -1 and start_idx < end_idx

    def fingerprint(self) -> str:
        """Return a fingerprint of the anchor block and adapter version.

        Uses SHA1 of the anchor block content plus the adapter version string.
        """
        anchor_block = self._read_anchor_block()
        data = f"{anchor_block}|{self._name}|{__version__}"
        return hashlib.sha1(data.encode("utf-8")).hexdigest()

    def _read_anchor_block(self) -> str:
        """Read the canonical anchor block from the template."""
        template_path = Path(__file__).resolve().parents[1] / "templates" / "agents-md-anchor.md"
        return template_path.read_text(encoding="utf-8").strip()


hermes_adapter = HermesAdapter()


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        claude_md = Path(tmpdir) / "CLAUDE.md"
        adapter = HermesAdapter()
        adapter.emit(claude_md)
        print("emit done")
        print("lint:", adapter.lint(claude_md))
        print("fingerprint:", adapter.fingerprint())
        adapter.register_hooks(claude_md)
        print("register_hooks done")
