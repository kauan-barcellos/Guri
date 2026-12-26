# =====================================================================
# GURI - Instalador Modular Interativo (Windows PowerShell 5.1+)
# Execucao Direta (Web):
#   irm https://raw.githubusercontent.com/kauan-barcellos/Guri/main/instalar_guri.ps1 | iex
# Execucao Local:
#   .\instalar_guri.ps1                     # essencial + menu de pacotes
#   .\instalar_guri.ps1 -Minimal            # somente o essencial
#   .\instalar_guri.ps1 -All                # essencial + todos os pacotes
#   .\instalar_guri.ps1 -Packs kicad,docs   # essencial + pacotes escolhidos
# =====================================================================

[CmdletBinding()]
param(
    [string]$RepoUrl = "https://github.com/kauan-barcellos/Guri.git",
    [switch]$SkipCliStack,
    [string[]]$Packs,
    [switch]$All,
    [switch]$Minimal
)

$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = "Continue"

try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $script:InstallLog = @()
    $script:IsInteractive = ($env:TERM -ne "dumb") -and (-not [Console]::IsOutputRedirected)
    $script:TotalStart = [System.Diagnostics.Stopwatch]::StartNew()

    # ---------------------- Helpers de UI e Log ----------------------

    function Format-Elapsed {
        param([TimeSpan]$Span)
        return ("{0:00}:{1:00}" -f [int][Math]::Floor($Span.TotalMinutes), $Span.Seconds)
    }

    function Add-SummaryEntry {
        param([string]$Item, [string]$Status, [string]$Detail = "")
        $script:InstallLog += [PSCustomObject]@{
            Item   = $Item
            Status = $Status
            Detail = $Detail
        }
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

    function Show-PhaseHeader {
        param([string]$Title, [string]$Description)
        Write-Host ""
        Write-Host "----------------------------------------------------------------" -ForegroundColor DarkCyan
        Write-Host "  $Title" -ForegroundColor Cyan
        if ($Description) {
            Write-Host "  $Description" -ForegroundColor DarkGray
        }
        Write-Host "----------------------------------------------------------------" -ForegroundColor DarkCyan
    }

    function Show-Step {
        param([int]$Current, [int]$Total, [string]$Title, [string]$Detail = "")
        $pct = [int][Math]::Round(($Current / [Math]::Max($Total, 1)) * 100)
        $filled = [int][Math]::Round(($Current / [Math]::Max($Total, 1)) * 12)
        $empty = 12 - $filled
        $bar = ("#" * $filled) + ("." * $empty)
        Write-Host ""
        Write-Host ("[{0}/{1}] [{2}] {3,3}%  {4}" -f $Current, $Total, $bar, $pct, $Title) -ForegroundColor Yellow
        if ($Detail) {
            Write-Host "      -> $Detail" -ForegroundColor DarkGray
        }
    }

    function Invoke-WithSpinner {
        param(
            [string]$Label,
            [scriptblock]$Action,
            [object[]]$ArgumentList = @()
        )
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        $currentPath = $env:PATH

        if (-not $script:IsInteractive) {
            Write-Host "  [*] $Label..." -ForegroundColor Gray
            $outLines = @()
            $code = 0
            $global:LASTEXITCODE = 0
            try {
                $outLines = @(& $Action @ArgumentList 2>&1)
                if ($null -ne $global:LASTEXITCODE) { $code = [int]$global:LASTEXITCODE }
            } catch {
                $outLines = @($_.Exception.Message)
                $code = 1
            }
            $sw.Stop()
            $elapsed = Format-Elapsed $sw.Elapsed
            if ($code -eq 0) {
                Write-Host "  [OK] $Label ($elapsed)" -ForegroundColor Green
            } else {
                Write-Host "  [AVISO] $Label (codigo $code, $elapsed)" -ForegroundColor Yellow
            }
            return [PSCustomObject]@{ ExitCode = $code; Elapsed = $elapsed; Output = $outLines }
        }

        $job = Start-Job -ScriptBlock {
            param($InjectedPath, $ScriptText, $ArgsPassed)
            $env:PATH = $InjectedPath
            $global:LASTEXITCODE = 0
            $sb = [scriptblock]::Create($ScriptText)
            $ec = 0
            $res = @()
            try {
                $res = @(& $sb @ArgsPassed 2>&1 | ForEach-Object { "$_" })
                if ($null -ne $global:LASTEXITCODE -and [int]$global:LASTEXITCODE -ne 0) {
                    $ec = [int]$global:LASTEXITCODE
                }
            } catch {
                $res += $_.Exception.Message
                $ec = if ($null -ne $global:LASTEXITCODE -and [int]$global:LASTEXITCODE -ne 0) { [int]$global:LASTEXITCODE } else { 1 }
            }
            [PSCustomObject]@{ ExitCode = $ec; Lines = $res }
        } -ArgumentList $currentPath, $Action.ToString(), $ArgumentList

        $frames = @("|", "/", "-", "\")
        $idx = 0
        $jobFailed = $false
        try {
            while ($job.State -eq "Running" -or $job.State -eq "NotStarted") {
                $f = $frames[$idx % $frames.Count]
                $el = Format-Elapsed $sw.Elapsed
                $msg = "`r  [$f] $Label  ($el)   "
                Write-Host -NoNewline $msg -ForegroundColor DarkCyan
                Start-Sleep -Milliseconds 140
                $idx++
            }
            $jobFailed = ($job.State -eq "Failed")
            $jobResult = Receive-Job -Job $job -ErrorAction SilentlyContinue | Select-Object -Last 1
        } finally {
            Remove-Job -Job $job -Force -ErrorAction SilentlyContinue
        }

        $sw.Stop()
        $elapsed = Format-Elapsed $sw.Elapsed
        $code = if ($jobFailed -or $null -eq $jobResult -or $null -eq $jobResult.ExitCode) { 1 } else { [int]$jobResult.ExitCode }
        $lines = if ($jobResult -and $jobResult.Lines) { @($jobResult.Lines) } else { @() }

        $clearPad = " " * ([Math]::Max(8, $Label.Length + 20))
        Write-Host -NoNewline "`r$clearPad`r"

        if ($code -eq 0) {
            Write-Host "  [OK] $Label ($elapsed)" -ForegroundColor Green
        } else {
            Write-Host "  [AVISO] $Label (codigo $code, $elapsed)" -ForegroundColor Yellow
            $tail = @($lines | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Select-Object -Last 4)
            foreach ($tl in $tail) {
                Write-Host "         $tl" -ForegroundColor DarkGray
            }
        }
        return [PSCustomObject]@{ ExitCode = $code; Elapsed = $elapsed; Output = $lines }
    }

    # -------------------- Helpers de Sistema ------------------------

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

    function Disable-WindowsStorePythonAliases {
        $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
        $appsDir = Join-Path $localApp "Microsoft\WindowsApps"
        $removed = @()
        foreach ($stub in @("python.exe", "python3.exe")) {
            $stubPath = Join-Path $appsDir $stub
            if (-not (Get-Item -LiteralPath $stubPath -Force -ErrorAction SilentlyContinue)) { continue }
            $isRealPython = $false
            try {
                $verOut = & $stubPath --version 2>&1
                $isRealPython = ($LASTEXITCODE -eq 0 -and "$verOut" -match "Python\s+\d+")
            } catch {}
            if ($isRealPython) { continue }
            try {
                Remove-Item -LiteralPath $stubPath -Force -ErrorAction Stop
                $removed += $stub
            } catch {
                Write-Host "  [AVISO] Nao foi possivel remover alias '$stub' da Microsoft Store: $($_.Exception.Message)" -ForegroundColor Yellow
                Write-Host "          Desative em: Configuracoes > Aplicativos > Configuracoes avancadas do aplicativo > Aliases de execucao." -ForegroundColor DarkGray
            }
        }
        if ($removed.Count -gt 0) {
            Write-Host "  [OK] Aliases falsos da Microsoft Store removidos: $($removed -join ', ')" -ForegroundColor Green
        }
    }

    function Ensure-PowerShellExecutionPolicy {
        $current = Get-ExecutionPolicy -Scope CurrentUser
        if ($current -in @("Undefined", "Restricted", "AllSigned")) {
            try {
                Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force -ErrorAction Stop
                Write-Host "  [OK] ExecutionPolicy (CurrentUser) ajustada para RemoteSigned." -ForegroundColor Green
            } catch {
                Write-Host "  [AVISO] Nao foi possivel ajustar ExecutionPolicy: $($_.Exception.Message)" -ForegroundColor Yellow
                Write-Host "          Rode manualmente: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned" -ForegroundColor DarkGray
            }
        }
    }

    function Ensure-PythonInPath {
        if (Test-WorkingPython) { return $true }
        $pyExe = $null
        if (Get-Command py -ErrorAction SilentlyContinue) {
            try {
                $cand = (& py -3 -c "import sys; print(sys.executable)" 2>$null | Select-Object -First 1)
                if ($cand -and (Test-Path $cand.Trim())) { $pyExe = $cand.Trim() }
            } catch {}
        }
        if (-not $pyExe) {
            $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
            $found = Get-ChildItem (Join-Path $localApp "Programs\Python") -Filter "Python3*" -Directory -ErrorAction SilentlyContinue |
                Sort-Object Name -Descending | ForEach-Object { Join-Path $_.FullName "python.exe" } |
                Where-Object { Test-Path $_ } | Select-Object -First 1
            if ($found) { $pyExe = $found }
        }
        if ($pyExe) {
            $pyDir = Split-Path -Parent $pyExe
            $pyScripts = Join-Path $pyDir "Scripts"
            Add-UserPathEntry -Entry $pyDir
            if (Test-Path $pyScripts) { Add-UserPathEntry -Entry $pyScripts }
            $env:PATH = "$pyDir;$pyScripts;$env:PATH"
        }
        return (Test-WorkingPython)
    }

    function Sanitize-McpConfig {
        param([string]$ConfigDir)
        $mcpPath = Join-Path $ConfigDir "mcp_config.json"
        if (-not (Test-Path $mcpPath)) { return }
        try {
            $mcpJson = Get-Content $mcpPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if (-not $mcpJson -or -not $mcpJson.mcpServers) { return }
            $cleanServers = [PSCustomObject]@{}
            $removed = @()
            foreach ($prop in $mcpJson.mcpServers.PSObject.Properties) {
                $srv = $prop.Value
                $valid = $true
                $cmd = [string]$srv.command
                if ($cmd -match '^[A-Za-z]:\\') {
                    if (-not (Test-Path -LiteralPath $cmd)) { $valid = $false }
                } elseif ($cmd -and -not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
                    $valid = $false
                }
                if ($valid -and $srv.args) {
                    foreach ($a in @($srv.args)) {
                        if (([string]$a) -match '^[A-Za-z]:\\' -and -not (Test-Path -LiteralPath ([string]$a))) {
                            $valid = $false
                            break
                        }
                    }
                }
                if ($valid) {
                    $cleanServers | Add-Member -MemberType NoteProperty -Name $prop.Name -Value $srv -Force
                } else {
                    $removed += $prop.Name
                }
            }
            if ($removed.Count -gt 0) {
                $mcpJson.mcpServers = $cleanServers
                Write-Utf8NoBom -Path $mcpPath -Content (($mcpJson | ConvertTo-Json -Depth 10) + "`n")
                & git -C $ConfigDir update-index --skip-worktree mcp_config.json 2>$null
                Write-Host "  [INFO] MCPs sem binario local removidos de mcp_config.json: $($removed -join ', ')" -ForegroundColor Gray
            }
        } catch {
            Write-Host "  [AVISO] Nao foi possivel sanitizar mcp_config.json: $($_.Exception.Message)" -ForegroundColor Yellow
        }
    }

    function Install-WingetPkg {
        param([string]$Id, [string]$Label)
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
            Write-Host "  [AVISO] WinGet ausente; instale $Label ($Id) manualmente." -ForegroundColor Yellow
            return $false
        }
        $res = Invoke-WithSpinner -Label "Instalando $Label ($Id)" -ArgumentList @($Id) -Action {
            param($pkgId)
            & winget install --id $pkgId --exact --accept-source-agreements --accept-package-agreements --silent --disable-interactivity
        }
        Update-SessionPath
        return ($res.ExitCode -eq 0)
    }

    function Get-UvxCommand {
        $found = Get-Command uvx -ErrorAction SilentlyContinue
        if ($found) { return $found.Source }
        if (Test-Path "$HOME\AppData\Local\hermes\bin\uvx.exe") {
            return "$HOME\AppData\Local\hermes\bin\uvx.exe"
        }
        return "uvx"
    }

    function Set-McpServerConfig {
        param([string]$ConfigDir, [string]$Name, [PSCustomObject]$ServerObj)
        $mcpPath = Join-Path $ConfigDir "mcp_config.json"
        try {
            if (Test-Path $mcpPath) {
                $mcpJson = Get-Content $mcpPath -Raw -Encoding UTF8 | ConvertFrom-Json
            } else {
                $mcpJson = [PSCustomObject]@{ mcpServers = [PSCustomObject]@{} }
            }
            if (-not $mcpJson.mcpServers) {
                $mcpJson | Add-Member -MemberType NoteProperty -Name "mcpServers" -Value ([PSCustomObject]@{}) -Force
            }
            $mcpJson.mcpServers | Add-Member -MemberType NoteProperty -Name $Name -Value $ServerObj -Force
            Write-Utf8NoBom -Path $mcpPath -Content (($mcpJson | ConvertTo-Json -Depth 10) + "`n")
            & git -C $ConfigDir update-index --skip-worktree mcp_config.json 2>$null
            Write-Host "  [OK] MCP '$Name' salvo em mcp_config.json (protegido com skip-worktree)." -ForegroundColor Green
            return $true
        } catch {
            Write-Host "  [AVISO] Erro ao configurar MCP '$Name': $_" -ForegroundColor Yellow
            return $false
        }
    }

    # ---------------- Detectores de Status dos Pacotes ---------------

    function Get-KiCadBin {
        $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
        $dirs = @("C:\Program Files\KiCad\10.0\bin", (Join-Path $localApp "Programs\KiCad\10.0\bin"))
        return ($dirs | Where-Object { Test-Path (Join-Path $_ "kicad-cli.exe") } | Select-Object -First 1)
    }

    function Get-FreeCADDir {
        $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
        $roots = @("C:\Program Files", (Join-Path $localApp "Programs"))
        return ($roots | ForEach-Object {
            Get-ChildItem $_ -Filter "FreeCAD*" -Directory -ErrorAction SilentlyContinue
        } | Sort-Object Name -Descending | Select-Object -First 1)
    }

    function Get-DrawioExe {
        $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
        $cands = @(
            "C:\Program Files\draw.io\draw.io.exe",
            (Join-Path $localApp "Programs\draw.io\draw.io.exe"),
            "C:\Program Files (x86)\draw.io\draw.io.exe"
        )
        return ($cands | Where-Object { Test-Path $_ } | Select-Object -First 1)
    }

    function Test-PackInstalled {
        param([string]$PackId)
        switch ($PackId) {
            "kicad" {
                return ([bool](Get-KiCadBin) -and (Test-Path "C:\AI_Tools\KiCAD-MCP-Server\dist\index.js"))
            }
            "freecad" {
                return [bool](Get-FreeCADDir)
            }
            "docs" {
                $ok = $false
                try {
                    & python -c "import apread, pymupdf, rapidocr_onnxruntime, playwright" 2>$null
                    $ok = ($LASTEXITCODE -eq 0)
                } catch {}
                return $ok
            }
            "diagramas" {
                return [bool](Get-DrawioExe)
            }
            "office" {
                $excel = Join-Path $env:APPDATA "npm\node_modules\@sbroenne\mcp-server-excel\bin\mcp-excel.js"
                return (Test-Path $excel)
            }
            "transcricao" {
                return (Test-Path (Join-Path $HOME "transcricao_audio\.venv\Scripts\python.exe"))
            }
            "terminal-extras" {
                return ([bool](Get-Command atuin -ErrorAction SilentlyContinue) -and [bool](Get-Command yazi -ErrorAction SilentlyContinue))
            }
        }
        return $false
    }

    # -------------------- Instaladores por Pacote --------------------

    function Install-PackKiCad {
        param([string]$ConfigDir)
        $kicadBin = Get-KiCadBin
        if (-not $kicadBin) {
            $null = Install-WingetPkg -Id "KiCad.KiCad" -Label "KiCad"
            $kicadBin = Get-KiCadBin
        } else {
            Write-Host "  [OK] KiCad 10 ja instalado: $kicadBin" -ForegroundColor Green
        }

        $javaHome = $env:JAVA_HOME
        if (-not $javaHome -or -not (Test-Path $javaHome)) {
            $jre = Get-ChildItem "C:\Program Files\Eclipse Adoptium" -Filter "jre-*" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
            if ($jre) { $javaHome = $jre.FullName }
        }
        if ($javaHome -and (Test-Path $javaHome)) {
            Write-Host "  [OK] JAVA_HOME detectado: $javaHome" -ForegroundColor Green
        } else {
            Write-Host "  [INFO] Java JRE ausente (necessario apenas para FreeRouting)." -ForegroundColor Gray
        }

        $mcpDir = "C:\AI_Tools\KiCAD-MCP-Server"
        $mcpDist = Join-Path $mcpDir "dist\index.js"
        $mcpPy = Join-Path $mcpDir "venv\Scripts\python.exe"
        if ((Test-Path $mcpDist) -and $kicadBin) {
            $envObj = [PSCustomObject]@{
                PYTHON_PATH    = $mcpPy
                PYTHONPATH     = (Join-Path $kicadBin "Lib\site-packages")
                KICAD_CLI_PATH = (Join-Path $kicadBin "kicad-cli.exe")
            }
            if ($javaHome -and (Test-Path $javaHome)) {
                $envObj | Add-Member -MemberType NoteProperty -Name "JAVA_HOME" -Value $javaHome -Force
            }
            $ok = Set-McpServerConfig -ConfigDir $ConfigDir -Name "kicad" -ServerObj ([PSCustomObject]@{
                command = "node"
                args    = @($mcpDist)
                env     = $envObj
            })
            Add-SummaryEntry "Pacote: kicad" $(if ($ok) { "OK" } else { "AVISO" }) "KiCad 10 + MCP"
        } else {
            Write-Host "  [AVISO] KiCAD-MCP-Server nao encontrado em $mcpDir." -ForegroundColor Yellow
            Add-SummaryEntry "Pacote: kicad" "AVISO" "falta C:\AI_Tools\KiCAD-MCP-Server"
        }
    }

    function Install-PackFreeCAD {
        param([string]$ConfigDir, [string]$TargetBinDir)
        $fcDir = Get-FreeCADDir
        if (-not $fcDir) {
            $null = Install-WingetPkg -Id "FreeCAD.FreeCAD" -Label "FreeCAD"
            $fcDir = Get-FreeCADDir
        }
        if (-not $fcDir) {
            Add-SummaryEntry "Pacote: freecad" "FALHA" "FreeCAD nao encontrado apos instalacao"
            return
        }

        $freecadBin = Join-Path $fcDir.FullName "bin"
        $fcCmdExe = Join-Path $freecadBin "freecadcmd.exe"
        if (-not (Test-Path $fcCmdExe)) { $fcCmdExe = Join-Path $freecadBin "FreeCADCmd.exe" }
        Write-Host "  [OK] FreeCAD detectado: $freecadBin" -ForegroundColor Green

        Add-UserPathEntry -Entry $freecadBin
        if ($TargetBinDir) {
            Set-Content -Path "$TargetBinDir\freecad.cmd" -Value "@start `"`" `"$freecadBin\FreeCAD.exe`" %*" -Encoding ASCII
            Set-Content -Path "$TargetBinDir\freecadcmd.cmd" -Value "@`"$fcCmdExe`" %*" -Encoding ASCII
            Write-Host "  [OK] Atalhos 'freecad' e 'freecadcmd' criados em $TargetBinDir" -ForegroundColor Green
        }

        $fcBase = Join-Path $env:APPDATA "FreeCAD"
        $fcAppData = Get-ChildItem $fcBase -Filter "v*" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1 -ExpandProperty FullName
        if (-not $fcAppData) { $fcAppData = Join-Path $fcBase "v1-1" }
        $fcMod = Join-Path $fcAppData "Mod\FreeCADMCP"

        if (-not (Test-Path $fcMod)) {
            New-Item -ItemType Directory -Path (Join-Path $fcAppData "Mod") -Force | Out-Null
            $bundled = if ($PSScriptRoot) { Join-Path $PSScriptRoot "assets\FreeCADMCP" } else { "" }
            if (-not $bundled -or -not (Test-Path $bundled)) { $bundled = Join-Path $ConfigDir "assets\FreeCADMCP" }
            if (Test-Path $bundled) {
                Copy-Item -Recurse -Force $bundled $fcMod
                Write-Host "  [OK] Addon FreeCADMCP copiado do repositorio." -ForegroundColor Green
            } else {
                $tmpFc = Join-Path $env:TEMP "fc-mcp-tmp"
                if (Test-Path $tmpFc) { Remove-Item -Recurse -Force $tmpFc -ErrorAction SilentlyContinue }
                $cloneRes = Invoke-WithSpinner -Label "Baixando addon FreeCADMCP" -ArgumentList @($tmpFc) -Action {
                    param($dest)
                    & git clone --depth 1 https://github.com/neka-nat/freecad-mcp.git $dest --quiet
                }
                if ($cloneRes.ExitCode -eq 0 -and (Test-Path "$tmpFc\addon\FreeCADMCP")) {
                    Copy-Item -Recurse -Force "$tmpFc\addon\FreeCADMCP" $fcMod
                    Write-Host "  [OK] Addon FreeCADMCP instalado." -ForegroundColor Green
                }
                Remove-Item -Recurse -Force $tmpFc -ErrorAction SilentlyContinue
            }
        } else {
            Write-Host "  [OK] Addon FreeCADMCP ja presente." -ForegroundColor Green
        }

        $mcpSettingsFile = Join-Path $fcAppData "freecad_mcp_settings.json"
        $settingsObj = [PSCustomObject]@{
            remote_enabled = $false
            allowed_ips    = "127.0.0.1"
            auto_start_rpc = $true
            auth_token     = ""
        }
        if (Test-Path $mcpSettingsFile) {
            try {
                $existing = Get-Content $mcpSettingsFile -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($existing) {
                    $existing | Add-Member -MemberType NoteProperty -Name "auto_start_rpc" -Value $true -Force
                    $settingsObj = $existing
                }
            } catch {}
        }
        Write-Utf8NoBom -Path $mcpSettingsFile -Content (($settingsObj | ConvertTo-Json -Depth 5) + "`n")
        Write-Host "  [OK] Servidor RPC (porta 9875) configurado com auto_start_rpc=true." -ForegroundColor Green

        $ok = Set-McpServerConfig -ConfigDir $ConfigDir -Name "freecad" -ServerObj ([PSCustomObject]@{
            command = (Get-UvxCommand)
            args    = @("freecad-mcp", "--freecadcmd", $fcCmdExe)
        })
        Add-SummaryEntry "Pacote: freecad" $(if ($ok) { "OK" } else { "AVISO" }) $fcDir.Name
    }

    function Install-PackDocs {
        $pipRes = Invoke-WithSpinner -Label "Instalando pacotes Python (apread, PyMuPDF, RapidOCR, Playwright)" -Action {
            & python -m pip install --upgrade "numpy<2,>=1.26.4" "opencv-python<4.12" apread pymupdf rapidocr-onnxruntime playwright
        }
        $pwRes = Invoke-WithSpinner -Label "Baixando navegador Chromium (Playwright)" -Action {
            & python -m playwright install chromium
        }
        $ok = ($pipRes.ExitCode -eq 0 -and $pwRes.ExitCode -eq 0)
        Add-SummaryEntry "Pacote: docs" $(if ($ok) { "OK" } else { "AVISO" }) "pip=$($pipRes.Elapsed), chromium=$($pwRes.Elapsed)"
    }

    function Install-PackDiagramas {
        $existing = Get-DrawioExe
        if ($existing) {
            Write-Host "  [OK] draw.io ja instalado: $existing" -ForegroundColor Green
            Add-SummaryEntry "Pacote: diagramas" "OK" "ja instalado"
        } else {
            $ok = Install-WingetPkg -Id "JGraph.Draw" -Label "draw.io"
            Add-SummaryEntry "Pacote: diagramas" $(if ($ok) { "OK" } else { "FALHA" }) "JGraph.Draw"
        }
    }

    function Install-PackOffice {
        param([string]$ConfigDir)
        if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
            $null = Install-WingetPkg -Id "OpenJS.NodeJS.LTS" -Label "Node.js LTS"
        }
        $excelOk = $false
        if (Get-Command npm -ErrorAction SilentlyContinue) {
            $npmRes = Invoke-WithSpinner -Label "Instalando @sbroenne/mcp-server-excel (npm global)" -Action {
                & npm install -g @sbroenne/mcp-server-excel
            }
            $excelEntry = Join-Path $env:APPDATA "npm\node_modules\@sbroenne\mcp-server-excel\bin\mcp-excel.js"
            if (Test-Path $excelEntry) {
                $excelOk = Set-McpServerConfig -ConfigDir $ConfigDir -Name "excel" -ServerObj ([PSCustomObject]@{
                    command = "node"
                    args    = @($excelEntry)
                })
            } elseif ($npmRes.ExitCode -ne 0) {
                Write-Host "  [AVISO] Falha ao instalar @sbroenne/mcp-server-excel." -ForegroundColor Yellow
            }
        } else {
            Write-Host "  [AVISO] npm indisponivel; pulando MCP 'excel'." -ForegroundColor Yellow
        }

        if (-not (Get-Command uvx -ErrorAction SilentlyContinue)) {
            $null = Install-WingetPkg -Id "astral-sh.uv" -Label "uv"
        }
        $credsPath = Join-Path $HOME ".gemini\gdocs\credentials.json"
        $gwOk = Set-McpServerConfig -ConfigDir $ConfigDir -Name "google-workspace" -ServerObj ([PSCustomObject]@{
            command = (Get-UvxCommand)
            args    = @("workspace-mcp", "--single-user", "--tools", "docs", "drive", "sheets", "slides", "forms")
            env     = [PSCustomObject]@{
                GOOGLE_CLIENT_SECRET_PATH = $credsPath
            }
        })
        if (-not (Test-Path $credsPath)) {
            Write-Host "  [INFO] Para autenticar Google Workspace, copie credentials.json para:" -ForegroundColor Gray
            Write-Host "         $credsPath" -ForegroundColor Gray
        }
        $note = if (Test-Path $credsPath) { "excel + google-workspace prontos" } else { "falta credentials.json Google" }
        Add-SummaryEntry "Pacote: office" $(if ($excelOk -and $gwOk) { "OK" } else { "AVISO" }) $note
    }

    function Install-PackTranscricao {
        if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
            $null = Install-WingetPkg -Id "astral-sh.uv" -Label "uv"
        }
        if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
            Add-SummaryEntry "Pacote: transcricao" "FALHA" "uv indisponivel"
            return
        }
        $trDir = Join-Path $HOME "transcricao_audio"
        $venvDir = Join-Path $trDir ".venv"
        $venvPy = Join-Path $venvDir "Scripts\python.exe"
        New-Item -ItemType Directory -Force -Path $trDir | Out-Null

        if (-not (Test-Path $venvPy)) {
            $venvRes = Invoke-WithSpinner -Label "Criando ambiente isolado Python 3.11 (uv venv)" -ArgumentList @($venvDir) -Action {
                param($vd)
                & uv venv $vd --python 3.11
            }
            if ($venvRes.ExitCode -ne 0) {
                Add-SummaryEntry "Pacote: transcricao" "FALHA" "erro ao criar venv 3.11"
                return
            }
        } else {
            Write-Host "  [OK] Venv Python 3.11 ja existe em $venvDir" -ForegroundColor Green
        }

        $wxRes = Invoke-WithSpinner -Label "Instalando WhisperX + PyTorch + imageio-ffmpeg (demora alguns minutos)" -ArgumentList @($venvPy) -Action {
            param($vp)
            & uv pip install --python $vp whisperx imageio-ffmpeg
        }
        if ($wxRes.ExitCode -eq 0) {
            Write-Host "  [INFO] Para diarizacao (pyannote), defina `$env:HF_TOKEN na sessao." -ForegroundColor Gray
            Add-SummaryEntry "Pacote: transcricao" "OK" "venv Python 3.11 ($($wxRes.Elapsed))"
        } else {
            Add-SummaryEntry "Pacote: transcricao" "FALHA" "codigo $($wxRes.ExitCode)"
        }
    }

    function Install-PackTerminalExtras {
        $okA = $true
        $okY = $true
        if (-not (Get-Command atuin -ErrorAction SilentlyContinue)) {
            $okA = Install-WingetPkg -Id "Atuinsh.Atuin" -Label "Atuin"
        } else {
            Write-Host "  [OK] Atuin ja instalado." -ForegroundColor Green
        }
        if (-not (Get-Command yazi -ErrorAction SilentlyContinue)) {
            $okY = Install-WingetPkg -Id "sxyazi.yazi" -Label "Yazi"
        } else {
            Write-Host "  [OK] Yazi ja instalado." -ForegroundColor Green
        }
        Add-SummaryEntry "Pacote: terminal-extras" $(if ($okA -and $okY) { "OK" } else { "AVISO" }) "Atuin + Yazi"
    }

    # -------------------- Catalogo e Menu de Pacotes -----------------

    $packCatalog = @(
        @{ Num = "1"; Id = "kicad";           Name = "KiCad 10 + MCP";        Size = "grande"; Desc = "PCB, JLCPCB e FreeRouting" },
        @{ Num = "2"; Id = "freecad";         Name = "FreeCAD + MCP 3D";      Size = "grande"; Desc = "CAD parametrico passo a passo" },
        @{ Num = "3"; Id = "docs";            Name = "Documentos e Leitura";  Size = "medio";  Desc = "apread, PyMuPDF, RapidOCR, Chromium" },
        @{ Num = "4"; Id = "diagramas";       Name = "Diagramas (draw.io)";   Size = "medio";  Desc = "Exportacao PNG/SVG/PDF via CLI" },
        @{ Num = "5"; Id = "office";          Name = "Excel + Google MCP";    Size = "leve";   Desc = "mcp-server-excel e workspace-mcp" },
        @{ Num = "6"; Id = "transcricao";     Name = "Transcricao WhisperX";  Size = "grande"; Desc = "Venv Python 3.11 + PyTorch + ffmpeg" },
        @{ Num = "7"; Id = "terminal-extras"; Name = "Terminal Extras";       Size = "leve";   Desc = "Atuin (historico) e Yazi (arquivos)" }
    )

    function Resolve-SelectedPacks {
        if ($Minimal) { return @() }
        if ($All) { return @($packCatalog | ForEach-Object { $_.Id }) }
        if ($Packs -and $Packs.Count -gt 0) {
            $validIds = @($packCatalog | ForEach-Object { $_.Id })
            $parsed = @()
            foreach ($entry in $Packs) {
                foreach ($token in ($entry -split ',')) {
                    $id = $token.Trim().ToLower()
                    if (-not $id) { continue }
                    if ($validIds -contains $id) {
                        if ($parsed -notcontains $id) { $parsed += $id }
                    } else {
                        Write-Host "  [AVISO] Pacote desconhecido ignorado: '$id'" -ForegroundColor Yellow
                    }
                }
            }
            return $parsed
        }

        Write-Host "  Verificando o que ja esta instalado neste PC..." -ForegroundColor DarkGray
        $statusMap = @{}
        foreach ($p in $packCatalog) {
            $statusMap[$p.Id] = Test-PackInstalled -PackId $p.Id
        }

        Write-Host ""
        Write-Host "  #  Pacote                  Peso     Status           O que inclui" -ForegroundColor Cyan
        Write-Host "  -  ----------------------  -------  ---------------  ------------------------------------" -ForegroundColor DarkCyan
        foreach ($p in $packCatalog) {
            $stText = if ($statusMap[$p.Id]) { "ja instalado" } else { "nao instalado" }
            $stColor = if ($statusMap[$p.Id]) { "Green" } else { "Gray" }
            Write-Host -NoNewline ("  [{0}] {1,-22} {2,-7}  " -f $p.Num, $p.Name, $p.Size) -ForegroundColor White
            Write-Host -NoNewline ("{0,-15}  " -f $stText) -ForegroundColor $stColor
            Write-Host $p.Desc -ForegroundColor DarkGray
        }
        Write-Host ""
        Write-Host "  Opcoes: numeros (ex: 1,3,5) | F = so o que falta | T = todos | Enter = pular" -ForegroundColor Yellow
        $choice = Read-Host "  Sua escolha"
        if ([string]::IsNullOrWhiteSpace($choice)) { return @() }
        $upper = $choice.Trim().ToUpper()
        if ($upper -eq "T" -or $upper -eq "ALL") {
            return @($packCatalog | ForEach-Object { $_.Id })
        }
        if ($upper -eq "F") {
            return @($packCatalog | Where-Object { -not $statusMap[$_.Id] } | ForEach-Object { $_.Id })
        }

        $selected = @()
        foreach ($token in ($choice -split ',')) {
            $t = $token.Trim().ToLower()
            if (-not $t) { continue }
            $match = $packCatalog | Where-Object { $_.Num -eq $t -or $_.Id -eq $t } | Select-Object -First 1
            if ($match) {
                if ($selected -notcontains $match.Id) { $selected += $match.Id }
            } else {
                Write-Host "  [AVISO] Opcao invalida ignorada: '$t'" -ForegroundColor Yellow
            }
        }
        return $selected
    }

    # ========================= INICIO ===============================

    $modeLabel = if ($Minimal) {
        "Minimal (somente essencial)"
    } elseif ($All) {
        "Completo (essencial + todos os pacotes)"
    } elseif ($Packs -and $Packs.Count -gt 0) {
        "Personalizado ($($Packs -join ','))"
    } else {
        "Interativo (essencial + menu de pacotes)"
    }
    Write-BannerHeader -ModeLabel $modeLabel

    # ==================== FASE 1: ESSENCIAL =========================
    Show-PhaseHeader -Title "FASE 1 DE 3  |  Essencial do Guri" -Description "Prepara a base obrigatoria para o assistente funcionar em qualquer PC."
    $coreTotal = 6

    # 1/6 Git, Python, Antigravity CLI
    Show-Step -Current 1 -Total $coreTotal -Title "Dependencias base (Git, Python, Antigravity CLI)" -Detail "Confere ou instala as 3 ferramentas basicas do sistema."
    Ensure-PowerShellExecutionPolicy
    $hasWinget = [bool](Get-Command winget -ErrorAction SilentlyContinue)

    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        if ($hasWinget) { $null = Install-WingetPkg -Id "Git.Git" -Label "Git" }
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
            throw "Instale o Git (winget install --id Git.Git -e) e execute novamente."
        }
    }
    Write-Host "  [OK] Git: $(git --version)" -ForegroundColor Green

    Disable-WindowsStorePythonAliases
    if (-not (Ensure-PythonInPath)) {
        if ($hasWinget) { $null = Install-WingetPkg -Id "Python.Python.3.12" -Label "Python 3.12" }
        if (-not (Ensure-PythonInPath)) {
            throw "Instale o Python 3.10+ (winget install --id Python.Python.3.12 -e) e execute novamente."
        }
    }
    Write-Host "  [OK] Python: $(python --version 2>&1)" -ForegroundColor Green

    $localAppData = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
    $agyBinPath = Join-Path $localAppData "agy\bin"
    $agyInstalled = [bool](Get-Command agy -ErrorAction SilentlyContinue) -or (Test-Path "$agyBinPath\agy.exe")
    if (-not $agyInstalled) {
        try {
            $agyScript = Invoke-RestMethod -Uri "https://antigravity.google/cli/install.ps1" -ErrorAction Stop
            $null = Invoke-WithSpinner -Label "Instalando Antigravity CLI (agy)" -ArgumentList @($agyScript) -Action {
                param($code)
                & ([scriptblock]::Create($code))
            }
            Update-SessionPath
            $agyInstalled = [bool](Get-Command agy -ErrorAction SilentlyContinue) -or (Test-Path "$agyBinPath\agy.exe")
        } catch {
            Write-Host "  [AVISO] Nao foi possivel baixar o instalador do agy: $_" -ForegroundColor Yellow
        }
    }
    if ($agyInstalled) {
        Write-Host "  [OK] Antigravity CLI (agy) disponivel." -ForegroundColor Green
        Add-SummaryEntry "Essencial: Base" "OK" "Git, Python, agy"
    } else {
        Write-Host "  [INFO] Instale depois: irm https://antigravity.google/cli/install.ps1 | iex" -ForegroundColor Gray
        Add-SummaryEntry "Essencial: Base" "AVISO" "agy pendente"
    }

    # 2/6 Repositorio do cerebro
    $configPath = Join-Path $HOME ".gemini\config"
    Show-Step -Current 2 -Total $coreTotal -Title "Cerebro do Guri ($configPath)" -Detail "Clona ou atualiza regras, skills, agentes e hooks."
    if (-not (Test-Path $configPath)) { New-Item -ItemType Directory -Path $configPath -Force | Out-Null }

    $safeDir = ($configPath -replace '\\', '/')
    $existingSafeDirs = @(& git config --global --get-all safe.directory 2>$null)
    if ($existingSafeDirs -notcontains $safeDir) {
        & git config --global --add safe.directory $safeDir 2>$null
    }

    $cleanCompName = ($env:COMPUTERNAME -replace '[^a-zA-Z0-9-]', '').ToLower()
    $localHostname = $null
    $localCliHostname = $null
    if (Test-Path "$configPath\config.json") {
        try {
            $rawConfig = Get-Content "$configPath\config.json" -Raw -ErrorAction SilentlyContinue | ConvertFrom-Json
            if ($rawConfig.userSettings.remoteControlHostname -and $rawConfig.userSettings.remoteControlHostname -like "$cleanCompName-*") {
                $localHostname = $rawConfig.userSettings.remoteControlHostname
            }
            if ($rawConfig.userSettings.cliRemoteControlHostname -and $rawConfig.userSettings.cliRemoteControlHostname -like "$cleanCompName-*") {
                $localCliHostname = $rawConfig.userSettings.cliRemoteControlHostname
            }
        } catch {}
    }
    if (-not $localHostname) { $localHostname = "$cleanCompName-shard" }
    if (-not $localCliHostname) { $localCliHostname = "$cleanCompName-cli" }

    if (Test-Path "$configPath\.git") {
        $pullRes = Invoke-WithSpinner -Label "Atualizando cerebro (git pull --ff-only origin main)" -ArgumentList @($configPath) -Action {
            param($dir)
            & git -C $dir pull --ff-only origin main
        }
        Add-SummaryEntry "Essencial: Cerebro Git" $(if ($pullRes.ExitCode -eq 0) { "OK" } else { "AVISO" }) "git pull ($($pullRes.Elapsed))"
    } else {
        $cloneRes = Invoke-WithSpinner -Label "Baixando repositorio do Guri" -ArgumentList @($configPath, $RepoUrl) -Action {
            param($dir, $url)
            & git -C $dir init --quiet
            & git -C $dir remote add origin $url 2>$null
            & git -C $dir fetch origin main --quiet
            if ($LASTEXITCODE -ne 0) { throw "git fetch falhou (codigo $LASTEXITCODE)" }
            & git -C $dir checkout -f -B main origin/main --quiet
            if ($LASTEXITCODE -ne 0) { throw "git checkout falhou (codigo $LASTEXITCODE)" }
            & git -C $dir branch --set-upstream-to=origin/main main 2>$null
        }
        if ($cloneRes.ExitCode -ne 0) { throw "Falha ao sincronizar $RepoUrl em $configPath." }
        Add-SummaryEntry "Essencial: Cerebro Git" "OK" "clonado ($($cloneRes.Elapsed))"
    }

    & git -C "$configPath" config core.hooksPath skills/guri-core/hooks 2>$null
    if (Test-Path "$configPath\config.json") {
        try {
            $cfg = Get-Content "$configPath\config.json" -Raw | ConvertFrom-Json
            if (-not $cfg.userSettings) {
                $cfg | Add-Member -MemberType NoteProperty -Name "userSettings" -Value ([PSCustomObject]@{}) -Force
            }
            $cfg.userSettings | Add-Member -MemberType NoteProperty -Name "remoteControlHostname" -Value $localHostname -Force
            $cfg.userSettings | Add-Member -MemberType NoteProperty -Name "cliRemoteControlHostname" -Value $localCliHostname -Force
            Write-Utf8NoBom -Path "$configPath\config.json" -Content (($cfg | ConvertTo-Json -Depth 10) + "`n")
            & git -C "$configPath" update-index --skip-worktree config.json 2>$null
            Write-Host "  [OK] Hostnames locais protegidos: $localHostname / $localCliHostname" -ForegroundColor Green
        } catch {}
    }
    Sanitize-McpConfig -ConfigDir $configPath

    # 3/6 Executaveis globais
    Show-Step -Current 3 -Total $coreTotal -Title "Atalhos globais (guri e opt)" -Detail "Cria launchers para abrir o assistente e economizar tokens de qualquer pasta."
    $targetBinDir = if (Test-Path $agyBinPath) {
        $agyBinPath
    } elseif (Test-Path "$HOME\.gemini\antigravity-cli\bin") {
        "$HOME\.gemini\antigravity-cli\bin"
    } else {
        $fallbackBin = Join-Path $HOME "bin"
        if (-not (Test-Path $fallbackBin)) { New-Item -ItemType Directory -Path $fallbackBin -Force | Out-Null }
        $fallbackBin
    }
    Add-UserPathEntry -Entry $targetBinDir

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
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 "%USERPROFILE%\.gemini\config\skills\guri-core\scripts\banner.py"
) else (
    python "%USERPROFILE%\.gemini\config\skills\guri-core\scripts\banner.py"
)
agy %*
'@
    $optBatContent = @'
