@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".git" (
    echo [ERRO] Repositorio Git nao encontrado em "%~dp0".
    exit /b 1
)

where py >nul 2>&1
if %ERRORLEVEL%==0 (
    set "PY=py -3"
) else (
    set "PY=python"
)

echo [1/4] Validando repositorio...
%PY% "skills\guri-core\scripts\validate_repo.py"
if errorlevel 1 (
    echo [ERRO] validate_repo.py falhou. Sync abortado.
    exit /b 1
)

echo [2/4] Staging de arquivos rastreados modificados...
git add -u
git diff --cached --quiet
if errorlevel 1 (
    set "COMMIT_MSG=%~1"
    if "%COMMIT_MSG%"=="" set "COMMIT_MSG=chore(sync): sincronizacao da base Guri"
    echo [3/4] Commitando: %COMMIT_MSG%
    git commit -m "%COMMIT_MSG%"
    if errorlevel 1 (
        echo [ERRO] git commit falhou.
        exit /b 1
    )
) else (
    echo [3/4] Nada staged para commit.
)

echo [INFO] Arquivos novos nao adicionados automaticamente:
git ls-files --others --exclude-standard

echo [4/4] Enviando para origin main...
git push origin main
if errorlevel 1 (
    echo [ERRO] git push falhou. Verifique rede ou divergencia remota.
    exit /b 1
)

echo [OK] Sincronizacao concluida com sucesso.
exit /b 0
