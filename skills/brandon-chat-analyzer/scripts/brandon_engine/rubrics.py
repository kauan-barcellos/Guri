from __future__ import annotations

from dataclasses import dataclass
from .models import RelationshipContext


@dataclass(frozen=True)
class ContextRubric:
    context: RelationshipContext
    label: str
    weights: dict[str, float]
    focus_signals: list[str]
    normal_baselines: list[str]
    red_flag_patterns: list[str]
    enable_group_roles: bool = False


RUBRICS: dict[RelationshipContext, ContextRubric] = {
    "dating": ContextRubric(
        context="dating",
        label="Relacionamento / Namoro",
        weights={
            "reply_radar": 0.25,
            "repair_reflex": 0.25,
            "follow_through": 0.25,
            "interest_and_reciprocity": 0.25,
        },
        focus_signals=[
            "Equilibrio de iniciativa apos pausas longas",
            "Conversao de planos verbais em encontros reais",
            "Capacidade de reparar climas tensos sem punicao por silencio",
        ],
        normal_baselines=[
            "Atrasos pontuais em horario comercial sao normais",
            "Oscilacoes isoladas de humor em 1 dia nao configuram padrao",
        ],
        red_flag_patterns=[
            "Calor afetivo aparece apenas quando uma das partes puxa assunto",
            "Convites ficam sistematicamente em aberto sem data/hora",
            "Queda acentuada de investimento entre Q1 e Q4",
        ],
    ),
    "situationship": ContextRubric(
        context="situationship",
        label="Ficante / Relacao Indefinida",
        weights={
            "reply_radar": 0.25,
            "repair_reflex": 0.15,
            "follow_through": 0.30,
            "interest_and_reciprocity": 0.30,
        },
        focus_signals=[
            "Sinais mistos: alto interesse verbal seguido de baixa execucao",
            "Horario das mensagens (ex.: contato apenas de madrugada ou conveniencia)",
            "Reciprocidade de perguntas para manter a conversa viva",
        ],
        normal_baselines=[
            "Frequencia menor que namoro oficial e esperada no inicio",
        ],
        red_flag_patterns=[
            "Breadcrumbing: respostas minimas apenas para manter o vinculo ativo",
            "Cancelamentos recorrentes sem proposta de nova data",
        ],
    ),
    "ex": ContextRubric(
        context="ex",
        label="Ex-parceiro(a)",
        weights={
            "reply_radar": 0.20,
            "repair_reflex": 0.30,
            "follow_through": 0.20,
            "interest_and_reciprocity": 0.30,
        },
        focus_signals=[
            "Limites claros vs. nostalgia ambigua",
            "Reabertura de contato em momentos de carencia",
            "Repeticao de atritos antigos sem mudanca de comportamento",
        ],
        normal_baselines=[
            "Respostas mais curtas e objetivas sao esperadas apos termino",
        ],
        red_flag_patterns=[
            "Ciclo quente-frio apos encontros ou conversas longas",
            "Cobranca emocional sem compromisso pratico",
        ],
    ),
    "friends_group": ContextRubric(
        context="friends_group",
        label="Grupo de Amigos",
        weights={
            "reply_radar": 0.20,
            "repair_reflex": 0.30,
            "follow_through": 0.25,
            "interest_and_reciprocity": 0.25,
        },
        focus_signals=[
            "Papeis recorrentes no grupo (Planner, Diplomat, Ghost, Executor)",
            "Quem segura a organizacao de roles vs. quem so aparece pronto",
            "Como o grupo reage a brincadeiras que passam do ponto",
        ],
        normal_baselines=[
            "Varias mensagens sem resposta direta sao comuns em grupos ativos",
            "Assimetria de volume entre membros mais falantes e observadores e normal",
        ],
        red_flag_patterns=[
            "Um unico membro carrega toda a logistica enquanto o resto ignora",
            "Panelinha ou exclusao recorrente de um participante",
        ],
        enable_group_roles=True,
    ),
    "family": ContextRubric(
        context="family",
        label="Familia",
        weights={
            "reply_radar": 0.15,
            "repair_reflex": 0.35,
            "follow_through": 0.20,
            "interest_and_reciprocity": 0.30,
        },
        focus_signals=[
            "Comunicacao passivo-agressiva vs. direta",
            "Respeito a limites pessoais e reciprocidade de cuidado",
        ],
        normal_baselines=[
            "Mensagens curtas, avisos logisticos e links sao normais",
        ],
        red_flag_patterns=[
            "Culpabilizacao recorrente quando limites sao colocados",
        ],
        enable_group_roles=True,
    ),
    "work": ContextRubric(
        context="work",
        label="Trabalho / Equipe",
        weights={
            "reply_radar": 0.25,
            "repair_reflex": 0.20,
            "follow_through": 0.40,
            "interest_and_reciprocity": 0.15,
        },
        focus_signals=[
            "Clareza de dono e prazo nas combinacoes",
            "Fechamento de pendencias (Follow-Through)",
            "Tom construtivo sob pressao",
        ],
        normal_baselines=[
            "Respostas curtas e objetivas sao sinal de eficiencia, nao frieza",
            "Silencio fora do expediente e saudavel",
        ],
        red_flag_patterns=[
            "Promessas de entrega sem atualizacao posterior",
            "Transferencia recorrente de responsabilidade",
        ],
        enable_group_roles=True,
    ),
}


def get_rubric(context: RelationshipContext) -> ContextRubric:
    return RUBRICS[context]
