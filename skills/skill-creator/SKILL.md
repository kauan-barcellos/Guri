---
name: skill-creator
description: >-
  Criador e avaliador empirico de skills do Guri (inspirado em anthropics/skills, obra/superpowers e mattpocock/skills).
  Acionamento automatico obrigatorio sempre que o usuario pedir para criar uma nova skill, transformar
  um fluxo repetitivo em skill, editar/melhorar uma skill existente ou calibrar gatilhos e testes A/B,
  mesmo sem mencionar o nome skill-creator.
---

# Skill Creator (Criacao, Caça a No-Ops e Validacao Empirica)

Padroniza criacao, revisao e teste de skills no Guri, garantindo arquivos enxutos, sem contradicoes e com disparo previsivel.

---

## 1. Camada Certa e Modo de Disparo (Progressive Disclosure)

Antes de criar arquivos, defina:
1. **Camada:**
   * **Skill Core (`~/.gemini/config/skills/<nome>/SKILL.md`):** fluxos recorrentes de alto valor.
   * **Sub-modulo (`~/.gemini/config/skills/<hub>/modules/<nome>.md`):** especializacoes de um dominio ja existente (mantendo boot leve).
   * **Skill de Projeto (`<repo>/.agents/skills/<nome>/SKILL.md`):** regras especificas de um unico repositorio.
2. **Modo de disparo:** defina se a skill e **`Model-invoked`** (dispara pela intencao) ou **`User-invoked`** (so quando chamada explicitamente) e registre em `rules/commands-quick-ref.md`.

---

## 2. Fluxo em 5 Fases

### Fase 1: Entrevista Curta (Maximo 4 Perguntas)
Colete apenas o que faltar do pedido do usuario:
1. **Objetivo:** qual tarefa repetitiva a skill resolve?
2. **Gatilhos:** quais frases acionam e o que **nao** deve acionar?
3. **Entradas e Saidas:** formatos, scripts ou ferramentas envolvidos.
4. **Exemplos reais:** 1 bom resultado ou antipadrao a bloquear.

### Fase 2: Rascunho Enxuto + Caca a No-Ops (`writing-for-agents`)
Use como base o esqueleto oficial em `skills/skill-creator/template/SKILL.md` (crie `scripts/` e `references/` apenas se necessario):
* **Frontmatter YAML obrigatorio:** `name` em kebab-case identico a pasta e `description` com gatilho explicito + caso negativo ("Nao use para...").
* **Alvo de tamanho:** 300 a 1.500 palavras (teto pratico: 2.000 palavras; detalhes longos vao para `references/`).
* **Regra de Caca a No-Ops:** o conserto padrao em qualquer instrucao lida por agente e **deletar**, nao explicar. Remova toda frase que explica o que o modelo ja sabe (ex: recomendacoes genericas sobre qualidade ou estilo) pois gasta contexto sem mudar comportamento.
* **Checagem de Contradicao:** confirme que nenhuma regra nova contradiz `AGENTS.md` ou `ponytail`.

### Fase 3: Validacao Estrutural Automatizada
```powershell
python "$HOME\.gemini\config\skills\skill-creator\scripts\validate_skill.py" "$HOME\.gemini\config\skills\<nome>"
```
Corrija qualquer erro de YAML, sintaxe, travessao, excesso de palavras ou no-op sinalizado antes de testar.

### Fase 4: Teste Empirico A/B e Pressure Testing
Nao declare uma skill pronta sem testar disparo e resistencia:
1. **3 prompts de teste:**
   * **Tipico:** pedido direto que deve acionar a skill.
   * **Borda:** pedido incompleto ou sob restricao extra.
   * **Negativo:** pedido parecido que **nao** deve disparar a skill.
2. **Tabela de Racionalizacoes (apenas para skills de disciplina, ex: testes, seguranca, git):**
   * Simule pressao (pressa, mudanca "pequena demais") e feche brechas para desculpas tipicas ("so dessa vez nao precisa testar", "e so uma linha").
3. **Calibre a `description`:** ajuste os verbos de gatilho se houver falso positivo ou falso negativo.

### Fase 5: Registro e Validacao do Repositorio
1. Se for **Skill Core**, registre o nome em `C:\Users\kauam.barcellos\.gemini\config\AGENTS.md` (mantendo <= 150 linhas) e em `rules/commands-quick-ref.md`.
2. Valide todo o repositorio (incluindo anti-drift e Context Health Score):
```powershell
python "$HOME\.gemini\config\skills\guri-core\scripts\validate_repo.py"
```

---

## 3. Criterio de Pronto
* `validate_skill.py` aprovado com zero erros.
* Zero no-ops obvios e zero contradicoes com `AGENTS.md` / `ponytail`.
* 3 prompts de teste definidos (incluindo 1 caso negativo).
* `AGENTS.md` atualizado (se core) e `validate_repo.py` retornando `STATUS: OK`.
