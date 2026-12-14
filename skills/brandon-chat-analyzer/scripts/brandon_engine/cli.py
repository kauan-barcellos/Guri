from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .hybrid import (
    prepare_agent_bundle,
    retrieve_relevant_sessions_text,
    validate_and_build_agent_report,
)
from .llm_client import MockHeuristicLLM, OpenAICompatibleClient
from .models import Pass3PersonaReport, RelationshipContext
from .pipeline import AskBrandonEngine, BrandonPipeline


def _bar(score: float, width: int = 10) -> str:
    filled = max(0, min(width, round((score / 5.0) * width)))
    return "█" * filled + "░" * (width - filled)


def render_report(report: Pass3PersonaReport, console: Console) -> None:
    console.print()
    console.print(
        Panel(
            f"[bold]{report.headline}[/bold]\n\n{report.opening_read}",
            title="BRANDON ENGINE | VEREDITO",
            border_style="cyan",
        )
    )

    m_table = Table(title="Dossie Estatistico Deterministico (Codigo antes do LLM)")
    m_table.add_column("Participante", style="bold")
    m_table.add_column("Turnos", justify="right")
    m_table.add_column("Palavras/Turno", justify="right")
    m_table.add_column("Iniciativa", justify="right")
    m_table.add_column("Latencia Mediana", justify="right")
    m_table.add_column("Perguntas/100t", justify="right")
    m_table.add_column("Dead-End Rec.", justify="right")

    for p in report.metrics.participants:
        lat = f"{p.median_reply_minutes:.1f} min" if p.median_reply_minutes is not None else "n/a"
        m_table.add_row(
            p.sender,
            str(p.total_turns),
            f"{p.avg_words_per_turn:.1f}",
            f"{p.initiation_ratio * 100:.0f}% ({p.initiation_count})",
            lat,
            f"{p.question_rate_per_100_turns:.1f}",
            f"{p.dead_end_received_rate * 100:.0f}%",
        )
    console.print(m_table)

    sc = report.judge_data.scorecard
    s_table = Table(title=f"Scorecard Comportamental (Confianca geral: {report.judge_data.overall_confidence})")
    s_table.add_column("Eixo", style="bold")
    s_table.add_column("Nota", justify="center")
    s_table.add_column("Barra")
    s_table.add_column("Base Metrica + Textual")

    axes = [
        ("Reply Radar", sc.reply_radar),
        ("Repair Reflex", sc.repair_reflex),
        ("Follow-Through", sc.follow_through),
        ("Interest & Reciprocity", sc.interest_and_reciprocity),
    ]
    for name, axis in axes:
        s_table.add_row(
            name,
            f"{axis.score:.1f}/5.0",
            _bar(axis.score),
            f"{axis.metric_basis} {axis.textual_basis}",
        )
    console.print(s_table)

    for ex in report.judge_data.exhibits:
        comment = report.exhibit_commentaries.get(ex.exhibit_id, "")
        body = (
            f"[bold]Citacao Literal [M{ex.msg_id}]:[/bold] \"{ex.quote_exact}\"\n"
            f"[bold]Sessoes:[/bold] {ex.session_ids}  |  [bold]Confianca:[/bold] {ex.confidence}\n\n"
            f"[bold]Leitura Primaria:[/bold] {ex.primary_interpretation}\n"
            f"[bold]Counter-Read (Anti-Vies):[/bold] {ex.alternative_interpretation}"
        )
        if comment:
            body += f"\n\n[italic]Brandon:[/italic] {comment}"
        console.print(Panel(body, title=f"{ex.exhibit_id} | {ex.pattern_title}", border_style="magenta"))

    steps_txt = "\n".join(f"- {s}" for s in report.judge_data.actionable_next_steps)
    console.print(
        Panel(
            f"{report.closing_advice}\n\n[bold]Acoes praticas:[/bold]\n{steps_txt}",
            title="FECHAMENTO & PROXIMOS PASSOS",
            border_style="green",
        )
    )

    if report.validation_warnings:
        warn_txt = "\n".join(f"- {w}" for w in report.validation_warnings)
        console.print(Panel(warn_txt, title="Avisos do Validador de Travas", border_style="yellow"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Brandon Engine - Analisador comportamental de chats")
    parser.add_argument("chat_file", help="Caminho para exportacao .txt do WhatsApp")
    parser.add_argument(
        "--context",
        default="dating",
        choices=["dating", "situationship", "ex", "friends_group", "family", "work"],
        help="Contexto da relacao para calibrar rubrica",
    )
    parser.add_argument("--mock", action="store_true", help="Executa com motor heuristico offline (sem API key)")
    parser.add_argument("--ask", default=None, help="Pergunta de acompanhamento para o motor Ask Brandon")
    parser.add_argument("--export-json", default=None, help="Salva o relatorio completo em arquivo JSON")
    parser.add_argument(
        "--prepare",
        default=None,
        help="Modo hibrido: gera bundle deterministico (JSON) para o agente executar os 3 passes",
    )
    parser.add_argument(
        "--validate-render",
        default=None,
        help="Modo hibrido: valida citacoes do JSON gerado pelo agente e renderiza o relatorio",
    )
    parser.add_argument(
        "--retrieve",
        default=None,
        help="Modo hibrido (Ask Brandon): recupera Top-K sessoes via BM25 para uma pergunta",
    )
    args = parser.parse_args()

    console = Console()
    context: RelationshipContext = args.context

    if args.prepare:
        bundle = prepare_agent_bundle(args.chat_file, context=context)
        out_path = Path(args.prepare)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
        console.print(
            Panel(
                f"Bundle salvo em: [bold]{out_path}[/bold]\n"
                f"Mensagens: {bundle['metrics']['total_messages']} | "
                f"Sessoes: {bundle['sampling_info']['total_sessions']} | "
                f"Fatias amostradas: {bundle['sampling_info']['sampled_slices']} "
                f"(~{bundle['sampling_info']['estimated_tokens']} tokens)",
                title="BRANDON ENGINE | MODO HIBRIDO (PREPARE)",
                border_style="cyan",
            )
        )
        return

    if args.retrieve:
        snippets = retrieve_relevant_sessions_text(args.chat_file, args.retrieve, top_k=3)
        console.print(Panel(snippets, title=f"BM25 RETRIEVE | {args.retrieve}", border_style="blue"))
        return

    if args.validate_render:
        report = validate_and_build_agent_report(args.chat_file, args.validate_render)
        render_report(report, console)
        if args.export_json:
            Path(args.export_json).write_text(
                json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            console.print(f"[dim]Relatorio JSON salvo em: {args.export_json}[/dim]")
        return

    llm_client = None if args.mock else OpenAICompatibleClient()
    pipeline = BrandonPipeline(llm_client=llm_client)
    report = pipeline.run_from_file(args.chat_file, context=context, use_mock=args.mock)
    render_report(report, console)

    if args.export_json:
        Path(args.export_json).write_text(
            json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        console.print(f"[dim]Relatorio JSON salvo em: {args.export_json}[/dim]")

    if args.ask:
        ask_client = llm_client or MockHeuristicLLM(
            pipeline.messages, pipeline.sessions, report.metrics, context
        )
        ask_engine = AskBrandonEngine(report, pipeline.sessions, ask_client)
        answer = ask_engine.ask(args.ask)
        console.print(Panel(answer, title=f"ASK BRANDON | {args.ask}", border_style="blue"))


if __name__ == "__main__":
    main()
