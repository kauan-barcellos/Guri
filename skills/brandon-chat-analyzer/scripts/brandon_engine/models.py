from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator


RelationshipContext = Literal[
    "dating",
    "situationship",
    "ex",
    "friends_group",
    "family",
    "work",
]

ConfidenceLevel = Literal["high", "medium", "ambiguous"]


# ---------------------------------------------------------------------------
# Camada 1: Estruturas de ingestao e segmentacao
# ---------------------------------------------------------------------------

class RawMessage(BaseModel):
    msg_id: int
    timestamp: datetime
    sender: str
    text: str
    is_media: bool = False


class Turn(BaseModel):
    turn_id: int
    session_id: int
    sender: str
    start_ts: datetime
    end_ts: datetime
    msg_ids: list[int]
    text: str
    word_count: int
    question_count: int
    is_monosyllabic: bool


class Session(BaseModel):
    session_id: int
    start_ts: datetime
    end_ts: datetime
    gap_before_hours: float | None = None
    initiator: str
    turns: list[Turn]

    @property
    def total_words(self) -> int:
        return sum(t.word_count for t in self.turns)

    @property
    def participants(self) -> set[str]:
        return {t.sender for t in self.turns}


# ---------------------------------------------------------------------------
# Camada 2: Dossie Estatistico Deterministico
# ---------------------------------------------------------------------------

class ParticipantStats(BaseModel):
    sender: str
    total_turns: int
    total_words: int
    avg_words_per_turn: float
    initiation_count: int
    initiation_ratio: float
    median_reply_minutes: float | None
    p90_reply_minutes: float | None
    question_rate_per_100_turns: float
    monosyllabic_rate: float
    dead_end_received_rate: float


class QuartileTrend(BaseModel):
    quartile: Literal["Q1", "Q2", "Q3", "Q4"]
    start_date: str
    end_date: str
    sessions_count: int
    turns_by_sender: dict[str, int]
    avg_words_by_sender: dict[str, float]
    median_reply_minutes_by_sender: dict[str, float | None]


class ChatMetricsDossier(BaseModel):
    total_messages: int
    total_turns: int
    total_sessions: int
    date_range: tuple[str, str]
    participants: list[ParticipantStats]
    quartile_trends: list[QuartileTrend]


# ---------------------------------------------------------------------------
# Camada 3: Contratos JSON dos 3 Passes (Forense -> Juiz -> Persona)
# ---------------------------------------------------------------------------

class PlanOutcome(BaseModel):
    proposal_msg_id: int
    proposer: str
    proposal_summary: str
    outcome: Literal["executed", "rescheduled", "vague_stalled", "ignored"]
    evidence_msg_ids: list[int] = Field(min_length=1)


class FrictionEpisode(BaseModel):
    session_id: int
    trigger_msg_id: int
    summary: str
    recovery_style: Literal["humor", "warmth", "direct_resolution", "defensiveness", "avoidance", "unresolved"]
    followup_msg_ids: list[int] = Field(min_length=1)


class ForensicPatternCandidate(BaseModel):
    pattern_name: str
    description: str
    session_ids: list[int] = Field(min_length=2)
    evidence_msg_ids: list[int] = Field(min_length=2)
    contradicting_signals: list[str] = Field(default_factory=list)


class Pass1ForensicOutput(BaseModel):
    patterns: list[ForensicPatternCandidate] = Field(min_length=1)
    plans_and_outcomes: list[PlanOutcome] = Field(default_factory=list)
    friction_episodes: list[FrictionEpisode] = Field(default_factory=list)


class AxisScore(BaseModel):
    score: float = Field(ge=0.0, le=5.0)
    metric_basis: str
    textual_basis: str


class Scorecard(BaseModel):
    reply_radar: AxisScore
    repair_reflex: AxisScore
    follow_through: AxisScore
    interest_and_reciprocity: AxisScore


class Exhibit(BaseModel):
    exhibit_id: str
    pattern_title: str
    session_ids: list[int] = Field(min_length=2)
    msg_id: int
    quote_exact: str = Field(min_length=3)
    primary_interpretation: str = Field(min_length=10)
    alternative_interpretation: str = Field(min_length=10)
    confidence: ConfidenceLevel

    @field_validator("alternative_interpretation")
    @classmethod
    def check_counter_read_not_empty(cls, value: str) -> str:
        if len(value.strip()) < 10:
            raise ValueError("Counter-read obrigatorio precisa ter pelo menos 10 caracteres.")
        return value.strip()


class GroupRoleAssignment(BaseModel):
    sender: str
    archetype: str
    rationale: str
    proof_msg_ids: list[int] = Field(min_length=2)


class Pass2JudgeOutput(BaseModel):
    verdict_summary: str
    overall_confidence: ConfidenceLevel
    scorecard: Scorecard
    exhibits: list[Exhibit] = Field(min_length=1)
    group_roles: list[GroupRoleAssignment] = Field(default_factory=list)
    actionable_next_steps: list[str] = Field(min_length=1)


class Pass3PersonaReport(BaseModel):
    headline: str
    opening_read: str
    exhibit_commentaries: dict[str, str]
    closing_advice: str
    # Dados estruturados preservados intactos do Pass 2 (proibido alterar na camada de persona)
    judge_data: Pass2JudgeOutput
    metrics: ChatMetricsDossier
    validation_warnings: list[str] = Field(default_factory=list)
