# -*- coding: utf-8 -*-
"""
Rotina oficial de inicializacao do Guri (executada pelo comando `guri`).

Etapas:
1. Exibe o banner do Guri (banner.py)
2. Sincroniza o cerebro ($HOME/.gemini/config) via git fetch + pull --ff-only
   (com timeout curto para nao travar offline)
3. Inspeciona o workspace atual (branch/status Git)
4. Le .context/handoff.md (no diretorio atual ou raiz do repo) e exibe o resumo
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    from rich import box
    from rich.console import Console, Group
    from rich.panel import Panel
    from rich.rule import Rule
    from rich.table import Table

    HAS_RICH = True
except ImportError:
    HAS_RICH = False

# Garante UTF-8 no terminal Windows sem quebrar caracteres Unicode
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Habilita sequencias ANSI no console do Windows
if os.name == "nt":
    os.system("")

# Cores ANSI (mesma paleta do banner.py)
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
WHITE = "\033[97m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_DIR = SCRIPT_DIR.parents[2]  # ~/.gemini/config
FETCH_TIMEOUT_SEC = 5
OSIS_TIMEOUT_SEC = 3

DIAS_SEMANA_CURTO = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def run_git(repo_dir: Path, args: list[str], timeout: int = 5) -> tuple[int, str, str]:
    """Executa comando git retornando (returncode, stdout, stderr)."""
    try:
        proc = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-C", str(repo_dir), *args],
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


def show_banner() -> None:
    """Importa e imprime o banner padrao do Guri."""
    sys.path.insert(0, str(SCRIPT_DIR))
    try:
        import banner  # type: ignore

        banner.print_banner()
    except Exception:
        print(f"{CYAN}{BOLD}>> GURI • A mente que pensa{RESET}")


def sync_brain(skip_sync: bool = False) -> tuple[str, str, list[str]]:
    """Sincroniza o repositorio de configuracao do Guri com origin/main.

    Retorna: (badge_color, resumo_linha, notas_extras)
    """
    notes: list[str] = []

    if skip_sync:
        return YELLOW, "Sync ignorado (--no-sync)", notes

    if not (CONFIG_DIR / ".git").exists():
        return YELLOW, "Repo de configuracao sem .git", notes

    rc_fetch, _, err_fetch = run_git(
        CONFIG_DIR, ["fetch", "origin", "main", "--quiet"], timeout=FETCH_TIMEOUT_SEC
    )

    rc_dirty, dirty_out, _ = run_git(CONFIG_DIR, ["status", "--porcelain"], timeout=3)
    dirty_count = len(dirty_out.splitlines()) if rc_dirty == 0 and dirty_out else 0

    if rc_fetch != 0:
        status = "Offline / sem acesso ao GitHub (modo local)"
        if dirty_count > 0:
            notes.append(f"{dirty_count} arquivo(s) local(is) pendente(s) no config")
        return YELLOW, status, notes

    _, behind_str, _ = run_git(CONFIG_DIR, ["rev-list", "--count", "HEAD..origin/main"])
    _, ahead_str, _ = run_git(CONFIG_DIR, ["rev-list", "--count", "origin/main..HEAD"])

    behind = int(behind_str) if behind_str.isdigit() else 0
    ahead = int(ahead_str) if ahead_str.isdigit() else 0

    if behind > 0:
        rc_pull, _, err_pull = run_git(
            CONFIG_DIR, ["pull", "--ff-only", "--quiet", "origin", "main"], timeout=10
        )
        if rc_pull == 0:
            resumo = f"Atualizado (+{behind} commit(s) do GitHub)"
            badge = GREEN
        else:
            resumo = f"Divergente ({behind} atras, pull --ff-only bloqueado)"
            badge = YELLOW
            if err_pull:
                notes.append("Resolva manualmente em ~/.gemini/config")
    elif ahead > 0:
        resumo = f"Sincronizado ({ahead} commit(s) local(is) a enviar)"
        badge = CYAN
    else:
        resumo = "Alinhado com origin/main (100%)"
        badge = GREEN

    if dirty_count > 0:
        notes.append(f"{dirty_count} alteracao(oes) nao commitada(s) em ~/.gemini/config")

    return badge, resumo, notes


def inspect_workspace(cwd: Path) -> dict[str, object]:
    """Coleta informacoes de Git do diretorio atual."""
    info: dict[str, object] = {
        "cwd": str(cwd),
        "is_git": False,
        "repo_root": None,
        "branch": None,
        "commit": None,
        "modified_count": 0,
    }

    rc, root_out, _ = run_git(cwd, ["rev-parse", "--show-toplevel"], timeout=3)
    if rc != 0 or not root_out:
        return info

    repo_root = Path(root_out)
    info["is_git"] = True
    info["repo_root"] = repo_root

    _, branch, _ = run_git(repo_root, ["rev-parse", "--abbrev-ref", "HEAD"], timeout=3)
    _, commit, _ = run_git(repo_root, ["log", "-1", "--oneline"], timeout=3)
    _, status_out, _ = run_git(repo_root, ["status", "--short"], timeout=3)

    info["branch"] = branch or "N/A"
    info["commit"] = commit or "N/A"
    info["modified_count"] = len(status_out.splitlines()) if status_out else 0
    return info


def find_handoff(cwd: Path, repo_root: Path | None) -> Path | None:
    """Procura .context/handoff.md no diretorio atual, raiz do repo ou home."""
    candidates = [cwd / ".context" / "handoff.md"]
    if repo_root and repo_root != cwd:
        candidates.append(repo_root / ".context" / "handoff.md")
    home_handoff = Path.home() / ".context" / "handoff.md"
    if home_handoff not in candidates:
        candidates.append(home_handoff)

    for path in candidates:
        if path.is_file():
            return path
    return None


def parse_handoff(handoff_path: Path) -> dict[str, object]:
    """Extrai metadados, bloqueios e proximo passo imediato do handoff.md."""
    text = handoff_path.read_text(encoding="utf-8", errors="replace")

    def extract_section(header_pattern: str) -> list[str]:
        m = re.search(
            rf"^##\s+{header_pattern}.*?\r?\n(.*?)(?=^##\s+|\Z)",
            text,
            re.MULTILINE | re.DOTALL | re.IGNORECASE,
        )
        if not m:
            return []
        lines = []
        for raw in m.group(1).splitlines():
            clean = raw.strip()
            if not clean:
                continue
            if clean.startswith(("*", "-")):
                clean = clean.lstrip("*- ").strip()
            lines.append(clean)
        return lines

    meta_lines = extract_section(r"1\.\s*Metadados")
    blockers = extract_section(r"4\.\s*Bloqueios")
    next_steps = extract_section(r"5\.\s*Pr[oó]ximo Passo")

    data_hora = ""
    branch = ""
    for line in meta_lines:
        low = line.lower()
        if low.startswith("data/hora:"):
            data_hora = line.split(":", 1)[1].strip()
        elif low.startswith("branch"):
            branch = line.split(":", 1)[1].strip()

    # Filtra textos padrao vazios de bloqueios
    real_blockers = [
        b
        for b in blockers
        if "nao ha bloqueios" not in b.lower() and "não há bloqueios" not in b.lower()
    ]

    return {
        "path": handoff_path,
        "data_hora": data_hora,
        "branch": branch,
        "blockers": real_blockers[:3],
        "next_steps": next_steps[:3],
    }


def fetch_osis_for_boot(skip_osis: bool = False, timeout_sec: int = OSIS_TIMEOUT_SEC) -> dict[str, object] | None:
    """Consulta resumo de horas e OSIs via morning_panel.py com fallback rapido."""
    if skip_osis:
        return None
    sys.path.insert(0, str(SCRIPT_DIR))
    try:
        import morning_panel  # type: ignore

        return morning_panel.collect_osis_summary(timeout_sec=timeout_sec)
    except Exception:
        return {"available": False, "reason": "indisponível no boot"}


def _bar(value: float, total: float, width: int = 10) -> str:
    if total <= 0:
        return "░" * width
    ratio = min(1.0, max(0.0, value / total))
    filled = int(round(ratio * width))
    return "█" * filled + "░" * (width - filled)


def _ansi_to_rich_color(ansi_code: str) -> str:
    if ansi_code == GREEN:
        return "green"
    if ansi_code == YELLOW:
        return "yellow"
    if ansi_code == RED:
        return "red"
    if ansi_code == CYAN:
        return "cyan"
    return "white"


def _print_boot_card_rich(
    sync_result: tuple[str, str, list[str]],
    ws_info: dict[str, object],
    handoff_data: dict[str, object] | None,
    osis_data: dict[str, object] | None,
    elapsed_ms: int,
) -> None:
    """Imprime o card organizado e alinhado em 84 colunas usando Rich."""
    badge_color, sync_msg, sync_notes = sync_result
    b_col = _ansi_to_rich_color(badge_color)

    now = datetime.now()
    dia_txt = DIAS_SEMANA_CURTO[now.weekday()]
    dt_short = f"{dia_txt}, {now.day:02d}/{now.month:02d} • {now.strftime('%H:%M')}"

    sections: list[object] = []

    # --- Secao 1: Ambiente (Cerebro + Workspace) ---
    t_env = Table.grid(expand=True, padding=(0, 1))
    t_env.add_column(width=13, no_wrap=True)
    t_env.add_column(ratio=1)

    brain_val = f"{sync_msg}"
    if sync_notes:
        brain_val += "\n" + "\n".join(f"[yellow]↳ {n}[/yellow]" for n in sync_notes)
    t_env.add_row(f"[{b_col}]●[/{b_col}] [bold]Cérebro[/bold]", brain_val)

    cwd_display = str(ws_info["cwd"])
    if ws_info["is_git"]:
        branch = ws_info["branch"]
        mod = int(ws_info["modified_count"])  # type: ignore[arg-type]
        mod_txt = f"[yellow]{mod} pendente(s)[/yellow]" if mod > 0 else "[green]limpo[/green]"
        ws_val = f"{cwd_display} [dim]([/dim][cyan]{branch}[/cyan] [dim]|[/dim] {mod_txt}[dim])[/dim]"
        t_env.add_row("[green]●[/green] [bold]Workspace[/bold]", ws_val)
    else:
        t_env.add_row(
            "[dim]○[/dim] [bold]Workspace[/bold]",
            f"{cwd_display} [dim](sem Git)[/dim]",
        )
    sections.append(t_env)

    # --- Secao 2: Passagem de Turno (Handoff) ---
    sections.append(Rule(style="dim", characters="─"))
    t_hand = Table.grid(expand=True, padding=(0, 1))
    t_hand.add_column(width=13, no_wrap=True)
    t_hand.add_column(ratio=1)

    if handoff_data:
        dt = handoff_data.get("data_hora") or "sem data"
        h_lines = [f"Último registro [dim]({dt})[/dim]"]
        blockers = handoff_data.get("blockers") or []
        for b in blockers:
            h_lines.append(f"[yellow]! Bloqueio:[/yellow] {b}")
        next_steps = handoff_data.get("next_steps") or []
        for step in next_steps:
            h_lines.append(f"[cyan]→ Próximo:[/cyan]  {step}")
        t_hand.add_row("[green]●[/green] [bold]Handoff[/bold]", "\n".join(h_lines))
    else:
        t_hand.add_row(
            "[dim]○[/dim] [bold]Handoff[/bold]",
            "[dim]nenhum .context/handoff.md encontrado[/dim]",
        )
    sections.append(t_hand)

    # --- Secao 3: Horas & OSIs ---
    if osis_data is not None:
        sections.append(Rule(style="dim", characters="─"))
        t_osis = Table.grid(expand=True, padding=(0, 1))
        t_osis.add_column(width=13, no_wrap=True)
        t_osis.add_column(ratio=1)

        if osis_data.get("available"):
            wk_h = float(osis_data.get("week_hours") or 0.0)  # type: ignore[arg-type]
            wk_t = float(osis_data.get("week_target") or 42.5)  # type: ignore[arg-type]
            today_h = float(osis_data.get("today_hours") or 0.0)  # type: ignore[arg-type]
            pending_days = osis_data.get("pending_days") or []
            pending_h = float(osis_data.get("pending_hours") or 0.0)  # type: ignore[arg-type]
            top_acts = osis_data.get("top_activities") or []

            bar = _bar(wk_h, wk_t, width=12)
            pct = int(round(min(100.0, (wk_h / wk_t) * 100.0))) if wk_t > 0 else 0
            wk_col = "green" if wk_h >= wk_t else ("cyan" if wk_h > 0 else "yellow")
            today_txt = (
                f"[green]{today_h:.1f}h[/green]"
                if today_h >= 8.5
                else (f"[cyan]{today_h:.1f}h[/cyan]" if today_h > 0 else "[dim]em aberto[/dim]")
            )
            badge = "yellow" if pending_days else "green"

            o_lines = [
                f"[{wk_col}]{bar}[/{wk_col}] [bold]{wk_h:.1f}[/bold]/{wk_t:.1f}h "
                f"[dim]({pct}%)[/dim]  [dim]|[/dim]  Hoje: {today_txt}"
            ]
            if pending_days:
                dias = ", ".join(f"{d['date']}(-{d['deficit']:.1f}h)" for d in pending_days[:4])  # type: ignore[index]
                if len(pending_days) > 4:  # type: ignore[arg-type]
                    dias += f" +{len(pending_days) - 4}"  # type: ignore[arg-type]
                o_lines.append(
                    f"[yellow]! Pendências:[/yellow] {len(pending_days)} dia(s) "  # type: ignore[arg-type]
                    f"({pending_h:.1f}h) [dim]→[/dim] {dias}"
                )
            else:
                o_lines.append("[green]✓ Mês em dia[/green] [dim](sem pendências anteriores)[/dim]")

            if top_acts:
                top = top_acts[0]  # type: ignore[index]
                raw_name = str(top["name"]).strip()
                nome_curto = (raw_name[:60] + "…") if len(raw_name) > 61 else raw_name
                o_lines.append(
                    f"[cyan]→ Saldo:[/cyan] [yellow]#{top['id']}[/yellow] {nome_curto} "
                    f"[green]({top['balance']:.1f}h)[/green] [dim]• guri-hoje[/dim]"
                )

            t_osis.add_row(f"[{badge}]●[/{badge}] [bold]OSIs[/bold]", "\n".join(o_lines))
        else:
            t_osis.add_row(
                "[dim]○[/dim] [bold]OSIs[/bold]",
                "[dim]fora da intranet • use [bold]guri-hoje[/bold] na rede da empresa[/dim]",
            )
        sections.append(t_osis)

    card_width = 144
    panel = Panel(
        Group(*sections),
        title="[bold red]●[/bold red][bold yellow]●[/bold yellow][bold green]●[/bold green] [bold white]ROTINA DE INICIALIZAÇÃO[/bold white]",
        title_align="left",
        subtitle=f"[dim]{dt_short}  •  {elapsed_ms} ms[/dim]",
        subtitle_align="right",
        border_style="bright_black",
        box=box.DOUBLE,
        width=card_width,
        padding=(0, 1),
    )

    console = Console(width=card_width)
    console.print(panel)
    console.print()


def print_boot_card(
    sync_result: tuple[str, str, list[str]],
    ws_info: dict[str, object],
    handoff_data: dict[str, object] | None,
    osis_data: dict[str, object] | None,
    elapsed_ms: int,
) -> None:
    """Imprime o card compacto de status da inicializacao (84 colunas)."""
    if HAS_RICH:
        _print_boot_card_rich(sync_result, ws_info, handoff_data, osis_data, elapsed_ms)
        return

    badge_color, sync_msg, sync_notes = sync_result

    now = datetime.now()
    dia_txt = DIAS_SEMANA_CURTO[now.weekday()]
    dt_short = f"{dia_txt}, {now.day:02d}/{now.month:02d} {now.strftime('%H:%M')}"

    card_width = 84
    header_prefix = f"┌─ ROTINA DE INICIALIZAÇÃO • {dt_short} ({elapsed_ms} ms) "
    top_fill = "─" * max(2, card_width - len(header_prefix))
    bottom_bar = "└" + "─" * (card_width - 1)

    print(f"{CYAN}{BOLD}{header_prefix}{top_fill}{RESET}")

    # 1. Cerebro
    print(f"{CYAN}│{RESET} {badge_color}[●]{RESET} {BOLD}Cérebro:{RESET}   {sync_msg}")
    for note in sync_notes:
        print(f"{CYAN}│{RESET}     {YELLOW}↳ {note}{RESET}")

    # 2. Workspace
    cwd_display = str(ws_info["cwd"])
    if ws_info["is_git"]:
        branch = ws_info["branch"]
        mod = int(ws_info["modified_count"])  # type: ignore[arg-type]
        mod_txt = f"{YELLOW}{mod} pendente(s){RESET}" if mod > 0 else f"{GREEN}limpo{RESET}"
        print(
            f"{CYAN}│{RESET} {GREEN}[●]{RESET} {BOLD}Workspace:{RESET} {cwd_display} "
            f"{DIM}({branch} | {mod_txt}{DIM}){RESET}"
        )
    else:
        print(f"{CYAN}│{RESET} {DIM}[○]{RESET} {BOLD}Workspace:{RESET} {cwd_display} {DIM}(sem Git){RESET}")

    # 3. Session Handoff
    if handoff_data:
        dt = handoff_data.get("data_hora") or "sem data"
        print(f"{CYAN}│{RESET} {GREEN}[●]{RESET} {BOLD}Handoff:{RESET}   encontrado {DIM}({dt}){RESET}")
        blockers = handoff_data.get("blockers") or []
        if blockers:
            for b in blockers:
                print(f"{CYAN}│{RESET}     {YELLOW}[!] Bloqueio:{RESET} {b}")
        next_steps = handoff_data.get("next_steps") or []
        if next_steps:
            for step in next_steps:
                print(f"{CYAN}│{RESET}     {CYAN}[→] Próximo:{RESET}  {step}")
    else:
        print(f"{CYAN}│{RESET} {DIM}[○]{RESET} {BOLD}Handoff:{RESET}   {DIM}nenhum .context/handoff.md neste workspace{RESET}")

    # 4. Horas & OSIs (complemento do Painel Matinal)
    if osis_data is not None:
        if osis_data.get("available"):
            wk_h = float(osis_data.get("week_hours") or 0.0)  # type: ignore[arg-type]
            wk_t = float(osis_data.get("week_target") or 42.5)  # type: ignore[arg-type]
            today_h = float(osis_data.get("today_hours") or 0.0)  # type: ignore[arg-type]
            pending_days = osis_data.get("pending_days") or []
            pending_h = float(osis_data.get("pending_hours") or 0.0)  # type: ignore[arg-type]
            top_acts = osis_data.get("top_activities") or []

            bar = _bar(wk_h, wk_t, width=10)
            wk_col = GREEN if wk_h >= wk_t else (CYAN if wk_h > 0 else YELLOW)
            today_txt = (
                f"{GREEN}{today_h:.1f}h{RESET}"
                if today_h >= 8.5
                else (f"{CYAN}{today_h:.1f}h{RESET}" if today_h > 0 else f"{DIM}em aberto{RESET}")
            )
            badge = YELLOW if pending_days else GREEN
            print(
                f"{CYAN}│{RESET} {badge}[●]{RESET} {BOLD}OSIs:{RESET}      "
                f"{wk_col}{bar}{RESET} {wk_h:.1f}/{wk_t:.1f}h sem  {DIM}|{RESET}  Hoje: {today_txt}"
            )
            if pending_days:
                dias = ", ".join(f"{d['date']}(-{d['deficit']:.1f}h)" for d in pending_days[:4])  # type: ignore[index]
                if len(pending_days) > 4:  # type: ignore[arg-type]
                    dias += f" +{len(pending_days) - 4}"  # type: ignore[arg-type]
                print(
                    f"{CYAN}│{RESET}     {YELLOW}[!] Pendente:{RESET} "
                    f"{len(pending_days)} dia(s) ({pending_h:.1f}h) -> {dias}"  # type: ignore[arg-type]
                )
            else:
                print(f"{CYAN}│{RESET}     {GREEN}[✓] Mês:{RESET}      em dia (sem pendências anteriores)")
            if top_acts:
                top = top_acts[0]  # type: ignore[index]
                nome_curto = str(top["name"])[:34]
                print(
                    f"{CYAN}│{RESET}     {CYAN}[→] Saldo:{RESET}    "
                    f"#{top['id']} {nome_curto} ({top['balance']:.1f}h) {DIM}• guri-hoje{RESET}"
                )
        else:
            print(
                f"{CYAN}│{RESET} {DIM}[○]{RESET} {BOLD}OSIs:{RESET}      "
                f"{DIM}fora da intranet (use guri-hoje na rede da empresa){RESET}"
            )

    print(f"{CYAN}{BOLD}{bottom_bar}{RESET}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Rotina de inicializacao do Guri")
    parser.add_argument("--no-banner", action="store_true", help="Nao exibe o banner ASCII")
    parser.add_argument("--no-sync", action="store_true", help="Pula git fetch/pull do cerebro")
    parser.add_argument("--no-handoff", action="store_true", help="Pula leitura do handoff")
    parser.add_argument("--no-osis", action="store_true", help="Pula consulta de horas/OSIs")
    args = parser.parse_args()

    t0 = time.perf_counter()

    if not args.no_banner:
        show_banner()

    cwd = Path.cwd()
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        fut_sync = pool.submit(sync_brain, args.no_sync)
        fut_ws = pool.submit(inspect_workspace, cwd)
        fut_osis = pool.submit(fetch_osis_for_boot, args.no_osis, OSIS_TIMEOUT_SEC)

        sync_result = fut_sync.result()
        ws_info = fut_ws.result()
        osis_data = fut_osis.result()

    handoff_data = None
    if not args.no_handoff:
        repo_root = ws_info.get("repo_root")
        handoff_path = find_handoff(cwd, repo_root if isinstance(repo_root, Path) else None)
        if handoff_path:
            try:
                handoff_data = parse_handoff(handoff_path)
            except Exception:
                handoff_data = None

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    print_boot_card(sync_result, ws_info, handoff_data, osis_data, elapsed_ms)
    return 0


if __name__ == "__main__":
    sys.exit(main())
