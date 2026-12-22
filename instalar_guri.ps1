# =====================================================================
# GURI - Script de Instalacao Universal para Novas Maquinas
# Execucao Direta (Web):
#   irm https://raw.githubusercontent.com/kauan-barcellos/Guri/main/instalar_guri.ps1 | iex
# Execucao Local:
#   .\instalar_guri.ps1
# =====================================================================

[CmdletBinding()]
param(
    [string]$RepoUrl = "https://github.com/kauan-barcellos/Guri.git",
    [switch]$SkipCliStack
)

$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = "Continue"

try {
    # Garantir TLS 1.2 no Windows PowerShell 5.1 para downloads HTTPS
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    function Update-SessionPath {
        $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
        $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $env:PATH = (@($machinePath, $userPath) | Where-Object { $_ }) -join ";"
    }

    function Add-UserPathEntry {
        param([string]$Entry)
        if (-not $Entry) { return }
        $raw = [Environment]::GetEnvironmentVariable("Path", "User")
        $parts = @($raw -split ';' | Where-Object { $_ })
        if ($parts -notcontains $Entry) {
            $parts += $Entry
            [Environment]::SetEnvironmentVariable("Path", ($parts -join ';'), "User")
            Update-SessionPath
        }
    }

    function Write-Utf8NoBom {
        param([string]$Path, [string]$Content)
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($Path, $Content, $utf8NoBom)
    }

    function Test-WorkingPython {
        try {
            $out = & python --version 2>&1
            return ($LASTEXITCODE -eq 0 -and "$out" -match "Python\s+\d+")
        } catch {
            return $false
        }
    }

    Write-Host "`n=======================================================" -ForegroundColor Cyan
    Write-Host "         INSTALADOR AUTOMATICO DO GURI                 " -ForegroundColor Cyan
    Write-Host "             >> A mente que pensa <<                   " -ForegroundColor Yellow
    Write-Host "=======================================================`n" -ForegroundColor Cyan

    # 1. Checagem e Instalacao de Dependencias Essenciais
    Write-Host "[1/8] Verificando dependencias essenciais (Git, Python, Antigravity CLI)..." -ForegroundColor Yellow
    $hasWinget = [bool](Get-Command winget -ErrorAction SilentlyContinue)

    # Git
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        if ($hasWinget) {
            Write-Host "  [*] Git ausente. Instalando via WinGet..." -ForegroundColor Gray
            & winget install --id Git.Git --exact --accept-source-agreements --accept-package-agreements --silent --disable-interactivity | Out-Null
            Update-SessionPath
        }
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
            Write-Host "[X] Git nao encontrado no sistema." -ForegroundColor Red
            Write-Host "    Para instalar via terminal, execute: winget install --id Git.Git -e" -ForegroundColor Gray
            throw "Instale o Git e execute este instalador novamente."
        }
    }
    Write-Host "  [+] Git detectado: $(git --version)" -ForegroundColor Green

    # Python (valida execucao real para nao cair no stub vazio da Microsoft Store)
    if (-not (Test-WorkingPython)) {
        if ($hasWinget) {
            Write-Host "  [*] Python funcional nao detectado. Instalando Python 3.12 via WinGet..." -ForegroundColor Gray
            & winget install --id Python.Python.3.12 --exact --accept-source-agreements --accept-package-agreements --silent --disable-interactivity | Out-Null
            Update-SessionPath
        }
        if (-not (Test-WorkingPython)) {
            Write-Host "[X] Python funcional nao encontrado no sistema." -ForegroundColor Red
            Write-Host "    Para instalar via terminal, execute: winget install --id Python.Python.3.12 -e" -ForegroundColor Gray
            throw "Instale o Python 3.10+ e execute este instalador novamente."
        }
    }
    Write-Host "  [+] Python detectado: $(python --version 2>&1)" -ForegroundColor Green

    # Antigravity CLI (agy)
    $localAppData = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
    $agyBinPath = Join-Path $localAppData "agy\bin"
    $agyInstalled = [bool](Get-Command agy -ErrorAction SilentlyContinue) -or (Test-Path "$agyBinPath\agy.exe")
    if (-not $agyInstalled) {
        Write-Host "  [*] Antigravity CLI (agy) nao encontrado. Instalando via instalador oficial..." -ForegroundColor Gray
        try {
            $agyScript = Invoke-RestMethod -Uri "https://antigravity.google/cli/install.ps1" -ErrorAction Stop
            & ([scriptblock]::Create($agyScript))
            Update-SessionPath
            $agyInstalled = [bool](Get-Command agy -ErrorAction SilentlyContinue) -or (Test-Path "$agyBinPath\agy.exe")
            if ($agyInstalled) {
                Write-Host "  [+] Antigravity CLI instalado com sucesso!" -ForegroundColor Green
            } else {
                Write-Host "  [!] Instalacao do Antigravity CLI finalizou sem detectar agy.exe; abra um novo terminal para confirmar." -ForegroundColor Yellow
            }
        } catch {
            Write-Host "  [!] Aviso: nao foi possivel instalar o Antigravity CLI agora: $_" -ForegroundColor Yellow
            Write-Host "      Para instalar depois: irm https://antigravity.google/cli/install.ps1 | iex" -ForegroundColor Gray
        }
    } else {
        Write-Host "  [+] Antigravity CLI detectado." -ForegroundColor Green
    }

    # 2. Configuracao do Cerebro (~/.gemini/config)
    $configPath = Join-Path $HOME ".gemini\config"
    Write-Host "`n[2/8] Configurando repositorio do cerebro em $configPath..." -ForegroundColor Yellow

    if (-not (Test-Path $configPath)) {
        New-Item -ItemType Directory -Path $configPath -Force | Out-Null
    }

    # Registrar safe.directory evita 'dubious ownership' quando o instalador roda como Administrador
    $safeDir = ($configPath -replace '\\', '/')
    $existingSafeDirs = @(& git config --global --get-all safe.directory 2>$null)
    if ($existingSafeDirs -notcontains $safeDir) {
        & git config --global --add safe.directory $safeDir 2>$null
        Write-Host "  [+] Diretorio liberado no Git global (safe.directory): $safeDir" -ForegroundColor Green
    }

    $localHostname = $null
    if (Test-Path "$configPath\config.json") {
        try {
            $rawConfig = Get-Content "$configPath\config.json" -Raw -ErrorAction SilentlyContinue | ConvertFrom-Json
            if ($rawConfig.userSettings.remoteControlHostname) {
                $localHostname = $rawConfig.userSettings.remoteControlHostname
            }
        } catch {}
    }

    if (-not $localHostname) {
        $cleanCompName = ($env:COMPUTERNAME -replace '[^a-zA-Z0-9-]', '').ToLower()
        $localHostname = "$cleanCompName-shard"
    }

    if (Test-Path "$configPath\.git") {
        Write-Host "  [*] Repositorio Git existente detectado. Atualizando via git pull..." -ForegroundColor Gray
        & git -C "$configPath" pull origin main
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [+] Cerebro atualizado com sucesso!" -ForegroundColor Green
        } else {
            Write-Host "  [!] Aviso: Nao foi possivel rodar git pull agora (sem conexao ou conflito local)." -ForegroundColor Yellow
        }
    } else {
        Write-Host "  [*] Conectando $configPath ao repositorio $RepoUrl..." -ForegroundColor Gray
        & git -C "$configPath" init --quiet
        & git -C "$configPath" remote add origin $RepoUrl 2>$null
        & git -C "$configPath" fetch origin main --quiet
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao baixar a branch main de $RepoUrl."
        }
        & git -C "$configPath" checkout -f -B main origin/main --quiet
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao sincronizar a branch main em $configPath."
        }
        & git -C "$configPath" branch --set-upstream-to=origin/main main 2>$null
        Write-Host "  [+] Arquivos sincronizados com a branch main!" -ForegroundColor Green
    }

    # Configurar hooks versionados do Guri
    & git -C "$configPath" config core.hooksPath skills/guri-core/hooks 2>$null

    # Preservar o hostname local (JSON UTF-8 sem BOM) e ignorar mudancas locais no Git
    if (Test-Path "$configPath\config.json") {
        try {
            $cfg = Get-Content "$configPath\config.json" -Raw | ConvertFrom-Json
            if (-not $cfg.userSettings) {
                $cfg | Add-Member -MemberType NoteProperty -Name "userSettings" -Value ([PSCustomObject]@{}) -Force
            }
            $cfg.userSettings | Add-Member -MemberType NoteProperty -Name "remoteControlHostname" -Value $localHostname -Force
            Write-Utf8NoBom -Path "$configPath\config.json" -Content (($cfg | ConvertTo-Json -Depth 10) + "`n")
            & git -C "$configPath" update-index --skip-worktree config.json 2>$null
            Write-Host "  [+] Hostname local configurado: $localHostname (protegido contra sobrescrita)" -ForegroundColor Green
        } catch {
            Write-Host "  [!] Nota: Nao foi possivel ajustar o hostname em config.json." -ForegroundColor Yellow
        }
    }

    # 3. Instalacao dos Executaveis Globais (guri.cmd e opt.cmd)
    Write-Host "`n[3/8] Criando executaveis globais (guri e opt)..." -ForegroundColor Yellow

    $targetBinDir = $null
    if (Test-Path $agyBinPath) {
        $targetBinDir = $agyBinPath
    } elseif (Test-Path "$HOME\.gemini\antigravity-cli\bin") {
        $targetBinDir = "$HOME\.gemini\antigravity-cli\bin"
    } else {
        $targetBinDir = Join-Path $HOME "bin"
        if (-not (Test-Path $targetBinDir)) {
            New-Item -ItemType Directory -Path $targetBinDir -Force | Out-Null
        }
        Add-UserPathEntry -Entry $targetBinDir
    }

    $guriBatContent = @'
