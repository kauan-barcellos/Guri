#Requires -Version 5.1
# Guri Installer - UI enxuta, perfil da maquina e resumo com remediacao

function Format-Elapsed {
    param([TimeSpan]$Span)
    return ("{0:00}:{1:00}" -f [int][Math]::Floor($Span.TotalMinutes), $Span.Seconds)
}

function Write-BannerHeader {
    param([string]$ModeLabel)
    Write-Host ""
    Write-Host "+==============================================================+" -ForegroundColor Cyan
    Write-Host "|              GURI - INSTALADOR MODULAR                       |" -ForegroundColor Cyan
    Write-Host "|                >> A mente que pensa <<                       |" -ForegroundColor Yellow
    Write-Host "+==============================================================+" -ForegroundColor Cyan
    $safeMode = if ($ModeLabel.Length -gt 46) { $ModeLabel.Substring(0, 43) + "..." } else { $ModeLabel }
    Write-Host "|  Modo atual : $($safeMode.PadRight(46)) |" -ForegroundColor White
    Write-Host "|  Fase 1     : Essencial (Git, Python, agy, cerebro, CLI)     |" -ForegroundColor Gray
    Write-Host "|  Fase 2     : Pacotes opcionais (voce escolhe o que quer)    |" -ForegroundColor Gray
    Write-Host "|  Fase 3     : Verificacao final (banner + validate_repo.py)  |" -ForegroundColor Gray
    Write-Host "+==============================================================+" -ForegroundColor Cyan
}

function Show-MachineProfileCard {
    param([Parameter(Mandatory = $true)]$Context)
    $perfil = if ($Context.IsSystem) { "SYSTEM" } elseif ($Context.IsAdmin) { "Admin" } else { "Usuario padrao" }
    $disk = if ($null -ne $Context.FreeGb) { "$($Context.FreeGb) GB livres ($($Context.DriveRoot):)" } else { "n/d" }
    Write-Host "  Perfil : $($Context.UserName)@$($Context.ComputerName) | $perfil | PS $($Context.PsVersion)" -ForegroundColor DarkGray
    Write-Host "  Host   : $disk | Repo commit: $($Context.RepoCommit)" -ForegroundColor DarkGray
}

function Show-PhaseHeader {
    param([string]$Title, [string]$Description)
    Write-Host ""
    Write-Host "----------------------------------------------------------------" -ForegroundColor DarkCyan
    Write-Host "  $Title" -ForegroundColor Cyan
    if ($Description) { Write-Host "  $Description" -ForegroundColor DarkGray }
    Write-Host "----------------------------------------------------------------" -ForegroundColor DarkCyan
}

function Show-Step {
    param([int]$Current, [int]$Total, [string]$Title, [string]$Detail = "")
    $pct = [int][Math]::Round(($Current / [Math]::Max($Total, 1)) * 100)
    $filled = [int][Math]::Round(($Current / [Math]::Max($Total, 1)) * 12)
    $bar = ("#" * $filled) + ("." * (12 - $filled))
    Write-Host ""
    Write-Host ("[{0}/{1}] [{2}] {3,3}%  {4}" -f $Current, $Total, $bar, $pct, $Title) -ForegroundColor Yellow
    if ($Detail) { Write-Host "      -> $Detail" -ForegroundColor DarkGray }
}

function Show-InstallSummary {
    param(
        [Parameter(Mandatory = $true)][array]$Entries,
        [string]$TotalElapsed = "00:00",
        [string[]]$SelectedPacks = @(),
        [string]$UserName = "usuario",
        [string]$TranscriptPath = "",
        [string]$JsonlPath = ""
    )
    Write-Host ""
    Write-Host "+==============================================================+" -ForegroundColor Cyan
    Write-Host ("|  RESUMO DA INSTALACAO  (tempo total: {0})                  |" -f $TotalElapsed) -ForegroundColor Cyan
    Write-Host "+==============================================================+" -ForegroundColor Cyan
    $issues = @()
    foreach ($entry in $Entries) {
        $color = switch ($entry.Status) {
            "OK"    { "Green" }
            "AVISO" { "Yellow" }
            default { "Red" }
        }
        $tag = ("[{0}]" -f $entry.Status).PadRight(7)
        Write-Host -NoNewline "  $tag " -ForegroundColor $color
        Write-Host ("{0,-28} {1}" -f $entry.Item, $entry.Detail) -ForegroundColor White
        if ($entry.Status -ne "OK" -and $entry.PSObject.Properties["Remediation"] -and $entry.Remediation) {
            $issues += $entry
        }
    }
    Write-Host "+==============================================================+" -ForegroundColor Cyan

    if ($issues.Count -gt 0) {
        Write-Host ""
        Write-Host "Acoes recomendadas:" -ForegroundColor Yellow
        foreach ($it in $issues) {
            Write-Host "  * $($it.Item): $($it.Remediation)" -ForegroundColor DarkYellow
        }
    }

    Write-Host ""
    Write-Host "Proximos passos ($UserName):" -ForegroundColor White
    Write-Host "  1. Abra um novo terminal para carregar o PATH e o prompt Starship." -ForegroundColor Yellow
    Write-Host "  2. Digite 'guri' para iniciar ou 'guri-validar' para auditar o repo." -ForegroundColor Cyan
    if ($SelectedPacks -contains "office") {
        Write-Host "  3. Google Workspace: copie credentials.json para $HOME\.gemini\gdocs\credentials.json" -ForegroundColor Gray
    }
    if ($SelectedPacks -contains "transcricao") {
        Write-Host "  4. WhisperX diarizacao: defina `$env:HF_TOKEN na sessao antes de transcrever." -ForegroundColor Gray
    }
    if (Get-Command git -ErrorAction SilentlyContinue) {
        $gitUser = (& git config --global user.name 2>$null)
        $gitEmail = (& git config --global user.email 2>$null)
        if ([string]::IsNullOrWhiteSpace($gitUser) -or [string]::IsNullOrWhiteSpace($gitEmail)) {
            Write-Host "  * Identidade Git pendente (para 'guri-salvar' e 'sync.bat'):" -ForegroundColor Yellow
            Write-Host "    git config --global user.name `"Seu Nome`"" -ForegroundColor DarkGray
            Write-Host "    git config --global user.email `"seu@email.com`"" -ForegroundColor DarkGray
        }
    }
    if ($TranscriptPath) { Write-Host "  * Log texto : $TranscriptPath" -ForegroundColor DarkGray }
    if ($JsonlPath) { Write-Host "  * Log JSONL : $JsonlPath" -ForegroundColor DarkGray }
    Write-Host "  * Adicionar pacotes depois: .\instalar_guri.ps1 -Packs kicad,freecad,docs" -ForegroundColor DarkGray
    Write-Host ""
}
