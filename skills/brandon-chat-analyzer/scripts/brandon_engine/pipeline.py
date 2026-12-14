from __future__ import annotations

import json
import math
import re
from collections import Counter

from .llm_client import LLMClient, MockHeuristicLLM
from .metrics import compute_metrics_dossier
from .models import (
    ChatMetricsDossier,
    Pass1ForensicOutput,
    Pass2JudgeOutput,
    Pass3PersonaReport,
    RawMessage,
    RelationshipContext,
    Session,
)
from .parser import build_sessions_and_turns, parse_whatsapp_file, parse_whatsapp_text
from .rubrics import get_rubric
from .sampler import even_sample_sessions, format_session_transcript, render_sampled_transcript
from .validator import validate_judge_output

PASS1_SYSTEM_PROMPT = """Voce e um analista forense de conversas (Pass 1).
Seu papel e puramente objetivo, neutro e sem humor.
Regras obrigatorias:
1. Ignore ruido isolado (1 unica mensagem curta ou atraso pontual nao e padrao).
2. Liste apenas padroes recorrentes em pelo menos 2 sessoes distintas (session_ids >= 2).
3. Extraia pares de (proposta de plano -> desfecho observado) e episodios de atrito/pausa tensa.
4. Sempre aponte sinais contraditorios que enfraquecam cada padrao.
5. Cite exclusivamente msg_ids reais presentes na transcricao (ex.: [M104] -> 104)."""

PASS2_SYSTEM_PROMPT = """Voce e um juiz comportamental estruturado (Pass 2).
Recebera o dossie estatistico deterministico, os achados do Pass 1 e a rubrica do contexto.
Aplique rigorosamente as 4 travas cognitivas:
1. Trava Longitudinal: cada Exhibit deve apontar >= 2 session_ids distintos.
2. Trava de Evidencias: quote_exact deve ser copia LITERAL de uma mensagem do chat com seu msg_id exato.
3. Trava Anti-Vies (Counter-read): em todo Exhibit, escreva em alternative_interpretation a hipotese benigna mais plausivel para o mesmo fato.
4. Trava de Incerteza: se houver sinais conflitantes, use confidence='ambiguous' em vez de fingir certeza."""

PASS3_SYSTEM_PROMPT = """Voce e a camada de persona 'Brandon' (Pass 3).
Voce recebe um relatorio JA VALIDADO (notas, metricas e exhibits).
Seu papel e APENAS escrever os textos de apresentacao (headline, opening_read, exhibit_commentaries, closing_advice)
em portugues do Brasil, com tom direto, lucido, leve humor acido e zero bajulacao.
PROIBIDO alterar notas, inventar novas citacoes ou contradizer os counter-reads validados."""

PASS3_SCHEMA = {
    "type": "object",
    "properties": {
        "headline": {"type": "string"},
        "opening_read": {"type": "string"},
        "exhibit_commentaries": {
            "type": "object",
            "additionalProperties": {"type": "string"},
        },
        "closing_advice": {"type": "string"},
    },
    "required": ["headline", "opening_read", "exhibit_commentaries", "closing_advice"],
}


