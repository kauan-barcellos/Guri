# -*- coding: utf-8 -*-
"""Gera, le e valida o arquivo vivo .context/handoff.md."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PLACEHOLDER_MARKERS = (
    "Preencher com as tarefas fechadas nesta sessao",
    "Primeira acao concreta para retomar o fluxo",
)
DEFAULT_CONFIG_REPO = Path.home() / ".gemini" / "config"


def _run_git(repo_dir: Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return proc.returncode, proc.stdout.strip()
    except Exception:
        return 1, ""


def _resolve_git_repo(target_dir: Path, explicit_repo: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit_repo:
        candidates.append(Path(explicit_repo).expanduser().resolve())
    candidates.append(target_dir.resolve())
    if (DEFAULT_CONFIG_REPO / ".git").exists():
        candidates.append(DEFAULT_CONFIG_REPO.resolve())

    for candidate in candidates:
        if not candidate.exists():
            continue
        rc, top = _run_git(candidate, ["rev-parse", "--show-toplevel"])
        if rc == 0 and top:
            return Path(top)
    return None


def get_git_info(target_dir: Path, explicit_repo: str | None = None) -> dict[str, object]:
    info: dict[str, object] = {
        "repo": "N/A",
        "branch": "N/A",
        "commit": "N/A",
        "modified": [],
    }
    repo = _resolve_git_repo(target_dir, explicit_repo)
    if repo is None:
        return info

    info["repo"] = str(repo)
    rc, branch = _run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
    if rc == 0 and branch:
        info["branch"] = branch

    rc, commit = _run_git(repo, ["log", "-1", "--oneline"])
    if rc == 0 and commit:
        info["commit"] = commit

    rc, status = _run_git(repo, ["status", "--short"])
    if rc == 0 and status:
        info["modified"] = [line.strip() for line in status.splitlines() if line.strip()]
    return info


def _format_checklist(items: list[str], checked: bool, fallback: str) -> str:
    if not items:
        return fallback
    mark = "x" if checked else " "
    return "\n".join(f"* [{mark}] {item.strip()}" for item in items if item.strip())


def _format_bullets(items: list[str], fallback: str) -> str:
    cleaned = [item.strip() for item in items if item.strip()]
    if not cleaned:
        return fallback
    return "\n".join(f"* {item}" for item in cleaned)


def generate_handoff(
    target_dir: Path,
    done: list[str],
    next_steps: list[str],
    blockers: list[str],
    notes: list[str],
    explicit_repo: str | None = None,
) -> Path:
    context_dir = target_dir / ".context"
    context_dir.mkdir(parents=True, exist_ok=True)
    handoff_path = context_dir / "handoff.md"

    git_info = get_git_info(target_dir, explicit_repo)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    modified = git_info["modified"]
    modified_text = (
        "\n".join(f"  * `{m}`" for m in modified)
        if isinstance(modified, list) and modified
        else "  * Nenhum arquivo pendente de commit"
    )
    done_text = _format_checklist(
        done, checked=True, fallback="* [ ] Preencher com as tarefas fechadas nesta sessao"
    )
    next_text = _format_checklist(
        next_steps, checked=False, fallback="* [ ] Primeira acao concreta para retomar o fluxo"
    )
    blockers_text = _format_bullets(
        blockers, fallback="* Nao ha bloqueios criticos no momento"
    )
    notes_text = _format_bullets(
        notes, fallback="* Sem parametros criticos adicionais registrados"
    )

    content = f"""# Session Handoff

## 1. Metadados da Sessao
* Data/Hora: {now_str}
* Repositorio: {git_info['repo']}
* Branch Git: {git_info['branch']}
* Ultimo Commit: {git_info['commit']}

## 2. O que foi Concluido
{done_text}

## 3. Estado Atual e Variaveis Criticas
* Arquivos em alteracao:
{modified_text}
{notes_text}

## 4. Bloqueios e Questoes Pendentes
{blockers_text}

## 5. Proximo Passo Imediato
{next_text}
"""
    handoff_path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"[session-handoff] Handoff criado/atualizado em: {handoff_path}")
    if not done or not next_steps:
        print(
            "[session-handoff] AVISO: handoff contem placeholders. "
            "Passe --done e --next (ou edite o arquivo) e valide com --check."
        )
    return handoff_path


def read_handoff(target_dir: Path) -> int:
    handoff_path = target_dir / ".context" / "handoff.md"
    if not handoff_path.is_file():
        print(f"[session-handoff] Nenhum handoff encontrado em {handoff_path}")
        return 1
    print(handoff_path.read_text(encoding="utf-8"))
    return 0


def check_handoff(target_dir: Path) -> int:
    handoff_path = target_dir / ".context" / "handoff.md"
    if not handoff_path.is_file():
        print(f"[session-handoff] ERRO: arquivo nao encontrado em {handoff_path}")
        return 1
    text = handoff_path.read_text(encoding="utf-8")
    issues: list[str] = []
    for marker in PLACEHOLDER_MARKERS:
        if marker in text:
            issues.append(f"Placeholder nao preenchido: '{marker}'")
    if "* Branch Git: N/A" in text:
        issues.append("Metadado 'Branch Git' esta como N/A")
    if issues:
        for issue in issues:
            print(f"[session-handoff] FALHA: {issue}")
        return 1
    print(f"[session-handoff] OK: {handoff_path} valido e sem placeholders.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Gerencia o arquivo vivo .context/handoff.md")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--generate", action="store_true", help="Gera ou atualiza .context/handoff.md")
    mode.add_argument("--read", action="store_true", help="Exibe .context/handoff.md")
    mode.add_argument("--check", action="store_true", help="Valida se .context/handoff.md esta completo")
    parser.add_argument("--target", default=".", help="Diretorio do workspace (padrao: .)")
    parser.add_argument("--repo", default=None, help="Repositorio Git explicitamente inspecionado")
    parser.add_argument("--done", action="append", default=[], help="Item concluido na sessao (repetivel)")
    parser.add_argument("--next", dest="next_steps", action="append", default=[], help="Proximo passo imediato (repetivel)")
    parser.add_argument("--blocker", action="append", default=[], help="Bloqueio ou pendencia aberta (repetivel)")
    parser.add_argument("--note", action="append", default=[], help="Parametro critico ou nota de estado (repetivel)")
    args = parser.parse_args()

    target_dir = Path(args.target).expanduser()
    if args.read:
        return read_handoff(target_dir)
    if args.check:
        return check_handoff(target_dir)

    generate_handoff(
        target_dir=target_dir,
        done=args.done,
        next_steps=args.next_steps,
        blockers=args.blocker,
        notes=args.note,
        explicit_repo=args.repo,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
