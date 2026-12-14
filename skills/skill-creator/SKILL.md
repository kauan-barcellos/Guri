---
name: skill-creator
description: >-
  Criador e avaliador empirico de skills do Guri (inspirado no skill-creator oficial da Anthropic).
  Acionamento automatico obrigatorio sempre que o usuario pedir para criar uma nova skill, transformar
  um fluxo repetitivo em skill, editar/melhorar uma skill existente ou calibrar gatilhos e testes A/B,
  mesmo sem mencionar o nome skill-creator.
---

# Skill Creator (Criacao e Validacao Empirica)

Este fluxo padroniza a criacao, calibracao e teste de novas skills no ecossistema do Guri, evitando skills inchadas, ambiguas ou que nunca disparam.

---

## 1. Quando Usar e Onde Salvar (Progressive Disclosure)

Antes de criar arquivos, defina a camada certa:
1. **Skill Core (`~/.gemini/config/skills/<nome>/SKILL.md`):** fluxos recorrentes de alto valor que precisam estar no indice principal.
2. **Sub-modulo (`~/.gemini/config/skills/<hub>/modules/<nome>.md`):** especializacoes granulares de um dominio ja existente (ex: `lgpd-audit/modules/`), mantendo o boot enxuto.
3. **Skill de Projeto (`<repo>/.agents/skills/<nome>/SKILL.md`):** regras especificas de um unico repositorio.

---

## 2. Fluxo em 5 Fases

### Fase 1: Entrevista Curta (Maximo 4 Perguntas)
Colete apenas o que faltar do pedido do usuario:
1. **Objetivo:** qual tarefa repetitiva a skill resolve?
2. **Gatilhos:** quais frases ou contextos devem acionar a skill (e o que **nao** deve acionar)?
3. **Entradas e Saidas:** quais arquivos, ferramentas ou formatos entram e saem?
4. **Exemplos reais:** 1 ou 2 exemplos de bom resultado (ou antipadrao a evitar).

### Fase 2: Rascunho Enxuto (`SKILL.md`)
Crie a pasta da skill (`SKILL.md` obrigatorio; `scripts/` e `references/` apenas se realmente necessarios):
- **Frontmatter YAML obrigatorio:**
  - `name`: kebab-case identico ao nome da pasta (ex: `relatorio-semanal`).
  - `description`: claro, direto e com gatilhos explicitos de quando usar ("Use sempre que..."). E o unico texto que o sistema le antes de decidir carregar a skill.
- **Corpo do `SKILL.md`:**
  - Alvo: **300 a 1.500 palavras** (teto pratico: 2.500 palavras). Conteudo extenso vai para `references/`.
  - Linguagem imperativa, direta, em pt-BR, respeitando as regras anti-IA do Guri (sem travessao, sem cliches, sem enrolacao).
  - Incluir casos de borda e criterio objetivo de "pronto".

### Fase 3: Validacao Estrutural Automatizada
Rode o validador local antes de testar com prompts:

```powershell
python "$HOME\.gemini\config\skills\skill-creator\scripts\validate_skill.py" "$HOME\.gemini\config\skills\<nome>"
```

Corrija qualquer erro de YAML, tamanho excessivo ou regra de estilo antes de avancar.

### Fase 4: Teste Empirico A/B (Com vs. Sem Skill)
Nao declare uma skill pronta sem testar disparo e qualidade:
1. **Crie 3 prompts de teste realistas:**
   - **Caso 1 (Tipico):** pedido direto que deve acionar a skill.
   - **Caso 2 (Borda):** pedido incompleto, ambiguo ou com restricoes extras.
   - **Caso 3 (Negativo):** pedido parecido que **nao** deve disparar a skill.
2. **Avalie o resultado lado a lado (Baseline vs. Com Skill):**
   - A skill reduziu retrabalho, seguiu o formato esperado e evitou erros do baseline?
   - Se for necessario isolar o teste, use um subagente (`invoke_subagent`) com e sem as instrucoes da skill.
3. **Calibre a `description`:** se houve falso positivo ou falso negativo, refine os verbos de gatilho no YAML e reteste.

### Fase 5: Registro e Validacao do Repositorio
1. Se for **Skill Core**, adicione o nome da skill na categoria correta em `C:\Users\kauam.barcellos\.gemini\config\AGENTS.md` (mantendo o arquivo em <= 150 linhas).
2. Valide todo o repositorio do Guri:

```powershell
python "$HOME\.gemini\config\skills\guri-core\scripts\validate_repo.py"
```

---

## 3. Criterio de Pronto
- `validate_skill.py` aprovado com zero erros.
- 3 prompts de teste definidos e validados (incluindo 1 caso negativo).
- `AGENTS.md` atualizado (se skill core) e `validate_repo.py` retornando `STATUS: OK`.
