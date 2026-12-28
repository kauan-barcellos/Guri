#Requires -Version 5.1
# Gera um arquivo .wsb dinamico com o caminho real do repositorio e abre o Windows Sandbox.
param(
    [string]$RepoPath = (Split-Path -Parent $PSScriptRoot)
)
$resolved = (Resolve-Path -LiteralPath $RepoPath).Path
$wsbPath = Join-Path $env:TEMP ("guri_sandbox_" + [Guid]::NewGuid().ToString("N") + ".wsb")
$xml = "<Configuration>`n  <Networking>Enable</Networking>`n  <MappedFolders>`n    <MappedFolder>`n      <HostFolder>$resolved</HostFolder>`n      <SandboxFolder>C:\GuriRepo</SandboxFolder>`n      <ReadOnly>true</ReadOnly>`n    </MappedFolder>`n  </MappedFolders>`n  <LogonCommand>`n    <Command>powershell -ExecutionPolicy Bypass -NoProfile -File `"C:\GuriRepo\tools\sandbox_bootstrap.ps1`"</Command>`n  </LogonCommand>`n</Configuration>`n"
[System.IO.File]::WriteAllText($wsbPath, $xml, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "[OK] Arquivo .wsb dinamico gerado: $wsbPath" -ForegroundColor Green
Write-Host "     HostFolder: $resolved" -ForegroundColor Gray
if (Get-Command WindowsSandbox.exe -ErrorAction SilentlyContinue) {
    Start-Process -FilePath "WindowsSandbox.exe" -ArgumentList "`"$wsbPath`""
} else {
    Write-Host "[INFO] Windows Sandbox nao esta habilitado neste host. Abra o arquivo manualmente quando disponivel." -ForegroundColor Yellow
}
