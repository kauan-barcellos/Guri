# =====================================================================
# GURI - Instalador da Stack Visual, CLI e TUI (Windows)
# Instala pacotes Python base + 13 ferramentas CLI via WinGet + Git delta
# =====================================================================

[CmdletBinding()]
param(
    [switch]$SkipPython,
    [switch]$SkipCli
)

$ErrorActionPreference = "Continue"
$hasError = $false

function Update-GuriSessionPath {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:PATH = (@($machinePath, $userPath) | Where-Object { $_ }) -join ";"
}

function Invoke-GuriPy {
    param([string[]]$PyArgs)
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 @PyArgs
    } else {
        & python @PyArgs
    }
}

# 1. Pacotes Python essenciais do Guri (TUI, graficos e automacao)
if (-not $SkipPython) {
    $pyOk = $false
    try {
        $ver = Invoke-GuriPy @("--version") 2>&1
        if ($LASTEXITCODE -eq 0 -and "$ver" -match "Python\s+\d+") { $pyOk = $true }
    } catch {}

    if ($pyOk) {
        Write-Host "[Guri] Instalando/atualizando pacotes Python base..." -ForegroundColor Cyan
        Invoke-GuriPy @("-m", "pip", "install", "--upgrade", "--quiet", "rich", "textual", "plotext", "textual-plotext", "pyyaml", "requests", "python-dotenv")
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [+] Pacotes Python validados (rich, textual, plotext, pyyaml, requests, dotenv)." -ForegroundColor Green
        } else {
            $hasError = $true
            Write-Host "  [!] Aviso: pip retornou codigo $LASTEXITCODE ao instalar pacotes Python." -ForegroundColor Yellow
        }
    } else {
        $hasError = $true
        Write-Host "  [!] Python funcional nao detectado; pulando pacotes Python." -ForegroundColor Yellow
    }
}

# 2. Stack CLI moderna via WinGet (idempotente: instala apenas o que falta)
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
            if (Get-Command $item.Cmd -ErrorAction SilentlyContinue) {
                continue
            }
            Write-Host "  [*] Instalando $($item.Cmd) ($($item.Id))..." -ForegroundColor Gray
            & winget install --id $item.Id --exact --accept-source-agreements --accept-package-agreements --silent --disable-interactivity | Out-Null
            if ($LASTEXITCODE -eq 0) {
                $installedNow++
                Write-Host "  [+] $($item.Cmd) instalado." -ForegroundColor Green
            } else {
                $failedNow++
                Write-Host "  [!] Falha ao instalar $($item.Cmd) (codigo $LASTEXITCODE)." -ForegroundColor Yellow
            }
        }

        Update-GuriSessionPath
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
