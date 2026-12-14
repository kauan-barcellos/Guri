from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Any

from .models import (
    AxisScore,
    ChatMetricsDossier,
    Exhibit,
    ForensicPatternCandidate,
    FrictionEpisode,
    GroupRoleAssignment,
    Pass1ForensicOutput,
    Pass2JudgeOutput,
    PlanOutcome,
    RawMessage,
    RelationshipContext,
    Scorecard,
    Session,
)
from .rubrics import get_rubric


class LLMClient(ABC):
    @abstractmethod
    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        json_schema: dict[str, Any],
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.5,
    ) -> str:
        raise NotImplementedError


class OpenAICompatibleClient(LLMClient):
    """Cliente HTTP stdlib compativel com OpenAI, OpenRouter, Gemini OpenAI-compat e Ollama."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 90,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise RuntimeError(
                "Defina OPENROUTER_API_KEY ou OPENAI_API_KEY (ou rode com --mock / modo hibrido --prepare)."
            )
        if base_url:
            self.base_url = base_url.rstrip("/")
        elif os.getenv("BRANDON_API_BASE"):
            self.base_url = os.environ["BRANDON_API_BASE"].rstrip("/")
        elif os.getenv("OPENROUTER_API_KEY") and not os.getenv("OPENAI_API_KEY"):
            self.base_url = "https://openrouter.ai/api/v1"
        else:
            self.base_url = "https://api.openai.com/v1"

        self.model = model or os.getenv("BRANDON_MODEL") or (
            "anthropic/claude-3.5-sonnet"
            if "openrouter" in self.base_url
            else "gpt-4o-mini"
        )
        self.timeout_seconds = timeout_seconds

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/chat/completions"
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Erro HTTP {exc.code} na API LLM: {detail}") from exc

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        json_schema: dict[str, Any],
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"{system_prompt}\n\n"
                        f"Responda EXCLUSIVAMENTE com JSON valido seguindo este schema ({schema_name}):\n"
                        f"{json.dumps(json_schema, ensure_ascii=False)}"
                    ),
                },
                {"role": "user", "content": user_prompt},
            ],
        }
        data = self._post(payload)
        content = data["choices"][0]["message"]["content"]
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.IGNORECASE)
        return json.loads(cleaned)

    def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.5,
    ) -> str:
        payload = {
            "model": self.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = self._post(payload)
        return data["choices"][0]["message"]["content"].strip()


class MockHeuristicLLM(LLMClient):
    """Motor offline deterministico para testes sem API key."""

    def __init__(
        self,
        messages: list[RawMessage],
        sessions: list[Session],
        metrics: ChatMetricsDossier,
        context: RelationshipContext,
    ) -> None:
        self.messages = messages
        self.sessions = sessions
        self.metrics = metrics
        self.context = context

    def _find_messages_matching(self, pattern: str) -> list[tuple[int, RawMessage]]:
        rx = re.compile(pattern, re.IGNORECASE)
        hits: list[tuple[int, RawMessage]] = []
        msg_to_sess = {
            mid: s.session_id
            for s in self.sessions
            for t in s.turns
            for mid in t.msg_ids
        }
        for m in self.messages:
            if rx.search(m.text):
                hits.append((msg_to_sess.get(m.msg_id, 1), m))
        return hits

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        json_schema: dict[str, Any],
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        if schema_name == "Pass1ForensicOutput":
            return self._mock_pass1().model_dump()
        if schema_name == "Pass2JudgeOutput":
            return self._mock_pass2().model_dump()
        if schema_name == "Pass3PersonaPayload":
            return self._mock_pass3()
        raise ValueError(f"Schema nao suportado no MockHeuristicLLM: {schema_name}")

    def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.5,
    ) -> str:
        top = sorted(self.metrics.participants, key=lambda p: p.initiation_ratio, reverse=True)
        lead = top[0].sender
        other = top[-1].sender
        return (
            f"Olhando os trechos recuperados do historico e o placar ja fechado: "
            f"{lead} puxa {top[0].initiation_ratio * 100:.0f}% das conversas, enquanto {other} "
            f"concentra respostas mais curtas nos momentos de combinacao. "
            f"Proponha um plano com dia e horario fechados uma unica vez e observe se ha contraproposta concreta."
        )

    def _mock_pass1(self) -> Pass1ForensicOutput:
        plan_hits = self._find_messages_matching(r"\b(sexta|sabado|sábado|jantar|sair|marcar|combinar|cinema|cafe|café)\b")
        friction_hits = self._find_messages_matching(r"\b(sumiu|sumi|corrido|desculpa|frio|estranho|sem tempo|depois a gente ve|depois a gente vê)\b")
        all_sess_ids = [s.session_id for s in self.sessions]
        fallback_sids = all_sess_ids[:2] if len(all_sess_ids) >= 2 else [1, 1]
        fallback_mids = [self.messages[0].msg_id, self.messages[-1].msg_id]
        top = sorted(self.metrics.participants, key=lambda p: p.initiation_ratio, reverse=True)
        lead, other = top[0], top[-1]

        patterns = [
            ForensicPatternCandidate(
                pattern_name="Assimetria de iniciativa ao longo das sessoes",
                description=(
                    f"{lead.sender} inicia {lead.initiation_ratio * 100:.0f}% das sessoes "
                    f"e mantem media de {lead.avg_words_per_turn:.1f} palavras/turno contra "
                    f"{other.avg_words_per_turn:.1f} de {other.sender}."
                ),
                session_ids=fallback_sids,
                evidence_msg_ids=fallback_mids,
                contradicting_signals=[
                    f"{other.sender} respondeu com engajamento mais alto no inicio do historico (Q1)."
                ],
            )
        ]

        plans = [
            PlanOutcome(
                proposal_msg_id=msg.msg_id,
                proposer=msg.sender,
                proposal_summary=msg.text[:90],
                outcome="vague_stalled",
                evidence_msg_ids=[msg.msg_id],
            )
            for _, msg in plan_hits[:2]
        ]
        frictions = [
            FrictionEpisode(
                session_id=sid,
                trigger_msg_id=msg.msg_id,
                summary=f"Sinal de desalinhamento/atraso na sessao #{sid}.",
                recovery_style="avoidance",
                followup_msg_ids=[msg.msg_id],
            )
            for sid, msg in friction_hits[:2]
        ]
        return Pass1ForensicOutput(patterns=patterns, plans_and_outcomes=plans, friction_episodes=frictions)

    def _mock_pass2(self) -> Pass2JudgeOutput:
        top = sorted(self.metrics.participants, key=lambda p: p.initiation_ratio, reverse=True)
        lead, other = top[0], top[-1]
        rubric = get_rubric(self.context)
        reciprocity_gap = abs(lead.initiation_ratio - other.initiation_ratio)
        reciprocity_score = round(max(1.0, min(5.0, 4.6 - reciprocity_gap * 4.0)), 1)
        dead_end_avg = (lead.dead_end_received_rate + other.dead_end_received_rate) / 2.0
        reply_score = round(max(1.2, min(5.0, 4.8 - dead_end_avg * 5.0)), 1)

        plan_hits = self._find_messages_matching(r"\b(sexta|sabado|sábado|jantar|sair|marcar|combinar|cafe|café)\b")
        friction_hits = self._find_messages_matching(r"\b(sumiu|sumi|corrido|desculpa|estranho|sem tempo|depois a gente ve|depois a gente vê)\b")
        all_sids = [s.session_id for s in self.sessions]
        two_sids = all_sids[:2] if len(all_sids) >= 2 else [1, 1]

        exhibits: list[Exhibit] = []
        if plan_hits:
            _, msg0 = plan_hits[0]
            sids_plan = sorted({sid for sid, _ in plan_hits})
            exhibits.append(
                Exhibit(
                    exhibit_id="EX-1",
                    pattern_title="Convites abertos sem fechamento",
                    session_ids=sids_plan[:3] if len(sids_plan) >= 2 else two_sids,
                    msg_id=msg0.msg_id,
                    quote_exact=msg0.text,
                    primary_interpretation=f"{msg0.sender} tenta converter o papo em encontro concreto, mas a conversa esfria antes de definir horario e local.",
                    alternative_interpretation="A agenda real da semana pode estar instavel, levando a respostas adiadas sem intencao deliberada de evitar o encontro.",
                    confidence="medium",
                )
            )
        if friction_hits:
            _, msg1 = friction_hits[0]
            sids_fric = sorted({sid for sid, _ in friction_hits})
            exhibits.append(
                Exhibit(
                    exhibit_id="EX-2",
                    pattern_title="Justificativas recorrentes de correria e queda de ritmo",
                    session_ids=sids_fric[:3] if len(sids_fric) >= 2 else two_sids,
                    msg_id=msg1.msg_id,
                    quote_exact=msg1.text,
                    primary_interpretation="Quando o ritmo cai, a reparacao fica apenas no pedido rapido de desculpa sem retomada ativa.",
                    alternative_interpretation="Pode ser um pico genuino de sobrecarga no trabalho ou estudos coincidindo com esse trecho.",
                    confidence="ambiguous",
                )
            )
        if not exhibits:
            m0 = self.messages[0]
            exhibits.append(
                Exhibit(
                    exhibit_id="EX-1",
                    pattern_title="Distribuicao de iniciativa",
                    session_ids=two_sids,
                    msg_id=m0.msg_id,
                    quote_exact=m0.text,
                    primary_interpretation=f"{lead.sender} concentra a abertura da maioria das sessoes.",
                    alternative_interpretation="Estilos diferentes de iniciar conversa no WhatsApp podem explicar parte do desequilibrio.",
                    confidence="medium",
                )
            )

        group_roles: list[GroupRoleAssignment] = []
        if rubric.enable_group_roles:
            for p in self.metrics.participants:
                p_msgs = [m.msg_id for m in self.messages if m.sender == p.sender]
                proof = p_msgs[:2] if len(p_msgs) >= 2 else [self.messages[0].msg_id, self.messages[-1].msg_id]
                archetype = "Planner" if p.initiation_ratio >= 0.4 else ("Ghost" if p.monosyllabic_rate > 0.35 else "Diplomat")
                group_roles.append(
                    GroupRoleAssignment(
                        sender=p.sender,
                        archetype=archetype,
                        rationale=f"Inicia {p.initiation_ratio*100:.0f}% das sessoes com media de {p.avg_words_per_turn:.1f} palavras/turno.",
                        proof_msg_ids=proof,
                    )
                )

        scorecard = Scorecard(
            reply_radar=AxisScore(
                score=reply_score,
                metric_basis=f"Dead-end medio de {dead_end_avg*100:.1f}% e latencia mediana de {other.median_reply_minutes} min ({other.sender}).",
                textual_basis="Respostas inicialmente engajadas perderam ganchos de continuacao nas sessoes mais recentes.",
            ),
            repair_reflex=AxisScore(
                score=2.8 if friction_hits else 3.8,
                metric_basis=f"{len(friction_hits)} sinais de atrito/atraso detectados ao longo de {self.metrics.total_sessions} sessoes.",
                textual_basis="Tentativas de reparacao existem, mas costumam encerrar o tema sem propor novo ritmo.",
            ),
            follow_through=AxisScore(
                score=2.2 if plan_hits else 3.5,
                metric_basis=f"{len(plan_hits)} mencoes a planos/encontros identificadas na amostra temporal.",
                textual_basis="Ideias de encontro aparecem no texto com baixa conversao em data e horario confirmados.",
            ),
            interest_and_reciprocity=AxisScore(
                score=reciprocity_score,
                metric_basis=f"Iniciativa: {lead.sender} {lead.initiation_ratio*100:.0f}% vs {other.sender} {other.initiation_ratio*100:.0f}%.",
                textual_basis="O investimento verbal esta concentrado de um lado nas sessoes finais.",
            ),
        )

        return Pass2JudgeOutput(
            verdict_summary=f"No contexto '{rubric.label}', o historico mostra assimetria clara de iniciativa ({lead.sender} puxa {lead.initiation_ratio*100:.0f}% das sessoes).",
            overall_confidence="medium",
            scorecard=scorecard,
            exhibits=exhibits,
            group_roles=group_roles,
            actionable_next_steps=[
                "Troque convites abertos por uma proposta fechada com dia e hora.",
                "Reduza a iniciativa por 1 ciclo de sessao para medir se o outro lado assume o puxao de assunto.",
            ],
        )

    def _mock_pass3(self) -> dict[str, Any]:
        top = sorted(self.metrics.participants, key=lambda p: p.initiation_ratio, reverse=True)
        lead, other = top[0], top[-1]
        return {
            "headline": f"{lead.sender} esta carregando o piano enquanto {other.sender} acena da plateia",
            "opening_read": f"Os numeros nao mentem: {lead.sender} abre {lead.initiation_ratio*100:.0f}% das conversas e escreve em media {lead.avg_words_per_turn:.1f} palavras por turno.",
            "exhibit_commentaries": {
                "EX-1": "Repara no padrao: a vontade aparece na frase, mas o calendario nunca aparece junto.",
                "EX-2": "Rotina corrida acontece com todo mundo; o sinal real e se existe contraproposta depois do pedido de desculpa.",
            },
            "closing_advice": "Manda um convite objetivo com dia e horario: se vier contraproposta concreta, o jogo segue; se vier outro 'vamos vendo', voce ja tem a resposta.",
        }
