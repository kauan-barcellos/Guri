---
name: agent-memory
description: >-
  Padrão de memória persistente de projeto em arquivo vivo (PROJECT_MEMORY.md).
  Use em projetos de hardware/PCB para registrar pinouts, componentes LCSC validados e lições de ERC/DRC sem misturar com o cofre global (segundo-cerebro) nem ADRs formais (hardware-adr).
---

# Agent Memory Architecture (Estado de Projeto)

Fronteira única de memória do Guri:
* **Cofre global entre projetos:** `segundo-cerebro` (`$env:USERPROFILE\Segundo_Cerebro\Memoria\`).
* **Decisão formal de topologia/arquitetura de hardware:** `hardware-adr` (`.agents/adr/ADR-xxx.md`).
* **Estado vivo do projeto de PCB/hardware atual:** esta skill (`<projeto>/PROJECT_MEMORY.md`).

## 1. Camadas de Memória
1. **Trabalho (curto prazo):** contexto da conversa ativa e saídas de ferramentas.
2. **Semântica (longo prazo):** regras globais em `AGENTS.md` e `rules/`.
3. **Episódica do projeto:** arquivo `<projeto>/PROJECT_MEMORY.md` com MCU escolhido, pinos ocupados, códigos LCSC validados e lições de DRC/ERC.

## 2. Protocolo
1. **Ao iniciar a sessão:** ler `<projeto>/PROJECT_MEMORY.md` se existir.
2. **Ao concluir um bloco funcional:** atualizar tabela de pinos e componentes.
3. **Ao corrigir erro de DRC/ERC:** anotar causa raiz e solução em Lições Aprendidas.
