"""Command-line interface for mem-constant."""

from __future__ import annotations

import argparse
import importlib.resources as ir
import json
import shutil
import sys
from pathlib import Path

from mem_constant import __version__
from mem_constant.carryover import ensure_carryover_scaffold, find_project_root, last_session_file
from mem_constant.init_scaffold import run_init
from mem_constant.lint import hits_to_json, lint_enabled, lint_text
from mem_constant.coordination.claims import normalize_claim
from mem_constant.coordination.handoff import validate_handoff
from mem_constant.coordination.ledger import render_ledger
from mem_constant.inject import DEFAULT_BUDGET, assemble_inject
from mem_constant.laya_http import LayaHTTPClient
from mem_constant.profiles import apply_profile, list_profiles, load_profile_text
from mem_constant.transports.local_spool import LocalSpoolTransport
from mem_constant.transports.tailnet_http import TailnetHTTPTransport


def _resolve_init_target(ns: argparse.Namespace) -> tuple[Path, str | None]:
    requested = Path(ns.path).resolve()
    if ns.path == ".":
        cwd = Path.cwd().resolve()
        home = Path.home().resolve()
        if cwd == home:
            target = home / ".mem-constant"
            note = "init location: running in $HOME with default --path, using ~/.mem-constant/"
            return target, note
    return requested, None


def cmd_init(ns: argparse.Namespace) -> int:
    target, note = _resolve_init_target(ns)
    if note:
        print(note)
    try:
        for line in run_init(
            target,
            yes=ns.yes,
            with_cursor_rules=ns.with_cursor_rules,
            with_ide_scaffolds=ns.with_ide_scaffolds,
            with_cli_scaffolds=ns.with_cli_scaffolds,
            with_workflow_skills=ns.with_workflow_skills,
            with_role_agents=ns.with_role_agents,
            role_agents_repo=ns.role_agents_repo,
            skip_specs=ns.skip_specs,
        ):
            print(line)
    except FileExistsError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print("\nNext: read docs/mem-constant/autonomous-memory-architecture.md")
    print("MemPalace: https://github.com/kineticdirt/mem-constant/blob/master/docs/INTEGRATION-MEMPALACE.md")
    print("Claude Mem: https://github.com/kineticdirt/mem-constant/blob/master/docs/INTEGRATION-CLAUDE-MEM.md")
    return 0


def _carryover_root(ns: argparse.Namespace) -> Path | None:
    return find_project_root(Path(ns.carryover_base))


def cmd_carryover_show(ns: argparse.Namespace) -> int:
    root = _carryover_root(ns)
    if not root:
        print("error: mem-constant.yaml not found (search upward from --path)", file=sys.stderr)
        return 1
    path = last_session_file(root)
    if not path.is_file():
        return 0
    data = path.read_bytes()
    sys.stdout.buffer.write(data)
    if not data.endswith(b"\n"):
        sys.stdout.buffer.write(b"\n")
    return 0


