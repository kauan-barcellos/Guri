from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .models import Exhibit, Pass2JudgeOutput, RawMessage, Session


@dataclass
class ValidationResult:
    valid_exhibits: list[Exhibit]
    warnings: list[str]
    rejected_count: int


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _quote_matches_source(quote: str, source_text: str, min_ratio: float = 0.78) -> bool:
    q = _normalize(quote)
    s = _normalize(source_text)
    if not q or not s:
        return False
    if q in s:
        return True
    ratio = SequenceMatcher(None, q, s).ratio()
    return ratio >= min_ratio


def validate_judge_output(
    judge_output: Pass2JudgeOutput,
    messages: list[RawMessage],
    sessions: list[Session],
) -> ValidationResult:
    msg_by_id = {m.msg_id: m for m in messages}
    turn_text_by_msg_id: dict[int, str] = {}
    valid_session_ids = {s.session_id for s in sessions}

    for sess in sessions:
        for turn in sess.turns:
            for mid in turn.msg_ids:
                turn_text_by_msg_id[mid] = turn.text

    valid_exhibits: list[Exhibit] = []
    warnings: list[str] = []
    rejected = 0

    for ex in judge_output.exhibits:
        if ex.msg_id not in msg_by_id:
            warnings.append(f"[{ex.exhibit_id}] Rejeitado: msg_id {ex.msg_id} nao existe no chat.")
            rejected += 1
            continue

        source_msg_text = msg_by_id[ex.msg_id].text
        source_turn_text = turn_text_by_msg_id.get(ex.msg_id, source_msg_text)
        if not (
            _quote_matches_source(ex.quote_exact, source_msg_text)
            or _quote_matches_source(ex.quote_exact, source_turn_text)
        ):
            warnings.append(
                f"[{ex.exhibit_id}] Rejeitado: citacao literal nao confere com msg_id {ex.msg_id}."
            )
            rejected += 1
            continue

        distinct_valid_sessions = {sid for sid in ex.session_ids if sid in valid_session_ids}
        if len(distinct_valid_sessions) < 2:
            warnings.append(
                f"[{ex.exhibit_id}] Aviso longitudinal: menos de 2 sessoes validas citadas ({ex.session_ids})."
            )

        sim = SequenceMatcher(
            None,
            _normalize(ex.primary_interpretation),
            _normalize(ex.alternative_interpretation),
        ).ratio()
        if sim > 0.85:
            warnings.append(
                f"[{ex.exhibit_id}] Aviso anti-vies: counter-read muito semelhante a interpretacao primaria."
            )

        valid_exhibits.append(ex)

    for role in judge_output.group_roles:
        missing = [mid for mid in role.proof_msg_ids if mid not in msg_by_id]
        if missing:
            warnings.append(
                f"[Role {role.sender}] proof_msg_ids inexistentes removidos da confianca: {missing}."
            )

    return ValidationResult(
        valid_exhibits=valid_exhibits,
        warnings=warnings,
        rejected_count=rejected,
    )
