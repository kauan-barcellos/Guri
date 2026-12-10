# Arquitetura de Checkpoint em 3 Camadas (Guri)

Esta regra protege o progresso da sessao contra quedas de conexao ou fechamento inesperado do terminal sem poluir o historico Git nem interromper cada micro-interacao.

---

## Camada 1: Protecao Silenciosa (Hook `Stop` + Debounce)
* Configurada em `~/.gemini/config/hooks.json` apontando para `skills/guri-core/scripts/stop_snapshot.py`.
* Roda fora do LLM (0 tokens, sem ruído no chat, sem `git commit` e sem `git push`).
* **Debounce:** so grava `.context/auto_snapshot.md` quando ha alteracoes novas E (`>= 15 min` desde o ultimo snapshot OU `>= 3` arquivos modificados).
* Nunca sobrescreve `.context/handoff.md`.

---

## Camada 2: Marco Real (`checkpoint.py` sob Criterio Rigido)
O Guri aciona `checkpoint.py` **apenas** em marcos reais e coesos:

### Quando Disparar
1. **Entrega completa fechada:** skill nova inteira, feature/modulo implementado e testado, bloco completo de CAD/PCB ou refatoracao coesa finalizada.
2. **Troca de contexto:** mudanca de projeto/assunto no meio da sessao ou antes de rodar `/compact`.
3. **Pedido explicito do usuario:** quando o Kauan pedir para salvar checkpoint ou subir alteracoes.

### Quando NAO Disparar (Regra Estrita)
* Ajustes cosmeticos, alinhamento visual, correcoes pontuais ou edicoes de 1 arquivo pequeno (deixe acumular no working tree ate fechar a entrega ou encerrar a sessao).
* Validacoes rapidas, leitura de arquivos, pesquisas ou perguntas de consulta.
* No meio de uma implementacao incompleta ou com teste quebrado.

### Comportamento do `--brain` e `--workspace`
* `--brain`: valida sintaxe Python (`ast.parse`), bloqueia `.env`/temporarios e cria **commit local** em `~/.gemini/config`. **Nao faz `git push` automatico** (use `--push` apenas sob pedido explicito ou no encerramento).
* `--workspace`: atualiza `.context/handoff.md` com itens concluidos e proximo passo, removendo `.context/auto_snapshot.md` obsoleto (nunca faz `git push` em repositorios de projetos).
* Reporte discreto em 1 linha no final da resposta apenas quando o comando rodar.

---

## Camada 3: Encerramento Formal (`sync.bat` + `handoff.py`)
Ao encerrar a sessao ("vou encerrar", "vamos parar por hoje", "pode fechar", "ate amanha"):
1. Higiene (`janitor.py --clean`) e passagem de turno (`handoff.py --generate`).
2. Validacao (`validate_repo.py`) e 1 unico `git push` limpo via `sync.bat` (`HEAD == origin/main`).

---

## Comandos do Script

```powershell
# Commit local de marco real no cerebro (sem push)
python "$HOME\.gemini\config\skills\guri-core\scripts\checkpoint.py" --brain --msg "nova arquitetura de checkpoint"

# Commit + push imediato no cerebro (somente sob pedido explicito)
python "$HOME\.gemini\config\skills\guri-core\scripts\checkpoint.py" --brain --push --msg "entrega finalizada"

# Handoff de marco real no workspace
python "$HOME\.gemini\config\skills\guri-core\scripts\checkpoint.py" --workspace --done "Bloco de alimentacao validado" --next "Rotear I2C"
```
