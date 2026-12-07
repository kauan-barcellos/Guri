# =====================================================================
# GURI TERMINAL STACK — Integracao automatica das 10 ferramentas CLI
# Starship | Zoxide | Atuin | fzf | fd | rg | bat | delta | lazygit | yazi
# =====================================================================

$guriTerminalDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# 1. Starship (Prompt moderno com tema Guri)
if (Get-Command starship -ErrorAction SilentlyContinue) {
    $env:STARSHIP_CONFIG = Join-Path $guriTerminalDir "starship.toml"
    Invoke-Expression (& starship init powershell)
}

# 2. Zoxide (cd inteligente: use 'z pasta' ou 'zi' interativo)
if (Get-Command zoxide -ErrorAction SilentlyContinue) {
    Invoke-Expression (& { (zoxide init powershell | Out-String) })
}

# 3. Atuin (Historico SQLite turbinado no Ctrl+R)
if (Get-Command atuin -ErrorAction SilentlyContinue) {
    try {
        Invoke-Expression (& { (atuin init powershell | Out-String) })
    } catch {}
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

function guri-mascote {
    param(
        [ValidateSet("janela", "painel")]
        [string]$Modo = "janela",
        [ValidateSet("boina", "capacete", "fone", "festa", "capelo", "coroa", "gorro", "chef", "nenhuma")]
        [string]$Roupa = "boina"
    )
    $script = "$HOME\.gemini\config\skills\guri-core\mascote\abrir_mascote.ps1"
    if (Test-Path $script) {
        & powershell -NoProfile -ExecutionPolicy Bypass -File $script -Modo $Modo -Roupa $Roupa
    }
}
