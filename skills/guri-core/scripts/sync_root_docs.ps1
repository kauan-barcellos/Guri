# =====================================================================
# GURI — Sincroniza badges do README.md e integra hooks/TUI no instalar_guri.ps1
# =====================================================================
$ErrorActionPreference = "Stop"
$repoRoot = Join-Path $HOME ".gemini\config"
$readmePath = Join-Path $repoRoot "README.md"
$installerPath = Join-Path $repoRoot "instalar_guri.ps1"

# 1. Atualizar badge de skills no README.md (91 Modulares -> 44 Core + 47 Modulos)
if (Test-Path $readmePath) {
    $readme = Get-Content -Path $readmePath -Raw -Encoding UTF8
    $readmeNew = $readme -replace "Skills-91%20Modulares-success", "Skills-44%20Core%20%2B%2047%20Modulos-success"
    if ($readmeNew -ne $readme) {
        [System.IO.File]::WriteAllText($readmePath, $readmeNew, (New-Object System.Text.UTF8Encoding $false))
        Write-Host "[Guri] README.md atualizado (badge de skills)." -ForegroundColor Green
    } else {
        Write-Host "[Guri] README.md ja estava atualizado." -ForegroundColor Gray
    }
}

# 2. Garantir chamada do instalar_stack_tui.ps1 e core.hooksPath no instalar_guri.ps1
if (Test-Path $installerPath) {
    $inst = Get-Content -Path $installerPath -Raw -Encoding UTF8
    if ($inst -notmatch "instalar_stack_tui\.ps1") {
        $snippet = @"

# --- Integracao automatica da Stack TUI/CLI e Git Hooks (Guri) ---
`$tuiInstaller = Join-Path `$HOME ".gemini\config\skills\guri-core\terminal\instalar_stack_tui.ps1"
if (Test-Path `$tuiInstaller) {
    & `$tuiInstaller
}
git -C (Join-Path `$HOME ".gemini\config") config core.hooksPath skills/guri-core/hooks 2>`$null
"@
        [System.IO.File]::WriteAllText($installerPath, $inst.TrimEnd() + "`n" + $snippet, (New-Object System.Text.UTF8Encoding $false))
        Write-Host "[Guri] instalar_guri.ps1 atualizado com stack TUI e Git hooks." -ForegroundColor Green
    } else {
        Write-Host "[Guri] instalar_guri.ps1 ja incluia a stack TUI." -ForegroundColor Gray
    }
}

# 3. Validar e sincronizar
python (Join-Path $repoRoot "skills\guri-core\scripts\validate_repo.py")
git -C $repoRoot add README.md instalar_guri.ps1
if (git -C $repoRoot status --porcelain README.md instalar_guri.ps1) {
    git -C $repoRoot commit -m "docs(bootstrap): atualiza badge do README e integra stack TUI/hooks no instalador"
    git -C $repoRoot push origin main
    Write-Host "[Guri] Push concluido com sucesso!" -ForegroundColor Cyan
}
