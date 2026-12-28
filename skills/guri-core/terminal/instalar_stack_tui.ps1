#Requires -Version 5.1
# =====================================================================
# GURI - Instalador da Stack Visual, CLI e TUI (Windows)
# Reaproveita skills/guri-core/installer/packages.ps1 quando disponivel
# =====================================================================

[CmdletBinding()]
param(
    [switch]$SkipPython,
    [switch]$SkipCli
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"
$hasError = $false

$_sharedPkgMod = Join-Path (Split-Path -Parent $PSScriptRoot) "installer\packages.ps1"
if (Test-Path -LiteralPath $_sharedPkgMod) {
    . $_sharedPkgMod
} else {
    function Update-SessionPath {
        $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
        $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $env:PATH = (@($machinePath, $userPath) | Where-Object { $_ }) -join ";"
    }
    function Get-WingetExitAction {
        param([int]$ExitCode)
        switch ($ExitCode) {
            0           { return "ok" }
            -1978335189 { return "ok_already_installed" }
            -2011934703 { return "retry_network" }
            -2147023728 { return "repair_winget" }
            -2011934676 { return "fail_not_found" }
            default     { return "fail" }
        }
    }
}

function Invoke-WingetInstallWithRetry {
    param([string]$PackageId, [int]$MaxNetworkRetries = 2)
    $delays = @(3, 8)
    $attempt = 0
    while ($true) {
        $attempt++
        $global:LASTEXITCODE = 0
        & winget install --id $PackageId --exact --accept-source-agreements --accept-package-agreements --silent --disable-interactivity | Out-Null
        $ec = if ($null -ne $global:LASTEXITCODE) { [int]$global:LASTEXITCODE } else { 0 }
        $action = Get-WingetExitAction -ExitCode $ec
        if ($action -eq "ok" -or $action -eq "ok_already_installed") {
            return [PSCustomObject]@{ Ok = $true; ExitCode = $ec; Action = $action }
        }
        if ($action -eq "retry_network" -and $attempt -le $MaxNetworkRetries) {
            $delay = $delays[[Math]::Min($attempt - 1, $delays.Count - 1)]
            Write-Host "  [*] Rede/fonte instavel para $PackageId (codigo $ec). Tentando novamente em ${delay}s..." -ForegroundColor DarkGray
            Start-Sleep -Seconds $delay
            continue
        }
        return [PSCustomObject]@{ Ok = $false; ExitCode = $ec; Action = $action }
    }
}

function Invoke-GuriPy {
    param([string[]]$PyArgs)
    if (Get-Command py -ErrorAction SilentlyContinue) { & py -3 @PyArgs } else { & python @PyArgs }
}

# 1. Pacotes Python essenciais do Guri (versoes pinadas)
if (-not $SkipPython) {
    $pyOk = $false
    try {
        $ver = Invoke-GuriPy @("--version") 2>&1
        if ($LASTEXITCODE -eq 0 -and "$ver" -match "Python\s+\d+") { $pyOk = $true }
    } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "Python version check: $m" }

    if ($pyOk) {
        Write-Host "[Guri] Instalando/validando pacotes Python base..." -ForegroundColor Cyan
        $pyPkgs = @(
            "rich==15.0.0",
            "textual==8.2.8",
            "plotext==5.3.2",
            "textual-plotext==1.0.1",
            "PyYAML==6.0.5",
            "requests==2.34.2",
            "python-dotenv==1.2.4"
        )
        Invoke-GuriPy (@("-m", "pip", "install", "--quiet") + $pyPkgs)
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [+] Pacotes Python validados (versoes pinadas)." -ForegroundColor Green
        } else {
            $hasError = $true
            Write-Host "  [!] Aviso: pip retornou codigo $LASTEXITCODE ao instalar pacotes Python." -ForegroundColor Yellow
        }
    } else {
        $hasError = $true
        Write-Host "  [!] Python funcional nao detectado; pulando pacotes Python." -ForegroundColor Yellow
    }
}

# 2. Stack CLI moderna via WinGet (idempotente)
if (-not $SkipCli) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        $cliStack = @(
            @{ Cmd = "rg";       Id = "BurntSushi.ripgrep.MSVC" },
            @{ Cmd = "fd";       Id = "sharkdp.fd" },
            @{ Cmd = "bat";      Id = "sharkdp.bat" },
            @{ Cmd = "eza";      Id = "eza-community.eza" },
            @{ Cmd = "glow";     Id = "charmbracelet.glow" },
            @{ Cmd = "gum";      Id = "charmbracelet.gum" },
            @{ Cmd = "delta";    Id = "dandavison.delta" },
            @{ Cmd = "gh";       Id = "GitHub.cli" },
            @{ Cmd = "lazygit";  Id = "JesseDuffield.lazygit" },
            @{ Cmd = "starship"; Id = "Starship.Starship" },
            @{ Cmd = "zoxide";   Id = "ajeetdsouza.zoxide" },
            @{ Cmd = "fzf";      Id = "junegunn.fzf" },
            @{ Cmd = "uv";       Id = "astral-sh.uv" }
        )
        Write-Host "[Guri] Verificando stack CLI moderna via WinGet (13 ferramentas)..." -ForegroundColor Cyan
        $installedNow = 0
        $failedNow = 0
        foreach ($item in $cliStack) {
            if (Get-Command $item.Cmd -ErrorAction SilentlyContinue) { continue }
            Write-Host "  [*] Instalando $($item.Cmd) ($($item.Id))..." -ForegroundColor Gray
            $wgRes = Invoke-WingetInstallWithRetry -PackageId $item.Id
            if ($wgRes.Ok) {
                $installedNow++
                $suffix = if ($wgRes.Action -eq "ok_already_installed") { "ja atualizado/instalado" } else { "instalado" }
                Write-Host "  [+] $($item.Cmd) $suffix." -ForegroundColor Green
            } else {
                $failedNow++
                Write-Host "  [!] Falha ao instalar $($item.Cmd) (codigo $($wgRes.ExitCode), $($wgRes.Action))." -ForegroundColor Yellow
            }
        }
        Update-SessionPath
        if ($installedNow -eq 0 -and $failedNow -eq 0) {
            Write-Host "  [+] Toda a stack CLI moderna ja estava instalada." -ForegroundColor Green
        } elseif ($failedNow -gt 0) {
            $hasError = $true
            Write-Host "  [!] $failedNow ferramenta(s) da stack CLI falharam na instalacao via WinGet." -ForegroundColor Yellow
        }
    } else {
        Write-Host "  [!] WinGet nao encontrado. Instale a stack CLI manualmente quando desejar." -ForegroundColor Yellow
    }
}

# 3. Configuracao global do Delta no Git (se disponivel)
if ((Get-Command git -ErrorAction SilentlyContinue) -and (Get-Command delta -ErrorAction SilentlyContinue)) {
    & git config --global core.pager delta 2>$null
    & git config --global interactive.diffFilter "delta --color-only" 2>$null
    & git config --global delta.navigate true 2>$null
    & git config --global delta.side-by-side true 2>$null
    & git config --global delta.line-numbers true 2>$null
    & git config --global merge.conflictStyle zdiff3 2>$null
    Write-Host "  [+] Delta configurado como pager global do Git." -ForegroundColor Green
}

if ($hasError) {
    Write-Host "[Guri] Stack finalizada com avisos; revise as mensagens acima." -ForegroundColor Yellow
    exit 1
}

Write-Host "[Guri] Stack Visual, CLI e TUI pronta! Abra um novo terminal para ativar o PATH." -ForegroundColor Green
