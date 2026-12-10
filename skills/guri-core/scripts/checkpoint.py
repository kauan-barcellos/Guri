# -*- coding: utf-8 -*-
"""
Auto-Checkpoint por Marcos do Guri.

Evita perda de progresso caso a conexao caia ou o terminal feche antes da
rotina formal de encerramento.

Modos:
  --brain      Valida e faz commit local do cerebro (~/.gemini/config); use --push para enviar ao remoto
  --workspace  Atualiza .context/handoff.md no workspace atual com o marco concluido
"""

from __future__ import annotations

import argparse
import ast
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_DIR = SCRIPT_DIR.parents[2]  # ~/.gemini/config
FORBIDDEN_PATTERNS = ("__pycache__", ".pyc", ".bak", ".tmp", "thumbs.db", ".ds_store")


def run_git(repo_dir: Path, args: list[str], timeout: int = 10) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except FileNotFoundError:
        return 127, "", "git nao encontrado"
    except Exception as exc:
        return 1, "", str(exc)


def parse_porcelain_paths(porcelain_output: str) -> list[str]:
    paths: list[str] = []
    for line in porcelain_output.splitlines():
        if len(line) < 4:
            continue
        raw = line[3:].strip()
        if " -> " in raw:
            raw = raw.split(" -> ", 1)[1].strip()
        raw = raw.strip('"')
        if raw:
            paths.append(raw)
    return paths


def validate_changed_files(repo_dir: Path, rel_paths: list[str]) -> list[str]:
    errors: list[str] = []
    for rel in rel_paths:
        low = rel.lower()
        base = os.path.basename(low)
        if base == ".env" or (base.endswith(".env") and not base.endswith(".env.example")):
            errors.append(f"Credencial bloqueada: {rel}")
            continue
        if any(pat in low for pat in FORBIDDEN_PATTERNS):
            errors.append(f"Arquivo temporario/cache bloqueado: {rel}")
            continue
        if rel.endswith(".py"):
            full = repo_dir / rel
            if full.is_file():
                try:
                    ast.parse(full.read_text(encoding="utf-8"))
                except SyntaxError as exc:
                    errors.append(f"Erro de sintaxe em {rel}: linha {exc.lineno}")
    return errors


def checkpoint_brain(message: str, push: bool = False, dry_run: bool = False) -> int:
    if not (CONFIG_DIR / ".git").exists():
        print("[checkpoint] Repo ~/.gemini/config nao possui .git.")
        return 1

    rc, status_out, err = run_git(CONFIG_DIR, ["status", "--porcelain"], timeout=5)
    if rc != 0:
        print(f"[checkpoint] Erro ao ler git status do cerebro: {err}")
        return 1

    if not status_out:
        print("[checkpoint] Cerebro ja esta limpo (sem alteracoes para salvar).")
        return 0

    changed = parse_porcelain_paths(status_out)
    errors = validate_changed_files(CONFIG_DIR, changed)
    if errors:
        print("[checkpoint] Bloqueado por validacao de seguranca/sintaxe:")
        for e in errors:
            print(f"  - {e}")
        return 2

    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    commit_msg = f"Checkpoint: {message.strip()} ({now_str})"

    if dry_run:
        print(f"[checkpoint:dry-run] {len(changed)} arquivo(s) prontos para commit:")
        for p in changed:
            print(f"  - {p}")
        print(f"[checkpoint:dry-run] Mensagem: {commit_msg}")
        return 0

    rc_add, _, err_add = run_git(CONFIG_DIR, ["add", "-A"], timeout=10)
    if rc_add != 0:
        print(f"[checkpoint] Falha no git add: {err_add}")
        return 1

    rc_commit, _, err_commit = run_git(CONFIG_DIR, ["commit", "-m", commit_msg], timeout=10)
    if rc_commit != 0:
        print(f"[checkpoint] Falha no git commit: {err_commit}")
        return 1

    _, short_hash, _ = run_git(CONFIG_DIR, ["rev-parse", "--short", "HEAD"], timeout=5)

    if not push:
        print(
            f"[checkpoint] Commit local salvo ({short_hash}, {len(changed)} arq.). "
            f"Push fica para o encerramento (ou use --push)."
        )
        return 0

    rc_push, _, err_push = run_git(CONFIG_DIR, ["push", "origin", "main"], timeout=12)
    if rc_push == 0:
        print(f"[checkpoint] Cerebro sincronizado: {short_hash} -> origin/main ({len(changed)} arq.)")
        return 0

    print(
        f"[checkpoint] Commit local salvo ({short_hash}, {len(changed)} arq.), "
        f"mas push offline/pendente ({err_push or 'sem rede'})."
    )
    return 0


