---
name: session-handoff
description: >-
  Protocolo de passagem de turno e persistencia de estado entre sessoes via .context/handoff.md.
  Use ao encerrar tarefas longas, antes de reiniciar a conversa ou ao iniciar uma nova sessao para recuperar o fio da meada.
---

# Protocolo de Passagem de Turno (Session Handoff)

Esta skill resolve a perda de contexto operacional entre diferentes sessoes de terminal ou reinicios de conversa, garantindo que o assistente retome o trabalho exatamente do ponto em que parou sem exigir que o usuario reexplique o estado do projeto.

---

## 1. O Arquivo Vivo (.context/handoff.md)

Toda passagem de turno e registrada em um arquivo centralizado no projeto em `.context/handoff.md`. Esse arquivo e mantido no workspace e segue a estrutura padrao abaixo:

```markdown
# Session Handoff: [Nome do Projeto / Modulo]

## 1. Metadados da Sessao
* Data/Hora: YYYY-MM-DD HH:MM
* Branch Git: feature/... ou main
* Ultimo Commit: [hash ou mensagem]
* Responsavel: [Usuario / Assistente]

## 2. O que foi Concluido
* [x] Item 1 finalizado e verificado
* [x] Item 2 com testes passando

## 3. Estado Atual e Variaveis Criticas
* Arquivos modificados principais: `caminho/para/arquivo`
* Parametros de configuracao: pinagens, taxas de amostragem, limites eletricos ou regras ativas
* Decisoes tecnicas tomadas no turno

## 4. Bloqueios e Questoes Pendentes
* Duvidas de projeto aguardando validacao
* Testes que falharam ou dependencias externas pendentes

## 5. Proximo Passo Imediato
* Primeira acao concreta a ser executada no inicio do proximo turno
```

---

## 2. Regras de Ativacao

### Ao Iniciar uma Nova Sessao
1. Verificar se existe o arquivo `.context/handoff.md` no workspace.
2. Se existir, ler os itens 3 (Estado Atual) e 5 (Proximo Passo Imediato).
3. Reportar ao usuario em 2 a 3 linhas o estado encontrado e confirmar se prossegue com o proximo passo imediato.

### Ao Finalizar uma Sessao ou Marco
1. Executar `python scripts/handoff.py --generate` passando obrigatoriamente `--done` e `--next` (e opcionalmente `--blocker`, `--note`, `--repo`).
2. Nunca encerrar com placeholders padrao: validar com `python scripts/handoff.py --check` (deve retornar codigo 0).
3. Quando o diretorio atual nao for um repositorio Git, o script faz fallback automatico para `~/.gemini/config` para evitar `Branch Git: N/A`.

---

## 3. Script Auxiliar de Automacao

O script `scripts/handoff.py` automatiza geracao, leitura e validacao do handoff:

```bash
# Gerar handoff completo com dados reais da sessao:
python scripts/handoff.py --generate --done "Resumo da entrega" --next "Proxima acao concreta"

# Validar que nao restaram placeholders nem metadados N/A (obrigatorio no encerramento):
python scripts/handoff.py --check

# Ler rapidamente o resumo da sessao anterior:
python scripts/handoff.py --read
```
