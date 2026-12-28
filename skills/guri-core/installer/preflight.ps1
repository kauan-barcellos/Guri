#Requires -Version 5.1
# Guri Installer - Preflight e preparacao de ambiente Windows

function Test-IsAdmin {
    try {
        $id = [Security.Principal.WindowsIdentity]::GetCurrent()
        $pr = New-Object Security.Principal.WindowsPrincipal($id)
        return $pr.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch {
        return $false
    }
}

function Test-WorkingPython {
    param([int]$MinMajor = 3, [int]$MinMinor = 10)
    try {
        $out = & python --version 2>&1
        if ($LASTEXITCODE -eq 0 -and "$out" -match "Python\s+(\d+)\.(\d+)") {
            $maj = [int]$Matches[1]
            $min = [int]$Matches[2]
            return ($maj -gt $MinMajor -or ($maj -eq $MinMajor -and $min -ge $MinMinor))
        }
        return $false
    } catch {
        return $false
    }
}

function Disable-WindowsStorePythonAliases {
    param([switch]$DryRun)
    $localApp = if (Test-Path Env:LOCALAPPDATA) { [string]$env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
    $appsDir = Join-Path $localApp "Microsoft\WindowsApps"
    $removed = @()
    foreach ($stub in @("python.exe", "python3.exe")) {
        $stubPath = Join-Path $appsDir $stub
        if (-not (Get-Item -LiteralPath $stubPath -Force -ErrorAction SilentlyContinue)) { continue }
        $isRealPython = $false
        try {
            $verOut = & $stubPath --version 2>&1
            $isRealPython = ($LASTEXITCODE -eq 0 -and "$verOut" -match "Python\s+\d+")
        } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "stub Python: $m" }
        if ($isRealPython) { continue }
        if ($DryRun) {
            Write-Host "  [WHATIF] Removeria alias falso da Microsoft Store: $stubPath" -ForegroundColor DarkGray
            continue
        }
        try {
            Remove-Item -LiteralPath $stubPath -Force -ErrorAction Stop
            $removed += $stub
        } catch {
            Write-Host "  [AVISO] Nao foi possivel remover alias '$stub': $($_.Exception.Message)" -ForegroundColor Yellow
            Write-Host "          Desative em: Configuracoes > Aplicativos > Aliases de execucao." -ForegroundColor DarkGray
        }
    }
    if ($removed.Count -gt 0) {
        Write-Host "  [OK] Aliases falsos da Microsoft Store removidos: $($removed -join ', ')" -ForegroundColor Green
    }
}

function Ensure-PowerShellExecutionPolicy {
    param([switch]$DryRun)
    $current = Get-ExecutionPolicy -Scope CurrentUser
    if ($current -in @("Undefined", "Restricted", "AllSigned")) {
        if ($DryRun) {
            Write-Host "  [WHATIF] Ajustaria ExecutionPolicy (CurrentUser) para RemoteSigned." -ForegroundColor DarkGray
            return
        }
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
            if ($cand -and (Test-Path -LiteralPath $cand.Trim())) { $pyExe = $cand.Trim() }
        } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "py -3 lookup: $m" }
    }
    if (-not $pyExe) {
        $localApp = if (Test-Path Env:LOCALAPPDATA) { [string]$env:LOCALAPPDATA } else { Join-Path $HOME "AppData\Local" }
        $found = Get-ChildItem (Join-Path $localApp "Programs\Python") -Filter "Python3*" -Directory -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending | ForEach-Object { Join-Path $_.FullName "python.exe" } |
            Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if ($found) { $pyExe = $found }
    }
    if ($pyExe) {
        $pyDir = Split-Path -Parent $pyExe
        $pyScripts = Join-Path $pyDir "Scripts"
        Add-UserPathEntry -Entry $pyDir
        if (Test-Path -LiteralPath $pyScripts) { Add-UserPathEntry -Entry $pyScripts }
        $env:PATH = "$pyDir;$pyScripts;$env:PATH"
    }
    return (Test-WorkingPython)
}

function Invoke-GuriPreflight {
    param(
        [Parameter(Mandatory = $true)]$Context,
        [string[]]$SelectedPacks = @(),
        [switch]$AllPacks
    )
    $warnings = @()
    if ($Context.IsSystem) {
        $warnings += @{ Msg = "Execucao como NT AUTHORITY\SYSTEM; WinGet costuma falhar fora de sessao de usuario."; Fix = "Execute em sessao normal de usuario." }
    }
    if ($null -ne $Context.FreeGb) {
        $minGb = if ($SelectedPacks -contains "transcricao" -or $SelectedPacks -contains "kicad" -or $AllPacks) { 5 } else { 2 }
        if ($Context.FreeGb -lt $minGb) {
            $warnings += @{ Msg = "Espaco livre baixo em $($Context.DriveRoot): $($Context.FreeGb) GB (recomendado >= ${minGb} GB)."; Fix = "Libere espaco em disco antes de instalar pacotes grandes." }
        }
    }
    try {
        $req = [System.Net.WebRequest]::Create("https://github.com")
        $req.Method = "HEAD"
        $req.Timeout = 5000
        $resp = $req.GetResponse()
        $resp.Close()
    } catch {
        $warnings += @{ Msg = "Sem resposta rapida de https://github.com (rede offline ou proxy)."; Fix = "Verifique internet/proxy ou rode com -SkipPreflight." }
    }
    try {
        $pending = Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager" -Name "PendingFileRenameOperations" -ErrorAction SilentlyContinue
        if ($pending -and $pending.PSObject.Properties["PendingFileRenameOperations"] -and $pending.PendingFileRenameOperations) {
            $warnings += @{ Msg = "Reboot pendente detectado (PendingFileRenameOperations)."; Fix = "Reinicie o Windows se algum instalador falhar." }
        }
    } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "PendingFileRenameOperations: $m" }
    $profileCandidate = if ($PROFILE) { [string]$PROFILE } else { "" }
    if ($profileCandidate -match "OneDrive") {
        $warnings += @{ Msg = "Perfil do PowerShell dentro do OneDrive ($profileCandidate)."; Fix = "Pause o sync do OneDrive se houver erro de arquivo travado." }
    }
    try {
        $lp = Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -ErrorAction SilentlyContinue
        if (-not $lp -or -not $lp.PSObject.Properties["LongPathsEnabled"] -or [int]$lp.LongPathsEnabled -ne 1) {
            $warnings += @{ Msg = "LongPathsEnabled desativado no Windows; Git usara core.longpaths=true."; Fix = "Opcional: habilite LongPathsEnabled=1 como admin." }
        }
    } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "LongPathsEnabled: $m" }

    if ($warnings.Count -gt 0) {
        Write-Host "  [PREFLIGHT] Pontos de atencao detectados:" -ForegroundColor Yellow
        foreach ($w in $warnings) {
            Write-Host "    - $($w.Msg)" -ForegroundColor DarkYellow
        }
        $firstFix = ($warnings[0].Fix)
        Add-SummaryEntry -Item "Preflight" -Status "AVISO" -Detail "$($warnings.Count) ponto(s)" -Remediation $firstFix
    } else {
        Write-Host "  [OK] Preflight concluido sem alertas." -ForegroundColor Green
        Add-SummaryEntry -Item "Preflight" -Status "OK" -Detail "ambiente ok"
    }
    return $warnings
}
