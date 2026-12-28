# -*- coding: utf-8 -*-
"""
Hook silencioso de protecao contra perda de estado (Evento `Stop` do Antigravity CLI).

Camada 1 da arquitetura de checkpoint do Guri:
- Executa fora do LLM (0 tokens, sem ruído no chat, sem git commit e sem git push).
- Aplica debounce por tempo (15 min) ou volume (>= 3 arquivos alterados).
- Grava .context/auto_snapshot.md sem sobrescrever .context/handoff.md.
- Cumpre estritamente o contrato protojson do evento Stop: retorna {"decision": "allow"}.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

COOLDOWN_SECONDS = 15 * 60  # 15 minutos
MIN_FILES_THRESHOLD = 3
GIT_TIMEOUT_SEC = 2

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_DIR = SCRIPT_DIR.parents[2]  # ~/.gemini/config
STATE_FILE = Path.home() / ".gemini" / "guri_snapshot_state.json"


def run_git(repo_dir: Path, args: list[str]) -> tuple[int, str]:
    """Executa git com timeout curto para nunca travar o encerramento do turno."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SEC,
        )
        return proc.returncode, proc.stdout.strip()
    except Exception:
        return 1, ""


def load_state() -> dict[str, dict[str, object]]:
    if not STATE_FILE.is_file():
        return {}
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(state: dict[str, dict[str, object]]) -> None:
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def inspect_repo(target_dir: Path) -> dict[str, object]:
    rc, root_out = run_git(target_dir, ["rev-parse", "--show-toplevel"])
    if rc != 0 or not root_out:
        return {"is_git": False, "root": target_dir, "branch": "N/A", "head": "N/A", "dirty": []}

    root = Path(root_out)
    _, branch = run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"])
    _, head = run_git(root, ["log", "-1", "--oneline"])
    _, status = run_git(root, ["status", "--porcelain"])
    dirty = [line.rstrip() for line in status.splitlines() if line.strip()]
    return {
        "is_git": True,
        "root": root,
        "branch": branch or "N/A",
        "head": head or "N/A",
        "dirty": dirty,
    }


def compute_signature(ws_info: dict[str, object], brain_dirty: list[str]) -> str:
    payload = {
        "ws_head": ws_info.get("head"),
        "ws_dirty": ws_info.get("dirty"),
        "brain_dirty": brain_dirty,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def process_stop_event(payload: dict[str, object], force: bool = False) -> dict[str, object]:
    """Processa payload do evento Stop e retorna metadados de diagnostico."""
    term_reason = str(payload.get("terminationReason") or "")
    if term_reason in ("USER_CANCELED", "ERROR") and not force:
        return {"action": "skipped", "reason": f"terminationReason={term_reason}"}

    cwd_raw = str(payload.get("cwd") or Path.cwd())
    cwd = Path(cwd_raw).resolve()
    ws_info = inspect_repo(cwd)
    base_dir = Path(ws_info["root"])  # type: ignore[arg-type]

    ws_dirty: list[str] = list(ws_info["dirty"])  # type: ignore[arg-type]

    brain_dirty: list[str] = []
    if (CONFIG_DIR / ".git").exists():
        _, b_status = run_git(CONFIG_DIR, ["status", "--porcelain"])
        brain_dirty = [line.rstrip() for line in b_status.splitlines() if line.strip()]

    total_dirty = len(ws_dirty) + len(brain_dirty)
    if total_dirty == 0 and not force:
        return {"action": "skipped", "reason": "no_changes"}

    state = load_state()
    ws_key = str(base_dir).lower()
    prev = state.get(ws_key, {})

    now_ts = time.time()
    last_ts = float(prev.get("last_ts", 0.0)) if isinstance(prev.get("last_ts"), (int, float)) else 0.0
    last_sig = str(prev.get("signature", ""))
    cur_sig = compute_signature(ws_info, brain_dirty)

    if cur_sig == last_sig and not force:
        return {"action": "skipped", "reason": "unchanged_since_last_snapshot"}

    elapsed = now_ts - last_ts
    hit_cooldown = elapsed >= COOLDOWN_SECONDS
    hit_volume = total_dirty >= MIN_FILES_THRESHOLD

    if not (hit_cooldown or hit_volume or force):
        return {
            "action": "debounced",
            "reason": f"elapsed={int(elapsed)}s<{COOLDOWN_SECONDS}s, dirty={total_dirty}<{MIN_FILES_THRESHOLD}",
        }

    # So cria .context/auto_snapshot.md em repos Git ou diretorios que ja usam .context/
    context_dir = base_dir / ".context"
    if not ws_info["is_git"] and not context_dir.exists():
        # Ainda assim atualiza o estado para evitar reavaliar repetidamente
        state[ws_key] = {"last_ts": now_ts, "signature": cur_sig, "dirty_count": total_dirty}
        save_state(state)
        return {"action": "skipped", "reason": "non_git_without_context_dir"}

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    last_input = str(payload.get("lastUserInput") or "").strip().replace("\n", " ")
    import re as _re
    last_input = _re.sub(
        r"(?i)(hf_[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,}|sk-[A-Za-z0-9\-]{10,}|AIza[0-9A-Za-z\-_]{10,}|Bearer\s+\S+|(?:password|token|secret)\s*[:=]\s*\S+)",
        "[REDACTED]",
        last_input,
    )
    if len(last_input) > 160:
        last_input = last_input[:157] + "..."

    ws_lines = "\n".join(f"* `{line}`" for line in ws_dirty[:25]) if ws_dirty else "* Nenhuma alteracao local"
    brain_lines = (
        "\n".join(f"* `{line}`" for line in brain_dirty[:25])
        if brain_dirty
        else "* Cerebro limpo"
    )

    trigger_reason = "force" if force else ("volume" if hit_volume else "cooldown")
    content = f"""# Auto-Snapshot Silencioso (Camada 1)

> Gerado automaticamente pelo hook `Stop` (gatilho: `{trigger_reason}`).
> Nao substitui `.context/handoff.md`; serve apenas como rede de seguranca em caso de queda.

## Metadados
* Data/Hora: {now_str}
* Diretorio: `{base_dir}`
* Branch Git: {ws_info['branch']}
* Ultimo Commit: {ws_info['head']}
* Ultimo Comando do Usuario: {last_input or 'N/A'}

## Workspace ({len(ws_dirty)} pendente(s))
{ws_lines}

## Cerebro ~/.gemini/config ({len(brain_dirty)} pendente(s))
{brain_lines}
"""

    context_dir.mkdir(parents=True, exist_ok=True)
    snap_path = context_dir / "auto_snapshot.md"
    snap_path.write_text(content, encoding="utf-8")

    state[ws_key] = {
        "last_ts": now_ts,
        "signature": cur_sig,
        "dirty_count": total_dirty,
        "snapshot_path": str(snap_path),
    }
    save_state(state)
    return {"action": "saved", "reason": trigger_reason, "path": str(snap_path)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Hook Stop silencioso com debounce do Guri")
    parser.add_argument("--debug", action="store_true", help="Exibe diagnostico no stderr")
    parser.add_argument("--force", action="store_true", help="Ignora debounce para testes manuais")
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
        result = process_stop_event(payload, force=args.force)
        if args.debug:
            print(f"[stop_snapshot] {json.dumps(result, ensure_ascii=False)}", file=sys.stderr)
    except Exception as exc:
        if args.debug:
            print(f"[stop_snapshot] erro ignorado (fail-open): {exc}", file=sys.stderr)

    # Contrato obrigatorio do Stop hook: sempre permitir encerramento normal do turno
    print(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
