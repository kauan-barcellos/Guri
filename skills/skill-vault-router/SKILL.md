---
name: skill-vault-router
description: >-
  Roteador sob demanda para o acervo externo de 1.700+ skills (~/.agents/skills_vault)
  indexado por area em SQLite FTS5. Use sempre que uma tarefa exigir tecnologia,
  framework ou dominio especifico fora das 88 skills core do Guri (ex: Kubernetes,
  Terraform, Rust, SwiftUI, Shopify, n8n, SEO, cloud), filtrando por area e termo
  antes de ler apenas o SKILL.md escolhido.
---

# Skill Vault Router (Progressive Disclosure Off-Context)

O acervo externo de 1.700+ skills fica fora do autoload em `%USERPROFILE%\.agents\skills_vault`
para proteger o orcamento de contexto do Guri. Use `tools/skill_router.py` para descobrir
apenas os 1 a 3 candidatos relevantes antes de ler qualquer `SKILL.md`.

## Fluxo Obrigatorio (3 passos)

1. **Busca Unificada (Recomendado — Core + Subagentes JIT + Vault em 1 comando):**
   ```powershell
   python "$HOME\.gemini\config\tools\skill_router.py" --all --query "<termos>" --top 3
   ```
   Ou buscas segmentadas:
   ```powershell
   # Apenas Vault externo (1.797+ skills) por area ou termo
   python "$HOME\.gemini\config\tools\skill_router.py" --area <area> --query "<termos>" --top 3
   python "$HOME\.gemini\config\tools\skill_router.py" --query "<termos>" --top 5

   # Apenas Subagentes JIT (85 perfis)
   python "$HOME\.gemini\config\tools\skill_router.py" --agents --query "<termos>" --top 3

   # Apenas Skills Core do Guri (88 skills)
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
