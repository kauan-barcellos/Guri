# -*- coding: utf-8 -*-
"""
Hook leve de inicializacao de sessao (Evento `SessionStart` do Antigravity CLI).

Funcoes:
- Verifica se ha .context/handoff.md ou .context/auto_snapshot.md no workspace atual.
- Verifica pendencias rapidas (git status) no cerebro ~/.gemini/config.
- Injeta apenas um resumo curto (<= 8 linhas) via contrato protojson `injectSteps`.
- Se nao houver contexto pendente, retorna `{}` (zero tokens extras no boot).
- Fail-open total: nunca trava nem quebra a abertura da sessao.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

GIT_TIMEOUT_SEC = 2
SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_DIR = SCRIPT_DIR.parents[2]  # ~/.gemini/config


def _run_git(repo_dir: Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SEC,
        )
        return proc.returncode, proc.stdout.strip()
    except Exception:
        return 1, ""


def _resolve_workspace_root(cwd: Path) -> Path:
    rc, top = _run_git(cwd, ["rev-parse", "--show-toplevel"])
    return Path(top) if (rc == 0 and top) else cwd


def _extract_handoff_summary(path: Path) -> list[str]:
    """Extrai ate 4 linhas uteis do handoff (proximo passo / bloqueios / cabecalho)."""
    try:
        lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    except Exception:
        return []
    picks: list[str] = []
    capture = False
    for line in lines:
        low = line.lower()
        if any(k in low for k in ("proximo passo", "próximo passo", "bloqueio", "pendencia", "pendência")):
            capture = True
            picks.append(line.lstrip("# ").strip())
            continue
        if capture:
            if line.startswith("#"):
                capture = False
            elif line and len(picks) < 4:
                picks.append(line[:140])
    if not picks:
        picks = [l[:140] for l in lines if l and not l.startswith(">")][:3]
    return picks[:4]


def build_startup_notice(payload: dict[str, object]) -> str:
    ws_paths = payload.get("workspacePaths")
    if isinstance(ws_paths, list) and ws_paths:
        raw_cwd = str(ws_paths[0])
    else:
        raw_cwd = str(payload.get("cwd") or Path.cwd())

    cwd = Path(raw_cwd).resolve()
    root = _resolve_workspace_root(cwd)
    notes: list[str] = []

    home_ctx = Path.home() / ".context"
    handoff = root / ".context" / "handoff.md"
    snapshot = root / ".context" / "auto_snapshot.md"
    perfil_local = root / ".context" / "perfil_maquina.md"
    home_perfil = home_ctx / "perfil_maquina.md"
    home_handoff = home_ctx / "handoff.md"
    if perfil_local.is_file():
        notes.append("[Perfil local ativo] Leia .context/perfil_maquina.md antes de assumir usuario, conta MCP ou salvar memoria.")
    elif home_perfil.is_file():
        notes.append(f"[Perfil local ativo] Leia {home_perfil} antes de assumir usuario, conta MCP ou salvar memoria.")
    if handoff.is_file():
        summary = _extract_handoff_summary(handoff)
        if summary:
            notes.append(f"[Handoff ativo em {handoff.name}] " + " | ".join(summary))
    elif snapshot.is_file():
        notes.append(f"[Auto-snapshot disponivel em {snapshot.relative_to(root).as_posix()}]")
    elif home_handoff.is_file() and home_handoff.resolve() != handoff.resolve():
        summary = _extract_handoff_summary(home_handoff)
        if summary:
            notes.append(f"[Handoff global em {home_handoff}] " + " | ".join(summary))

    if (CONFIG_DIR / ".git").exists():
        rc, status = _run_git(CONFIG_DIR, ["status", "--porcelain"])
        if rc == 0 and status:
            dirty = [l for l in status.splitlines() if l.strip()]
            notes.append(f"[Cerebro ~/.gemini/config] {len(dirty)} alteracao(oes) local(is) aguardando validacao/sync.")

    if not notes:
        return ""
    return "Resumo automatico de inicio de sessao (Guri):\n" + "\n".join(f"- {n}" for n in notes[:6])


def main() -> int:
    parser = argparse.ArgumentParser(description="Hook SessionStart leve do Guri")
    parser.add_argument("--debug", action="store_true", help="Mostra saida detalhada no stderr")
    args = parser.parse_args()

    payload: dict[str, object] = {}
    if not sys.stdin.isatty():
        try:
            raw = sys.stdin.read().strip()
            if raw:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    payload = parsed
        except Exception:
            payload = {}

    try:
        notice = build_startup_notice(payload)
        if notice:
            out = {"injectSteps": [{"systemMessage": {"systemMessage": notice}}]}
        else:
            out = {}
    except Exception as exc:
        if args.debug:
            print(f"[session_start] erro ignorado (fail-open): {exc}", file=sys.stderr)
        out = {}

    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