def cmd_carryover_write(ns: argparse.Namespace) -> int:
    root = _carryover_root(ns)
    if not root:
        print("error: mem-constant.yaml not found (search upward from --path)", file=sys.stderr)
        return 1
    src_file = getattr(ns, "file", None)
    if src_file:
        data = Path(src_file).expanduser().resolve().read_bytes()
    else:
        data = sys.stdin.buffer.read()
    dest = last_session_file(root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    print(f"wrote {dest}")
    return 0


def cmd_carryover_path(ns: argparse.Namespace) -> int:
    root = _carryover_root(ns)
    if not root:
        print("error: mem-constant.yaml not found (search upward from --path)", file=sys.stderr)
        return 1
    print(last_session_file(root))
    return 0


def cmd_carryover_bootstrap(ns: argparse.Namespace) -> int:
    root = find_project_root(Path(ns.carryover_base).resolve())
    if not root:
        print("error: mem-constant.yaml not found (search upward from --path)", file=sys.stderr)
        return 1
    log: list[str] = []
    ensure_carryover_scaffold(root, log)
    for line in log:
        print(line)
    if not log:
        print("carryover scaffold already present")
    return 0


def _health_ok(health: object) -> bool:
    if isinstance(health, dict):
        return bool(health.get("ok"))
    return bool(health)


def _print_adapter_lines() -> None:
    try:
        from mem_constant.adapters import get_adapter, list_adapters
    except ImportError:
        print("adapter.registry: unavailable")
        return
    names = list_adapters()
    if not names:
        print("adapter.registry: empty")
        return
    for name in names:
        adapter = get_adapter(name)
        if adapter is None:
            print(f"adapter.{name}: missing")
            continue
        try:
            health = adapter.health()
        except Exception:
            print(f"adapter.{name}: registered (health=fail)")
            continue
        status = "ok" if _health_ok(health) else "fail"
        print(f"adapter.{name}: registered (health={status})")


def _claude_mem_detected(path: Path) -> bool:
    return (
        _json_contains_token(path, "claude-mem")
        or _json_contains_token(path, "thedotmack")
        or _json_contains_token(path, "worker-service.cjs")
    )


def cmd_doctor(_ns: argparse.Namespace) -> int:
    print(f"mem-constant {__version__}")
    print(f"python: {sys.version.split()[0]} ({sys.executable})")
    try:
        import mempalace  # type: ignore

        print(f"mempalace: installed ({getattr(mempalace, '__version__', 'version unknown')})")
    except ImportError:
        print("mempalace: not installed (optional; pip install mempalace)")
    try:
        import yaml  # type: ignore

        print(f"pyyaml: installed ({yaml.__version__})")
    except ImportError:
        print("pyyaml: not installed (optional; only needed if you parse mem-constant.yaml in tooling)")
    node = shutil.which("node")
    npx = shutil.which("npx")
    print(f"node: {'found' if node else 'not found'}{f' ({node})' if node else ''}")
    print(f"npx: {'found' if npx else 'not found'}{f' ({npx})' if npx else ''}")
    _print_adapter_lines()

    project_root = find_project_root(Path(_ns.doctor_base).resolve())
    if not project_root:
        print("project: mem-constant.yaml not found (search upward from --path)")
    else:
        print(f"project: {project_root}")
        ls = last_session_file(project_root)
        print(f"carryover.last_session: {'present' if ls.is_file() else 'missing'} ({ls})")
        claude_md = project_root / "CLAUDE.md"
        vscode_instr = project_root / ".github" / "copilot-instructions.md"
        agents_md = project_root / "AGENTS.md"
        gemini_md = project_root / "GEMINI.md"
        print(f"claude.project_instructions: {'present' if claude_md.is_file() else 'missing'} ({claude_md})")
        print(
            f"vscode.project_instructions: {'present' if vscode_instr.is_file() else 'missing'} ({vscode_instr})"
        )
        print(
            f"codex_opencode.project_instructions: {'present' if agents_md.is_file() else 'missing'} ({agents_md})"
        )
        print(f"gemini.project_instructions: {'present' if gemini_md.is_file() else 'missing'} ({gemini_md})")
        ws_hooks = project_root / ".cursor" / "hooks.json"
        precompact = project_root / ".cursor" / "hooks" / "precompact_carryover.py"
        carry_hook = project_root / ".cursor" / "hooks" / "mem_constant_carryover_hooks.py"
        if ws_hooks.is_file():
            has_mc = (
                _json_contains_token(ws_hooks, "mem_constant_carryover_hooks.py")
                or _json_contains_token(ws_hooks, "precompact_carryover.py")
                or precompact.is_file()
                or carry_hook.is_file()
            )
            print(f"cursor.workspace_hooks: present ({ws_hooks})")
            print(f"cursor.workspace_hooks.mem_constant: {'detected' if has_mc else 'not detected'}")
        else:
            print(f"cursor.workspace_hooks: missing ({ws_hooks})")
            if precompact.is_file() or carry_hook.is_file():
                print("cursor.workspace_hooks.mem_constant: detected")
        local_profile = project_root / "mem-constant.local.yaml"
        print(
            f"host.profile: {'present' if local_profile.is_file() else 'missing'} ({local_profile})"
        )

    gf_signal = _detect_graphify(project_root)
    if gf_signal:
        print(f"graphify: detected ({gf_signal})")
        print(
            "  reminder: L1 structural graph is read-only; promotion to MemPalace (L4) "
            "still requires routing thresholds. See docs/INTEGRATION-GRAPHIFY.md."
        )

    home = Path.home()
    user_hooks = home / ".cursor" / "hooks.json"
    user_mcp = home / ".cursor" / "mcp.json"
    claude_user = home / ".claude" / "CLAUDE.md"
    host_yaml = home / ".config" / "memconst" / "host.yaml"
    print(f"cursor.user_hooks: {'present' if user_hooks.is_file() else 'missing'} ({user_hooks})")
    print(f"cursor.user_mcp: {'present' if user_mcp.is_file() else 'missing'} ({user_mcp})")
    print(f"claude.user_instructions: {'present' if claude_user.is_file() else 'missing'} ({claude_user})")
    print(f"host.yaml: {'present' if host_yaml.is_file() else 'missing'} ({host_yaml})")
    if user_hooks.is_file():
        print("claude-mem.hooks: " + ("detected" if _claude_mem_detected(user_hooks) else "not detected"))
    if user_mcp.is_file():
        print("claude-mem.mcp: " + ("detected" if _claude_mem_detected(user_mcp) else "not detected"))
    plugin_hint = home / ".cursor" / "plugins"
    if plugin_hint.is_dir():
        worker = list(plugin_hint.rglob("worker-service.cjs"))
        thedot = any("thedotmack" in str(p).lower() for p in plugin_hint.rglob("*") if p.is_file())
        if worker or thedot:
            print("claude-mem.plugin: detected")
    return 0


def _json_contains_token(path: Path, token: str) -> bool:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return token.lower() in json.dumps(data, ensure_ascii=False).lower()


def _detect_graphify(project_root: Path | None) -> str | None:
    """Return a short signal string when Graphify integration markers exist, else ``None``.

    Detection is intentionally cheap and read-only: a file/dir under the project root
    or an importable ``graphifyy`` package. The doctor uses this to print a single
    reminder that L1 (structural graph) is not authoritative. See
    ``docs/INTEGRATION-GRAPHIFY.md``.
    """

    found: list[str] = []
    try:
        import importlib.util as _ilu

        if _ilu.find_spec("graphifyy") is not None:
            found.append("'graphifyy' importable")
    except (ImportError, ValueError):
        pass
    if project_root is not None:
        out_dir = project_root / "graphify-out"
        if out_dir.is_dir():
            found.append(f"{out_dir.name}/ in project root")
    return ", ".join(found) if found else None


def cmd_lint(ns: argparse.Namespace) -> int:
    """Run prose anti-slop lint. BOUNDARY: no ponytail, janitor, or complexity-check."""
    lint_root = Path(ns.lint_base).resolve()
    project_root = find_project_root(lint_root) or lint_root
    if not lint_enabled(project_root):
        print("lint disabled")
        return 0

    targets = list(ns.files or [])
    texts: list[tuple[str, str]] = []
    if not targets:
        texts.append(("<stdin>", sys.stdin.read()))
    else:
        for item in targets:
            if item == "-":
                texts.append(("<stdin>", sys.stdin.read()))
                continue
            path = Path(item)
            if not path.is_file():
                print(f"error: file not found: {path}", file=sys.stderr)
                return 1
            texts.append((str(path), path.read_text(encoding="utf-8")))

    all_hits = []
    for label, text in texts:
        hits = lint_text(text)
        for hit in hits:
            all_hits.append((label, hit))

    if ns.json:
        payload = hits_to_json([hit for _label, hit in all_hits])
        print(json.dumps(payload, ensure_ascii=False))
    else:
        for label, hit in all_hits:
            print(f"{label}:{hit.line}:{hit.column}: rule={hit.rule_id} {hit.match}")
        if not all_hits:
            print("lint clean")
    return 1 if all_hits else 0


def cmd_specs(ns: argparse.Namespace) -> int:
    dest = Path(ns.dest).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    root = ir.files("mem_constant.spec")
    n = 0
    for item in sorted(root.iterdir(), key=lambda p: p.name):
        if not item.is_file() or not item.name.endswith(".md"):
            continue
        out = dest / item.name
        out.write_bytes(item.read_bytes())
        n += 1
    print(f"exported {n} markdown files to {dest}")
    return 0


def cmd_profile_list(_ns: argparse.Namespace) -> int:
    for name in list_profiles():
        print(name)
    return 0


def cmd_profile_show(ns: argparse.Namespace) -> int:
    try:
        sys.stdout.write(load_profile_text(ns.name))
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def cmd_profile_apply(ns: argparse.Namespace) -> int:
    try:
        for line in apply_profile(ns.name, Path(ns.profile_base)):
            print(line)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="mem-constant",
        description="mem-constant: scaffold and docs for MemPalace + working-cache memory stacks.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create mem-constant.yaml and copy bundled specs into the project.")
    p_init.add_argument(
        "--path",
        default=".",
        help="Project root (default: current directory).",
    )
    p_init.add_argument(
        "--yes",
        action="store_true",
        help="Overwrite existing mem-constant.yaml / docs/mem-constant/ / Cursor rule when present; refreshes .mem-constant scaffold.",
    )
    p_init.add_argument(
        "--with-cursor-rules",
        action="store_true",
        help="Write .cursor/rules/mem-constant.mdc plus carryover hooks (.cursor/hooks.json + script).",
    )
    p_init.add_argument(
        "--with-ide-scaffolds",
        action="store_true",
        help="Write CLAUDE.md and .github/copilot-instructions.md mem-constant blocks (merge when --yes).",
    )
    p_init.add_argument(
        "--with-cli-scaffolds",
        action="store_true",
        help="Write AGENTS.md (Codex CLI + opencode) and GEMINI.md (Gemini CLI) mem-constant blocks (merge when --yes).",
    )
    p_init.add_argument(
        "--with-workflow-skills",
        action="store_true",
        help="Drop bundled AI-coding workflow skills under .cursor/skills/ (34 skills; see docs/WORKFLOW-SKILLS.md).",
    )
    p_init.add_argument(
        "--with-role-agents",
        action="store_true",
        help=(
            "Install role-agent cluster under .cursor/agents/roles/ + role-cluster skill "
            "(UI/UX/FE/BE/CI/DevOps/Cloud). Pulls GitHub when reachable; else bundled templates. "
            "See docs/ROLE-AGENTS.md."
        ),
    )
    p_init.add_argument(
        "--role-agents-repo",
        default=None,
        metavar="URL",
        help=(
            "Git URL for --with-role-agents (default: "
            "https://github.com/kineticdirt/agent-role-cluster.git)."
        ),
    )
    p_init.add_argument(
        "--skip-specs",
        action="store_true",
        help="Only write mem-constant.yaml (no docs/mem-constant/ copy).",
    )
    p_init.set_defaults(func=cmd_init)

    p_doc = sub.add_parser(
        "doctor",
        help="Show environment + optional MemPalace/PyYAML and Cursor/Claude-Mem integration signals.",
    )
    p_doc.add_argument(
        "--path",
        default=".",
        dest="doctor_base",
        metavar="DIR",
        help="Directory to search upward from for mem-constant.yaml (default: .).",
    )
    p_doc.set_defaults(func=cmd_doctor)

    p_lint = sub.add_parser("lint", help="Lint prose for anti-slop hits.")
    p_lint.add_argument(
        "--path",
        default=".",
        dest="lint_base",
        metavar="DIR",
        help="Directory to search upward from for mem-constant.yaml (default: .).",
    )
    p_lint.add_argument("--json", action="store_true", help="Print hits as a JSON array.")
    p_lint.add_argument(
        "files",
        nargs="*",
        help="Files to lint, or - for stdin. Default: stdin.",
    )
    p_lint.set_defaults(func=cmd_lint)

    p_spec = sub.add_parser("specs", help="Export bundled markdown specs to a directory.")
    p_spec.add_argument(
        "dest",
        help="Output directory (created if missing).",
    )
    p_spec.set_defaults(func=cmd_specs)

    p_prof = sub.add_parser("profile", help="List, show, or apply a host profile.")
    p_prof.add_argument(
        "--path",
        default=".",
        dest="profile_base",
        metavar="DIR",
        help="Directory that receives mem-constant.local.yaml (default: .).",
    )
    prof_sub = p_prof.add_subparsers(dest="profile_cmd", required=True)
    p_pl = prof_sub.add_parser("list", help="Print bundled host profile names.")
    p_pl.set_defaults(func=cmd_profile_list)
    p_ps = prof_sub.add_parser("show", help="Print one host profile.")
    p_ps.add_argument("name", help="Profile name.")
    p_ps.set_defaults(func=cmd_profile_show)
    p_pa = prof_sub.add_parser("apply", help="Write local host profile files.")
    p_pa.add_argument("name", help="Profile name.")
    p_pa.set_defaults(func=cmd_profile_apply)

    p_co = sub.add_parser(
        "carryover",
        help="Read/write .mem-constant/last-session.md for cross-chat continuity (see Cursor rule).",
    )
    p_co.add_argument(
        "--path",
        default=".",
        dest="carryover_base",
        metavar="DIR",
        help="Directory to search upward from for mem-constant.yaml (default: .).",
    )
    co_sub = p_co.add_subparsers(dest="carryover_cmd", required=True)

    p_cos = co_sub.add_parser("show", help="Print last-session.md to stdout (nothing if missing).")
    p_cos.set_defaults(func=cmd_carryover_show)

    p_cow = co_sub.add_parser(
        "write",
        help="Write stdin or FILE to last-session.md (UTF-8 bytes; creates .mem-constant/ if needed).",
    )
    p_cow.add_argument(
        "file",
        nargs="?",
        default=None,
        help="Optional source file; omit to read stdin.",
    )
    p_cow.set_defaults(func=cmd_carryover_write)

    p_cop = co_sub.add_parser("path", help="Print absolute path to last-session.md.")
    p_cop.set_defaults(func=cmd_carryover_path)

    p_cob = co_sub.add_parser(
        "bootstrap",
        help="Create .mem-constant/README.md and gitignore rule without re-running full init.",
    )
    p_cob.set_defaults(func=cmd_carryover_bootstrap)

    p_sync = sub.add_parser("sync", help="Replay the local spool to the spine hub.")
    p_sync.set_defaults(func=cmd_sync)

    p_claim = sub.add_parser("claim", help="Publish a claim/v1 lease to the spine hub.")
    p_claim.add_argument("--id", required=True)
    p_claim.add_argument("--holder", required=True)
    p_claim.add_argument("--scope", required=True)
    p_claim.add_argument("--ttl-sec", type=int, default=3600)
    p_claim.set_defaults(func=cmd_claim)

    p_handoff = sub.add_parser("handoff", help="Publish a handoff/v1 record to the spine hub.")
    p_handoff.add_argument("file", help="JSON file with the handoff/v1 record.")
    p_handoff.set_defaults(func=cmd_handoff)

    p_ledger = sub.add_parser("ledger", help="Render a bounded AI_GROUPCHAT view.")
    ledger_sub = p_ledger.add_subparsers(dest="ledger_cmd", required=True)
    p_lr = ledger_sub.add_parser("render", help="Print claims and handoffs from the hub.")
    p_lr.set_defaults(func=cmd_ledger_render)

    p_inj = sub.add_parser("inject", help="Print a budgeted standing-goals and hub inject pack.")
    p_inj.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    p_inj.add_argument("--path", default=".", dest="inject_base")
    p_inj.set_defaults(func=cmd_inject)

    p_laya = sub.add_parser("laya", help="Call the Laya HTTP endpoint or skip if unreachable.")
    p_laya.add_argument("note", nargs="?", default="")
    p_laya.set_defaults(func=cmd_laya)

    p_claim_list = sub.add_parser("claims", help="List claims from the spine hub.")
    p_claim_list.set_defaults(func=cmd_claims)

    return p


