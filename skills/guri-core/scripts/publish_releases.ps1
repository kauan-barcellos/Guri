# Wrapper PowerShell para o publicador UTF-8 em Python (publish_releases.py)
$script = Join-Path $PSScriptRoot "publish_releases.py"
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 $script @args
} else {
    & python $script @args
}
