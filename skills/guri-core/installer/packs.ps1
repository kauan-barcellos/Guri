#Requires -Version 5.1
# Guri Installer - Deteccao dinamica, MCP config e pacotes opcionais

function Get-KiCadBin {
    $localApp = if (Test-Path Env:LOCALAPPDATA) { [string]$env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
    $roots = @("C:\Program Files\KiCad", (Join-Path $localApp "Programs\KiCad"))
    $cands = foreach ($r in $roots) {
        if (Test-Path -LiteralPath $r) {
            Get-ChildItem -Path $r -Directory -ErrorAction SilentlyContinue |
                Sort-Object Name -Descending |
                ForEach-Object { Join-Path $_.FullName "bin" }
        }
    }
    return ($cands | Where-Object { Test-Path -LiteralPath (Join-Path $_ "kicad-cli.exe") } | Select-Object -First 1)
}

function Get-FreeCADDir {
    $localApp = if (Test-Path Env:LOCALAPPDATA) { [string]$env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
    $roots = @("C:\Program Files", (Join-Path $localApp "Programs"))
    return ($roots | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object {
        Get-ChildItem -Path $_ -Filter "FreeCAD*" -Directory -ErrorAction SilentlyContinue
    } | Sort-Object Name -Descending | Select-Object -First 1)
}

function Get-DrawioExe {
    $localApp = if (Test-Path Env:LOCALAPPDATA) { [string]$env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
    $cands = @(
        "C:\Program Files\draw.io\draw.io.exe",
        (Join-Path $localApp "Programs\draw.io\draw.io.exe"),
        "C:\Program Files (x86)\draw.io\draw.io.exe"
    )
    return ($cands | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1)
}

function Get-JavaHome {
    if ((Test-Path Env:JAVA_HOME) -and (Test-Path -LiteralPath $env:JAVA_HOME)) {
        return [string]$env:JAVA_HOME
    }
    $root = "C:\Program Files\Eclipse Adoptium"
    if (Test-Path -LiteralPath $root) {
        $jre = Get-ChildItem -Path $root -Filter "jre-*" -Directory -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending | Select-Object -First 1
        if ($jre) { return $jre.FullName }
    }
    return $null
}

function Get-UvxCommand {
    $found = Get-Command uvx -ErrorAction SilentlyContinue
    if ($found) { return $found.Source }
    $localApp = if (Test-Path Env:LOCALAPPDATA) { [string]$env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
    $hermes = Join-Path $localApp "hermes\bin\uvx.exe"
    if (Test-Path -LiteralPath $hermes) { return $hermes }
    return "uvx"
}

function Sanitize-McpConfig {
    param([string]$ConfigDir, [switch]$DryRun)
    $mcpPath = Join-Path $ConfigDir "mcp_config.json"
    if (-not (Test-Path -LiteralPath $mcpPath)) { return }
    try {
        $mcpJson = Get-Content -LiteralPath $mcpPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if (-not $mcpJson -or -not $mcpJson.PSObject.Properties["mcpServers"] -or -not $mcpJson.mcpServers) { return }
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
            if ($valid -and $srv.PSObject.Properties["args"] -and $srv.args) {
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
            if ($DryRun) {
                Write-Host "  [WHATIF] Removeria MCPs orfaos: $($removed -join ', ')" -ForegroundColor DarkGray
                return
            }
            $mcpJson.mcpServers = $cleanServers
            Write-FileAtomic -Path $mcpPath -Content (($mcpJson | ConvertTo-Json -Depth 10) + "`n") -ValidateJson
            Write-Host "  [INFO] MCPs sem binario local removidos de mcp_config.json: $($removed -join ', ')" -ForegroundColor Gray
        }
    } catch {
        Write-Host "  [AVISO] Nao foi possivel sanitizar mcp_config.json: $($_.Exception.Message)" -ForegroundColor Yellow
    }
}

function Set-McpServerConfig {
    param([string]$ConfigDir, [string]$Name, [PSCustomObject]$ServerObj)
    $mcpPath = Join-Path $ConfigDir "mcp_config.json"
    try {
        if (Test-Path -LiteralPath $mcpPath) {
            $mcpJson = Get-Content -LiteralPath $mcpPath -Raw -Encoding UTF8 | ConvertFrom-Json
        } else {
            $mcpJson = [PSCustomObject]@{ mcpServers = [PSCustomObject]@{} }
        }
        if (-not $mcpJson.PSObject.Properties["mcpServers"] -or -not $mcpJson.mcpServers) {
            $mcpJson | Add-Member -MemberType NoteProperty -Name "mcpServers" -Value ([PSCustomObject]@{}) -Force
        }
        $mcpJson.mcpServers | Add-Member -MemberType NoteProperty -Name $Name -Value $ServerObj -Force
        Write-FileAtomic -Path $mcpPath -Content (($mcpJson | ConvertTo-Json -Depth 10) + "`n") -ValidateJson
        Write-Host "  [OK] MCP '$Name' salvo em mcp_config.json." -ForegroundColor Green
        return $true
    } catch {
        Write-Host "  [AVISO] Erro ao configurar MCP '$Name': $_" -ForegroundColor Yellow
        return $false
    }
}

function Get-PackCatalog {
    return @(
        @{ Num = "1"; Id = "kicad";           Name = "KiCad + MCP";           Size = "grande"; Desc = "PCB, JLCPCB e FreeRouting" },
        @{ Num = "2"; Id = "freecad";         Name = "FreeCAD + MCP 3D";      Size = "grande"; Desc = "CAD parametrico passo a passo" },
        @{ Num = "3"; Id = "docs";            Name = "Documentos e Leitura";  Size = "medio";  Desc = "apread, PyMuPDF, RapidOCR, Chromium" },
        @{ Num = "4"; Id = "diagramas";       Name = "Diagramas (draw.io)";   Size = "medio";  Desc = "Exportacao PNG/SVG/PDF via CLI" },
        @{ Num = "5"; Id = "office";          Name = "Excel + Google MCP";    Size = "leve";   Desc = "mcp-server-excel e workspace-mcp" },
        @{ Num = "6"; Id = "transcricao";     Name = "Transcricao WhisperX";  Size = "grande"; Desc = "Venv Python 3.11 + PyTorch + ffmpeg" },
        @{ Num = "7"; Id = "terminal-extras"; Name = "Terminal Extras";       Size = "leve";   Desc = "Atuin (historico) e Yazi (arquivos)" }
    )
}

function Test-PackInstalled {
    param([string]$PackId)
    switch ($PackId) {
        "kicad"           { return ([bool](Get-KiCadBin) -and (Test-Path "C:\AI_Tools\KiCAD-MCP-Server\dist\index.js")) }
        "freecad"         { return [bool](Get-FreeCADDir) }
        "docs" {
            try {
                & python -c "import apread, pymupdf, rapidocr_onnxruntime, playwright" 2>$null
                return ($LASTEXITCODE -eq 0)
            } catch { return $false }
        }
        "diagramas"       { return [bool](Get-DrawioExe) }
        "office"          { return (Test-Path (Join-Path $env:APPDATA "npm\node_modules\@sbroenne\mcp-server-excel\bin\mcp-excel.js")) }
        "transcricao"     { return (Test-Path (Join-Path $HOME "transcricao_audio\.venv\Scripts\python.exe")) }
        "terminal-extras" { return ([bool](Get-Command atuin -ErrorAction SilentlyContinue) -and [bool](Get-Command yazi -ErrorAction SilentlyContinue)) }
    }
    return $false
}

function Resolve-SelectedPacks {
    param(
        [array]$Catalog,
        [string[]]$RequestedPacks,
        [switch]$AllPacks,
        [switch]$MinimalMode
    )
    if ($MinimalMode) { return @() }
    if ($AllPacks) { return @($Catalog | ForEach-Object { $_.Id }) }
    if ($RequestedPacks -and $RequestedPacks.Count -gt 0) {
        $valid = @($Catalog | ForEach-Object { $_.Id })
        $out = @()
        foreach ($raw in $RequestedPacks) {
            foreach ($tok in ($raw -split ',')) {
                $id = $tok.Trim().ToLower()
                if ($valid -contains $id -and $out -notcontains $id) { $out += $id }
                elseif ($id) { Write-Host "  [AVISO] Pacote desconhecido ignorado: '$id'" -ForegroundColor Yellow }
            }
        }
        return $out
    }
    if (($env:TERM -eq "dumb") -or [Console]::IsOutputRedirected) { return @() }

    Write-Host "  Checando o que ja esta instalado neste PC..." -ForegroundColor DarkGray
    $statusMap = @{}
    foreach ($p in $Catalog) { $statusMap[$p.Id] = Test-PackInstalled -PackId $p.Id }

    Write-Host ""
    Write-Host "  #  Pacote                  Peso     Status           O que inclui" -ForegroundColor Cyan
    Write-Host "  -  ----------------------  -------  ---------------  ------------------------------------" -ForegroundColor DarkCyan
    foreach ($p in $Catalog) {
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
    if ($upper -eq "T" -or $upper -eq "ALL") { return @($Catalog | ForEach-Object { $_.Id }) }
    if ($upper -eq "F") { return @($Catalog | Where-Object { -not $statusMap[$_.Id] } | ForEach-Object { $_.Id }) }

    $selected = @()
    foreach ($token in ($choice -split ',')) {
        $t = $token.Trim().ToLower()
        if (-not $t) { continue }
        $match = $Catalog | Where-Object { $_.Num -eq $t -or $_.Id -eq $t } | Select-Object -First 1
        if ($match) {
            if ($selected -notcontains $match.Id) { $selected += $match.Id }
        } else {
            Write-Host "  [AVISO] Opcao invalida ignorada: '$t'" -ForegroundColor Yellow
        }
    }
    return $selected
}

function Install-PackKiCad {
    param([string]$ConfigDir)
    $kicadBin = Get-KiCadBin
    if (-not $kicadBin) {
        $null = Install-WingetPkg -Id "KiCad.KiCad" -Label "KiCad"
        $kicadBin = Get-KiCadBin
    } else {
        Write-Host "  [OK] KiCad ja instalado: $kicadBin" -ForegroundColor Green
    }
    $javaHome = Get-JavaHome
    if ($javaHome) { Write-Host "  [OK] JAVA_HOME detectado: $javaHome" -ForegroundColor Green }
    else { Write-Host "  [INFO] Java JRE ausente (necessario apenas para FreeRouting)." -ForegroundColor Gray }

    $mcpDir = "C:\AI_Tools\KiCAD-MCP-Server"
    $mcpDist = Join-Path $mcpDir "dist\index.js"
    $mcpPy = Join-Path $mcpDir "venv\Scripts\python.exe"
    if ((Test-Path -LiteralPath $mcpDist) -and $kicadBin) {
        $envObj = [PSCustomObject]@{
            PYTHON_PATH    = $mcpPy
            PYTHONPATH     = (Join-Path $kicadBin "Lib\site-packages")
            KICAD_CLI_PATH = (Join-Path $kicadBin "kicad-cli.exe")
        }
        if ($javaHome) { $envObj | Add-Member -MemberType NoteProperty -Name "JAVA_HOME" -Value $javaHome -Force }
        $ok = Set-McpServerConfig -ConfigDir $ConfigDir -Name "kicad" -ServerObj ([PSCustomObject]@{
            command = "node"; args = @($mcpDist); env = $envObj
        })
        Add-SummaryEntry "Pacote: kicad" $(if ($ok) { "OK" } else { "AVISO" }) "KiCad + MCP" $(if (-not $ok) { "Revise mcp_config.json" } else { "" })
    } else {
        Add-SummaryEntry "Pacote: kicad" "AVISO" "falta C:\AI_Tools\KiCAD-MCP-Server" "Clone/compile o KiCAD-MCP-Server em C:\AI_Tools\KiCAD-MCP-Server"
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
        Add-SummaryEntry "Pacote: freecad" "FALHA" "FreeCAD nao encontrado" "winget install --id FreeCAD.FreeCAD -e"
        return
    }
    $freecadBin = Join-Path $fcDir.FullName "bin"
    $fcCmdExe = Join-Path $freecadBin "freecadcmd.exe"
    if (-not (Test-Path -LiteralPath $fcCmdExe)) { $fcCmdExe = Join-Path $freecadBin "FreeCADCmd.exe" }
    Add-UserPathEntry -Entry $freecadBin
    if ($TargetBinDir) {
        Write-Utf8NoBom -Path "$TargetBinDir\freecad.cmd" -Content "@start `"`" `"$freecadBin\FreeCAD.exe`" %*`r`n"
        Write-Utf8NoBom -Path "$TargetBinDir\freecadcmd.cmd" -Content "@`"$fcCmdExe`" %*`r`n"
    }
    $fcBase = Join-Path $env:APPDATA "FreeCAD"
    $fcAppData = Get-ChildItem $fcBase -Filter "v*" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1 -ExpandProperty FullName
    if (-not $fcAppData) { $fcAppData = Join-Path $fcBase "v1-1" }
    $fcMod = Join-Path $fcAppData "Mod\FreeCADMCP"
    if (-not (Test-Path -LiteralPath $fcMod)) {
        New-Item -ItemType Directory -Path (Join-Path $fcAppData "Mod") -Force | Out-Null
        $bundled = Join-Path $ConfigDir "assets\FreeCADMCP"
        if (Test-Path -LiteralPath $bundled) {
            Copy-Item -Recurse -Force $bundled $fcMod
        } else {
            $tmpFc = Join-Path $env:TEMP ("fc-mcp-" + [Guid]::NewGuid().ToString("N"))
            try {
                $cloneRes = Invoke-WithSpinner -Label "Baixando addon FreeCADMCP" -ArgumentList @($tmpFc) -Action {
                    param($dest)
                    & git clone --depth 1 https://github.com/neka-nat/freecad-mcp.git $dest --quiet
                }
                if ($cloneRes.ExitCode -eq 0 -and (Test-Path "$tmpFc\addon\FreeCADMCP")) {
                    Copy-Item -Recurse -Force "$tmpFc\addon\FreeCADMCP" $fcMod
                }
            } finally {
                Remove-Item -Recurse -Force $tmpFc -ErrorAction SilentlyContinue
            }
        }
    }
    $mcpSettingsFile = Join-Path $fcAppData "freecad_mcp_settings.json"
    $settingsObj = [PSCustomObject]@{ remote_enabled = $false; allowed_ips = "127.0.0.1"; auto_start_rpc = $true; auth_token = "" }
    if (Test-Path -LiteralPath $mcpSettingsFile) {
        try {
            $existing = Get-Content -LiteralPath $mcpSettingsFile -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($existing) {
                $existing | Add-Member -MemberType NoteProperty -Name "auto_start_rpc" -Value $true -Force
                $settingsObj = $existing
            }
        } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "freecad_mcp_settings.json: $m" }
    }
    Write-FileAtomic -Path $mcpSettingsFile -Content (($settingsObj | ConvertTo-Json -Depth 5) + "`n") -ValidateJson
    $ok = Set-McpServerConfig -ConfigDir $ConfigDir -Name "freecad" -ServerObj ([PSCustomObject]@{
        command = (Get-UvxCommand); args = @("freecad-mcp", "--freecadcmd", $fcCmdExe)
    })
    Add-SummaryEntry "Pacote: freecad" $(if ($ok) { "OK" } else { "AVISO" }) $fcDir.Name
}

function Install-PackDocs {
    $pipRes = Invoke-WithSpinner -Label "Instalando pacotes Python (versoes pinadas)" -Action {
        & python -m pip install "numpy==1.26.4" "opencv-python==4.11.0.86" "apread==1.1.3" "pymupdf==2.3" "rapidocr-onnxruntime==1.4.4" "playwright==1.66.1"
    }
    $pwRes = Invoke-WithSpinner -Label "Baixando navegador Chromium (Playwright)" -Action {
        & python -m playwright install chromium
    }
    $ok = ($pipRes.ExitCode -eq 0 -and $pwRes.ExitCode -eq 0)
    Add-SummaryEntry "Pacote: docs" $(if ($ok) { "OK" } else { "AVISO" }) "pip=$($pipRes.Elapsed), chromium=$($pwRes.Elapsed)" $(if (-not $ok) { "python -m pip install numpy==1.26.4 opencv-python==4.11.0.86 apread==1.1.3 pymupdf==2.3 rapidocr-onnxruntime==1.4.4 playwright==1.66.1" } else { "" })
}

function Install-PackDiagramas {
    $existing = Get-DrawioExe
    if ($existing) {
        Write-Host "  [OK] draw.io ja instalado: $existing" -ForegroundColor Green
        Add-SummaryEntry "Pacote: diagramas" "OK" "ja instalado"
    } else {
        $ok = Install-WingetPkg -Id "JGraph.Draw" -Label "draw.io"
        Add-SummaryEntry "Pacote: diagramas" $(if ($ok) { "OK" } else { "FALHA" }) "JGraph.Draw" $(if (-not $ok) { "winget install --id JGraph.Draw -e" } else { "" })
    }
}

function Install-PackOffice {
    param([string]$ConfigDir)
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        $null = Install-WingetPkg -Id "OpenJS.NodeJS.LTS" -Label "Node.js LTS"
    }
    $excelOk = $false
    if (Get-Command npm -ErrorAction SilentlyContinue) {
        $npmRes = Invoke-WithSpinner -Label "Instalando @sbroenne/mcp-server-excel@2.6.13 (npm global)" -Action {
            & npm install -g "@sbroenne/mcp-server-excel@2.6.13"
        }
        $excelEntry = Join-Path $env:APPDATA "npm\node_modules\@sbroenne\mcp-server-excel\bin\mcp-excel.js"
        if (Test-Path -LiteralPath $excelEntry) {
            $excelOk = Set-McpServerConfig -ConfigDir $ConfigDir -Name "excel" -ServerObj ([PSCustomObject]@{
                command = "node"; args = @($excelEntry)
            })
        } elseif ($npmRes.ExitCode -ne 0) {
            Write-Host "  [AVISO] Falha ao instalar @sbroenne/mcp-server-excel." -ForegroundColor Yellow
        }
    }
    if (-not (Get-Command uvx -ErrorAction SilentlyContinue)) {
        $null = Install-WingetPkg -Id "astral-sh.uv" -Label "uv"
    }
    $credsPath = Join-Path $HOME ".gemini\gdocs\credentials.json"
    $gwOk = Set-McpServerConfig -ConfigDir $ConfigDir -Name "google-workspace" -ServerObj ([PSCustomObject]@{
        command = (Get-UvxCommand)
        args    = @("workspace-mcp", "--single-user", "--tools", "docs", "drive", "sheets", "slides", "forms")
        env     = [PSCustomObject]@{ GOOGLE_CLIENT_SECRET_PATH = $credsPath }
    })
    $note = if (Test-Path -LiteralPath $credsPath) { "excel + google-workspace prontos" } else { "falta credentials.json Google" }
    $fix = if (-not (Test-Path -LiteralPath $credsPath)) { "Copie credentials.json para $credsPath" } else { "" }
    Add-SummaryEntry "Pacote: office" $(if ($excelOk -and $gwOk) { "OK" } else { "AVISO" }) $note $fix
}

function Install-PackTranscricao {
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        $null = Install-WingetPkg -Id "astral-sh.uv" -Label "uv"
    }
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        Add-SummaryEntry "Pacote: transcricao" "FALHA" "uv indisponivel" "winget install --id astral-sh.uv -e"
        return
    }
    $trDir = Join-Path $HOME "transcricao_audio"
    $venvDir = Join-Path $trDir ".venv"
    $venvPy = Join-Path $venvDir "Scripts\python.exe"
    New-Item -ItemType Directory -Force -Path $trDir | Out-Null
    if (-not (Test-Path -LiteralPath $venvPy)) {
        $venvRes = Invoke-WithSpinner -Label "Criando ambiente isolado Python 3.11 (uv venv)" -ArgumentList @($venvDir) -Action {
            param($vd); & uv venv $vd --python 3.11
        }
        if ($venvRes.ExitCode -ne 0) {
            Add-SummaryEntry "Pacote: transcricao" "FALHA" "erro ao criar venv 3.11" "uv venv `"$venvDir`" --python 3.11"
            return
        }
    }
    $wxRes = Invoke-WithSpinner -Label "Instalando WhisperX + PyTorch + imageio-ffmpeg" -ArgumentList @($venvPy) -Action {
        param($vp); & uv pip install --python $vp whisperx imageio-ffmpeg
    }
    if ($wxRes.ExitCode -eq 0) {
        Add-SummaryEntry "Pacote: transcricao" "OK" "venv Python 3.11 ($($wxRes.Elapsed))"
    } else {
        Add-SummaryEntry "Pacote: transcricao" "FALHA" "codigo $($wxRes.ExitCode)" "uv pip install --python `"$venvPy`" whisperx imageio-ffmpeg"
    }
}

function Install-PackTerminalExtras {
    $okA = if (Get-Command atuin -ErrorAction SilentlyContinue) { $true } else { Install-WingetPkg -Id "Atuinsh.Atuin" -Label "Atuin" }
    $okY = if (Get-Command yazi -ErrorAction SilentlyContinue) { $true } else { Install-WingetPkg -Id "sxyazi.yazi" -Label "Yazi" }
    Add-SummaryEntry "Pacote: terminal-extras" $(if ($okA -and $okY) { "OK" } else { "AVISO" }) "Atuin + Yazi" $(if (-not ($okA -and $okY)) { "winget install --id Atuinsh.Atuin -e; winget install --id sxyazi.yazi -e" } else { "" })
}