def cmd_sync(_ns: argparse.Namespace) -> int:
    spool = LocalSpoolTransport()
    hub = TailnetHTTPTransport()
    pending = spool.pending()
    if not pending:
        print("sync: spool empty")
        return 0
    health = hub.health()
    if not health.get("ok"):
        print("sync: spine unreachable; spool kept", file=sys.stderr)
        return 1
    for key, revision, payload in pending:
        hub.put(key, {"revision": revision, "payload": payload})
        print(f"synced {key}@{revision}")
    return 0


def cmd_claim(ns: argparse.Namespace) -> int:
    try:
        claim = normalize_claim(
            {
                "id": ns.id,
                "holder": ns.holder,
                "scope": ns.scope,
                "ttl_sec": ns.ttl_sec,
            }
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    hub = TailnetHTTPTransport()
    try:
        result = hub.request("POST", "/claims", body=claim)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_handoff(ns: argparse.Namespace) -> int:
    path = Path(ns.file)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("handoff file must contain a JSON object")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    hub = TailnetHTTPTransport()
    try:
        result = hub.request("POST", "/handoffs", body=raw)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_inject(ns: argparse.Namespace) -> int:
    root = Path(ns.inject_base).resolve()
    text = assemble_inject(root, budget=int(ns.budget))
    sys.stdout.write(text)
    if text and not text.endswith("\n"):
        sys.stdout.write("\n")
    return 0


def cmd_laya(ns: argparse.Namespace) -> int:
    client = LayaHTTPClient()
    result = client.decide(ns.note or "")
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_claims(_ns: argparse.Namespace) -> int:
    hub = TailnetHTTPTransport()
    try:
        result = hub.request("GET", "/claims")
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_ledger_render(_ns: argparse.Namespace) -> int:
    hub = TailnetHTTPTransport()
    try:
        claims = hub.request("GET", "/claims").get("items") or []
        handoffs = hub.request("GET", "/handoffs").get("items") or []
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(render_ledger(claims, handoffs))
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv in (["--version"], ["-V"]):
        print(f"mem-constant {__version__}")
        return 0
    parser = build_parser()
    ns = parser.parse_args(argv)
    return int(ns.func(ns))


if __name__ == "__main__":
    raise SystemExit(main())
