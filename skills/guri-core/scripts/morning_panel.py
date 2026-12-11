# -*- coding: utf-8 -*-
"""
Painel Matinal do Guri (`guri-hoje`).

Exibe em uma unica tela limpa no terminal:
1. Saudacao e data/hora atual
2. Estado do Cerebro do Guri (~/.gemini/config) e Workspace atual
3. Ultimo Session Handoff (.context/handoff.md) com bloqueios e proximo passo
4. Resumo de Horas e OSIs (semana vigente, dias pendentes no mes e saldos)
   com fallback rapido quando fora da intranet.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

# Garante UTF-8 no terminal Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

if os.name == "nt":
    os.system("")

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_DIR = SCRIPT_DIR.parents[2]  # ~/.gemini/config
OSIS_SCRIPTS_DIR = CONFIG_DIR / "skills" / "osis-timesheet-manager" / "scripts"

sys.path.insert(0, str(SCRIPT_DIR))
import boot  # noqa: E402

try:
    from rich import box
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text

    HAS_RICH = True
except ImportError:
    HAS_RICH = False

DIAS_SEMANA_PT = [
    "Segunda",
    "Terça",
    "Quarta",
    "Quinta",
    "Sexta",
    "Sábado",
    "Domingo",
]


def _greeting(now: datetime) -> str:
    h = now.hour
    if h < 12:
        return "Bom dia"
    if h < 18:
        return "Boa tarde"
    return "Boa noite"


def _progress_bar(value: float, total: float, width: int = 12) -> str:
    if total <= 0:
        return "░" * width
    ratio = min(1.0, max(0.0, value / total))
    filled = int(round(ratio * width))
    return "█" * filled + "░" * (width - filled)


def collect_brain_status(do_fetch: bool = False) -> dict[str, Any]:
    """Coleta status do repositorio ~/.gemini/config."""
    result: dict[str, Any] = {
        "ok": False,
        "status": "Repo de configuração sem .git",
        "level": "yellow",
        "ahead": 0,
        "behind": 0,
        "dirty": 0,
        "branch": "N/A",
    }

    if not (CONFIG_DIR / ".git").exists():
        return result

    _, branch, _ = boot.run_git(CONFIG_DIR, ["rev-parse", "--abbrev-ref", "HEAD"], timeout=2)
    result["branch"] = branch or "main"

    if do_fetch:
        boot.run_git(CONFIG_DIR, ["fetch", "origin", "main", "--quiet"], timeout=4)

    rc_dirty, dirty_out, _ = boot.run_git(CONFIG_DIR, ["status", "--porcelain"], timeout=2)
    dirty_count = len(dirty_out.splitlines()) if rc_dirty == 0 and dirty_out else 0
    result["dirty"] = dirty_count

    rc_b, behind_str, _ = boot.run_git(
        CONFIG_DIR, ["rev-list", "--count", "HEAD..origin/main"], timeout=2
    )
    rc_a, ahead_str, _ = boot.run_git(
        CONFIG_DIR, ["rev-list", "--count", "origin/main..HEAD"], timeout=2
    )

    behind = int(behind_str) if rc_b == 0 and behind_str.isdigit() else 0
    ahead = int(ahead_str) if rc_a == 0 and ahead_str.isdigit() else 0
    result["behind"] = behind
    result["ahead"] = ahead
    result["ok"] = True

    if behind > 0 and ahead > 0:
        result["status"] = f"Divergente ({ahead} à frente, {behind} atrás de origin/main)"
        result["level"] = "yellow"
    elif behind > 0:
        result["status"] = f"{behind} commit(s) atrás de origin/main"
        result["level"] = "yellow"
    elif ahead > 0:
        result["status"] = f"{ahead} commit(s) local(is) pendente(s) de push"
        result["level"] = "cyan"
    else:
        result["status"] = "Alinhado com origin/main"
        result["level"] = "green"

    return result


def collect_workspace_and_handoff(cwd: Path) -> dict[str, Any]:
    """Inspeciona workspace atual e procura handoff mais relevante."""
    ws = boot.inspect_workspace(cwd)
    repo_root = ws.get("repo_root")
    handoff_path = boot.find_handoff(cwd, repo_root if isinstance(repo_root, Path) else None)

    # Fallback para o handoff global em ~/.context/handoff.md
    if not handoff_path:
        home_handoff = Path.home() / ".context" / "handoff.md"
        if home_handoff.is_file():
            handoff_path = home_handoff

    handoff_data = None
    if handoff_path:
        try:
            parsed = boot.parse_handoff(handoff_path)
            handoff_data = {
                "path": str(parsed["path"]),
                "data_hora": parsed["data_hora"],
                "branch": parsed["branch"],
                "blockers": parsed["blockers"],
                "next_steps": parsed["next_steps"],
            }
        except Exception:
            handoff_data = None

    return {
        "cwd": str(ws["cwd"]),
        "is_git": bool(ws["is_git"]),
        "branch": ws.get("branch"),
        "commit": ws.get("commit"),
        "modified_count": int(ws.get("modified_count") or 0),
        "handoff": handoff_data,
    }


def collect_osis_summary(timeout_sec: int = 3) -> dict[str, Any]:
    """Consulta OSIs e horas na intranet com fallback limpo se offline."""
    summary: dict[str, Any] = {
        "available": False,
        "reason": "",
        "user": "",
        "today_hours": 0.0,
        "week_hours": 0.0,
        "week_target": 42.5,
        "pending_days": [],
        "pending_hours": 0.0,
        "top_activities": [],
    }

    if not (OSIS_SCRIPTS_DIR / "osis_tracker.py").is_file():
        summary["reason"] = "Script osis_tracker.py não encontrado"
        return summary

    sys.path.insert(0, str(OSIS_SCRIPTS_DIR))
    try:
        import osis_tracker  # type: ignore
    except Exception as exc:
        summary["reason"] = f"Erro ao importar osis_tracker: {exc}"
        return summary

    env = osis_tracker.load_env()
    url = env.get("OSIS_URL")
    user = env.get("OSIS_USER")
    password = env.get("OSIS_PASS")
    if not (url and user and password):
        summary["reason"] = "Credenciais OSIS não configuradas (.env)"
        return summary

    summary["user"] = user

    # Aplica timeout curto no socket para nao travar o painel fora da intranet
    import socket

    old_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(timeout_sec)
    try:
        client = osis_tracker.OsisClient(url, user, password)
        client.login()
        activities = client.get_all_user_activities()
    except Exception:
        summary["reason"] = "Fora da intranet ou servidor OSIS inacessível"
        return summary
    finally:
        socket.setdefaulttimeout(old_timeout)

    today = date.today()
    month_prefix = today.strftime("%Y-%m")
    today_iso = today.strftime("%Y-%m-%d")

    daily_totals: dict[str, float] = {}
    for act in activities:
        for log in act.get("daily_logs", []):
            d_str = str(log.get("data", ""))
            hrs = float(log.get("horas", 0.0) or 0.0)
            if d_str:
                daily_totals[d_str] = daily_totals.get(d_str, 0.0) + hrs

    # Semana vigente (segunda a sexta)
    start_of_week = today - timedelta(days=today.weekday())
    week_hours = 0.0
    for i in range(7):
        d = start_of_week + timedelta(days=i)
        week_hours += daily_totals.get(d.strftime("%Y-%m-%d"), 0.0)

    # Dias uteis anteriores no mes com deficit (< 8.5h)
    std_daily = float(getattr(osis_tracker, "STANDARD_DAILY_HOURS", 8.5))
    pending_days: list[dict[str, Any]] = []
    pending_hours = 0.0

    cursor = date(today.year, today.month, 1)
    while cursor < today:
        if cursor.weekday() < 5:  # seg-sex
            iso = cursor.strftime("%Y-%m-%d")
            logged = daily_totals.get(iso, 0.0)
            if logged < std_daily - 0.01:
                deficit = round(std_daily - logged, 2)
                pending_days.append(
                    {
                        "date": cursor.strftime("%d/%m"),
                        "logged": round(logged, 2),
                        "deficit": deficit,
                    }
                )
                pending_hours += deficit
        cursor += timedelta(days=1)

    # Top 3 atividades com maior saldo disponivel
    open_acts = [a for a in activities if float(a.get("balance", 0.0) or 0.0) > 0]
    open_acts.sort(key=lambda x: float(x.get("balance", 0.0) or 0.0), reverse=True)
    top_acts = [
        {
            "id": a.get("id"),
            "name": a.get("name", "N/A"),
            "osi": str(a.get("osi_title", "")).split(" - ")[0],
            "balance": round(float(a.get("balance", 0.0) or 0.0), 1),
            "spent": round(float(a.get("spent", 0.0) or 0.0), 1),
            "designated": round(float(a.get("designated", 0.0) or 0.0), 1),
        }
        for a in open_acts[:3]
    ]

    summary["available"] = True
    summary["today_hours"] = round(daily_totals.get(today_iso, 0.0), 1)
    summary["week_hours"] = round(week_hours, 1)
    summary["pending_days"] = pending_days
    summary["pending_hours"] = round(pending_hours, 1)
    summary["top_activities"] = top_acts
    summary["month_prefix"] = month_prefix
    return summary


def render_rich(
    now: datetime,
    brain: dict[str, Any],
    ws: dict[str, Any],
    osis: dict[str, Any] | None,
    elapsed_ms: int,
) -> None:
    console = Console()
    dia_sem = DIAS_SEMANA_PT[now.weekday()][:3]
    data_fmt = f"{dia_sem}, {now.day:02d}/{now.month:02d} • {now.strftime('%H:%M')}"

    header = Text()
    header.append("G", style="bold red")
    header.append("U", style="bold yellow")
    header.append("R", style="bold green")
    header.append("I ", style="bold red")
    header.append("• Painel Matinal", style="bold white")
    header.append(f" | {_greeting(now)}, Kauan | ", style="green")
    header.append(data_fmt, style="dim")
    header.append(f" ({elapsed_ms} ms)", style="dim")

    console.print(Panel(header, border_style="bright_white", box=box.DOUBLE, padding=(0, 1)))

    # --- Card Esquerdo: Cerebro + Workspace ---
    env_lines: list[str] = []
    b_color = brain["level"]
    env_lines.append(
        f"[{b_color}]●[/{b_color}] [bold]Cérebro:[/bold] {brain['status']} [dim]({brain['branch']})[/dim]"
    )
    if brain["dirty"] > 0:
        env_lines.append(
            f"  [yellow]↳ {brain['dirty']} alteração(ões) pendente(s) em ~/.gemini/config[/yellow]"
        )

    cwd_str = ws["cwd"]
    if ws["is_git"]:
        mod = ws["modified_count"]
        mod_txt = f"[yellow]{mod} pendente(s)[/yellow]" if mod > 0 else "[green]limpo[/green]"
        env_lines.append(
            f"[green]●[/green] [bold]Workspace:[/bold] {cwd_str}\n"
            f"  [dim]branch:[/dim] [cyan]{ws['branch']}[/cyan]  |  {mod_txt}"
        )
    else:
        env_lines.append(f"[dim]○[/dim] [bold]Workspace:[/bold] {cwd_str} [dim](sem Git)[/dim]")

    p_env = Panel(
        "\n".join(env_lines),
        title="[bold cyan]Ambiente & Sync[/bold cyan]",
        border_style="cyan",
        box=box.ROUNDED,
        padding=(0, 1),
    )

    # --- Card Direito: Handoff ---
    handoff = ws.get("handoff")
    h_lines: list[str] = []
    if handoff:
        dt = handoff.get("data_hora") or "sem data"
        h_lines.append(f"[green]●[/green] [bold]Último registro:[/bold] [dim]{dt}[/dim]")
        blockers = handoff.get("blockers") or []
        if blockers:
            for b in blockers:
                h_lines.append(f"  [yellow][!] {b}[/yellow]")
        else:
            h_lines.append("  [dim]Sem bloqueios registrados[/dim]")
        next_steps = handoff.get("next_steps") or []
        if next_steps:
            h_lines.append("")
            h_lines.append("[bold cyan]Próximo passo imediato:[/bold cyan]")
            for step in next_steps:
                h_lines.append(f"  [cyan]→[/cyan] {step}")
    else:
        h_lines.append("[dim]Nenhum .context/handoff.md encontrado.[/dim]")

    p_handoff = Panel(
        "\n".join(h_lines),
        title="[bold cyan]Passagem de Turno (Handoff)[/bold cyan]",
        border_style="cyan",
        box=box.ROUNDED,
        padding=(0, 1),
    )

    if console.width >= 100:
        grid = Table.grid(expand=True, padding=(0, 1))
        grid.add_column(ratio=1)
        grid.add_column(ratio=1)
        grid.add_row(p_env, p_handoff)
        console.print(grid)
    else:
        console.print(p_env)
        console.print(p_handoff)

    # --- Bloco Inferior: Horas e OSIs ---
    if osis is None:
        console.print(
            Panel(
                "[dim]Consulta OSIS ignorada (--no-osis). Use [bold]guri-horas[/bold] quando precisar.[/dim]",
                title="[bold cyan]Horas & OSIs[/bold cyan]",
                border_style="dim",
                box=box.ROUNDED,
                padding=(0, 1),
            )
        )
        return

    if not osis["available"]:
        console.print(
            Panel(
                f"[yellow]○[/yellow] {osis['reason']}.\n"
                "[dim]Quando estiver na rede da empresa, rode [bold]guri-hoje[/bold] ou [bold]guri-horas --tui[/bold].[/dim]",
                title="[bold cyan]Horas & OSIs[/bold cyan]",
                border_style="yellow",
                box=box.ROUNDED,
                padding=(0, 1),
            )
        )
        return

    wk_h = osis["week_hours"]
    wk_t = osis["week_target"]
    wk_bar = _progress_bar(wk_h, wk_t, width=16)
    wk_color = "green" if wk_h >= wk_t else ("cyan" if wk_h > 0 else "yellow")

    today_h = osis["today_hours"]
    today_badge = (
        f"[green]{today_h:.1f}h lançadas[/green]"
        if today_h >= 8.5
        else (f"[cyan]{today_h:.1f}h parciais[/cyan]" if today_h > 0 else "[dim]em aberto[/dim]")
    )

    pending_days = osis["pending_days"]
    if pending_days:
        dias_lista = ", ".join(f"{d['date']} (-{d['deficit']:.1f}h)" for d in pending_days[:6])
        if len(pending_days) > 6:
            dias_lista += f" +{len(pending_days) - 6}"
        pend_txt = (
            f"[bold yellow]{len(pending_days)} dia(s) pendente(s) no mês "
            f"({osis['pending_hours']:.1f}h):[/bold yellow] {dias_lista}"
        )
    else:
        pend_txt = "[bold green]Nenhum dia anterior pendente no mês.[/bold green]"

    osis_lines = [
        f"[bold]Semana atual:[/bold] [{wk_color}]{wk_bar}[/{wk_color}] "
        f"[bold]{wk_h:.1f}h[/bold] / {wk_t:.1f}h   |   [bold]Hoje:[/bold] {today_badge}",
        f"[bold]Auditoria mês:[/bold] {pend_txt}",
    ]

    top_acts = osis.get("top_activities") or []
    if top_acts:
        osis_lines.append("")
        t = Table(
            box=box.SIMPLE_HEAD,
            show_edge=False,
            pad_edge=False,
            header_style="bold dim",
            expand=True,
        )
        t.add_column("ID", style="yellow", width=7, no_wrap=True)
        t.add_column("OSI / Atividade (maior saldo)", ratio=3)
        t.add_column("Uso", width=18, no_wrap=True)
        t.add_column("Saldo", justify="right", width=9, no_wrap=True)
        for a in top_acts:
            bar = _progress_bar(a["spent"], a["designated"], width=8)
            t.add_row(
                str(a["id"]),
                f"[white]{a['name']}[/white] [cyan]({a['osi']})[/cyan]",
                f"[green]{bar}[/green] {a['spent']:.0f}/{a['designated']:.0f}h",
                f"[bold green]{a['balance']:.1f}h[/bold green]",
            )

        from rich.console import Group

        body = Group(
            Text.from_markup("\n".join(osis_lines)),
            t,
            Text.from_markup("[dim]Atalho: [bold]guri-horas --tui[/bold] para lançar horas.[/dim]"),
        )
    else:
        osis_lines.append("[dim]Atalho: [bold]guri-horas --tui[/bold] para lançar horas.[/dim]")
        body = "\n".join(osis_lines)

    console.print(
        Panel(
            body,
            title="[bold cyan]Horas & OSIs (Intranet)[/bold cyan]",
            border_style="yellow" if pending_days else "green",
            box=box.ROUNDED,
            padding=(0, 1),
        )
    )


def render_plain(
    now: datetime,
    brain: dict[str, Any],
    ws: dict[str, Any],
    osis: dict[str, Any] | None,
    elapsed_ms: int,
) -> None:
    print(f"=== GURI • Painel Matinal | {_greeting(now)}, Kauan ({now.strftime('%d/%m/%Y %H:%M')}) [{elapsed_ms}ms] ===")
    print(f"[Cerebro]   {brain['status']} (dirty={brain['dirty']})")
    print(f"[Workspace] {ws['cwd']} (branch={ws['branch']}, pendentes={ws['modified_count']})")
    handoff = ws.get("handoff")
    if handoff:
        print(f"[Handoff]   {handoff.get('data_hora')}")
        for step in handoff.get("next_steps") or []:
            print(f"            -> {step}")
    if osis is not None:
        if osis["available"]:
            print(
                f"[OSIS]      Semana: {osis['week_hours']:.1f}/{osis['week_target']:.1f}h | "
                f"Hoje: {osis['today_hours']:.1f}h | Pendencias mes: {len(osis['pending_days'])} dia(s)"
            )
        else:
            print(f"[OSIS]      {osis['reason']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Painel Matinal do Guri (guri-hoje)")
    parser.add_argument("--fetch", action="store_true", help="Faz git fetch em ~/.gemini/config antes de checar")
    parser.add_argument("--no-osis", action="store_true", help="Pula consulta a intranet OSIS")
    parser.add_argument("--osis-timeout", type=int, default=3, help="Timeout em segundos para OSIS (padrao: 3)")
    parser.add_argument("--json", action="store_true", help="Saida em JSON estruturado")
    args = parser.parse_args()

    t0 = time.perf_counter()
    now = datetime.now()
    cwd = Path.cwd()

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        fut_brain = pool.submit(collect_brain_status, args.fetch)
        fut_ws = pool.submit(collect_workspace_and_handoff, cwd)
        fut_osis = None if args.no_osis else pool.submit(collect_osis_summary, args.osis_timeout)

        brain = fut_brain.result()
        ws = fut_ws.result()
        osis = fut_osis.result() if fut_osis is not None else None

    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    if args.json:
        payload = {
            "timestamp": now.isoformat(timespec="seconds"),
            "elapsed_ms": elapsed_ms,
            "brain": brain,
            "workspace": ws,
            "osis": osis,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if HAS_RICH:
        render_rich(now, brain, ws, osis, elapsed_ms)
    else:
        render_plain(now, brain, ws, osis, elapsed_ms)

    return 0


if __name__ == "__main__":
    sys.exit(main())
