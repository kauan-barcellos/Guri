---
name: subagent-orchestrator-jit
description: >-
  Orquestrador dinâmico Just-in-Time (JIT) de subagentes. Analisa a complexidade da solicitação em 3 níveis e convoca
  subagentes especializados sob demanda apenas quando a tarefa for complexa ou crítica, preservando a janela de contexto.
---

# Subagent Orchestrator JIT: Orquestração Dinâmica Just-in-Time

Este guia estabelece o protocolo operacional do agente principal como Engenheiro Coordenador, garantindo que subagentes especializados sejam ativados apenas quando estritamente necessários, mantendo a conversa principal rápida, concisa e econômica em tokens.

---

## 1. O Triângulo de Classificação de Complexidade

Antes de iniciar qualquer execução, analise a solicitação do usuário e enquadre-a em um dos três níveis:

```
[ Solicitação do Usuário ]
            │
            ├─► Nível 1: Baixa Complexidade ──► Execução Direta (Sem subagente)
            │
            ├─► Nível 2: Média Complexidade ──► Execução com Skills Locais
            │
            └─► Nível 3: Alta Complexidade ───► Ativação Dinâmica JIT de Subagente
```

### Nível 1: Baixa Complexidade (Execução Direta)
* **Critérios:** Tarefas pontuais, ajustes em uma única função, consultas conceituais, correções de sintaxe ou comandos simples.
* **Ação:** O agente principal resolve imediatamente no chat principal.
* **Proibição:** Não invocar nenhum subagente.

### Nível 2: Média Complexidade (Execução com Skills Locais)
* **Critérios:** Implementação de novas funcionalidades em até 2 arquivos, escrita de testes convencionais, refatorações moderadas ou criação de commits semânticos.
* **Ação:** O agente principal implementa seguindo as diretrizes das Skills carregadas (`python-testing`, `git-workflow`, `search-first`).

### Nível 3: Alta Complexidade e Criticidade (Ativação Dinâmica JIT Obrigatória)
* **Gatilhos Obrigatórios (basta 1 para exigir `invoke_subagent`, sem absorver tudo no turno principal):**
  1. **Paralelismo Real (2+ frentes independentes):** editar múltiplas skills/módulos ou executar análises sem dependência mútua.
  2. **Volume de Leitura:** ler mais de 3 arquivos grandes, vários repositórios ou centenas de linhas de logs/transcripts.
  3. **Novo Script/Módulo ou Mudança >2 Arquivos:** delegar testes de casos de borda ou revisão adversarial antes de fechar a entrega.
  4. **Imparcialidade ou Alto Risco:** auditoria de segurança, migração com dados reais, banco em produção ou configuração de rede.
  5. **Falha Persistente:** compilação ou teste quebrou mais de 2 vezes seguidas no mesmo problema.

### Tabela Rápida: Gatilho -> Subagente Padrão
| Cenário / Gatilho | Subagente Recomendado |
| :--- | :--- |
| Varredura de codebase, logs extensos ou pesquisa multi-arquivo | `research` |
| Testes unitários, casos de borda e validação de novo script/módulo | `test-engineer` |
| Decomposição de arquitetura ou plano complexo | `planner-architect` |
| Auditoria de segurança, segredos ou OWASP | `security-auditor` / `network-security` |
| Firmware embarcado (ESP32, STM32, Arduino, LabJack/Lua) | `esp32-specialist`, `stm32-specialist`, `arduino-specialist`, `embedded-firmware` |
| Backend, Frontend, Dados, Infra ou Migração | `api-specialist`, `frontend-specialist`, `data-engineer`, `devops-engineer`, `migration-specialist` |
| Gate final de prontidão, auditoria cética baseada em evidência | `reality-checker` |
| Revisão adversarial geral, governança Guri ou tarefas paralelas de escrita | `self` |

---

## 2. Protocolo de Ciclo de Vida JIT

Quando uma tarefa é classificada como **Nível 3**, o orquestrador executa o seguinte fluxo:

