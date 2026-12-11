# =====================================================================
# GURI — Atualiza o banner oficial em assets/ e no README.md raiz
# =====================================================================
param(
    [string]$ImagePath = "C:\Users\kauam.barcellos\.gemini\antigravity-cli\brain\4e839416-95d3-4eaf-b03b-a38efff19437\.user_uploaded\uploaded_media_1797007332508.jpg",
    [switch]$Push
)

$ErrorActionPreference = "Stop"
$repoRoot = Join-Path $HOME ".gemini\config"
$assetsDir = Join-Path $repoRoot "assets"
$targetImg = Join-Path $assetsDir "guri_banner.jpg"
$readmePath = Join-Path $repoRoot "README.md"
$validator = Join-Path $repoRoot "skills\guri-core\scripts\validate_repo.py"

Write-Host "[1/4] Copiando imagem oficial do banner para assets/..." -ForegroundColor Cyan
if (-not (Test-Path $assetsDir)) {
    New-Item -ItemType Directory -Path $assetsDir -Force | Out-Null
}
if (Test-Path $ImagePath) {
    Copy-Item -Path $ImagePath -Destination $targetImg -Force
    Write-Host "      OK: $targetImg" -ForegroundColor Green
} elseif (Test-Path $targetImg) {
    Write-Host "      Usando imagem ja existente em $targetImg" -ForegroundColor Yellow
} else {
    throw "Imagem de origem nao encontrada: $ImagePath"
}

Write-Host "[2/4] Atualizando banner no README.md..." -ForegroundColor Cyan
if (-not (Test-Path $readmePath)) {
    throw "README.md nao encontrado em $readmePath"
}

$readme = Get-Content -Path $readmePath -Raw -Encoding UTF8
$newBannerBlock = @"
<p align="center">
  <img src="assets/guri_banner.jpg" alt="Guri Terminal Banner" width="100%">
</p>
"@

$updated = $false

# Caso 1: ja existe referencia a guri_banner.jpg
if ($readme -match "assets/guri_banner\.jpg") {
    Write-Host "      README.md ja aponta para assets/guri_banner.jpg." -ForegroundColor Yellow
    $updated = $true
}
# Caso 2: substituir bloco ASCII antigo do Guri (``` ... ______ ... ```)
elseif ($readme -match '(?s)```[a-zA-Z]*\r?\n[^\r\n]*______\s+__\s+______.*?```') {
    $readme = [regex]::Replace(
        $readme,
        '(?s)```[a-zA-Z]*\r?\n[^\r\n]*______\s+__\s+______.*?```',
        $newBannerBlock,
        1
    )
    $updated = $true
}
# Caso 3: substituir bloco de imagem de banner anterior no topo
elseif ($readme -match '(?s)<p align="center">\s*<img[^>]+banner[^>]*>\s*</p>') {
    $readme = [regex]::Replace(
        $readme,
        '(?s)<p align="center">\s*<img[^>]+banner[^>]*>\s*</p>',
        $newBannerBlock,
        1
    )
    $updated = $true
}
# Caso 4: inserir logo no topo se nao houver banner anterior detectavel
else {
    $readme = $newBannerBlock + "`r`n`r`n" + $readme.TrimStart()
    $updated = $true
    Write-Host "      Banner antigo nao detectado por padrao; novo banner inserido no topo." -ForegroundColor Yellow
}

if ($updated) {
    [System.IO.File]::WriteAllText($readmePath, $readme, (New-Object System.Text.UTF8Encoding $false))
    Write-Host "      OK: README.md atualizado." -ForegroundColor Green
}

Write-Host "[3/4] Validando integridade do repositorio (validate_repo.py)..." -ForegroundColor Cyan
python $validator
if ($LASTEXITCODE -ne 0) {
    throw "validate_repo.py falhou (exit $LASTEXITCODE)."
}

Write-Host "[4/4] Resumo Git em ~/.gemini/config:" -ForegroundColor Cyan
git -C $repoRoot status --short

if ($Push) {
    Write-Host "[Push] Commitando e enviando para origin/main..." -ForegroundColor Cyan
    git -C $repoRoot add assets/guri_banner.jpg README.md skills/guri-core/
    git -C $repoRoot commit -m "feat(guri-core): banner oficial Truecolor 144 cols, painel matinal guri-hoje e boot integrado com OSIs"
    git -C $repoRoot push origin main
    Write-Host "[Guri] Sincronizacao concluida com sucesso!" -ForegroundColor Green
} else {
    Write-Host "`nRevise o diff acima. Para commitar e enviar tudo, rode:" -ForegroundColor Yellow
    Write-Host '  & "$HOME\.gemini\config\skills\guri-core\scripts\update_banner_readme.ps1" -Push' -ForegroundColor White
    Write-Host "ou execute o sync.bat ao encerrar a sessao." -ForegroundColor Gray
}
