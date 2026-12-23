---
name: subagent-orchestrator-jit
description: >-
  Orquestrador dinâmico Just-in-Time (JIT) de subagentes em 3 níveis.
  Use quando a tarefa envolver paralelismo real (2+ frentes), leitura extensa, alto risco ou falha persistente (>2 tentativas).
---

# Subagent Orchestrator JIT

Coordene subagentes sob demanda usando `invoke_subagent` (alinhado com os gatilhos do `AGENTS.md`), mantendo a conversa principal enxuta.

## 1. Classificação em 3 Níveis
* **Nível 1 (Direto):** ajustes pontuais, dúvidas ou comandos simples. Não abra subagente.
* **Nível 2 (Skills Locais):** tarefas moderadas resolvidas com as skills do Guri no turno principal.
* **Nível 3 (Subagente JIT):** acione quando houver ganho real de contexto, paralelismo ou risco:
  1. 2+ frentes independentes (paralelizar).
  2. Leitura ampla (>3 arquivos grandes ou logs extensos -> `research`).
  3. Alto risco ou módulo crítico (segurança, contrato público, mudança grande multi-arquivo -> `test-engineer` / `security-auditor` / `reality-checker`).
  4. Falha persistente (>2 tentativas no mesmo erro -> especialista do domínio em `agents/INDEX.md`).

## 2. Ciclo de Vida
1. Consulte o perfil em `$HOME\.gemini\config\agents\INDEX.md`.
2. Invoque com `invoke_subagent` enviando apenas o contexto necessário (para tarefas críticas, inclua Contexto, Arquivos, Critério de Aceite e Evidência esperada).
3. Consolide apenas o parecer técnico conciso no turno principal.

## 3. Fan-Out / MapReduce
Para varredura concorrente acima de 10 arquivos independentes ou múltiplos repositórios, consulte [subagent-orchestrator-mapreduce](../skill-vault-router/modules/subagent-orchestrator-mapreduce/SKILL.md).

## 4. Gate `reality-checker` (Entregas Críticas)
* Entregas críticas ou grandes passam por `agents/reality-checker.md` (exige prova empírica, escopo travado em correção).
* **Teto de 3 tentativas:** após 3 falhas seguidas no gate, pare e escale ao usuário com histórico, causa raiz provável e opções.
* Em tarefas pequenas ou rascunhos rápidos, siga direto sem gate formal.

## 5. Runbooks Declarativos (`references/runbooks.json`)
Para fluxos recorrentes (`pcb-novo-projeto`, `ensaio-catman-relatorio`, `firmware-embarcado`, `auditoria-painel-eletrico`, `nova-skill-ou-modulo-guri`), consulte [runbooks.json](references/runbooks.json).
