from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .metrics import compute_metrics_dossier
from .models import (
    Pass2JudgeOutput,
    Pass3PersonaReport,
    RelationshipContext,
)
from .parser import build_sessions_and_turns, parse_whatsapp_file
from .pipeline import AskBrandonEngine
from .rubrics import get_rubric
from .sampler import even_sample_sessions, format_session_transcript, render_sampled_transcript
from .validator import validate_judge_output


def prepare_agent_bundle(
    chat_file: str | Path,
    context: RelationshipContext = "dating",
    max_sample_tokens: int = 30000,
    num_slices: int = 10,
    sender_aliases: dict[str, str] | None = None,
) -> dict[str, Any]:
    messages = parse_whatsapp_file(chat_file, sender_aliases=sender_aliases, sanitize=True)
    sessions = build_sessions_and_turns(messages)
    metrics = compute_metrics_dossier(messages, sessions)
    slices = even_sample_sessions(sessions, max_tokens=max_sample_tokens, num_slices=num_slices)
    transcript = render_sampled_transcript(slices)
    rubric = get_rubric(context)

    return {
        "chat_file": str(Path(chat_file).resolve()),
        "context": context,
        "rubric": asdict(rubric),
        "metrics": metrics.model_dump(mode="json"),
        "sampling_info": {
            "total_sessions": len(sessions),
            "sampled_slices": len(slices),
            "sampled_sessions": sum(len(s.sessions) for s in slices),
            "estimated_tokens": sum(s.estimated_tokens for s in slices),
        },
        "sampled_transcript": transcript,
        "expected_agent_output_schema": {
            "headline": "string",
            "opening_read": "string",
            "exhibit_commentaries": {"EX-1": "string"},
            "closing_advice": "string",
            "judge_data": Pass2JudgeOutput.model_json_schema(),
        },
    }


def validate_and_build_agent_report(
    chat_file: str | Path,
    agent_output_json: str | Path,
    sender_aliases: dict[str, str] | None = None,
) -> Pass3PersonaReport:
    messages = parse_whatsapp_file(chat_file, sender_aliases=sender_aliases, sanitize=True)
    sessions = build_sessions_and_turns(messages)
    metrics = compute_metrics_dossier(messages, sessions)

    raw_payload = json.loads(Path(agent_output_json).read_text(encoding="utf-8"))
    judge = Pass2JudgeOutput.model_validate(raw_payload["judge_data"])

    validation = validate_judge_output(judge, messages, sessions)
    if validation.valid_exhibits:
        judge = judge.model_copy(update={"exhibits": validation.valid_exhibits})

    return Pass3PersonaReport(
        headline=raw_payload["headline"],
        opening_read=raw_payload["opening_read"],
        exhibit_commentaries=raw_payload.get("exhibit_commentaries", {}),
        closing_advice=raw_payload["closing_advice"],
        judge_data=judge,
        metrics=metrics,
        validation_warnings=validation.warnings,
    )


def retrieve_relevant_sessions_text(
    chat_file: str | Path,
    question: str,
    top_k: int = 3,
    sender_aliases: dict[str, str] | None = None,
) -> str:
    messages = parse_whatsapp_file(chat_file, sender_aliases=sender_aliases, sanitize=True)
    sessions = build_sessions_and_turns(messages)
    engine = AskBrandonEngine(report=None, sessions=sessions, llm_client=None)  # type: ignore[arg-type]
    relevant = engine.retrieve_sessions(question, top_k=top_k)
    return "\n\n".join(format_session_transcript(s) for s in relevant)