def checkpoint_workspace(
    target_dir: Path,
    done_items: list[str],
    next_items: list[str],
    blockers: list[str],
    dry_run: bool = False,
) -> int:
    rc_root, root_out, _ = run_git(target_dir, ["rev-parse", "--show-toplevel"], timeout=3)
    base_dir = Path(root_out) if (rc_root == 0 and root_out) else target_dir

    branch = "N/A"
    commit = "N/A"
    modified: list[str] = []

    if rc_root == 0 and root_out:
        _, b, _ = run_git(base_dir, ["rev-parse", "--abbrev-ref", "HEAD"], timeout=3)
        _, c, _ = run_git(base_dir, ["log", "-1", "--oneline"], timeout=3)
        _, s, _ = run_git(base_dir, ["status", "--short"], timeout=3)
        branch = b or "N/A"
        commit = c or "N/A"
        modified = [line.strip() for line in s.splitlines()] if s else []

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    done_md = (
        "\n".join(f"* [x] {item}" for item in done_items)
        if done_items
        else "* [x] Marco parcial registrado automaticamente"
    )
    mod_md = (
        "\n".join(f"* `{m}`" for m in modified[:20])
        if modified
        else "* Nenhum arquivo pendente de commit"
    )
    blockers_md = (
        "\n".join(f"* {b}" for b in blockers)
        if blockers
        else "* Nao ha bloqueios criticos no momento"
    )
    next_md = (
        "\n".join(f"* [ ] {n}" for n in next_items)
        if next_items
        else "* [ ] Continuar a partir do ultimo marco salvo"
    )

    content = f"""# Session Handoff

## 1. Metadados da Sessao
* Data/Hora: {now_str}
* Branch Git: {branch}
* Ultimo Commit: {commit}

## 2. O que foi Concluido
{done_md}

## 3. Estado Atual e Variaveis Criticas
* Arquivos em alteracao:
{mod_md}

## 4. Bloqueios e Questoes Pendentes
{blockers_md}

## 5. Proximo Passo Imediato
{next_md}
"""

    handoff_path = base_dir / ".context" / "handoff.md"
    if dry_run:
        print(f"[checkpoint:dry-run] Atualizaria {handoff_path}")
        return 0

    handoff_path.parent.mkdir(parents=True, exist_ok=True)
    handoff_path.write_text(content, encoding="utf-8")

    # Remove auto_snapshot.md antigo pois o handoff oficial passa a ser a fonte mais recente
    auto_snap = base_dir / ".context" / "auto_snapshot.md"
    if auto_snap.is_file():
        try:
            auto_snap.unlink()
        except Exception:
            pass

    print(f"[checkpoint] Handoff atualizado em {handoff_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-checkpoint por marcos do Guri")
    parser.add_argument("--brain", action="store_true", help="Salva commit local do cerebro (~/.gemini/config)")
    parser.add_argument("--push", action="store_true", help="Envia o commit do cerebro para origin/main (usar com --brain)")
    parser.add_argument("--workspace", action="store_true", help="Atualiza .context/handoff.md no workspace atual")
    parser.add_argument("--msg", default="atualizacao de marco", help="Resumo curto do marco para o commit do cerebro")
    parser.add_argument("--done", action="append", default=[], help="Item concluido no marco (pode repetir)")
    parser.add_argument("--next", dest="next_items", action="append", default=[], help="Proximo passo imediato (pode repetir)")
    parser.add_argument("--blocker", action="append", default=[], help="Bloqueio ou pendencia ativa (pode repetir)")
    parser.add_argument("--dir", default=".", help="Diretorio alvo para --workspace")
    parser.add_argument("--dry-run", action="store_true", help="Simula sem commitar ou gravar")
    args = parser.parse_args()

    if not args.brain and not args.workspace:
        parser.error("Informe ao menos --brain ou --workspace.")

    exit_code = 0
    if args.brain:
        rc = checkpoint_brain(args.msg, push=args.push, dry_run=args.dry_run)
        if rc != 0:
            exit_code = rc
    if args.workspace:
        rc = checkpoint_workspace(
            Path(args.dir).resolve(),
            done_items=args.done,
            next_items=args.next_items,
            blockers=args.blocker,
            dry_run=args.dry_run,
        )
        if rc != 0:
            exit_code = rc

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
