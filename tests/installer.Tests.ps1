#Requires -Version 5.1
# Suite de testes unitarios do instalador modular do Guri (Pester 3.4.0 e 5+).

Describe "Guri Installer Modular" {
    BeforeAll {
        $script:RepoRoot = Split-Path -Parent $PSScriptRoot
        $script:ModDir = Join-Path $script:RepoRoot "skills\guri-core\installer"
        $script:InstalarGuri = Join-Path $script:RepoRoot "instalar_guri.ps1"
        $script:SetupPs1 = Join-Path $script:RepoRoot "skills\guri-core\scripts\setup.ps1"
        $script:InstalarStackTui = Join-Path $script:RepoRoot "skills\guri-core\terminal\instalar_stack_tui.ps1"
        $script:GuriTerminal = Join-Path $script:RepoRoot "skills\guri-core\terminal\guri_terminal.ps1"
        $script:SandboxBootstrap = Join-Path $script:RepoRoot "tools\sandbox_bootstrap.ps1"
        $script:RunSandbox = Join-Path $script:RepoRoot "tools\run_sandbox.ps1"

        . (Join-Path $script:ModDir "core.ps1")
        . (Join-Path $script:ModDir "ui.ps1")
        . (Join-Path $script:ModDir "packages.ps1")
        . (Join-Path $script:ModDir "preflight.ps1")
        . (Join-Path $script:ModDir "packs.ps1")

        function Assert-True { param([bool]$Cond, [string]$Msg = "Esperado true") if (-not $Cond) { throw "ASSERT_TRUE: $Msg" } }
        function Assert-False { param([bool]$Cond, [string]$Msg = "Esperado false") if ($Cond) { throw "ASSERT_FALSE: $Msg" } }
        function Assert-Equal { param($Exp, $Act, [string]$Msg = "") if ($Exp -ne $Act) { throw "ASSERT_EQUAL: $Msg Esperado='$Exp' Atual='$Act'" } }
        function New-TempDir { $d = Join-Path $env:TEMP ("guri_t_" + [Guid]::NewGuid().ToString("N")); New-Item -ItemType Directory -Path $d -Force | Out-Null; return $d }
        function Get-AstErrors { param([string]$P) $t = $null; $e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile($P, [ref]$t, [ref]$e); return @($e) }
    }

    Context "Sintaxe AST" {
        It "todos os scripts e modulos do instalador nao tem erro de sintaxe" {
            $all = @(
                $script:InstalarGuri,
                $script:SetupPs1,
                $script:InstalarStackTui,
                $script:GuriTerminal,
                $script:SandboxBootstrap,
                $script:RunSandbox,
                (Join-Path $script:ModDir "core.ps1"),
                (Join-Path $script:ModDir "ui.ps1"),
                (Join-Path $script:ModDir "packages.ps1"),
                (Join-Path $script:ModDir "preflight.ps1"),
                (Join-Path $script:ModDir "packs.ps1")
            )
            foreach ($f in $all) {
                $errs = Get-AstErrors -P $f
                Assert-Equal 0 $errs.Count "Arquivo $f : $(($errs | ForEach-Object { $_.Message }) -join '; ')"
            }
        }
    }

    Context "Funcoes Reais dos Modulos" {
        It "Get-GuriUserContext retorna dados dinamicos do ambiente atual" {
            $ctx = Get-GuriUserContext -ConfigDir $script:RepoRoot
            Assert-Equal $env:USERNAME $ctx.UserName "UserName deve vir do ambiente."
            Assert-Equal $env:COMPUTERNAME $ctx.ComputerName "ComputerName deve vir do ambiente."
            Assert-True ($ctx.PsVersion.Length -gt 0) "PsVersion preenchida."
        }

        It "Get-WingetExitAction mapeia todos os codigos esperados" {
            $cases = @(
                @{ Code = 0;           Exp = "ok" },
                @{ Code = -1978335189; Exp = "ok_already_installed" },
                @{ Code = -2011934703; Exp = "retry_network" },
                @{ Code = -2147023728; Exp = "repair_winget" },
                @{ Code = -2011934676; Exp = "fail_not_found" },
                @{ Code = 1603;        Exp = "fail" }
            )
            foreach ($c in $cases) {
                Assert-Equal $c.Exp (Get-WingetExitAction -ExitCode $c.Code) "ExitCode=$($c.Code)"
            }
        }

        It "Backup-FileOnce ignora vazio/inexistente e respeita KeepLast" {
            $tmp = New-TempDir
            try {
                $empty = Join-Path $tmp "vazio.txt"
                Write-Utf8NoBom -Path $empty -Content ""
                Backup-FileOnce -FilePath (Join-Path $tmp "nope.txt") -KeepLast 2
                Backup-FileOnce -FilePath $empty -KeepLast 2
                Assert-Equal 0 @(Get-ChildItem $tmp -Filter "*.bak.*" -ErrorAction SilentlyContinue).Count "Sem backup de vazio/inexistente."

                $target = Join-Path $tmp "cfg.json"
                for ($i = 1; $i -le 3; $i++) {
                    Write-Utf8NoBom -Path $target -Content "{`"v`": $i}"
                    Backup-FileOnce -FilePath $target -KeepLast 2
                    if ($i -lt 3) { Start-Sleep -Milliseconds 1100 }
                }
                $baks = @(Get-ChildItem $tmp -Filter "cfg.json.bak.*" -ErrorAction SilentlyContinue)
                Assert-True ($baks.Count -ge 1 -and $baks.Count -le 2) "KeepLast=2 violado ($($baks.Count))."
            } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
        }

        It "Write-FileAtomic valida JSON e nao corrompe destino em erro" {
            $tmp = New-TempDir
            try {
                $cfg = Join-Path $tmp "app.json"
                Write-FileAtomic -Path $cfg -Content '{"ok": true}' -ValidateJson
                Assert-Equal '{"ok": true}' ([System.IO.File]::ReadAllText($cfg)) "Gravacao valida."

                $threw = $false
                try { Write-FileAtomic -Path $cfg -Content '{json_quebrado' -ValidateJson } catch { $threw = $true }
                Assert-True $threw "Deve lancar excecao em JSON invalido."
                Assert-Equal '{"ok": true}' ([System.IO.File]::ReadAllText($cfg)) "Destino deve permanecer intacto."
            } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
        }

        It "Checkpoint salva, le e limpa estado corretamente" {
            $tmp = New-TempDir
            try {
                Save-GuriCheckpoint -LogDir $tmp -StepKey "core_base" -Status "OK"
                Save-GuriCheckpoint -LogDir $tmp -StepKey "pack_docs" -Status "FALHA"
                $cp = Get-GuriCheckpoint -LogDir $tmp
                Assert-Equal "OK" $cp["core_base"] "core_base"
                Assert-Equal "FALHA" $cp["pack_docs"] "pack_docs"
                Clear-GuriCheckpoint -LogDir $tmp
                Assert-Equal 0 (Get-GuriCheckpoint -LogDir $tmp).Count "Checkpoint limpo."
            } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
        }

        It "Test-ScriptAstValid retorna true para valido e false para invalido" {
            $tmp = New-TempDir
            try {
                $v = Join-Path $tmp "ok.ps1"; $bad = Join-Path $tmp "bad.ps1"
                Write-Utf8NoBom -Path $v -Content 'Write-Output "ok"'
                Write-Utf8NoBom -Path $bad -Content 'function X { if ($true) {'
                Assert-True (Test-ScriptAstValid $v) "Valido"
                Assert-False (Test-ScriptAstValid $bad) "Invalido"
            } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
        }

        It "Write-FileAtomic com -NoBackup nao cria arquivo .bak" {
            $tmp = New-TempDir
            try {
                $f = Join-Path $tmp "state.json"
                Write-FileAtomic -Path $f -Content '{"step": 1}' -ValidateJson -NoBackup
                Write-FileAtomic -Path $f -Content '{"step": 2}' -ValidateJson -NoBackup
                Assert-Equal 0 @(Get-ChildItem $tmp -Filter "*.bak.*" -ErrorAction SilentlyContinue).Count "Nao deve gerar .bak."
            } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
        }

        It "Normalize-GuriPathEntry preserva raiz de drive e expande variaveis" {
            Assert-Equal "C:\" (Normalize-GuriPathEntry "C:\") "Raiz deve manter barra."
            Assert-Equal "C:\Tools\bin" (Normalize-GuriPathEntry ' "C:\Tools\bin\" ') "Remove aspas e barra final."
            $expUser = (Normalize-GuriPathEntry "%USERPROFILE%\bin")
            Assert-Equal (Normalize-GuriPathEntry (Join-Path $env:USERPROFILE "bin")) $expUser "Deduplicacao logica."
        }

        It "Invoke-GuriLogRotation mantem pares pedidos, exclui par ativo e preserva outros logs" {
            $tmp = New-TempDir
            try {
                $keepOther = Join-Path $tmp "debloat.log"
                $keepBak = Join-Path $tmp "mcp_config.json.pre_refactor.bak"
                Write-Utf8NoBom -Path $keepOther -Content "terceiro"
                Write-Utf8NoBom -Path $keepBak -Content "{}"
                for ($i = 1; $i -le 5; $i++) {
                    $base = "install_2026010${i}_120000"
                    $lp = Join-Path $tmp "$base.log"
                    $jp = Join-Path $tmp "$base.jsonl"
                    Write-Utf8NoBom -Path $lp -Content "log$i"
                    Write-Utf8NoBom -Path $jp -Content "{}"
                    $dt = (Get-Date "2026-01-01").AddDays($i)
                    (Get-Item $lp).LastWriteTimeUtc = $dt
                    (Get-Item $jp).LastWriteTimeUtc = $dt
                }
                $activeLog = Join-Path $tmp "install_20260101_120000.log"
                Invoke-GuriLogRotation -LogDir $tmp -KeepPairs 2 -ExcludePaths @($activeLog)
                Assert-True (Test-Path -LiteralPath $keepOther) "debloat.log preservado."
                Assert-True (Test-Path -LiteralPath $keepBak) "backup preservado."
                Assert-True (Test-Path -LiteralPath $activeLog) "par ativo log preservado."
                Assert-True (Test-Path -LiteralPath (Join-Path $tmp "install_20260101_120000.jsonl")) "par ativo jsonl preservado."
                Assert-True (Test-Path -LiteralPath (Join-Path $tmp "install_20260105_120000.log")) "mais novo preservado."
                Assert-True (Test-Path -LiteralPath (Join-Path $tmp "install_20260104_120000.log")) "segundo mais novo preservado."
                Assert-False (Test-Path -LiteralPath (Join-Path $tmp "install_20260102_120000.log")) "antigo removido."
            } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
        }

        It "Add-UserPathEntry usa REG_EXPAND_SZ sem GetEnvironmentVariable" {
            $raw = [System.IO.File]::ReadAllText((Join-Path $script:ModDir "packages.ps1"), [System.Text.Encoding]::UTF8)
            Assert-True ($raw.Contains("DoNotExpandEnvironmentNames")) "Leitura raw obrigatoria."
            Assert-True ($raw.Contains("ExpandString")) "Gravacao ExpandString obrigatoria."
        }

        It "nenhum script do instalador possui catch vazio" {
            $files = @(
                $script:InstalarGuri,
                $script:SetupPs1,
                $script:InstalarStackTui,
                $script:GuriTerminal,
                (Join-Path $script:ModDir "core.ps1"),
                (Join-Path $script:ModDir "ui.ps1"),
                (Join-Path $script:ModDir "packages.ps1"),
                (Join-Path $script:ModDir "preflight.ps1"),
                (Join-Path $script:ModDir "packs.ps1")
            )
            foreach ($f in $files) {
                $raw = [System.IO.File]::ReadAllText($f, [System.Text.Encoding]::UTF8)
                Assert-False ($raw -match "catch\s*\{\s*\}") "Catch vazio encontrado em $f"
            }
        }
    }

    Context "Portabilidade e Qualidade Estatica" {
        It "instalar_guri.ps1 e enxuto (<= 380 linhas) e sem nome Kauan em launchers" {
            $lines = Get-Content -LiteralPath $script:InstalarGuri
            Assert-True ($lines.Count -le 380) "instalar_guri.ps1 ficou grande demais: $($lines.Count)"
            $raw = [System.IO.File]::ReadAllText($script:InstalarGuri, [System.Text.Encoding]::UTF8)
            Assert-False ($raw.Contains("echo [*] Kauan")) "Launcher guri.cmd nao deve ter Kauan hardcoded."
            Assert-True ($raw.Contains("%USERNAME%")) "Launcher guri.cmd deve usar %USERNAME%."
        }

        It "setup.ps1 nao possui nome Kauan hardcoded nas mensagens" {
            $raw = [System.IO.File]::ReadAllText($script:SetupPs1, [System.Text.Encoding]::UTF8)
            Assert-False ($raw -match "Kauan,") "setup.ps1 nao deve fixar nome Kauan nas mensagens."
        }

        It "mcp_config.example.json e JSON valido e sem caminhos pessoais" {
            $exPath = Join-Path $script:RepoRoot "mcp_config.example.json"
            Assert-True (Test-Path -LiteralPath $exPath) "mcp_config.example.json deve existir."
            $raw = [System.IO.File]::ReadAllText($exPath, [System.Text.Encoding]::UTF8)
            $null = $raw | ConvertFrom-Json
            Assert-False ($raw -match "kauan|kauam") "Template nao pode conter usuario pessoal."
            $gi = [System.IO.File]::ReadAllText((Join-Path $script:RepoRoot ".gitignore"), [System.Text.Encoding]::UTF8)
            Assert-True ($gi -match "(?m)^mcp_config\.json\s*$") "mcp_config.json deve estar no .gitignore."
        }

        It "instalar_stack_tui.ps1 reaproveita packages.ps1 e tem versoes pinadas" {
            $raw = [System.IO.File]::ReadAllText($script:InstalarStackTui, [System.Text.Encoding]::UTF8)
            Assert-True ($raw.Contains("installer\packages.ps1")) "Deve importar packages.ps1."
            Assert-True ($raw -match "==\d+\.\d+") "Pacotes Python pinados."
        }
    }
}
