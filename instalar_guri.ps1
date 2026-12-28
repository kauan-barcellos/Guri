#Requires -Version 5.1
# =====================================================================
# GURI - Instalador Modular Interativo (Windows PowerShell 5.1+)
# Execucao Direta (Web):
#   irm https://raw.githubusercontent.com/kauan-barcellos/Guri/main/instalar_guri.ps1 | iex
# Execucao Local:
#   .\instalar_guri.ps1                     # essencial + menu de pacotes
#   .\instalar_guri.ps1 -Minimal            # somente o essencial
#   .\instalar_guri.ps1 -All                # essencial + todos os pacotes
#   .\instalar_guri.ps1 -Packs kicad,docs   # essencial + pacotes escolhidos
#   .\instalar_guri.ps1 -Resume             # retoma pulando etapas ja OK
# =====================================================================

[Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSReviewUnusedParameter', 'SkipCliStack', Justification = 'Usado dentro de Invoke-GuriStep -Body.')]
[Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSReviewUnusedParameter', 'AgyInstallerSha256', Justification = 'Usado dentro de Invoke-GuriStep -Body.')]
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$RepoUrl = "https://github.com/kauan-barcellos/Guri.git",
    [string]$ZipUrl = "",
    [string]$Branch = "main",
    [switch]$SkipCliStack,
    [switch]$SkipPreflight,
    [switch]$Resume,
    [string]$AgyInstallerSha256 = "",
    [string[]]$Packs,
    [switch]$All,
    [switch]$Minimal
)

Set-StrictMode -Version Latest
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$script:InstallLog = @()
$script:TotalStart = [System.Diagnostics.Stopwatch]::StartNew()
$script:HasFatalError = $false
$script:LockMutex = $null
$script:Ctx = $null

function _Bootstrap-GuriModules {
    param([string]$ConfigPath, [string]$Url, [string]$ArchiveUrl = "", [string]$Ref = "main")
    $modOrder = @("core.ps1", "ui.ps1", "packages.ps1", "preflight.ps1", "packs.ps1")
    $roots = @()
    if (-not [string]::IsNullOrWhiteSpace($PSScriptRoot)) { $roots += (Join-Path $PSScriptRoot "skills\guri-core\installer") }
    $roots += (Join-Path $ConfigPath "skills\guri-core\installer")

    $modDir = $roots | Where-Object { Test-Path -LiteralPath (Join-Path $_ "core.ps1") } | Select-Object -First 1
    if (-not $modDir) {
        if (-not (Test-Path -LiteralPath $ConfigPath)) { New-Item -ItemType Directory -Path $ConfigPath -Force | Out-Null }
        if (Get-Command git -ErrorAction SilentlyContinue) {
            & git -C $ConfigPath init --quiet
            & git -C $ConfigPath config core.longpaths true 2>$null
            & git -C $ConfigPath remote add origin $Url 2>$null
            & git -C $ConfigPath fetch origin $Ref --quiet
            if ($LASTEXITCODE -ne 0) { throw "Falha ao baixar modulos de $Url (codigo $LASTEXITCODE)." }
            & git -C $ConfigPath checkout -f -B $Ref "origin/$Ref" --quiet
            if ($LASTEXITCODE -ne 0) { throw "Falha ao extrair branch $Ref (codigo $LASTEXITCODE)." }
            $modDir = Join-Path $ConfigPath "skills\guri-core\installer"
        } elseif (-not (Test-Path -LiteralPath (Join-Path $ConfigPath ".git"))) {
            $derivedZip = $ArchiveUrl
            if ([string]::IsNullOrWhiteSpace($derivedZip)) {
                $cleanUrl = $Url.TrimEnd('/') -replace '\.git$', ''
                if ($cleanUrl -match '^https://github\.com/([^/]+/[^/]+)$') {
                    $escRef = (($Ref -split '/') | ForEach-Object { [uri]::EscapeDataString($_) }) -join '/'
                    $derivedZip = "https://github.com/$($Matches[1])/archive/refs/heads/$escRef.zip"
                } else {
                    throw "Git ausente e RepoUrl nao e GitHub padrao. Instale Git (winget install --id Git.Git -e) ou passe -ZipUrl."
                }
            }
            $tmpRoot = $null
            $prevProg = $ProgressPreference
            try {
                $ProgressPreference = 'SilentlyContinue'
                $tmpRoot = Join-Path $env:TEMP ("guri_boot_" + [Guid]::NewGuid().ToString("N"))
                $zipFile = Join-Path $tmpRoot "guri.zip"
                $stageDir = Join-Path $tmpRoot "stage"
                New-Item -ItemType Directory -Path $stageDir -Force | Out-Null
                Invoke-WebRequest -Uri $derivedZip -UseBasicParsing -TimeoutSec 60 -OutFile $zipFile -ErrorAction Stop
                if (-not (Test-Path -LiteralPath $zipFile) -or (Get-Item -LiteralPath $zipFile).Length -lt 1024) {
                    throw "ZIP de bootstrap vazio ou truncado: $derivedZip"
                }
                Add-Type -AssemblyName System.IO.Compression.FileSystem
                $stageFull = ([System.IO.Path]::GetFullPath($stageDir)).TrimEnd('\') + '\'
                $archive = [System.IO.Compression.ZipFile]::OpenRead($zipFile)
                try {
                    foreach ($entry in $archive.Entries) {
                        $norm = $entry.FullName -replace '\\', '/'
                        if (-not $entry.Name -or $norm.EndsWith('/')) { continue }
                        if ($norm -match '^[^/]+/skills/guri-core/installer/([^/]+)$') {
                            $fileName = $Matches[1]
                            $destPath = [System.IO.Path]::GetFullPath((Join-Path $stageDir $fileName))
                            if (-not $destPath.StartsWith($stageFull, [StringComparison]::OrdinalIgnoreCase)) {
                                throw "Entrada ZIP insegura detectada (Zip Slip): $norm"
                            }
                            [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $destPath, $true)
                        }
                    }
                } finally {
                    $archive.Dispose()
                }
                foreach ($m in $modOrder) {
                    $sp = Join-Path $stageDir $m
                    if (-not (Test-Path -LiteralPath $sp)) { throw "Modulo obrigatorio ausente no ZIP: $m" }
                    $tok = $null; $err = $null
                    $null = [System.Management.Automation.Language.Parser]::ParseFile($sp, [ref]$tok, [ref]$err)
                    if ($err -and $err.Count -gt 0) { throw "Erro AST no modulo $m do ZIP: $($err[0].Message)" }
                }
                $modDir = Join-Path $ConfigPath "skills\guri-core\installer"
                if (-not (Test-Path -LiteralPath $modDir)) { New-Item -ItemType Directory -Path $modDir -Force | Out-Null }
                Copy-Item -Path (Join-Path $stageDir "*") -Destination $modDir -Force
            } finally {
                $ProgressPreference = $prevProg
                if ($tmpRoot -and (Test-Path -LiteralPath $tmpRoot)) {
                    Remove-Item -LiteralPath $tmpRoot -Recurse -Force -ErrorAction SilentlyContinue
                }
            }
        } else {
            throw "Git ausente em instalacao existente com .git. Instale: winget install --id Git.Git -e"
        }
    }
    foreach ($m in $modOrder) {
        $mp = Join-Path $modDir $m
        if (-not (Test-Path -LiteralPath $mp)) { throw "Modulo obrigatorio ausente: $mp" }
    }
    return $modDir
}

function Invoke-GuriStep {
    param([string]$Key, [string]$Label, [scriptblock]$Body, [switch]$Critical, [string]$Remediation = "")
    if ($Resume -and $script:Checkpoint.ContainsKey($Key) -and $script:Checkpoint[$Key] -eq "OK") {
        Write-Host "  [SKIP] $Label (ja concluido em execucao anterior)." -ForegroundColor DarkGray
        Add-SummaryEntry -Item $Label -Status "OK" -Detail "retomado (checkpoint)"
        return
    }
    try {
        & $Body
        if (-not $WhatIfPreference) { Save-GuriCheckpoint -LogDir $script:Ctx.LogDir -StepKey $Key -Status "OK" }
    } catch {
        $msg = $_.Exception.Message
        Write-Host "  [FALHA] ${Label}: $msg" -ForegroundColor Red
        Add-SummaryEntry -Item $Label -Status "FALHA" -Detail $msg -Remediation $Remediation
        if (-not $WhatIfPreference) { Save-GuriCheckpoint -LogDir $script:Ctx.LogDir -StepKey $Key -Status "FALHA" }
        if ($Critical) { $script:HasFatalError = $true; throw }
    }
}

try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $homeDir = if ($HOME) { [string]$HOME } else { [Environment]::GetFolderPath("UserProfile") }
    $configPath = Join-Path $homeDir ".gemini\config"
    $script:ModDir = _Bootstrap-GuriModules -ConfigPath $configPath -Url $RepoUrl -ArchiveUrl $ZipUrl -Ref $Branch
    foreach ($m in @("core.ps1", "ui.ps1", "packages.ps1", "preflight.ps1", "packs.ps1")) {
        . (Join-Path $script:ModDir $m)
    }

    $script:Ctx = Get-GuriUserContext -ConfigDir $configPath
    if (-not $WhatIfPreference) {
        $script:LockMutex = Acquire-GuriLock
        if ($null -eq $script:LockMutex) { throw "Outra instancia do instalador do Guri ja esta em execucao nesta maquina." }
    }
    Start-GuriLogging -LogDir $script:Ctx.LogDir -SkipTranscript:$WhatIfPreference
    $script:Checkpoint = if ($Resume) { Get-GuriCheckpoint -LogDir $script:Ctx.LogDir } else { @{} }

    $modeLabel = if ($Minimal) { "Minimal (somente essencial)" }
        elseif ($All) { "Completo (essencial + todos os pacotes)" }
        elseif ($Packs -and $Packs.Count -gt 0) { "Personalizado ($($Packs -join ','))" }
        else { "Interativo (essencial + menu de pacotes)" }

    Write-BannerHeader -ModeLabel $modeLabel
    Show-MachineProfileCard -Context $script:Ctx

    if (-not $SkipPreflight) {
        $pfPacks = if ($Packs) { @($Packs) } else { @() }
        $null = Invoke-GuriPreflight -Context $script:Ctx -SelectedPacks $pfPacks -AllPacks:$All
    }

    Show-PhaseHeader -Title "FASE 1 DE 3  |  Essencial do Guri" -Description "Base obrigatoria adaptada ao usuario $($script:Ctx.UserName)."
    $coreTotal = 6
    $agyBinPath = Join-Path $script:Ctx.LocalAppData "agy\bin"
    $targetBinDir = if (Test-Path -LiteralPath $agyBinPath) { $agyBinPath }
        elseif (Test-Path -LiteralPath (Join-Path $script:Ctx.HomeDir ".gemini\antigravity-cli\bin")) { Join-Path $script:Ctx.HomeDir ".gemini\antigravity-cli\bin" }
        else { Join-Path $script:Ctx.HomeDir "bin" }

    Show-Step -Current 1 -Total $coreTotal -Title "Dependencias base (Git, Python, Antigravity CLI)" -Detail "Confere ou instala as 3 ferramentas basicas do sistema."
    Invoke-GuriStep -Key "core_base" -Label "Essencial: Base" -Critical -Remediation "Instale Git/Python 3.10+ via WinGet e reexecute com -Resume." -Body {
        Ensure-PowerShellExecutionPolicy -DryRun:$WhatIfPreference
        $hasWinget = [bool](Get-Command winget -ErrorAction SilentlyContinue)
        if (-not $hasWinget -and -not $WhatIfPreference) { $hasWinget = Repair-GuriWinget }
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
            if ($hasWinget) { $null = Install-WingetPkg -Id "Git.Git" -Label "Git" -DryRun:$WhatIfPreference }
            if (-not $WhatIfPreference -and -not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Instale o Git (winget install --id Git.Git -e) e execute novamente." }
        }
        if ((Get-Command git -ErrorAction SilentlyContinue) -and $PSCmdlet.ShouldProcess("Git global config", "Definir core.longpaths=true")) {
            & git config --global core.longpaths true 2>$null
        }
        Disable-WindowsStorePythonAliases -DryRun:$WhatIfPreference
        if (-not (Ensure-PythonInPath)) {
            $pyOverride = if ($script:Ctx.IsAdmin) { "/quiet InstallAllUsers=1 PrependPath=1" } else { "/quiet InstallAllUsers=0 PrependPath=1" }
            if ($hasWinget) { $null = Install-WingetPkg -Id "Python.Python.3.12" -Label "Python 3.12" -Override $pyOverride -DryRun:$WhatIfPreference }
            if (-not $WhatIfPreference -and -not (Ensure-PythonInPath)) { throw "Instale o Python 3.10+ (winget install --id Python.Python.3.12 -e --override `"/quiet PrependPath=1`") e execute novamente." }
        }
        $agyInstalled = [bool](Get-Command agy -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath (Join-Path $agyBinPath "agy.exe"))
        if (-not $agyInstalled -and $PSCmdlet.ShouldProcess("Antigravity CLI (agy)", "Baixar, validar AST/SHA256 e instalar")) {
            try {
                $null = Install-VerifiedRemoteScript -Uri "https://antigravity.google/cli/install.ps1" -Label "Antigravity CLI (agy)" -ExpectedSha256 $AgyInstallerSha256
                Update-SessionPath
                $agyInstalled = [bool](Get-Command agy -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath (Join-Path $agyBinPath "agy.exe"))
            } catch { Write-Host "  [AVISO] agy nao instalado: $($_.Exception.Message)" -ForegroundColor Yellow }
        }
        if ($agyInstalled) { Add-SummaryEntry "Essencial: Base" "OK" "Git, Python, agy" }
        else { Add-SummaryEntry "Essencial: Base" "AVISO" "agy pendente" "irm https://antigravity.google/cli/install.ps1 | iex" }
    }

    Show-Step -Current 2 -Total $coreTotal -Title "Cerebro do Guri ($configPath)" -Detail "Sincroniza regras, skills, agentes e hooks."
    Invoke-GuriStep -Key "core_repo" -Label "Essencial: Cerebro Git" -Critical -Remediation "Verifique internet/GitHub e rode com -Resume." -Body {
        if (-not (Test-Path -LiteralPath $configPath) -and $PSCmdlet.ShouldProcess($configPath, "Criar pasta")) { New-Item -ItemType Directory -Path $configPath -Force | Out-Null }
        if ((Get-Command git -ErrorAction SilentlyContinue) -and $PSCmdlet.ShouldProcess($configPath, "Sincronizar repositorio Git do Guri")) {
            $safeDir = ($configPath -replace '\\', '/')
            $existing = @(& git config --global --get-all safe.directory 2>$null)
            if ($existing -notcontains $safeDir) { & git config --global --add safe.directory $safeDir 2>$null }
            $syncRes = Invoke-GitSyncWithRetry -ConfigDir $configPath -RepoUrl $RepoUrl
            if ($syncRes.ExitCode -ne 0) { throw "Falha ao sincronizar $RepoUrl (codigo $($syncRes.ExitCode))." }
            & git -C $configPath config core.hooksPath skills/guri-core/hooks 2>$null
            Add-SummaryEntry "Essencial: Cerebro Git" "OK" "sincronizado ($($syncRes.Elapsed))"
        }
        $cleanComp = ($script:Ctx.ComputerName -replace '[^a-zA-Z0-9-]', '').ToLower()
        $cfgFile = Join-Path $configPath "config.json"
        if ((Test-Path -LiteralPath $cfgFile) -and $PSCmdlet.ShouldProcess($cfgFile, "Proteger hostnames locais")) {
            $cfg = Get-Content -LiteralPath $cfgFile -Raw -Encoding UTF8 | ConvertFrom-Json
            if (-not $cfg.PSObject.Properties["userSettings"] -or -not $cfg.userSettings) { $cfg | Add-Member -MemberType NoteProperty -Name "userSettings" -Value ([PSCustomObject]@{}) -Force }
            $us = $cfg.userSettings
            $h1 = if ($us.PSObject.Properties["remoteControlHostname"] -and $us.remoteControlHostname -like "$cleanComp-*") { $us.remoteControlHostname } else { "$cleanComp-shard" }
            $h2 = if ($us.PSObject.Properties["cliRemoteControlHostname"] -and $us.cliRemoteControlHostname -like "$cleanComp-*") { $us.cliRemoteControlHostname } else { "$cleanComp-cli" }
            $us | Add-Member -MemberType NoteProperty -Name "remoteControlHostname" -Value $h1 -Force
            $us | Add-Member -MemberType NoteProperty -Name "cliRemoteControlHostname" -Value $h2 -Force
            Write-FileAtomic -Path $cfgFile -Content (($cfg | ConvertTo-Json -Depth 10) + "`n") -ValidateJson
            & git -C $configPath update-index --skip-worktree config.json 2>$null
        }
        Sanitize-McpConfig -ConfigDir $configPath -DryRun:$WhatIfPreference
    }

    Show-Step -Current 3 -Total $coreTotal -Title "Atalhos globais (guri e opt)" -Detail "Cria launchers dinamicos para qualquer pasta."
    Invoke-GuriStep -Key "core_launchers" -Label "Essencial: Launchers" -Remediation "Verifique permissao de escrita em $targetBinDir." -Body {
        if ($PSCmdlet.ShouldProcess($targetBinDir, "Criar/atualizar guri.cmd e opt.cmd")) {
            if (-not (Test-Path -LiteralPath $targetBinDir)) { New-Item -ItemType Directory -Path $targetBinDir -Force | Out-Null }
            Add-UserPathEntry -Entry $targetBinDir
            $guriLines = @(
                '@echo off',
                'setlocal EnableDelayedExpansion',
                'if exist "%USERPROFILE%\.gemini\config\.git" (',
                '    git -C "%USERPROFILE%\.gemini\config" fetch origin main --quiet >nul 2>&1',
                '    set "BEHIND=0"',
                '    for /f %%i in (''git -C "%USERPROFILE%\.gemini\config" rev-list --count HEAD..origin/main 2^>nul'') do set "BEHIND=%%i"',
                '    if not "!BEHIND!"=="0" (',
                '        echo [*] %USERNAME%, sincronizando cerebro com !BEHIND! nova^(s^) alteracao^(oes^) do GitHub...',
                '        git -C "%USERPROFILE%\.gemini\config" pull --quiet origin main >nul 2>&1',
                '    )',
                ')',
                'endlocal',
                'where py >nul 2>&1',
                'if %errorlevel%==0 ( py -3 "%USERPROFILE%\.gemini\config\skills\guri-core\scripts\banner.py" ) else ( python "%USERPROFILE%\.gemini\config\skills\guri-core\scripts\banner.py" )',
                'agy %*'
            )
            $optLines = @(
                '@echo off',
                'set "PYTHONPATH=%USERPROFILE%\.gemini\config\skills\token-optimization\scripts"',
                'where py >nul 2>&1',
                'if %errorlevel%==0 ( py -3 -m token_optimizer %* ) else ( python -m token_optimizer %* )'
            )
            Write-FileAtomic -Path (Join-Path $targetBinDir "guri.cmd") -Content (($guriLines -join "`r`n") + "`r`n")
            Write-FileAtomic -Path (Join-Path $targetBinDir "opt.cmd") -Content (($optLines -join "`r`n") + "`r`n")
            Add-SummaryEntry "Essencial: Launchers" "OK" "guri.cmd, opt.cmd"
        }
    }

    Show-Step -Current 4 -Total $coreTotal -Title "Integracao com PowerShell" -Detail "Adiciona funcoes 'guri', 'guri-salvar' e stack de terminal ao perfil."
    Invoke-GuriStep -Key "core_profile" -Label "Essencial: Perfil PS" -Remediation "Execute skills\guri-core\scripts\setup.ps1 manualmente." -Body {
        $setupScript = Join-Path $configPath "skills\guri-core\scripts\setup.ps1"
        if ((Test-Path -LiteralPath $setupScript) -and $PSCmdlet.ShouldProcess($setupScript, "Atualizar perfil do PowerShell")) {
            & $setupScript | Out-Null
            Add-SummaryEntry "Essencial: Perfil PS" "OK" "setup.ps1"
        } elseif (-not (Test-Path -LiteralPath $setupScript)) {
            Add-SummaryEntry "Essencial: Perfil PS" "AVISO" "setup.ps1 ausente" "Verifique integridade do clone."
        }
    }

    Show-Step -Current 5 -Total $coreTotal -Title "Stack Python base, CLIs e Git delta" -Detail "Bibliotecas TUI pinadas e ferramentas CLI via WinGet."
    Invoke-GuriStep -Key "core_stack" -Label "Essencial: Stack CLI/TUI" -Remediation "Execute skills\guri-core\terminal\instalar_stack_tui.ps1." -Body {
        $tuiScript = Join-Path $configPath "skills\guri-core\terminal\instalar_stack_tui.ps1"
        if ((Test-Path -LiteralPath $tuiScript) -and $PSCmdlet.ShouldProcess($tuiScript, "Instalar/validar stack Python base e CLIs")) {
            $tuiRes = Invoke-WithSpinner -Label "Validando stack Python base + 13 CLIs WinGet" -ArgumentList @($tuiScript, [bool]$SkipCliStack) -Action {
                param($sp, $sk)
                if ($sk) { & $sp -SkipCli } else { & $sp }
            }
            Update-SessionPath
            Add-SummaryEntry "Essencial: Stack CLI/TUI" $(if ($tuiRes.ExitCode -eq 0) { "OK" } else { "AVISO" }) "elapsed=$($tuiRes.Elapsed)" $(if ($tuiRes.ExitCode -ne 0) { "Rode instalar_stack_tui.ps1 para ver detalhes." } else { "" })
        }
    }

    Show-Step -Current 6 -Total $coreTotal -Title "Cofre local (Segundo Cerebro)" -Detail "Estrutura Markdown inicial (sem sobrescrever)."
    Invoke-GuriStep -Key "core_vault" -Label "Essencial: Segundo Cerebro" -Remediation "Verifique permissao de escrita em $($script:Ctx.VaultDir)." -Body {
        foreach ($sub in @("00-Entrada", "Projetos", "Conhecimento", "Processos", "Reunioes", "Pessoal", "Ideias", "Memoria")) {
            $p = Join-Path $script:Ctx.VaultDir $sub
            if (-not (Test-Path -LiteralPath $p) -and $PSCmdlet.ShouldProcess($p, "Criar pasta")) { New-Item -ItemType Directory -Path $p -Force | Out-Null }
        }
        $seeds = @{
            "CLAUDE.md"                         = "# Segundo Cerebro (Mapa Raiz)`n`nCofre local em Markdown indexado por BM25 (`brain_cli.py`).`n"
            "Memoria\decisoes.md"               = "# Decisoes`n`nRegistro cronologico (AAAA-MM-DD | [Area] Decisao | Motivo).`n"
            "Memoria\aprendizados.md"           = "# Aprendizados`n`nRegistro cronologico (AAAA-MM-DD | [Area] Problema | Solucao).`n"
            "Memoria\referencias-frequentes.md" = "# Referencias Frequentes`n`n* Cerebro do Guri: $configPath`n* Cofre: $($script:Ctx.VaultDir)`n"
        }
        foreach ($rel in $seeds.Keys) {
            $fp = Join-Path $script:Ctx.VaultDir $rel
            if (-not (Test-Path -LiteralPath $fp) -and $PSCmdlet.ShouldProcess($fp, "Criar seed")) { Write-Utf8NoBom -Path $fp -Content $seeds[$rel] }
        }
        Add-SummaryEntry "Essencial: Segundo Cerebro" "OK" $script:Ctx.VaultDir
    }

    Show-PhaseHeader -Title "FASE 2 DE 3  |  Pacotes opcionais" -Description "Instale apenas as areas necessarias nesta maquina."
    $catalog = Get-PackCatalog
    $selectedPacks = @(Resolve-SelectedPacks -Catalog $catalog -RequestedPacks $Packs -AllPacks:$All -MinimalMode:$Minimal)
    $idx = 0
    foreach ($packId in $selectedPacks) {
        $idx++
        $meta = $catalog | Where-Object { $_.Id -eq $packId } | Select-Object -First 1
        Show-Step -Current $idx -Total $selectedPacks.Count -Title ("Pacote: " + $meta.Name) -Detail $meta.Desc
        if (-not $PSCmdlet.ShouldProcess("Pacote $packId", "Instalar")) { continue }
        Invoke-GuriStep -Key "pack_$packId" -Label "Pacote: $packId" -Remediation ".\instalar_guri.ps1 -Packs $packId" -Body {
            switch ($packId) {
                "kicad"           { Install-PackKiCad -ConfigDir $configPath }
                "freecad"         { Install-PackFreeCAD -ConfigDir $configPath -TargetBinDir $targetBinDir }
                "docs"            { Install-PackDocs }
                "diagramas"       { Install-PackDiagramas }
                "office"          { Install-PackOffice -ConfigDir $configPath }
                "transcricao"     { Install-PackTranscricao }
                "terminal-extras" { Install-PackTerminalExtras }
            }
        }
    }

    Show-PhaseHeader -Title "FASE 3 DE 3  |  Verificacao final" -Description "Confirma integridade do repositorio e exibe resumo acionavel."
    $banner = Join-Path $configPath "skills\guri-core\scripts\banner.py"
    if (Test-Path -LiteralPath $banner) { & python "$banner" }
    $validator = Join-Path $configPath "skills\guri-core\scripts\validate_repo.py"
    if (Test-Path -LiteralPath $validator) {
        & python "$validator"
        $vOk = ($LASTEXITCODE -eq 0)
        Add-SummaryEntry "Gate: validate_repo.py" $(if ($vOk) { "OK" } else { "AVISO" }) $(if ($vOk) { "integro" } else { "codigo $LASTEXITCODE" }) $(if (-not $vOk) { "python `"$validator`"" } else { "" })
    }

    $script:TotalStart.Stop()
    if (-not $WhatIfPreference -and (@($script:InstallLog | Where-Object { $_.Status -eq "FALHA" }).Count -eq 0)) { Clear-GuriCheckpoint -LogDir $script:Ctx.LogDir }
    $tp = (Get-Variable -Name GuriTranscriptPath -Scope Script -ValueOnly -ErrorAction SilentlyContinue)
    $jp = (Get-Variable -Name GuriJsonlPath -Scope Script -ValueOnly -ErrorAction SilentlyContinue)
    Show-InstallSummary -Entries $script:InstallLog -TotalElapsed (Format-Elapsed $script:TotalStart.Elapsed) -SelectedPacks $selectedPacks -UserName $script:Ctx.UserName -TranscriptPath "$tp" -JsonlPath "$jp"
    if ($script:HasFatalError -or (@($script:InstallLog | Where-Object { $_.Status -eq "FALHA" }).Count -gt 0)) { exit 1 }
} catch {
    Write-Host "[ERRO CRITICO] $($_.Exception.Message)" -ForegroundColor Red
    if ($script:Ctx) { Write-GuriEvent -Step "fatal" -Status "FALHA" -Detail $_.Exception.Message -ExitCode 1 }
    exit 1
} finally {
    if (Get-Command Stop-GuriLogging -ErrorAction SilentlyContinue) { Stop-GuriLogging }
    if (Get-Command Release-GuriLock -ErrorAction SilentlyContinue) { Release-GuriLock -Mutex $script:LockMutex }
    $ErrorActionPreference = $prevErrorAction
}
