#Requires -Version 5.1
# Guri Installer - Gerenciamento de pacotes, PATH, spinner, AST e retry

function Update-SessionPath {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:PATH = (@($machinePath, $userPath) | Where-Object { $_ }) -join ";"
}

function Normalize-GuriPathEntry {
    param([string]$RawPath)
    if ([string]::IsNullOrWhiteSpace($RawPath)) { return "" }
    $clean = $RawPath.Trim().Trim('"')
    $expanded = [Environment]::ExpandEnvironmentVariables($clean)
    if ($expanded -match '^[A-Za-z]:\\?$') { return ($expanded.Substring(0, 2) + '\') }
    return $expanded.TrimEnd('\')
}

function Send-GuriEnvironmentChange {
    if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') { return }
    try {
        if (-not ('Guri.Win32Env' -as [type])) {
            Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace Guri {
    public static class Win32Env {
        [DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        public static extern IntPtr SendMessageTimeout(
            IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam,
            uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);
    }
}
'@ -ErrorAction Stop
        }
        $res = [UIntPtr]::Zero
        $ret = [Guri.Win32Env]::SendMessageTimeout([IntPtr]0xffff, 0x001A, [UIntPtr]::Zero, "Environment", 0x0002, 2000, [ref]$res)
        if ($ret -eq [IntPtr]::Zero) { Write-Verbose "WM_SETTINGCHANGE retornou zero." }
    } catch {
        $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
        Write-Verbose "WM_SETTINGCHANGE falhou: $m"
    }
}

function Add-UserPathEntry {
    param([string]$Entry)
    if ([string]::IsNullOrWhiteSpace($Entry)) { return }
    $key = $null
    try {
        $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Environment')
        $raw = [string]$key.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        $parts = @($raw -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
        $normNew = Normalize-GuriPathEntry -RawPath $Entry
        $exists = $false
        foreach ($p in $parts) {
            if ([string]::Equals((Normalize-GuriPathEntry -RawPath $p), $normNew, [StringComparison]::OrdinalIgnoreCase)) {
                $exists = $true
                break
            }
        }
        if (-not $exists) {
            $cleanEntry = $Entry.Trim().Trim('"')
            if ($cleanEntry -notmatch '^[A-Za-z]:\\?$') { $cleanEntry = $cleanEntry.TrimEnd('\') }
            $parts += $cleanEntry
            $key.SetValue('Path', ($parts -join ';'), [Microsoft.Win32.RegistryValueKind]::ExpandString)
            Update-SessionPath
            Send-GuriEnvironmentChange
        }
    } finally {
        if ($null -ne $key) { $key.Dispose() }
    }
}

function Test-ScriptAstValid {
    param([string]$FilePath)
    $tokens = $null
    $errors = $null
    $null = [System.Management.Automation.Language.Parser]::ParseFile($FilePath, [ref]$tokens, [ref]$errors)
    return (-not $errors -or $errors.Count -eq 0)
}

function Get-WingetExitAction {
    param([int]$ExitCode)
    switch ($ExitCode) {
        0           { return "ok" }
        -1978335189 { return "ok_already_installed" } # 0x8A15002B UPDATE_NOT_APPLICABLE
        -2011934703 { return "retry_network" }        # 0x8A150011 SourceOpenFailed
        -2147023728 { return "repair_winget" }        # 0x80070490 Element not found / AppInstaller
        -2011934676 { return "fail_not_found" }       # 0x8A15002C NoApplicablePackagesFound
        default     { return "fail" }
    }
}

function Invoke-WithSpinner {
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseUsingScopeModifierInNewRunspaces', '', Justification = 'Variaveis entram via param() e -ArgumentList no Start-Job.')]
    param(
        [string]$Label,
        [scriptblock]$Action,
        [object[]]$ArgumentList = @()
    )
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $currentPath = $env:PATH
    $isInteractive = ($env:TERM -ne "dumb") -and (-not [Console]::IsOutputRedirected)

    if (-not $isInteractive) {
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
            $tail = @($outLines | ForEach-Object { "$_" } | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Select-Object -Last 4)
            foreach ($tl in $tail) { Write-Host "         $tl" -ForegroundColor DarkGray }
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
    $jobResult = $null
    try {
        while ($job.State -eq "Running" -or $job.State -eq "NotStarted") {
            $f = $frames[$idx % $frames.Count]
            $el = Format-Elapsed $sw.Elapsed
            Write-Host -NoNewline "`r  [$f] $Label ($el)   " -ForegroundColor Cyan
            Start-Sleep -Milliseconds 140
            $idx++
        }
        $jobFailed = ($job.State -eq "Failed")
        $jobResult = Receive-Job -Job $job -ErrorAction SilentlyContinue | Select-Object -Last 1
    } finally {
        if ($job.State -eq "Running" -or $job.State -eq "NotStarted") {
            try { Stop-Job -Job $job -ErrorAction SilentlyContinue } catch {
                $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
                Write-Verbose "Stop-Job: $m"
            }
        }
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
        foreach ($tl in $tail) { Write-Host "         $tl" -ForegroundColor DarkGray }
    }
    return [PSCustomObject]@{ ExitCode = $code; Elapsed = $elapsed; Output = $lines }
}

function Repair-GuriWinget {
    try {
        Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe -ErrorAction Stop | Out-Null
        Start-Sleep -Seconds 2
        Update-SessionPath
        if (Get-Command winget -ErrorAction SilentlyContinue) { return $true }
    } catch {
        $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
        Write-Verbose "Add-AppxPackage WinGet: $m"
    }
    try {
        if (-not (Get-Module -ListAvailable -Name Microsoft.WinGet.Client)) {
            if (-not (Get-PackageProvider -ListAvailable -Name NuGet -ErrorAction SilentlyContinue)) {
                Install-PackageProvider -Name NuGet -Force -Scope CurrentUser | Out-Null
            }
            Install-Module -Name Microsoft.WinGet.Client -Force -Repository PSGallery -Scope CurrentUser | Out-Null
        }
        Import-Module Microsoft.WinGet.Client -ErrorAction Stop
        Repair-WinGetPackageManager -Force -Latest -ErrorAction Stop | Out-Null
        Update-SessionPath
        return [bool](Get-Command winget -ErrorAction SilentlyContinue)
    } catch {
        Write-Host "  [AVISO] Nao foi possivel reparar WinGet: $($_.Exception.Message)" -ForegroundColor Yellow
        return $false
    }
}

function Install-WingetPkg {
    param(
        [Parameter(Mandatory = $true)][string]$Id,
        [string]$Label = $Id,
        [string]$Override = "",
        [switch]$DryRun
    )
    if ($DryRun) {
        Write-Host "  [WHATIF] Instalaria $Label ($Id) via WinGet." -ForegroundColor DarkGray
        return $true
    }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        if (-not (Repair-GuriWinget)) {
            Write-Host "  [AVISO] WinGet ausente; instale $Label ($Id) manualmente." -ForegroundColor Yellow
            return $false
        }
    }
    $delays = @(3, 8)
    $repaired = $false
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        $res = Invoke-WithSpinner -Label "Instalando $Label ($Id)" -ArgumentList @($Id, $Override) -Action {
            param($pkgId, $ovr)
            $wgArgs = @("install", "--id", $pkgId, "--exact", "--accept-source-agreements", "--accept-package-agreements", "--silent", "--disable-interactivity")
            if ($ovr) { $wgArgs += @("--override", $ovr) }
            & winget @wgArgs
        }
        $action = Get-WingetExitAction -ExitCode ([int]$res.ExitCode)
        if ($action -eq "ok" -or $action -eq "ok_already_installed") {
            Update-SessionPath
            return $true
        }
        if ($action -eq "fail_not_found") {
            Write-Host "  [AVISO] Pacote $Id nao encontrado no WinGet (codigo $($res.ExitCode))." -ForegroundColor Yellow
            return $false
        }
        if ($action -eq "repair_winget" -and -not $repaired) {
            $repaired = $true
            Write-Host "  [*] Framework WinGet com erro ($($res.ExitCode)); tentando reparar..." -ForegroundColor DarkGray
            if (Repair-GuriWinget) { continue }
        }
        if ($action -eq "retry_network" -and $attempt -lt 3) {
            $delay = $delays[[Math]::Min($attempt - 1, $delays.Count - 1)]
            Write-Host "  [*] Rede/fonte instavel para $Id. Tentando novamente em ${delay}s..." -ForegroundColor DarkGray
            Start-Sleep -Seconds $delay
            continue
        }
        break
    }
    Update-SessionPath
    return $false
}

function Invoke-GitSyncWithRetry {
    param(
        [Parameter(Mandatory = $true)][string]$ConfigDir,
        [Parameter(Mandatory = $true)][string]$RepoUrl,
        [int]$MaxAttempts = 2
    )
    $lastRes = $null
    for ($ga = 1; $ga -le $MaxAttempts; $ga++) {
        if (Test-Path (Join-Path $ConfigDir ".git")) {
            $lastRes = Invoke-WithSpinner -Label "Atualizando cerebro (git pull --ff-only origin main)" -ArgumentList @($ConfigDir) -Action {
                param($dir)
                & git -C $dir config core.longpaths true 2>$null
                & git -C $dir pull --ff-only origin main
            }
        } else {
            $lastRes = Invoke-WithSpinner -Label "Baixando repositorio do Guri" -ArgumentList @($ConfigDir, $RepoUrl) -Action {
                param($dir, $url)
                & git -C $dir init --quiet
                & git -C $dir config core.longpaths true 2>$null
                & git -C $dir remote add origin $url 2>$null
                & git -C $dir fetch origin main --quiet
                if ($LASTEXITCODE -ne 0) { throw "git fetch falhou (codigo $LASTEXITCODE)" }
                & git -C $dir checkout -f -B main origin/main --quiet
                if ($LASTEXITCODE -ne 0) { throw "git checkout falhou (codigo $LASTEXITCODE)" }
                & git -C $dir branch --set-upstream-to=origin/main main 2>$null
            }
        }
        if ($lastRes.ExitCode -eq 0) { return $lastRes }
        if ($ga -lt $MaxAttempts) { Start-Sleep -Seconds 3 }
    }
    return $lastRes
}

function Install-VerifiedRemoteScript {
    param(
        [Parameter(Mandatory = $true)][string]$Uri,
        [Parameter(Mandatory = $true)][string]$Label,
        [string]$ExpectedSha256 = ""
    )
    $tmpFile = Join-Path $env:TEMP ("guri_remote_" + [Guid]::NewGuid().ToString("N") + ".ps1")
    try {
        Invoke-WebRequest -Uri $Uri -UseBasicParsing -OutFile $tmpFile -ErrorAction Stop
        if (-not (Test-Path -LiteralPath $tmpFile) -or (Get-Item -LiteralPath $tmpFile).Length -lt 32) {
            throw "Script remoto vazio ou truncado."
        }
        if ($ExpectedSha256) {
            $actual = (Get-FileHash -LiteralPath $tmpFile -Algorithm SHA256).Hash
            if ($actual -ne $ExpectedSha256.Trim().ToUpperInvariant()) {
                throw "Hash SHA-256 divergente para $Label ($actual)."
            }
        }
        if (-not (Test-ScriptAstValid -FilePath $tmpFile)) {
            throw "Falha de sintaxe AST no script remoto de $Label."
        }
        $res = Invoke-WithSpinner -Label "Instalando $Label" -ArgumentList @($tmpFile) -Action {
            param($f)
            & $f
        }
        return ($res.ExitCode -eq 0)
    } finally {
        Remove-Item -LiteralPath $tmpFile -Force -ErrorAction SilentlyContinue
    }
}
