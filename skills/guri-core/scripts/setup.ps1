#Requires -Version 5.1
# =====================================================================
# Script de Instalacao e Configuracao do GURI no PowerShell
# Uso:
#   & "$HOME\.gemini\config\skills\guri-core\scripts\setup.ps1"
# =====================================================================

$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = "Stop"

try {
    Write-Host "`n=======================================================" -ForegroundColor Cyan
    Write-Host "         INSTALACAO DO GURI - A MENTE QUE PENSA        " -ForegroundColor Cyan
    Write-Host "=======================================================`n" -ForegroundColor Cyan

    # 1. Localizacao do perfil do PowerShell
    $targetProfile = if ($PROFILE) { $PROFILE } else { Join-Path $HOME "Documents\WindowsPowerShell\Microsoft.PowerShell_profile.ps1" }
    $profileDir = Split-Path -Parent $targetProfile
    if (-not (Test-Path $profileDir)) {
        New-Item -ItemType Directory -Path $profileDir -Force | Out-Null
    }
    if (-not (Test-Path $targetProfile)) {
        New-Item -ItemType File -Path $targetProfile -Force | Out-Null
    }

    # 2. Definicao das funcoes de inicializacao e sincronizacao
    $blocoGuri = @'
# =====================================================================
# GURI - Assistente de Engenharia, Codigo e Produtividade
# =====================================================================

function guri {
    <#
    .SYNOPSIS
        Inicia o Guri com comparacao ativa de historico e sincronizacao do GitHub.
    .EXAMPLE
        guri                     # Inicia nova sessao no diretorio atual
        guri -c <session-id>     # Reconecta a uma sessao anterior
    #>
    $configPath = "$HOME\.gemini\config"

    # 1. Compara ativamente com o repositorio remoto se houver Git
    $guriUser = if (Test-Path Env:USERNAME) { [string]$env:USERNAME } else { "usuario" }
    if (Test-Path "$configPath\.git") {
        try {
            git -C "$configPath" fetch origin main --quiet 2>$null

            $commitsAtras = (git -C "$configPath" rev-list --count HEAD..origin/main 2>$null)
            $commitsAfrente = (git -C "$configPath" rev-list --count origin/main..HEAD 2>$null)

            if ($commitsAtras -and [int]$commitsAtras -gt 0) {
                Write-Host "`n[*] $guriUser, foram encontradas $commitsAtras atualizacao(oes) no GitHub:" -ForegroundColor Yellow
                $limit = [math]::Min([int]$commitsAtras, 5)
                $logs = git -C "$configPath" log --oneline -n $limit HEAD..origin/main
                foreach ($l in $logs) {
                    Write-Host "    -> $l" -ForegroundColor Cyan
                }
                git -C "$configPath" pull --ff-only --quiet origin main 2>$null
                if ($LASTEXITCODE -eq 0) {
                    Write-Host "[+] Cerebro do Guri sincronizado com sucesso!`n" -ForegroundColor Green
                } else {
                    Write-Host "[!] Nao foi possivel sincronizar automaticamente (verifique divergencia/rede).`n" -ForegroundColor Yellow
                }
            } elseif ($commitsAfrente -and [int]$commitsAfrente -gt 0) {
                Write-Host "`n[i] $guriUser, esta maquina tem $commitsAfrente commit(s) local(is) pendente(s) de envio para o GitHub." -ForegroundColor DarkYellow
                Write-Host "    Use 'guri-salvar' quando quiser subir suas alteracoes.`n" -ForegroundColor Gray
            }
        } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "guri auto-sync: $m" }
    }

    # 2. Exibe o banner oficial com a frase do dia
    $bannerScript = "$configPath\skills\guri-core\scripts\banner.py"
    if (Test-Path $bannerScript) {
        if (Get-Command py -ErrorAction SilentlyContinue) { py -3 "$bannerScript" } else { python "$bannerScript" }
    }

    # 3. Executa o assistente com os argumentos passados
    agy @args
}

