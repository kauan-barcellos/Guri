param(
    [ValidateSet("janela", "painel")]
    [string]$Modo = "janela",

    [ValidateSet("boina", "capacete", "fone", "festa", "capelo", "coroa", "gorro", "chef", "nenhuma")]
    [string]$Roupa = "boina",

    [int]$Porta = 4173,

    [switch]$ApenasSeFechado
)

$ErrorActionPreference = "SilentlyContinue"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$servidorPy = Join-Path $scriptDir "servidor_mascote.py"

# Verifica se o servidor local ja esta ouvindo na porta
$aberto = $false
try {
    $tcp = New-Object System.Net.Sockets.TcpClient
    $iar = $tcp.BeginConnect("127.0.0.1", $Porta, $null, $null)
    if ($iar.AsyncWaitHandle.WaitOne(250, $false)) {
        $tcp.EndConnect($iar)
        $aberto = $true
    }
    $tcp.Close()
} catch {}

if (-not $aberto) {
    Start-Process -FilePath "pythonw" -ArgumentList "`"$servidorPy`" --port $Porta" -WindowStyle Hidden
    if (-not $?) {
        Start-Process -FilePath "python" -ArgumentList "`"$servidorPy`" --port $Porta" -WindowStyle Hidden
    }
    Start-Sleep -Milliseconds 600
}

if ($Modo -eq "janela") {
    $url = "http://127.0.0.1:$Porta/guri.html?janela&roupa=$Roupa"

    if ($ApenasSeFechado) {
        $jaAberta = Get-Process msedge -ErrorAction SilentlyContinue |
            Where-Object { $_.MainWindowTitle -like "*Mascote SVG*" }
        if ($jaAberta) {
            return
        }
    }

    $edge = Get-Command msedge -ErrorAction SilentlyContinue
    if (-not $edge) {
        $edgePaths = @(
            "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
            "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
        )
        foreach ($p in $edgePaths) {
            if (Test-Path $p) { $edge = $p; break }
        }
    } else {
        $edge = $edge.Source
    }

    if ($edge) {
        Start-Process -FilePath $edge -ArgumentList "--app=$url", "--window-size=320,360"
    } else {
        Start-Process $url
    }
} else {
    $url = "http://127.0.0.1:$Porta/guri.html?roupa=$Roupa"
    Start-Process $url
}

Write-Host "Mascote Guri aberto em: $url" -ForegroundColor Cyan
