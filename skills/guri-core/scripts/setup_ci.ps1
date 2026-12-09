$ErrorActionPreference = "Stop"
$repoRoot = Join-Path $HOME ".gemini\config"
$wfDir = Join-Path $repoRoot ".github\workflows"
$wfFile = Join-Path $wfDir "ci.yml"

New-Item -ItemType Directory -Force -Path $wfDir | Out-Null

$yaml = @(
    "name: Guri Repo CI"
    "on:"
    "  push:"
    "    branches: [ main ]"
    "  pull_request:"
    "    branches: [ main ]"
    ""
    "jobs:"
    "  validate:"
    "    runs-on: ubuntu-latest"
    "    steps:"
    "      - uses: actions/checkout@v4"
    "        with:"
    "          fetch-depth: 0"
    "      - uses: actions/setup-python@v5"
    "        with:"
    "          python-version: '3.12'"
    "      - run: python skills/guri-core/scripts/validate_repo.py"
    ""
    "  secrets:"
    "    runs-on: ubuntu-latest"
    "    steps:"
    "      - uses: actions/checkout@v4"
    "        with:"
    "          fetch-depth: 0"
    "      - uses: gitleaks/gitleaks-action@v2"
    "        env:"
    "          GITHUB_TOKEN: `${{ secrets.GITHUB_TOKEN }}"
) -join "`n"

[System.IO.File]::WriteAllText($wfFile, $yaml + "`n", (New-Object System.Text.UTF8Encoding $false))
Write-Host "[Guri CI] Criado: $wfFile" -ForegroundColor Green

git -C $repoRoot add .github/workflows/ci.yml skills/guri-core/scripts/setup_ci.ps1
git -C $repoRoot commit -m "ci: adiciona validacao automatica do repo e Gitleaks"
git -C $repoRoot push origin main
Write-Host "[Guri CI] Push concluido com sucesso!" -ForegroundColor Cyan