function guri-salvar {
    <#
    .SYNOPSIS
        Valida o repositorio, salva aprendizados e audita sincronia com o GitHub.
    .EXAMPLE
        guri-salvar
        guri-salvar "adicionado modulo de calibracao"
    #>
    param(
        [string]$mensagem = "Sincronizacao de aprendizados do Guri"
    )

    $configPath = "$HOME\.gemini\config"
    if (-not (Test-Path "$configPath\.git")) {
        Write-Host "`n[!] Repositorio Git nao encontrado em $configPath" -ForegroundColor Red
        return
    }

    # 0. Gate obrigatorio de integridade antes de commitar ou subir
    $validator = "$configPath\skills\guri-core\scripts\validate_repo.py"
    if (Test-Path $validator) {
        if (Get-Command py -ErrorAction SilentlyContinue) { py -3 "$validator" } else { python "$validator" }
        if ($LASTEXITCODE -ne 0) {
            Write-Host "`n[X] Validacao falhou (validate_repo.py). Corrija antes de sincronizar." -ForegroundColor Red
            return
        }
    }

    $guriUser = if (Test-Path Env:USERNAME) { [string]$env:USERNAME } else { "usuario" }
    Write-Host "`n[*] $guriUser, iniciando auditoria e sincronizacao com o GitHub..." -ForegroundColor Yellow

    # 1. Fetch para garantir estado atualizado das referencias remotas
    git -C "$configPath" fetch origin main --quiet 2>$null

    # 2. Stage apenas arquivos rastreados modificados (evita commitar .db/.env novos por acidente)
    git -C "$configPath" add -u
    $status = git -C "$configPath" diff --cached --name-only
    if ($status) {
        $dataHora = Get-Date -Format "dd/MM/yyyy HH:mm"
        git -C "$configPath" commit -m "$mensagem ($dataHora)" --quiet
        if ($LASTEXITCODE -ne 0) {
            Write-Host "`n[X] Commit falhou (codigo $LASTEXITCODE)." -ForegroundColor Red
            return
        }
        Write-Host "[+] Alteracoes locais commitadas: $mensagem" -ForegroundColor Green
    }

    # 3. Verifica e envia commits locais pendentes
    $pendentes = (git -C "$configPath" rev-list --count origin/main..HEAD 2>$null)
    if ($pendentes -and [int]$pendentes -gt 0) {
        Write-Host "[*] Enviando $pendentes commit(s) pendente(s) para o GitHub..." -ForegroundColor Yellow
        git -C "$configPath" push origin main --quiet
        if ($LASTEXITCODE -ne 0) {
            Write-Host "`n[X] Push falhou (codigo $LASTEXITCODE)." -ForegroundColor Red
            return
        }
    }

    # 4. Auditoria final de integridade: compara hashes exatos
    $hashLocal = (git -C "$configPath" rev-parse HEAD 2>$null)
    $hashRemoto = (git -C "$configPath" rev-parse origin/main 2>$null)

    if ($hashLocal -and $hashRemoto -and ($hashLocal -eq $hashRemoto)) {
        Write-Host "[OK] $guriUser, auditoria confirmada: o GitHub esta 100% espelhado e em dia com esta maquina!" -ForegroundColor Green
        Write-Host "     Hash de sincronia: $($hashLocal.Substring(0, 7))`n" -ForegroundColor DarkGray
    } else {
        Write-Host "[!] $guriUser, atencao: foram identificadas divergencias entre local e remoto." -ForegroundColor Yellow
        Write-Host "    Local:  $hashLocal" -ForegroundColor Gray
        Write-Host "    Remoto: $hashRemoto" -ForegroundColor Gray
        Write-Host "    Execute 'git -C `"$configPath`" status' para inspecionar os detalhes.`n" -ForegroundColor Yellow
    }
}
'@

    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $conteudoPerfil = [System.IO.File]::ReadAllText($targetProfile, $utf8NoBom)

    function Backup-ProfileOnce {
        param([string]$FilePath, [int]$KeepLast = 5)
        if (-not (Test-Path -LiteralPath $FilePath)) { return }
        if ((Get-Item -LiteralPath $FilePath).Length -eq 0) { return }
        $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $bakPath = "$FilePath.bak.$stamp"
        Copy-Item -LiteralPath $FilePath -Destination $bakPath -Force
        $dir = Split-Path -Parent $FilePath
        $base = Split-Path -Leaf $FilePath
        $olds = Get-ChildItem -Path $dir -Filter "$base.bak.*" -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending | Select-Object -Skip $KeepLast
        if ($olds) { $olds | Remove-Item -Force -ErrorAction SilentlyContinue }
    }

    # 3. Atualizar o profile sem duplicar (preservando UTF-8 sem BOM e backup previo)
    if ([string]::IsNullOrWhiteSpace($conteudoPerfil) -or $conteudoPerfil -notmatch "function guri\s*\{") {
        Backup-ProfileOnce -FilePath $targetProfile
        $novoConteudo = if ([string]::IsNullOrEmpty($conteudoPerfil)) { $blocoGuri + "`n" } else { $conteudoPerfil.TrimEnd() + "`n`n" + $blocoGuri + "`n" }
        [System.IO.File]::WriteAllText($targetProfile, $novoConteudo, $utf8NoBom)
        Write-Host "[+] Funcoes 'guri' e 'guri-salvar' adicionadas ao perfil do PowerShell!" -ForegroundColor Green
    } else {
        Write-Host "[*] Atualizando funcoes do Guri no seu perfil do PowerShell..." -ForegroundColor Yellow
        $padrao = "(?s)# ===+\r?\n# GURI - Assistente.*?function guri-salvar\s*\{.*?\r?\n\}"
        if ($conteudoPerfil -match $padrao) {
            $escapedBloco = $blocoGuri.Trim().Replace('$', '$$')
            $novoConteudo = $conteudoPerfil -replace $padrao, $escapedBloco
            if ($novoConteudo -ne $conteudoPerfil) {
                Backup-ProfileOnce -FilePath $targetProfile
                [System.IO.File]::WriteAllText($targetProfile, $novoConteudo, $utf8NoBom)
                Write-Host "[+] Perfil atualizado com sucesso!" -ForegroundColor Green
            } else {
                Write-Host "[+] Perfil ja estava atualizado." -ForegroundColor Green
            }
        } else {
            Write-Host "[!] Funcao 'guri' customizada detectada no perfil; mantida sem duplicar." -ForegroundColor Yellow
        }
    }

    # 4. Integracao da Stack de Terminal do Guri (Starship, Zoxide, fzf, atalhos guri-*)
    $blocoTerminal = @'
