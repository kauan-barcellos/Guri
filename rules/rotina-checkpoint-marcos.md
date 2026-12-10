# Auto-Checkpoint por Marcos (Sem Aprovacao Previa)

Esta regra protege o progresso da sessao contra quedas de conexao, fechamento inesperado do terminal ou reinicio de maquina, sem depender do encerramento formal.

---

## 1. Quando Disparar Automaticamente (Sem Pedir Aprovacao)

O Guri deve acionar o checkpoint por conta propria logo apos concluir um marco real e verificado:

### A. Marco de Cerebro (`$HOME\.gemini\config`)
Disparar `checkpoint.py --brain --msg "<resumo>"` sempre que concluir:
* Criacao ou alteracao de skills (`skills/`), regras (`rules/`, `AGENTS.md`), launchers ou scripts utilitarios (`tools/`, `guri-core`).
* Registro de novas decisoes permanentes de arquitetura ou preferencias do usuario.

### B. Marco de Workspace (Projeto Ativo)
Disparar `checkpoint.py --workspace --done "<item>" --next "<proximo>"` sempre que concluir:
* Uma entrega tecnica verificada (feature implementada e testada, etapa de plano concluida, bateria de analise/CAD/PCB finalizada).
* Uma mudanca de rumo importante ou descoberta de bloqueio que precisara ser retomada no proximo turno.

### Quando NAO Disparar
* Em perguntas rapidas de leitura/consulta que nao alteram arquivos nem fecham marco.
* No meio de uma edicao incompleta ou com teste quebrado.

---

## 2. Travas de Seguranca Obrigatorias
1. **Validacao antes de commitar:** o `checkpoint.py` valida sintaxe Python (`ast.parse`) e bloqueia credenciais (`.env`) ou temporarios (`.bak`, `.tmp`, `__pycache__`).
2. **Escopo restrito de push:** o push automatico acontece **apenas** no repositorio pessoal de configuracao (`$HOME\.gemini\config`). Em repositorios de projetos de trabalho/terceiros, o checkpoint atualiza apenas `.context/handoff.md` (nunca faz `git push` automatico).
3. **Resiliencia offline:** se nao houver internet no momento do marco, o commit local do cerebro fica salvo e o push sobe no proximo sync ou encerramento.
4. **Reporte discreto:** encerrar a resposta com 1 linha curta informando o checkpoint salvo (ex: `Checkpoint salvo: <hash> -> origin/main`).

---

## 3. Comandos do Script

```powershell
# Checkpoint do cerebro (~/.gemini/config)
python "$HOME\.gemini\config\skills\guri-core\scripts\checkpoint.py" --brain --msg "rotina de inicializacao"

# Checkpoint de workspace (.context/handoff.md)
python "$HOME\.gemini\config\skills\guri-core\scripts\checkpoint.py" --workspace --done "Layout de alimentacao concluido" --next "Rotear barramento I2C"

# Ambos no mesmo comando
python "$HOME\.gemini\config\skills\guri-core\scripts\checkpoint.py" --brain --workspace --msg "marco de sessao" --done "Item concluido" --next "Proximo passo"
```
