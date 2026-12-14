from __future__ import annotations

import statistics
from collections import defaultdict

from .models import (
    ChatMetricsDossier,
    ParticipantStats,
    QuartileTrend,
    RawMessage,
    Session,
)


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    k = (len(ordered) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(ordered) - 1)
    if f == c:
        return round(ordered[f], 2)
    return round(ordered[f] + (ordered[c] - ordered[f]) * (k - f), 2)


def _compute_reply_latencies(sessions: list[Session]) -> dict[str, list[float]]:
    """Calcula latencia (em minutos) de resposta entre turnos de remetentes distintos."""
    latencies: dict[str, list[float]] = defaultdict(list)
    for sess in sessions:
        for prev_turn, curr_turn in zip(sess.turns, sess.turns[1:]):
            if curr_turn.sender != prev_turn.sender:
                delta_min = (curr_turn.start_ts - prev_turn.end_ts).total_seconds() / 60.0
                if delta_min >= 0:
                    latencies[curr_turn.sender].append(delta_min)
    return latencies


def _compute_dead_end_received(sessions: list[Session]) -> dict[str, tuple[int, int]]:
    """
    Para cada remetente A, conta quantos turnos de A receberam um 'dead-end'
    (sessao acabou sem resposta de outro participante, ou o proximo turno de outro
    participante foi monossilabico e encerrou a sessao).
    Retorna {sender: (dead_ends, total_turns)}.
    """
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for sess in sessions:
        turns = sess.turns
        for idx, turn in enumerate(turns):
            counts[turn.sender][1] += 1
            if idx == len(turns) - 1:
                is_short_closer = (
                    idx > 0
                    and turns[idx - 1].sender != turn.sender
                    and turn.is_monosyllabic
                )
                if not is_short_closer and (turn.question_count > 0 or len(turns) == 1):
                    counts[turn.sender][0] += 1
            else:
                nxt = turns[idx + 1]
                if nxt.sender != turn.sender and nxt.is_monosyllabic and idx + 1 == len(turns) - 1:
                    counts[turn.sender][0] += 1
    return {sender: (v[0], v[1]) for sender, v in counts.items()}


def compute_metrics_dossier(
    messages: list[RawMessage],
    sessions: list[Session],
) -> ChatMetricsDossier:
    """Computa o dossie estatistico deterministico completo + evolucao Q1->Q4."""
    if not messages or not sessions:
        raise ValueError("Nao ha mensagens ou sessoes suficientes para calcular metricas.")

    all_turns = [t for s in sessions for t in s.turns]
    senders = sorted({t.sender for t in all_turns})

    latencies = _compute_reply_latencies(sessions)
    dead_ends = _compute_dead_end_received(sessions)

    initiations: dict[str, int] = defaultdict(int)
    for s in sessions:
        initiations[s.initiator] += 1

    participants: list[ParticipantStats] = []
    total_sessions = len(sessions)

    for sender in senders:
        s_turns = [t for t in all_turns if t.sender == sender]
        t_count = len(s_turns)
        w_count = sum(t.word_count for t in s_turns)
        q_count = sum(t.question_count for t in s_turns)
        mono_count = sum(1 for t in s_turns if t.is_monosyllabic)
        s_lat = latencies.get(sender, [])
        de_count, de_total = dead_ends.get(sender, (0, t_count))

        participants.append(
            ParticipantStats(
                sender=sender,
                total_turns=t_count,
                total_words=w_count,
                avg_words_per_turn=round(w_count / t_count, 2) if t_count else 0.0,
                initiation_count=initiations[sender],
                initiation_ratio=round(initiations[sender] / total_sessions, 3),
                median_reply_minutes=round(statistics.median(s_lat), 2) if s_lat else None,
                p90_reply_minutes=_percentile(s_lat, 90.0),
                question_rate_per_100_turns=round((q_count / t_count) * 100.0, 1) if t_count else 0.0,
                monosyllabic_rate=round(mono_count / t_count, 3) if t_count else 0.0,
                dead_end_received_rate=round(de_count / de_total, 3) if de_total else 0.0,
            )
        )

    quartile_labels = ("Q1", "Q2", "Q3", "Q4")
    quartile_trends: list[QuartileTrend] = []
    n_sess = len(sessions)
    for q_idx, q_label in enumerate(quartile_labels):
        start_i = (q_idx * n_sess) // 4
        end_i = ((q_idx + 1) * n_sess) // 4
        q_sessions = sessions[start_i:end_i]
        if not q_sessions:
            continue
        q_turns = [t for s in q_sessions for t in s.turns]
        q_lat = _compute_reply_latencies(q_sessions)

        turns_by_sender = {
            s: sum(1 for t in q_turns if t.sender == s) for s in senders
        }
        avg_words_by_sender = {
            s: round(
                sum(t.word_count for t in q_turns if t.sender == s) / max(1, turns_by_sender[s]),
                2,
            )
            for s in senders
        }
        median_reply_by_sender = {
            s: (round(statistics.median(q_lat[s]), 2) if q_lat.get(s) else None)
            for s in senders
        }
        quartile_trends.append(
            QuartileTrend(
                quartile=q_label,
                start_date=q_sessions[0].start_ts.strftime("%Y-%m-%d"),
                end_date=q_sessions[-1].end_ts.strftime("%Y-%m-%d"),
                sessions_count=len(q_sessions),
                turns_by_sender=turns_by_sender,
                avg_words_by_sender=avg_words_by_sender,
                median_reply_minutes_by_sender=median_reply_by_sender,
            )
        )

    return ChatMetricsDossier(
        total_messages=len(messages),
        total_turns=len(all_turns),
        total_sessions=total_sessions,
        date_range=(
            messages[0].timestamp.strftime("%Y-%m-%d"),
            messages[-1].timestamp.strftime("%Y-%m-%d"),
        ),
        participants=participants,
        quartile_trends=quartile_trends,
    )