# Integracao da Stack de Terminal do Guri (Starship, Zoxide, fzf, fd, bat, eza, glow, lazygit, atalhos guri-*)
$_guriTerminal = Join-Path $HOME ".gemini\config\skills\guri-core\terminal\guri_terminal.ps1"
if (Test-Path $_guriTerminal) {
    . $_guriTerminal
}
'@
    $conteudoPerfilAtual = [System.IO.File]::ReadAllText($targetProfile, $utf8NoBom)
    if ($conteudoPerfilAtual -notmatch "guri_terminal\.ps1") {
        Backup-ProfileOnce -FilePath $targetProfile
        $novoConteudo = $conteudoPerfilAtual.TrimEnd() + "`n`n" + $blocoTerminal + "`n"
        [System.IO.File]::WriteAllText($targetProfile, $novoConteudo, $utf8NoBom)
        Write-Host "[+] Modulo guri_terminal.ps1 integrado ao perfil do PowerShell!" -ForegroundColor Green
    } else {
        Write-Host "[+] Modulo guri_terminal.ps1 ja integrado ao perfil." -ForegroundColor Green
    }

    Write-Host "`n-------------------------------------------------------" -ForegroundColor Cyan
    Write-Host "Configuracao concluida com sucesso!" -ForegroundColor Green
    Write-Host "Como usar:" -ForegroundColor White
    Write-Host "  1. Digite 'guri' para iniciar qualquer sessao com auto-sync" -ForegroundColor Cyan
    Write-Host "  2. Digite 'guri -c <id>' para reconectar a uma sessao" -ForegroundColor Cyan
    Write-Host "  3. Digite 'guri-salvar' se quiser forcar o salvamento no GitHub" -ForegroundColor Cyan
    Write-Host "-------------------------------------------------------`n" -ForegroundColor Cyan
} finally {
    $ErrorActionPreference = $prevErrorAction
}