@echo off
setlocal EnableDelayedExpansion
if exist "%USERPROFILE%\.gemini\config\.git" (
    git -C "%USERPROFILE%\.gemini\config" fetch origin main --quiet >nul 2>&1
    set "BEHIND=0"
    for /f %%i in ('git -C "%USERPROFILE%\.gemini\config" rev-list --count HEAD..origin/main 2^>nul') do set "BEHIND=%%i"
    if not "!BEHIND!"=="0" (
        echo [*] Kauan, sincronizando cerebro com !BEHIND! nova^(s^) alteracao^(oes^) do GitHub...
        git -C "%USERPROFILE%\.gemini\config" pull --quiet origin main >nul 2>&1
    )
)
endlocal
python "%USERPROFILE%\.gemini\config\skills\guri-core\scripts\banner.py"
agy %*
'@

    $optBatContent = @'
@echo off
set "PYTHONPATH=%USERPROFILE%\.gemini\config\skills\token-optimization\scripts"
python -m token_optimizer %*
'@

    Set-Content -Path "$targetBinDir\guri.cmd" -Value $guriBatContent -Encoding ASCII
    Set-Content -Path "$targetBinDir\opt.cmd" -Value $optBatContent -Encoding ASCII
    Write-Host "  [+] Executaveis instalados em: $targetBinDir" -ForegroundColor Green

    # 4. Configuracao do Perfil do PowerShell (delega para setup.ps1 para evitar duplicacao)
    Write-Host "`n[4/8] Configurando integracao com o PowerShell..." -ForegroundColor Yellow
    $setupProfileScript = Join-Path $configPath "skills\guri-core\scripts\setup.ps1"
    if (Test-Path $setupProfileScript) {
        & $setupProfileScript
    } else {
        Write-Host "  [!] Script setup.ps1 nao encontrado em $setupProfileScript." -ForegroundColor Yellow
    }

    # 5. Stack Visual, CLI e TUI (Python libs + 13 ferramentas WinGet + Git delta)
    Write-Host "`n[5/8] Instalando stack Python, CLI moderna e Git delta..." -ForegroundColor Yellow
    $tuiInstaller = Join-Path $configPath "skills\guri-core\terminal\instalar_stack_tui.ps1"
    if (Test-Path $tuiInstaller) {
        if ($SkipCliStack) {
            & $tuiInstaller -SkipCli
        } else {
            & $tuiInstaller
        }
        Update-SessionPath
    } else {
        Write-Host "  [!] Script instalar_stack_tui.ps1 nao encontrado em $tuiInstaller." -ForegroundColor Yellow
    }

    # 6. Configuracao do FreeCAD e Servidor MCP (Bancada 3D)
    Write-Host "`n[6/8] Configurando FreeCAD e servidor MCP (modelagem passo a passo)..." -ForegroundColor Yellow

    $freecadBin = "C:\Program Files\FreeCAD 1.1\bin"
    if (-not (Test-Path "$freecadBin\FreeCAD.exe")) {
        $fcFound = Get-ChildItem "C:\Program Files" -Filter "FreeCAD*" -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($fcFound) { $freecadBin = "$($fcFound.FullName)\bin" }
    }

    if (Test-Path "$freecadBin\FreeCAD.exe") {
        Write-Host "  [+] FreeCAD detectado em: $freecadBin" -ForegroundColor Green

        # 1. PATH do usuario
        Add-UserPathEntry -Entry $freecadBin

        # 2. Executaveis freecad e freecadcmd no targetBinDir
        if ($targetBinDir) {
            Set-Content -Path "$targetBinDir\freecad.cmd" -Value "@start `"`" `"$freecadBin\FreeCAD.exe`" %*" -Encoding ASCII
            Set-Content -Path "$targetBinDir\freecadcmd.cmd" -Value "@`"$freecadBin\FreeCADCmd.exe`" %*" -Encoding ASCII
            Write-Host "  [+] Executaveis 'freecad' e 'freecadcmd' configurados em $targetBinDir" -ForegroundColor Green
        }

        # 3. Addon FreeCADMCP no Mod do FreeCAD
        $fcAppData = "$env:APPDATA\FreeCAD\v1-1"
        $fcMod = "$fcAppData\Mod\FreeCADMCP"
        if (-not (Test-Path $fcMod)) {
            New-Item -ItemType Directory -Path "$fcAppData\Mod" -Force | Out-Null
            $bundledAddon = if ($PSScriptRoot) { Join-Path $PSScriptRoot "assets\FreeCADMCP" } else { "" }
            if (-not $bundledAddon -or -not (Test-Path $bundledAddon)) {
                $bundledAddon = "$configPath\assets\FreeCADMCP"
            }
            if (Test-Path $bundledAddon) {
                Copy-Item -Recurse -Force $bundledAddon $fcMod
                Write-Host "  [+] Addon FreeCADMCP instalado a partir do repositorio!" -ForegroundColor Green
            } else {
                $tmpFcDir = Join-Path $env:TEMP "fc-mcp-tmp"
                if (Test-Path $tmpFcDir) {
                    Remove-Item -Recurse -Force $tmpFcDir -ErrorAction SilentlyContinue
                }
                & git clone --depth 1 https://github.com/neka-nat/freecad-mcp.git $tmpFcDir --quiet
                if ($LASTEXITCODE -eq 0 -and (Test-Path "$tmpFcDir\addon\FreeCADMCP")) {
                    Copy-Item -Recurse -Force "$tmpFcDir\addon\FreeCADMCP" $fcMod
                    Write-Host "  [+] Addon FreeCADMCP clonado e instalado com sucesso!" -ForegroundColor Green
                } else {
                    Write-Host "  [!] Nao foi possivel clonar FreeCADMCP agora." -ForegroundColor Yellow
                }
                Remove-Item -Recurse -Force $tmpFcDir -ErrorAction SilentlyContinue
            }
        } else {
            Write-Host "  [+] Addon FreeCADMCP ja instalado em Mod." -ForegroundColor Green
        }

        # 4. Habilitar auto_start_rpc preservando configuracoes existentes do usuario
        $mcpSettingsFile = "$fcAppData\freecad_mcp_settings.json"
        $settingsObj = [PSCustomObject]@{
            remote_enabled = $false
            allowed_ips    = "127.0.0.1"
            auto_start_rpc = $true
            auth_token     = ""
        }
        if (Test-Path $mcpSettingsFile) {
            try {
                $existingSettings = Get-Content $mcpSettingsFile -Raw | ConvertFrom-Json
                if ($existingSettings) {
                    $existingSettings | Add-Member -MemberType NoteProperty -Name "auto_start_rpc" -Value $true -Force
                    $settingsObj = $existingSettings
                }
            } catch {}
        }
        Write-Utf8NoBom -Path $mcpSettingsFile -Content (($settingsObj | ConvertTo-Json -Depth 5) + "`n")
        Write-Host "  [+] Auto-start do servidor RPC (porta 9875) configurado!" -ForegroundColor Green

        # 5. Ajustar mcp_config.json com caminho dinamico do uvx e proteger contra sujeira no Git
        $uvxCmd = (Get-Command uvx -ErrorAction SilentlyContinue).Source
        if (-not $uvxCmd) {
            if (Test-Path "$HOME\AppData\Local\hermes\bin\uvx.exe") {
                $uvxCmd = "$HOME\AppData\Local\hermes\bin\uvx.exe"
            } else {
                $uvxCmd = "uvx"
            }
        }

        $mcpConfigTarget = "$configPath\mcp_config.json"
        if (Test-Path $mcpConfigTarget) {
            try {
                $mcpJson = Get-Content $mcpConfigTarget -Raw | ConvertFrom-Json
                if (-not $mcpJson.mcpServers) {
                    $mcpJson | Add-Member -MemberType NoteProperty -Name "mcpServers" -Value ([PSCustomObject]@{}) -Force
                }
                $mcpJson.mcpServers | Add-Member -MemberType NoteProperty -Name "freecad" -Value ([PSCustomObject]@{
                    command = $uvxCmd
                    args    = @("freecad-mcp", "--freecadcmd", "$freecadBin\freecadcmd.exe")
                }) -Force
                Write-Utf8NoBom -Path $mcpConfigTarget -Content (($mcpJson | ConvertTo-Json -Depth 10) + "`n")
                & git -C "$configPath" update-index --skip-worktree mcp_config.json 2>$null
                Write-Host "  [+] Servidor freecad registrado em mcp_config.json com uvx dinamico." -ForegroundColor Green
            } catch {
                Write-Host "  [!] Erro ao ajustar mcp_config.json: $_" -ForegroundColor Yellow
            }
        }
    } else {
        Write-Host "  [!] FreeCAD nao encontrado em Program Files. Instale quando desejar." -ForegroundColor Gray
    }

    # 7. Inicializacao Idempotente do Segundo Cerebro Local
    Write-Host "`n[7/8] Verificando cofre local do Segundo Cerebro..." -ForegroundColor Yellow

    $vaultDir = if ($env:SEGUNDO_CEREBRO_DIR) { $env:SEGUNDO_CEREBRO_DIR } else { Join-Path $HOME "Segundo_Cerebro" }
    $vaultSubdirs = @("00-Entrada", "Projetos", "Conhecimento", "Processos", "Reunioes", "Pessoal", "Ideias", "Memoria")
    foreach ($sub in $vaultSubdirs) {
        $subPath = Join-Path $vaultDir $sub
        if (-not (Test-Path $subPath)) {
            New-Item -ItemType Directory -Path $subPath -Force | Out-Null
        }
    }

    $claudeSeed = @'
# Segundo Cerebro (Mapa Raiz)

Cofre local em Markdown compativel com Obsidian e indexado por busca BM25 (`brain_cli.py`).

## Estrutura

* `00-Entrada/`: inbox de captura rapida (revisada no fechamento do dia)
* `Projetos/`: notas por projeto (`slug.md`)
* `Conhecimento/`: estudos, resumos tecnicos, datasheets e referencias
* `Processos/`: passo a passo de rotinas recorrentes
* `Reunioes/`: atas no formato `AAAA-MM-DD-assunto.md`
* `Pessoal/`: metas, listas e planejamento pessoal
* `Ideias/`: ideias de projetos, automacoes e melhorias
* `Memoria/`: `decisoes.md`, `aprendizados.md` e `referencias-frequentes.md`

## Regras

1. Toda nota nova deve trazer frontmatter YAML curto (`titulo`, `data`, `tags`, `resumo`).
2. Nunca apagar historico: marcar decisoes superadas como `(antigo)` e apontar a substituicao.
3. Manter este `CLAUDE.md` abaixo de 200 linhas.
'@

    $seedFiles = @{
        "CLAUDE.md"                         = $claudeSeed + "`n"
        "Memoria\decisoes.md"               = "# Decisoes`n`nRegistro cronologico de decisoes tecnicas e operacionais (AAAA-MM-DD | [Area] Decisao | Motivo).`n"
        "Memoria\aprendizados.md"           = "# Aprendizados`n`nRegistro cronologico de problemas resolvidos e licoes de bancada (AAAA-MM-DD | [Area] Problema | Solucao).`n"
        "Memoria\referencias-frequentes.md" = "# Referencias Frequentes`n`n* Cerebro do Guri: $configPath`n* Cofre Segundo Cerebro: $vaultDir`n"
    }

    foreach ($relPath in $seedFiles.Keys) {
        $fullPath = Join-Path $vaultDir $relPath
        if (-not (Test-Path $fullPath)) {
            Write-Utf8NoBom -Path $fullPath -Content $seedFiles[$relPath]
        }
    }
    Write-Host "  [+] Segundo Cerebro pronto em: $vaultDir" -ForegroundColor Green

    # 8. Validacao Final da Instalacao
    Write-Host "`n[8/8] Validando instalacao e integridade do repositorio..." -ForegroundColor Yellow

    $bannerScript = "$configPath\skills\guri-core\scripts\banner.py"
    if (Test-Path $bannerScript) {
        & python "$bannerScript"
    }

    $validationOk = $true
    $validatorScript = "$configPath\skills\guri-core\scripts\validate_repo.py"
    if (Test-Path $validatorScript) {
        & python "$validatorScript"
        if ($LASTEXITCODE -ne 0) {
            $validationOk = $false
            Write-Host "  [!] Aviso: validate_repo.py retornou codigo $LASTEXITCODE." -ForegroundColor Yellow
        }
    }

    Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
    if ($validationOk) {
        Write-Host "Configuracao concluida com sucesso!" -ForegroundColor Green
    } else {
        Write-Host "Configuracao concluida com alertas na validacao acima." -ForegroundColor Yellow
    }
    Write-Host "Abra um novo terminal para carregar o PATH e o prompt Starship." -ForegroundColor Yellow
    Write-Host "Comandos disponiveis de qualquer pasta ou terminal:" -ForegroundColor White
    Write-Host "  guri                   -> Inicia sessao com auto-sync e banner" -ForegroundColor Cyan
    Write-Host "  guri -c <id>           -> Reconecta a sessao anterior" -ForegroundColor Cyan
    Write-Host "  guri-hoje / guri-horas -> Painel matinal e gestor de OSIs" -ForegroundColor Cyan
    Write-Host "  guri-validar           -> Audita saude do repositorio (100/100)" -ForegroundColor Cyan
    Write-Host "  guri-salvar            -> Valida e envia alteracoes para o GitHub" -ForegroundColor Cyan
    Write-Host "  opt --path <pasta>     -> Comprime tokens via AST Repo-Map" -ForegroundColor Cyan
    Write-Host "Nota: se usar chaves externas (Apify, OSIs, HF), crie/copie $configPath\.env." -ForegroundColor Gray
    Write-Host "-------------------------------------------------------`n" -ForegroundColor Cyan
} finally {
    $ErrorActionPreference = $prevErrorAction
}
