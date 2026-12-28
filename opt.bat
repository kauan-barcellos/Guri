@echo off
set PYTHONPATH=%~dp0skills\token-optimization\scripts
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 -m token_optimizer %*
) else (
    python -m token_optimizer %*
)
