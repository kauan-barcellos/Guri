# Governança e Melhoria Contínua do Repositório Guri

Esta diretriz define os padrões permanentes de organização, higiene, orçamento de contexto e validação contínua do repositório **Guri** (`$HOME\.gemini\config`).

---

## 1. Fonte Única de Verdade (Single Source of Truth)
* **`AGENTS.md`** é o briefing global injetado automaticamente em toda sessão.
* **Teto de Orçamento:** manter `AGENTS.md` sempre com **no máximo 150 linhas** para evitar diluição de atenção (*context rot*).
* **Sem Duplicidade:** regras universais moram em `AGENTS.md`; arquivos em `rules/` guardam apenas aprofundamentos por domínio, sem reescrever o que já está no núcleo.

---

## 2. Progressive Disclosure em 3 Camadas (Padrão Agent Skills)
* **Camada 1 (Boot / Autoload):** apenas `skills/<nome>/SKILL.md` com frontmatter YAML enxuto (`name` e `description` objetiva).
* **Camada 2 (Sob Demanda):** corpo completo do `SKILL.md` lido apenas quando o assunto entra em pauta.
* **Camada 3 (Módulos e Referências):** sub-skills granulares de um mesmo domínio ficam em `skills/<hub>/modules/` (ex: `skills/lgpd-audit/modules/`) ou no acervo externo (`~/.agents/skills_vault` via `tools/skill_router.py`), mantendo o boot leve.

---

## 3. Validação Obrigatória Antes de Todo Sync/Push
Antes de commitar ou sincronizar o repositório com o GitHub, executar obrigatoriamente:

```powershell
python "$HOME\.gemini\config\skills\guri-core\scripts\validate_repo.py"
```

Critérios de aprovação (Gate):
1. **0 erros de sintaxe** em todos os scripts `.py` (validados via `ast.parse`, sem gerar `__pycache__`).
2. **100% das skills** em `skills/*/SKILL.md` com frontmatter YAML (`name` e `description`) válido e tamanho sob controle (`<= 2000` palavras ideal).
3. **`AGENTS.md` <= 150 linhas** e **0 alertas anti-drift** (todas as skills listadas e todos os caminhos internos citados existentes no disco).
4. **0 arquivos proibidos** rastreados (`.env`, `__pycache__`, `.pyc`, `.bak`, `.tmp`, `Thumbs.db`).
5. **Context Health Score** exibido (meta: `>= 95/100`).
6. **Hooks ativos (`hooks.json`):** `SessionStart` (`session_start.py`, fail-open) e `Stop` (`stop_snapshot.py`, debounce silencioso).
7. **Decisões fechadas:** registradas em `rules/out-of-scope.md` para evitar reabrir temas já decididos.

---

## 4. Higiene, Segurança e Portabilidade
* **Sem Binários Pesados:** não versionar modelos CAD pesados (`.FCStd`, `.step`, `.stl`), vídeos ou dumps de dados dentro do repo de configuração do agente.
* **Sem Segredos:** credenciais e tokens ficam exclusivamente fora do repositório (variáveis de ambiente ou arquivos protegidos no `.gitignore`).
* **Stack Terminal/TUI:** manter `instalar_guri.ps1` e `skills/guri-core/terminal/guri_terminal.ps1` sincronizados com a stack ativa (`rich`, `textual`, `plotext`, `textual-plotext`, `gum`, `glow`, `starship`, `rg`, `fd`, `bat`, `eza`, `delta`, `gh`, `lazygit`).
* **Shell Headless Limpo:** qualquer integração no `$PROFILE` (Starship, Atuin) deve verificar `$env:TERM -ne "dumb"` para não poluir saídas automatizadas.
