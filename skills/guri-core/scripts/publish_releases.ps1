# Wrapper PowerShell para o publicador UTF-8 em Python (publish_releases.py)
$script = Join-Path $PSScriptRoot "publish_releases.py"
python $script @args
