# =====================================================================
# GURI — Instalador da Stack Visual, CLI e TUI (Windows)
# Instala: rich, textual, plotext, textual-plotext (Python) + gum, glow (WinGet)
# =====================================================================

Write-Host "[Guri] Instalando pacotes Python (rich, textual, plotext, textual-plotext)..." -ForegroundColor Cyan
python -m pip install --upgrade rich textual plotext textual-plotext

if (Get-Command winget -ErrorAction SilentlyContinue) {
    Write-Host "[Guri] Instalando ferramentas Charm via WinGet (gum, glow)..." -ForegroundColor Cyan
    winget install --id charmbracelet.gum --accept-source-agreements --accept-package-agreements --silent
    winget install --id charmbracelet.glow --accept-source-agreements --accept-package-agreements --silent
} else {
    Write-Host "[Aviso] WinGet nao encontrado. Instale gum e glow manualmente." -ForegroundColor Yellow
}

Write-Host "[Guri] Stack Visual e TUI pronta! Abra um novo terminal para ativar os comandos." -ForegroundColor Green
