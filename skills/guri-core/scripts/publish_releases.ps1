# =====================================================================
# GURI — Publicacao das Releases historicas (v1.0.0 a v2.0.0) no GitHub
# Requer GitHub CLI autenticado: gh auth login
# =====================================================================
$ErrorActionPreference = "Continue"
$repo = "kauan-barcellos/Guri"

# Verificar autenticacao do gh
gh auth status | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[Erro] Faca login primeiro com: gh auth login" -ForegroundColor Red
    exit 1
}

$existingTags = @(gh release list --repo $repo --limit 50 --json tagName --jq ".[].tagName" 2>$null)

$releases = @(
    @{
        Tag   = "v1.0.0"
        Title = "v1.0.0: Nascimento do Guri, Tom de Voz e Hardware KiCad 10"
        Notes = @"
### Marcos desta versao (17/11/2026)
* Fundacao do assistente **Guri** com regras permanentes de tom de voz direto e filtros anti-IA (`seu-tom-de-voz`).
* Catalogo inicial de engenharia de hardware: KiCad 10, modulos COTS, regras DFM JLCPCB e ADRs.
* Banner vetorial SVG e README estruturado com badges.
* Skills de pesquisa web e analise previa de prompts (DSPy, Fabric, Promptfoo).
"@
        Latest = $false
    },
    @{
        Tag   = "v1.1.0"
        Title = "v1.1.0: Orquestracao JIT, 82 Subagentes, Tokens e Embarcados"
        Notes = @"
### Marcos desta versao (18/11/2026)
* Orquestrador dinamico Just-in-Time (JIT) em 3 niveis de complexidade.
* Catalogo inicial de 82 subagentes especialistas sob demanda (`agents/`).
* Suite dinamica de otimizacao de tokens em 5 frentes (`opt.bat`).
* Ecossistema e diretrizes de firmware embarcado para ESP32, STM32 e Arduino em C/C++.
"@
        Latest = $false
    },
    @{
        Tag   = "v1.2.0"
        Title = "v1.2.0: Gestor de OSIs, Bancada FreeCAD MCP e Instalador Universal"
        Notes = @"
### Marcos desta versao (19/11 a 24/11/2026)
* Adicao do `osis-timesheet-manager` para auditoria diaria/mensal e lancamento de horas na intranet.
* Monitor de telemetria de tokens `guri-stats` e 11 novas skills de bancada, memoria e handoff.
* Integracao ao vivo com FreeCAD MCP (`GuriBridge`), modelagem passo a passo, regras de roscas 3D, TechDraw `CoarseView` e fixadores COTS.
* Instalador universal `instalar_guri.ps1` e rotina automatizada de sync.
"@
        Latest = $false
    },
    @{
        Tag   = "v1.3.0"
        Title = "v1.3.0: Roteador FTS5 (1.797 Skills), Google Workspace, Excel e WhisperX"
        Notes = @"
### Marcos desta versao (02/12 a 07/12/2026)
* `skill-vault-router` com busca SQLite FTS5 bilingue sobre 1.797 skills externas e 85 subagentes.
* Integracao MCP oficial com Google Workspace (Docs, Drive, Sheets, Slides, Forms) e Excel.
* Diretriz de escrita humana + ABNT para documentos corporativos e tecnicos.
* Novas skills `organizador-documentos` (auditoria SHA-256) e `transcricao-audio-whisperx` (transcricao local com diarizacao).
"@
        Latest = $false
    },
    @{
        Tag   = "v1.4.0"
        Title = "v1.4.0: Stack CLI Moderna no Terminal"
        Notes = @"
### Marcos desta versao (07/12/2026)
* Modulo `guri_terminal.ps1` integrado ao PowerShell com tema oficial do Guri.
* Stack completa: Starship, Zoxide, Atuin, fzf, fd, rg, bat (`ver`), delta, lazygit (`lg`), yazi (`y`), eza (`ll`/`la`/`lt`), glow (`ler`), gh, Terminal-Icons e CaskaydiaCove Nerd Font.
"@
        Latest = $false
    },
    @{
        Tag   = "v2.0.0"
        Title = "v2.0.0: Governanca, Progressive Disclosure (44 Core), CI e Stack TUI"
        Notes = @"
### Marcos desta versao (09/12/2026)
* **Fonte Unica de Verdade:** `AGENTS.md` enxuto (86/150 linhas) e `rules/diretrizes-gerais.md` sem duplicidade.
* **Progressive Disclosure (-52% no boot):** reducao de 91 para **44 skills core** no autoload, com 47 modulos versionados sob demanda (`skills/lgpd-audit/modules/` e `skills/skill-vault-router/modules/`).
* **Qualidade Automatizada:** GitHub Actions CI (`validate_repo.py` + Gitleaks) e hook local `pre-commit` via `core.hooksPath`.
* **Visual e TUIs no Terminal:** diretriz visual permanente, `osis_tracker.py` reescrito em `rich`, TUI interativa `guri-horas --tui` em `textual` + `plotext`, `gum` e instalador dedicado `instalar_stack_tui.ps1`.
* **Higiene do Repositorio:** remocao de binarios CAD pesados de exemplo e blindagem do shell contra `TERM=dumb`.
"@
        Latest = $true
    }
)

foreach ($r in $releases) {
    Write-Host "[Guri Release] Publicando $($r.Tag)..." -ForegroundColor Cyan
    $tmpNotes = [System.IO.Path]::GetTempFileName()
    [System.IO.File]::WriteAllText($tmpNotes, $r.Notes, (New-Object System.Text.UTF8Encoding $false))
    try {
        if ($existingTags -contains $r.Tag) {
            Write-Host "  -> $($r.Tag) ja existe, atualizando notas..." -ForegroundColor Yellow
            gh release edit $r.Tag --repo $repo --title $r.Title --notes-file $tmpNotes | Out-Null
        } else {
            $latestFlag = if ($r.Latest) { "--latest" } else { "--latest=false" }
            gh release create $r.Tag --repo $repo --title $r.Title --notes-file $tmpNotes $latestFlag | Out-Null
        }
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao publicar release $($r.Tag)"
        }
        Write-Host "  -> OK: $($r.Tag)" -ForegroundColor Green
    } finally {
        Remove-Item $tmpNotes -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "`n[Guri Release] Todas as 6 releases publicadas com sucesso!" -ForegroundColor Green