class BrandonPipeline:
    """Orquestrador completo do 'cerebro' do What Brandon Thinks."""

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        burst_window_minutes: float = 2.0,
        session_gap_hours: float = 4.0,
        max_sample_tokens: int = 30000,
        num_slices: int = 10,
    ) -> None:
        self.llm_client = llm_client
        self.burst_window_minutes = burst_window_minutes
        self.session_gap_hours = session_gap_hours
        self.max_sample_tokens = max_sample_tokens
        self.num_slices = num_slices
        self.messages: list[RawMessage] = []
        self.sessions: list[Session] = []
        self.metrics: ChatMetricsDossier | None = None
        self.report: Pass3PersonaReport | None = None

    def run_from_file(
        self,
        path: str,
        context: RelationshipContext = "dating",
        sender_aliases: dict[str, str] | None = None,
        use_mock: bool = False,
    ) -> Pass3PersonaReport:
        messages = parse_whatsapp_file(path, sender_aliases=sender_aliases, sanitize=True)
        return self.run_from_messages(messages, context=context, use_mock=use_mock)

    def run_from_text(
        self,
        raw_text: str,
        context: RelationshipContext = "dating",
        sender_aliases: dict[str, str] | None = None,
        use_mock: bool = False,
    ) -> Pass3PersonaReport:
        messages = parse_whatsapp_text(raw_text, sender_aliases=sender_aliases, sanitize=True)
        return self.run_from_messages(messages, context=context, use_mock=use_mock)

    def run_from_messages(
        self,
        messages: list[RawMessage],
        context: RelationshipContext = "dating",
        use_mock: bool = False,
    ) -> Pass3PersonaReport:
        self.messages = messages
        self.sessions = build_sessions_and_turns(
            messages,
            burst_window_minutes=self.burst_window_minutes,
            session_gap_hours=self.session_gap_hours,
        )
        self.metrics = compute_metrics_dossier(self.messages, self.sessions)
        slices = even_sample_sessions(
            self.sessions,
            max_tokens=self.max_sample_tokens,
            num_slices=self.num_slices,
        )
        sampled_transcript = render_sampled_transcript(slices)
        rubric = get_rubric(context)

        client: LLMClient
        if use_mock or self.llm_client is None:
            client = MockHeuristicLLM(self.messages, self.sessions, self.metrics, context)
        else:
            client = self.llm_client

        pass1_user = (
            f"CONTEXTO: {rubric.label}\n"
            f"DOSSIE ESTATISTICO:\n{self.metrics.model_dump_json(indent=2)}\n\n"
            f"TRANSCRICAO AMOSTRADA (FATIAS TEMPORAIS):\n{sampled_transcript}"
        )
        pass1_raw = client.complete_json(
            system_prompt=PASS1_SYSTEM_PROMPT,
            user_prompt=pass1_user,
            schema_name="Pass1ForensicOutput",
            json_schema=Pass1ForensicOutput.model_json_schema(),
            temperature=0.1,
        )
        pass1 = Pass1ForensicOutput.model_validate(pass1_raw)

        pass2_user = (
            f"RUBRICA DO CONTEXTO ({rubric.label}):\n"
            f"- Pesos: {json.dumps(rubric.weights)}\n"
            f"- Sinais foco: {rubric.focus_signals}\n"
            f"- Baseline normal: {rubric.normal_baselines}\n"
            f"- Alertas: {rubric.red_flag_patterns}\n"
            f"- Habilitar group_roles: {rubric.enable_group_roles}\n\n"
            f"DOSSIE ESTATISTICO:\n{self.metrics.model_dump_json(indent=2)}\n\n"
            f"ACHADOS FORENSES (PASS 1):\n{pass1.model_dump_json(indent=2)}\n\n"
            f"TRANSCRICAO AMOSTRADA:\n{sampled_transcript}"
        )
        pass2_raw = client.complete_json(
            system_prompt=PASS2_SYSTEM_PROMPT,
            user_prompt=pass2_user,
            schema_name="Pass2JudgeOutput",
            json_schema=Pass2JudgeOutput.model_json_schema(),
            temperature=0.2,
        )
        pass2 = Pass2JudgeOutput.model_validate(pass2_raw)

        validation = validate_judge_output(pass2, self.messages, self.sessions)
        if validation.valid_exhibits:
            pass2 = pass2.model_copy(update={"exhibits": validation.valid_exhibits})

        pass3_user = (
            f"CONTEXTO: {rubric.label}\n"
            f"RELATORIO VALIDADO (NAO ALTERE NOTAS NEM CITACOES):\n"
            f"{pass2.model_dump_json(indent=2)}\n\n"
            f"RESUMO NUMERICO:\n{self.metrics.model_dump_json(indent=2)}"
        )
        pass3_payload = client.complete_json(
            system_prompt=PASS3_SYSTEM_PROMPT,
            user_prompt=pass3_user,
            schema_name="Pass3PersonaPayload",
            json_schema=PASS3_SCHEMA,
            temperature=0.7,
        )

        self.report = Pass3PersonaReport(
            headline=pass3_payload["headline"],
            opening_read=pass3_payload["opening_read"],
            exhibit_commentaries=pass3_payload.get("exhibit_commentaries", {}),
            closing_advice=pass3_payload["closing_advice"],
            judge_data=pass2,
            metrics=self.metrics,
            validation_warnings=validation.warnings,
        )
        return self.report


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Záàâãéêíóôõúç0-9]{2,}", text.lower())


class AskBrandonEngine:
    """Motor de perguntas de acompanhamento ancorado no relatorio + BM25 sobre sessoes."""

    def __init__(
        self,
        report: Pass3PersonaReport,
        sessions: list[Session],
        llm_client: LLMClient,
    ) -> None:
        self.report = report
        self.sessions = sessions
        self.llm_client = llm_client
        self._docs = [_tokenize(" ".join(t.text for t in s.turns)) for s in sessions]
        self._avgdl = sum(len(d) for d in self._docs) / max(1, len(self._docs))
        self._df: Counter[str] = Counter()
        for doc in self._docs:
            for tok in set(doc):
                self._df[tok] += 1

    def retrieve_sessions(self, query: str, top_k: int = 3) -> list[Session]:
        q_tokens = _tokenize(query)
        if not q_tokens or not self.sessions:
            return self.sessions[-top_k:]

        n_docs = len(self._docs)
        k1, b = 1.5, 0.75
        scored: list[tuple[float, Session]] = []

        for doc, sess in zip(self._docs, self.sessions):
            tf = Counter(doc)
            dl = len(doc)
            score = 0.0
            for tok in q_tokens:
                df = self._df.get(tok, 0)
                if df == 0:
                    continue
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                freq = tf.get(tok, 0)
                score += idf * (freq * (k1 + 1.0)) / (freq + k1 * (1.0 - b + b * dl / max(1.0, self._avgdl)))
            scored.append((score, sess))

        scored.sort(key=lambda item: item[0], reverse=True)
        top = [sess for sc, sess in scored[:top_k] if sc > 0]
        return top if top else self.sessions[-top_k:]

    def ask(self, question: str, top_k: int = 3) -> str:
        relevant = self.retrieve_sessions(question, top_k=top_k)
        snippets = "\n\n".join(format_session_transcript(s) for s in relevant)
        system_prompt = (
            "Voce e Brandon respondendo uma pergunta de acompanhamento sobre um chat ja analisado. "
            "Mantenha coerencia com o relatorio validado, cite msg_ids recuperados quando relevante, "
            "seja direto e deixe claro quando houver ambiguidade."
        )
        user_prompt = (
            f"RELATORIO CONSOLIDADO:\n{self.report.judge_data.model_dump_json(indent=2)}\n\n"
            f"SESSOES RECUPERADAS PARA A PERGUNTA:\n{snippets}\n\n"
            f"PERGUNTA DO USUARIO:\n{question}"
        )
        return self.llm_client.complete_text(system_prompt, user_prompt, temperature=0.5)
