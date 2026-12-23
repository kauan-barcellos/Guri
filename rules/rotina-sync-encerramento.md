# Rotina de Encerramento e Sincronizacao do Agente

Esta regra e de cumprimento obrigatorio pelo Antigravity ao final de qualquer sessao de trabalho.

---

## Gatilhos de Ativacao
Quando o usuario disser palavras ou frases como:
* "Vou encerrar", "vamos parar por hoje", "fechar a sessao", "vou sair", "ate amanha", "tchau", "pode fechar", "fecha o dia", ou similar.

---

## Procedimento Obrigatorio

1. **Passagem de Turno e Higienizacao:**
   * Executar o `workspace-janitor` (`python "$HOME\.gemini\config\skills\workspace-janitor\scripts\janitor.py" --clean`) para eliminar arquivos temporarios ou caches orfaos.
   * Gerar ou atualizar o `.context/handoff.md` via `session-handoff` passando itens reais (`python "$HOME\.gemini\config\skills\session-handoff\scripts\handoff.py" --generate --done "..." --next "..."`) e validar obrigatoriamente com `--check` (codigo 0, sem placeholders nem `Branch Git: N/A`).

2. **Segundo Cerebro (`segundo-cerebro`) e Aprendizados:**
   * Acionar a skill `segundo-cerebro` (`python "$HOME\.gemini\config\skills\segundo-cerebro\scripts\brain_cli.py" inbox`) para triar `00-Entrada/` e mover itens novos para as pastas definitivas do cofre (`$env:USERPROFILE\Segundo_Cerebro`).
   * Destilar o que foi conversado de util na sessao, registrar decisoes em `Memoria/decisoes.md` (`brain_cli.py decide`) e erros/solucoes em `Memoria/aprendizados.md` (`brain_cli.py learn`), alem de indexar decisoes de bancada via `decision-distiller` quando aplicavel.
   * Mostrar em ate 5 linhas o que mudou no Segundo Cerebro e o que ficou sem lugar.

3. **Acionar Validação e Sync do Cérebro:**
   * Validar o repositório e sincronizar via script oficial:
     ```powershell
     python "$HOME\.gemini\config\skills\guri-core\scripts\validate_repo.py"
     & "$HOME\.gemini\config\sync.bat"
     ```

4. **Auditoria e Status de Confirmacao:**
   * Validar se o hash local do HEAD bate com `origin/main` (`git rev-parse HEAD` == `git rev-parse origin/main`).
   * Confirmar a Kauan que o repositorio remoto tem 100% do que foi trabalhado no dispositivo local e que o handoff esta pronto.
