from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .models import Session

_PLAN_KEYWORDS = re.compile(
    r"\b(marcar|combinar|sexta|sabado|sábado|domingo|amanha|amanhã|jantar|sair|viagem|vamos|bora|encontrar|horario|horário)\b",
    re.IGNORECASE,
)
_FRICTION_KEYWORDS = re.compile(
    r"\b(desculpa|chatead|sumiu|sumi|esquec|cobrando|estranho|frio|seca|seco|cansad|corrido|sem tempo|tanto faz|deixa pra la|deixa pra lá)\b",
    re.IGNORECASE,
)


@dataclass
class SampledSlice:
    slice_index: int
    total_slices: int
    sessions: list[Session]
    estimated_tokens: int


def estimate_tokens(text: str) -> int:
    """Estimativa conservadora (~4 chars por token em PT/EN)."""
    return max(1, math.ceil(len(text) / 4))


def _session_informativeness_score(session: Session) -> float:
    turns_count = len(session.turns)
    bilateral_bonus = 2.0 if len(session.participants) >= 2 else 0.5
    questions = sum(t.question_count for t in session.turns)
    joined = " ".join(t.text for t in session.turns)
    plan_hits = len(_PLAN_KEYWORDS.findall(joined))
    friction_hits = len(_FRICTION_KEYWORDS.findall(joined))
    return (
        bilateral_bonus * math.log1p(turns_count)
        + 0.6 * questions
        + 1.2 * plan_hits
        + 1.5 * friction_hits
    )


def format_session_transcript(session: Session, slice_label: str | None = None) -> str:
    header_parts = []
    if slice_label:
        header_parts.append(slice_label)
    header_parts.append(session.start_ts.strftime("%Y-%m-%d %H:%M"))
    header_parts.append(f"Sessao #{session.session_id}")
    header_parts.append(f"Iniciada por: {session.initiator}")
    if session.gap_before_hours is not None:
        header_parts.append(f"Pausa anterior: {session.gap_before_hours:.1f}h")

    lines = [f"[{' | '.join(header_parts)}]"]
    for turn in session.turns:
        first_id = turn.msg_ids[0]
        ts_str = turn.start_ts.strftime("%H:%M")
        lines.append(f"[M{first_id}] ({ts_str}) {turn.sender}: {turn.text}")
    return "\n".join(lines)


def even_sample_sessions(
    sessions: list[Session],
    max_tokens: int = 30000,
    num_slices: int = 10,
) -> list[SampledSlice]:
    if not sessions:
        return []

    total_estimated = sum(estimate_tokens(format_session_transcript(s)) for s in sessions)
    effective_slices = min(num_slices, len(sessions))

    t0 = sessions[0].start_ts.timestamp()
    t1 = sessions[-1].end_ts.timestamp()
    span = max(1.0, t1 - t0)

    buckets: list[list[Session]] = [[] for _ in range(effective_slices)]
    for sess in sessions:
        pos = (sess.start_ts.timestamp() - t0) / span
        idx = min(effective_slices - 1, int(pos * effective_slices))
        buckets[idx].append(sess)

    non_empty = [b for b in buckets if b]
    k = len(non_empty)
    if total_estimated <= max_tokens:
        return [
            SampledSlice(
                slice_index=i + 1,
                total_slices=k,
                sessions=bucket,
                estimated_tokens=sum(estimate_tokens(format_session_transcript(s)) for s in bucket),
            )
            for i, bucket in enumerate(non_empty)
        ]

    per_slice_budget = max(800, max_tokens // k)
    sampled: list[SampledSlice] = []

    for i, bucket in enumerate(non_empty):
        ranked = sorted(bucket, key=_session_informativeness_score, reverse=True)
        chosen: list[Session] = []
        used_tokens = 0
        for sess in ranked:
            tok = estimate_tokens(format_session_transcript(sess))
            if chosen and used_tokens + tok > per_slice_budget:
                continue
            chosen.append(sess)
            used_tokens += tok
            if used_tokens >= per_slice_budget:
                break

        chosen.sort(key=lambda s: s.start_ts)
        sampled.append(
            SampledSlice(
                slice_index=i + 1,
                total_slices=k,
                sessions=chosen,
                estimated_tokens=used_tokens,
            )
        )

    return sampled


def render_sampled_transcript(slices: list[SampledSlice]) -> str:
    blocks: list[str] = []
    for sl in slices:
        label = f"FATIA {sl.slice_index}/{sl.total_slices}"
        for sess in sl.sessions:
            blocks.append(format_session_transcript(sess, slice_label=label))
    return "\n\n".join(blocks)
