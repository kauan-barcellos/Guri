# Guri: Referência Rápida de Comandos e Skills (`commands-quick-ref`)

Folha de cola operacional do repositório `$HOME\.gemini\config`.

---

## 1. Comandos de Manutenção e Governança

```powershell
# Validar sintaxe Python, YAML de skills, anti-drift e Context Health Score (0-100)
python "$HOME\.gemini\config\skills\guri-core\scripts\validate_repo.py"

# Validar estrutura e no-ops de uma skill especifica
python "$HOME\.gemini\config\skills\skill-creator\scripts\validate_skill.py" "$HOME\.gemini\config\skills\<nome>"

# Faxina de temporarios, caches e arquivos orfaos do workspace atual
python "$HOME\.gemini\config\skills\workspace-janitor\scripts\janitor.py" --clean

# Verificar caixa de entrada do Segundo Cerebro
python "$HOME\.gemini\config\skills\segundo-cerebro\scripts\brain_cli.py" inbox

# Gerar passagem de turno (.context/handoff.md)
python "$HOME\.gemini\config\skills\session-handoff\scripts\handoff.py" --generate

# Sincronizacao final do repositorio Guri (commit + push limpo)
"$HOME\.gemini\config\sync.bat"
```

## 2. Ferramentas Locais (`tools/` e `opt.bat`)

```powershell
# Buscar skill sob demanda no acervo externo (~1.700+ skills em SQLite FTS5)
python "$HOME\.gemini\config\tools\skill_router.py" "<palavras-chave>"

# Ler/editar Google Docs e Drive via CLI
python "$HOME\.gemini\config\tools\gdocs.py" --help

# Orquestrar modelagem 3D no FreeCAD (RPC porta 9875 / fallback headless)
python "$HOME\.gemini\config\tools\guri_cad.py" --help

# Suite de economia de tokens (repo_map, log_filter, json_pruner, text_compressor, fact_cache)
"$HOME\.gemini\config\opt.bat" --help

# Leitor universal 100% local (PDF/EPUB/CBZ, imagens/mangas com OCR, sites)
python "$HOME\.gemini\config\skills\leitor-universal\scripts\reader.py" "<arquivo_pasta_ou_url>"
```

## 3. Hooks Ativos (`hooks.json`)

| Hook | Evento | Script | Função |
| :--- | :--- | :--- | :--- |
| `guri-session-start` | `SessionStart` | `skills/guri-core/scripts/session_start.py` | Injeta resumo curto de `.context/handoff.md` e alerta de freshness no início da sessão |
| `guri-stop-snapshot` | `Stop` | `skills/guri-core/scripts/stop_snapshot.py` | Salva `.context/auto_snapshot.md` com debounce (15 min ou >= 3 arquivos) |

## 4. Classificação de Acionamento de Skills

### Automáticas (`Model-invoked`, alinhadas com `AGENTS.md`)
* `ponytail` (toda escrita, refatoração ou revisão de código)
* `skill-creator` (criar, editar ou calibrar qualquer skill)
* `systematic-code-reviewer` (auditoria pré-commit)
* `systematic-debugging` (erros de código, ERC, DRC ou ferramenta)
* `evidence-backed-verification` (checagem empírica antes de declarar pronto)
* `github-repo-manager` + `git-workflow` (inclui higiene pré-commit e bloqueio de segredos/KiCad)
* `seu-tom-de-voz` (textos corporativos e documentos; `humanizer` apenas para inglês)

### Sob Demanda por Domínio (`User-invoked` ou contexto específico)
* **Hardware / CAD:** `kicad10-pcb-designer`, `kicad10-hardware-design`, `kicad-regime-classifier`, `bom-lifecycle-auditor`, `embedded-pinout-planner`, `hardware-adr`, `qelectrotech`, `electrical-panel-analyzer`.
* **Firmware / DAQ:** `embedded-c-cpp-patterns`, `platformio-workflow`, `labjack-lua`, `leitor-catman`, `data-quicklook`, `matplotlib`.
* **Leitura / Mídia / Docs:** `leitor-universal`, `transcricao-audio-whisperx`, `drawio`, `executive-summary`, `tech-doc-writer`, `brandon-chat-analyzer`, `organizador-documentos`, `osis-timesheet-manager`.
* **Pesquisa / Memória / Direito:** `pesquisa-tavily`, `pesquisa-firecrawl`, `pesquisa-brave`, `pesquisa-apify`, `doc-deepdive-scraper`, `github-repo-inspector`, `segundo-cerebro`, `lgpd-audit`, `advogado-especialista`.
