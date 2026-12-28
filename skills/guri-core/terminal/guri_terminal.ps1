# =====================================================================
# GURI TERMINAL STACK — Integracao automatica das 10 ferramentas CLI
# Starship | Zoxide | Atuin | fzf | fd | rg | bat | delta | lazygit | yazi
# =====================================================================

$guriTerminalDir = Split-Path -Parent $MyInvocation.MyCommand.Path

function _Invoke-GuriShellInit {
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSAvoidUsingInvokeExpression', '', Justification = 'Avalia saida oficial de inicializacao de starship, zoxide e atuin.')]
    param([string]$ScriptText)
    if (-not [string]::IsNullOrWhiteSpace($ScriptText)) {
        Invoke-Expression $ScriptText
    }
}

# 1. Starship (Prompt moderno com tema Guri, ignorado em terminais dumb/headless)
if ((Get-Command starship -ErrorAction SilentlyContinue) -and ($env:TERM -ne "dumb")) {
    $env:STARSHIP_CONFIG = Join-Path $guriTerminalDir "starship.toml"
    _Invoke-GuriShellInit ((& starship init powershell) | Out-String)
}

# 2. Zoxide (cd inteligente: use 'z pasta' ou 'zi' interativo)
if (Get-Command zoxide -ErrorAction SilentlyContinue) {
    _Invoke-GuriShellInit ((& zoxide init powershell) | Out-String)
}

# 3. Atuin (Historico SQLite turbinado no Ctrl+R, apenas em terminal interativo com PSReadLine)
if ((Get-Command atuin -ErrorAction SilentlyContinue) -and ($env:TERM -ne "dumb") -and (Get-Module PSReadLine)) {
    try {
        _Invoke-GuriShellInit ((& atuin init powershell) | Out-String)
    } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "Atuin init: $m" }
}

# 4. fzf + fd + bat (Busca fuzzy com preview colorido)
if (Get-Command fd -ErrorAction SilentlyContinue) {
    $env:FZF_DEFAULT_COMMAND = "fd --type f --strip-cwd-prefix --hidden --follow --exclude .git"
}
$env:FZF_DEFAULT_OPTS = "--height 45% --layout=reverse --border --color=pointer:#22D3EE,hl:#10B981,hl+:#22D3EE"

# 5. Yazi (funcao oficial 'y' que muda o diretorio do shell ao sair)
if (Get-Command yazi -ErrorAction SilentlyContinue) {
    function y {
        $tmp = [System.IO.Path]::GetTempFileName()
        try {
            yazi @args --cwd-file="$tmp"
            $cwd = Get-Content -Path $tmp -Encoding UTF8 -ErrorAction SilentlyContinue
            if (-not [String]::IsNullOrEmpty($cwd) -and $cwd -ne $PWD.Path) {
                Set-Location -LiteralPath $cwd
            }
        } finally {
            Remove-Item -Path $tmp -Force -ErrorAction SilentlyContinue
        }
    }
}

# 6. Terminal-Icons (icones coloridos no ls / dir nativo)
if (Get-Module -ListAvailable -Name Terminal-Icons) {
    Import-Module Terminal-Icons -ErrorAction SilentlyContinue
}

# 7. Atalhos praticos do dia a dia
if (Get-Command lazygit -ErrorAction SilentlyContinue) {
    Set-Alias -Name lg -Value lazygit -Scope Global
}

if (Get-Command bat -ErrorAction SilentlyContinue) {
    function ver { bat --paging=never @args }
}

if (Get-Command eza -ErrorAction SilentlyContinue) {
    function ll { eza --long --icons --git --group-directories-first @args }
    function la { eza --long --all --icons --git --group-directories-first @args }
    function lt { eza --tree --level=2 --icons --git-ignore @args }
}

if (Get-Command glow -ErrorAction SilentlyContinue) {
    function ler { glow -p @args }
}

if ((Get-Command fd -ErrorAction SilentlyContinue) -and (Get-Command fzf -ErrorAction SilentlyContinue)) {
    function ff {
        if (Get-Command bat -ErrorAction SilentlyContinue) {
            fd --type f --strip-cwd-prefix --hidden --follow --exclude .git | fzf --preview "bat --color=always --style=numbers --line-range :120 {}"
        } else {
            fd --type f --strip-cwd-prefix --hidden --follow --exclude .git | fzf
        }
    }
}

# 8. Atalhos das ferramentas do Guri
function _Invoke-GuriPython {
    param([string]$ScriptPath, [object[]]$PassArgs)
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3 $ScriptPath @PassArgs } else { python $ScriptPath @PassArgs }
}

function guri-hoje {
    _Invoke-GuriPython (Join-Path $HOME ".gemini\config\skills\guri-core\scripts\morning_panel.py") $args
}

function guri-horas {
    _Invoke-GuriPython (Join-Path $HOME ".gemini\config\skills\osis-timesheet-manager\scripts\osis_tracker.py") $args
}

function guri-validar {
    _Invoke-GuriPython (Join-Path $HOME ".gemini\config\skills\guri-core\scripts\validate_repo.py") $args
}

function guri-qet {
    _Invoke-GuriPython (Join-Path $HOME ".gemini\config\skills\qelectrotech\scripts\qet_tool.py") $args
}

function guri-drawio {
    _Invoke-GuriPython (Join-Path $HOME ".gemini\config\skills\drawio\scripts\drawio_tool.py") $args
}
