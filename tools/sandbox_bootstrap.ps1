#Requires -Version 5.1
# Bootstrap minimo para validar instalar_guri.ps1 no Windows Sandbox
$ErrorActionPreference = 'Stop'

try {
    Write-Host '[1/3] Registrando App Installer (winget)...'
    Add-AppxPackage -RegisterByFamilyName -MainPackage 'Microsoft.DesktopAppInstaller_8wekyb3d8bbwe'
    Start-Sleep -Seconds 3

    Write-Host '[2/3] Verificando disponibilidade do winget...'
    $winget = Get-Command winget -ErrorAction Stop
    Write-Host "winget encontrado em: $($winget.Source)"

    Write-Host '[3/3] Executando instalar_guri.ps1 -Minimal -SkipCliStack...'
    & 'C:\GuriRepo\instalar_guri.ps1' -Minimal -SkipCliStack
    Write-Host "Concluido (LASTEXITCODE=$LASTEXITCODE)."
} catch {
    Write-Error "Falha no bootstrap do Sandbox: $($_.Exception.Message)"
} finally {
    Read-Host 'Pressione Enter para fechar esta janela' | Out-Null
}