@echo off
set "PYTHONPATH=%USERPROFILE%\.gemini\config\skills\token-optimization\scripts"
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 -m token_optimizer %*
) else (
    python -m token_optimizer %*
)
'@
    Set-Content -Path "$targetBinDir\guri.cmd" -Value $guriBatContent -Encoding ASCII
    Set-Content -Path "$targetBinDir\opt.cmd" -Value $optBatContent -Encoding ASCII
    Write-Host "  [OK] Launchers criados em: $targetBinDir" -ForegroundColor Green
    Add-SummaryEntry "Essencial: Launchers" "OK" "guri.cmd, opt.cmd"

    # 4/6 Perfil PowerShell
    Show-Step -Current 4 -Total $coreTotal -Title "Integracao com PowerShell" -Detail "Adiciona funcoes 'guri', 'guri-salvar' e stack de terminal ao perfil."
    $setupProfileScript = Join-Path $configPath "skills\guri-core\scripts\setup.ps1"
    if (Test-Path $setupProfileScript) {
        try {
            & $setupProfileScript | Out-Null
            Write-Host "  [OK] Perfil PowerShell atualizado." -ForegroundColor Green
            Add-SummaryEntry "Essencial: Perfil PS" "OK" "setup.ps1"
        } catch {
            Write-Host "  [AVISO] Falha ao atualizar perfil PowerShell: $($_.Exception.Message)" -ForegroundColor Yellow
            Add-SummaryEntry "Essencial: Perfil PS" "AVISO" $_.Exception.Message
        }
    } else {
        Write-Host "  [AVISO] setup.ps1 nao encontrado." -ForegroundColor Yellow
        Add-SummaryEntry "Essencial: Perfil PS" "AVISO" "setup.ps1 ausente"
    }

    # 5/6 Stack Python base + CLI moderna + delta
    Show-Step -Current 5 -Total $coreTotal -Title "Stack Python base, CLIs e Git delta" -Detail "Instala bibliotecas TUI (rich, textual, plotext) e ferramentas CLI (rg, fd, bat, fzf...)."
    $tuiInstaller = Join-Path $configPath "skills\guri-core\terminal\instalar_stack_tui.ps1"
    if (Test-Path $tuiInstaller) {
        $tuiRes = Invoke-WithSpinner -Label "Validando stack Python base + 13 CLIs WinGet" -ArgumentList @($tuiInstaller, [bool]$SkipCliStack) -Action {
            param($scriptPath, $skipCli)
            if ($skipCli) { & $scriptPath -SkipCli } else { & $scriptPath }
        }
        Update-SessionPath
        Add-SummaryEntry "Essencial: Stack CLI/TUI" $(if ($tuiRes.ExitCode -eq 0) { "OK" } else { "AVISO" }) "elapsed=$($tuiRes.Elapsed)"
    } else {
        Write-Host "  [AVISO] instalar_stack_tui.ps1 nao encontrado." -ForegroundColor Yellow
        Add-SummaryEntry "Essencial: Stack CLI/TUI" "AVISO" "script ausente"
    }

    # 6/6 Segundo Cerebro
    Show-Step -Current 6 -Total $coreTotal -Title "Cofre local (Segundo Cerebro)" -Detail "Garante a estrutura de pastas Markdown e arquivos iniciais (sem sobrescrever)."
    $vaultDir = if ($env:SEGUNDO_CEREBRO_DIR) { $env:SEGUNDO_CEREBRO_DIR } else { Join-Path $HOME "Segundo_Cerebro" }
    foreach ($sub in @("00-Entrada", "Projetos", "Conhecimento", "Processos", "Reunioes", "Pessoal", "Ideias", "Memoria")) {
        $subPath = Join-Path $vaultDir $sub
        if (-not (Test-Path $subPath)) { New-Item -ItemType Directory -Path $subPath -Force | Out-Null }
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
        if (-not (Test-Path $fullPath)) { Write-Utf8NoBom -Path $fullPath -Content $seedFiles[$relPath] }
    }
    Write-Host "  [OK] Segundo Cerebro pronto em: $vaultDir" -ForegroundColor Green
    Add-SummaryEntry "Essencial: Segundo Cerebro" "OK" $vaultDir

    # ================= FASE 2: PACOTES OPCIONAIS ====================
    Show-PhaseHeader -Title "FASE 2 DE 3  |  Pacotes opcionais" -Description "Instale apenas as areas que voce vai usar nesta maquina."
    $selectedPacks = @(Resolve-SelectedPacks)

    if ($selectedPacks.Count -gt 0) {
        Write-Host ""
        Write-Host "  Fila de instalacao ($($selectedPacks.Count)): $($selectedPacks -join ', ')" -ForegroundColor Cyan
        $packTotal = $selectedPacks.Count
        $packIdx = 0
        foreach ($packId in $selectedPacks) {
            $packIdx++
            $meta = $packCatalog | Where-Object { $_.Id -eq $packId } | Select-Object -First 1
            Show-Step -Current $packIdx -Total $packTotal -Title ("Pacote: " + $meta.Name) -Detail $meta.Desc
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
    } else {
        Write-Host "  [INFO] Nenhum pacote opcional selecionado agora." -ForegroundColor Gray
        Write-Host "         Voce pode adicionar depois com: .\instalar_guri.ps1 -Packs kicad,docs" -ForegroundColor DarkGray
    }

    # ================= FASE 3: VALIDACAO FINAL ======================
    Show-PhaseHeader -Title "FASE 3 DE 3  |  Verificacao final" -Description "Confirma a integridade do repositorio e resume tudo que foi feito."

    $bannerScript = "$configPath\skills\guri-core\scripts\banner.py"
    if (Test-Path $bannerScript) { & python "$bannerScript" }

    $validationOk = $true
    $validatorScript = "$configPath\skills\guri-core\scripts\validate_repo.py"
    if (Test-Path $validatorScript) {
        & python "$validatorScript"
        $validationOk = ($LASTEXITCODE -eq 0)
        Add-SummaryEntry "Gate: validate_repo.py" $(if ($validationOk) { "OK" } else { "AVISO" }) $(if ($validationOk) { "integro" } else { "codigo $LASTEXITCODE" })
    }

    $script:TotalStart.Stop()
    $totalElapsed = Format-Elapsed $script:TotalStart.Elapsed

    Write-Host ""
    Write-Host "+==============================================================+" -ForegroundColor Cyan
    Write-Host ("|  RESUMO DA INSTALACAO  (tempo total: {0})                  |" -f $totalElapsed) -ForegroundColor Cyan
    Write-Host "+==============================================================+" -ForegroundColor Cyan
    foreach ($entry in $script:InstallLog) {
        $color = switch ($entry.Status) {
            "OK"    { "Green" }
            "AVISO" { "Yellow" }
            default { "Red" }
        }
        $tag = ("[{0}]" -f $entry.Status).PadRight(7)
        Write-Host -NoNewline "  $tag " -ForegroundColor $color
        Write-Host ("{0,-28} {1}" -f $entry.Item, $entry.Detail) -ForegroundColor White
    }
    Write-Host "+==============================================================+" -ForegroundColor Cyan

    Write-Host ""
    Write-Host "Proximos passos:" -ForegroundColor White
    Write-Host "  1. Abra um novo terminal para carregar o PATH e o prompt Starship." -ForegroundColor Yellow
    Write-Host "  2. Digite 'guri' para iniciar ou 'guri-validar' para auditar o repo." -ForegroundColor Cyan
    if ($selectedPacks -contains "office") {
        Write-Host "  3. Google Workspace: copie credentials.json para $HOME\.gemini\gdocs\credentials.json" -ForegroundColor Gray
    }
    if ($selectedPacks -contains "transcricao") {
        Write-Host "  4. WhisperX diarizacao: defina `$env:HF_TOKEN na sessao antes de transcrever." -ForegroundColor Gray
    }
    $gitUser = (& git config --global user.name 2>$null)
    $gitEmail = (& git config --global user.email 2>$null)
    if ([string]::IsNullOrWhiteSpace($gitUser) -or [string]::IsNullOrWhiteSpace($gitEmail)) {
        Write-Host "  * Identidade Git pendente (necessaria para 'guri-salvar' e 'sync.bat'):" -ForegroundColor Yellow
        Write-Host "    git config --global user.name `"Seu Nome`"" -ForegroundColor DarkGray
        Write-Host "    git config --global user.email `"seu@email.com`"" -ForegroundColor DarkGray
    }
    Write-Host "  * Adicionar pacotes depois: .\instalar_guri.ps1 -Packs kicad,freecad,docs" -ForegroundColor DarkGray
    Write-Host ""
} finally {
    $ErrorActionPreference = $prevErrorAction
}