```
1. Localizar Perfil no Catálogo
   (C:\Users\kauam.barcellos\.gemini\config\agents\<agente>.md)
              │
              ▼
2. Validar se Agente já está Registrado
   (Se não estiver, registrar dinamicamente com define_subagent)
              │
              ▼
3. Invocar Subagente com Prompt Delimitado
   (invoke_subagent com dados objetivos e isolamento de escopo)
              │
              ▼
4. Receber Relatório Sintetizado
   (Apenas o parecer técnico conciso entra no contexto principal)
              │
              ▼
5. Liberar Recursos
   (Encerrar o subagente após a entrega para liberar workspaces)
```

---

## 3. Catálogo de Perfis Especializados em Disco

Os perfis de agentes ficam armazenados em `C:\Users\kauam.barcellos\.gemini\config\agents\`. 
O orquestrador consulta o catálogo sob demanda, garantindo custo zero de tokens no cabeçalho durante tarefas rotineiras.

---

## 4. Checklist do Orquestrador

* [ ] Classifiquei o nível de complexidade antes de agir.
* [ ] Se for Nível 1 ou 2, executei diretamente sem abrir subagentes.
* [ ] Se for Nível 3, selecionei o perfil estritamente adequado para a tarefa.
* [ ] O prompt enviado ao subagente contém apenas o contexto necessário (arquivos específicos, logs ou diffs).
* [ ] O parecer final retornado ao usuário é limpo, direto e sem poluição de logs intermediários.


---

## 5. Integração com Fan-Out e MapReduce
Quando a tarefa de Nível 3 envolver varredura massiva de mais de 10 arquivos independentes ou auditoria concorrente de múltiplos repositórios, o orquestrador JIT convoca o padrão [subagent-orchestrator-mapreduce](file:///C:/Users/kauam.barcellos/.gemini/config/skills/subagent-orchestrator-mapreduce/SKILL.md) para processamento distribuído.
---

## 6. Contrato de Handoff entre Subagentes e Teto de 3 Voltas

Toda invocacao Nível 3 via `invoke_subagent` deve enviar um prompt delimitado com 4 blocos obrigatorios:
1. **Contexto:** estado atual e objetivo da sub-tarefa.
2. **Arquivos:** caminhos absolutos exatos que o subagente deve ler ou alterar.
3. **Criterio de Aceite:** condicoes verificaveis que definem pronto.
4. **Evidencia Obrigatoria:** prova que precisa voltar no parecer (saida de teste, comando, diff ou tabela auditada).

### Regras do Ciclo de Revisao (`Builder <-> Reality Checker`)
* **Gate cético:** entregas criticas ou multi-arquivo passam pelo perfil `reality-checker` (`agents/reality-checker.md`), que parte de `NEEDS WORK` e exige prova empirica.
* **Escopo travado em correcao:** quando o gate emitir `FAIL`, o ciclo de correcao edita apenas os defeitos apontados, proibindo adicionar novas funcionalidades.
* **Teto rigido de 3 tentativas:** se a mesma tarefa falhar 3 vezes no gate, interromper o loop e entregar um **Relatorio de Escalacao** ao usuario (historico das 3 tentativas, causa raiz provavel e opcoes de decisao).

---

## 7. Runbooks Declarativos (`references/runbooks.json`)

Para fluxos recorrentes de engenharia, consulte [runbooks.json](references/runbooks.json) antes de montar o plano de execucao. Cada runbook define fases, skills locais, subagentes (`always` ou `as_needed`) e o `exit_gate` obrigatorio:

| Runbook ID | Escopo | Gate Final |
| :--- | :--- | :--- |
| `pcb-novo-projeto` | KiCad 10 + JLCPCB (pinout, esquematico, BOM, layout) | `reality-checker` (ERC/DRC 0 erros) |
| `ensaio-catman-relatorio` | Leitura Catman/LabJack, estatisticas, graficos e resumo | `reality-checker` (conferencia numerica) |
| `firmware-embarcado` | ESP32, STM32, Arduino, PlatformIO e LabJack Lua | `test-engineer` + `reality-checker` |
| `auditoria-painel-eletrico` | Analise visual de paineis, QElectroTech e BOM eletrica | `reality-checker` (TAGs e lacunas) |
| `nova-skill-ou-modulo-guri` | Criacao/edicao de skill ou script no repositorio Guri | `test-engineer` + `reality-checker` + `validate_repo.py` |
