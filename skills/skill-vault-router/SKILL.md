---
name: skill-vault-router
description: >-
  Roteador sob demanda para módulos internos especializados (skills/skill-vault-router/modules/)
  e para o acervo externo de 1.700+ skills (~/.agents/skills_vault) indexado em SQLite FTS5.
  Use sempre que uma tarefa exigir tecnologia, framework ou dominio fora das 52 skills core do Guri
  (ex: React, Docker, Kubernetes, Terraform, Rust, GeoPandas, MLE, segurança avançada).
---

# Skill Vault Router (Progressive Disclosure Off-Context)

O acervo externo de 1.700+ skills fica fora do autoload em `%USERPROFILE%\.agents\skills_vault`
para proteger o orcamento de contexto do Guri. Use `tools/skill_router.py` para descobrir
apenas os 1 a 3 candidatos relevantes antes de ler qualquer `SKILL.md`.

## Módulos Internos Versionados (`skills/skill-vault-router/modules/`)
Para manter o boot enxuto (52 skills core), 29 skills especializadas ficam versionadas neste repositório em `skills/skill-vault-router/modules/<nome>/SKILL.md` e são lidas sob demanda:
* **Web/Frontend:** `frontend-expert`, `react-expert`, `javascript-pro`, `uiux-designer`
* **Backend/Dados/Infra/Mídia:** `database-migrations`, `docker-patterns`, `hexagonal-architecture`, `mle-workflow`, `geopandas`, `unlimited-svg`
* **Prompting/Orquestração:** `prompt-dspy`, `prompt-fabric`, `prompt-master`, `prompt-promptfoo`, `subagent-orchestrator-mapreduce`, `continuous-learning-v2`
* **Qualidade/Segurança/Git:** `code-reviewer`, `test-master`, `architecture-designer`, `project-architect`, `task-decomposition-and-tracking`, `search-first`, `gateguard`, `agent-shield`, `secret-sanitizer-and-privacy`, `secure-code-guardian`, `shell-safety-and-guardrails`, `github-ops`, `git-worktree-helper`

## Fluxo Obrigatorio (3 passos)

1. **Busca Unificada (Recomendado: Core + Subagentes JIT + Vault em 1 comando):**
   ```powershell
   python "$HOME\.gemini\config\tools\skill_router.py" --all --query "<termos>" --top 3
   ```
   Ou buscas segmentadas:
   ```powershell
   # Apenas Vault externo (1.797+ skills) por area ou termo
   python "$HOME\.gemini\config\tools\skill_router.py" --area <area> --query "<termos>" --top 3
   python "$HOME\.gemini\config\tools\skill_router.py" --query "<termos>" --top 5

   # Apenas Subagentes JIT (consulte agents/INDEX.md para o total ativo)
   python "$HOME\.gemini\config\tools\skill_router.py" --agents --query "<termos>" --top 3

   # Apenas Skills Core do Guri (52 skills)
   python "$HOME\.gemini\config\tools\skill_router.py" --core --query "<termos>" --top 3

   # Listar todas as areas disponiveis (use --all para ver core, agentes e vault)
   python "$HOME\.gemini\config\tools\skill_router.py" --areas --all
   ```

2. **Regra da Skill Primaria Unica:**
   * Avalie os 3 candidatos retornados.
   * Leia (`read_file`) **somente** o `SKILL.md` do melhor candidato e siga suas instrucoes.
   * Descarte os demais candidatos para manter o contexto limpo.

3. **Manutencao do Indice:**
   * Sempre que novas skills forem adicionadas em `~/.agents/skills_vault`, reindexe com:
     ```powershell
     python "$HOME\.gemini\config\tools\skill_router.py" --rebuild
     ```
