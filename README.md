<p align="center">
  <img src="assets/guri_banner.jpg" alt="Guri Terminal Banner" width="100%">
</p>

<div align="center">

# Guri: Assistente Pessoal e Engenheiro de Bancada

**Buenas, guri!** Inteligência central e parceiro operacional para desenvolvimento de hardware (**KiCad 10 + JLCPCB**), firmware para microcontroladores (**ESP32, STM32 e Arduino em C/C++**), ensaios físicos e aquisição de dados (**LabJack T7, HBM Catman**), engenharia de software de alta performance, conformidade jurídica (**LGPD**) e automação de bancada.

[![Status](https://img.shields.io/badge/Status-%C3%89%20s%C3%B3%20querer!-00C853?style=for-the-badge)](https://github.com/kauan-barcellos/Guri)
[![Language](https://img.shields.io/badge/Idioma-pt--BR-blue?style=for-the-badge)](https://github.com/kauan-barcellos/Guri)
[![Antigravity](https://img.shields.io/badge/Powered%20By-Antigravity%20CLI-blueviolet?style=for-the-badge)](https://antigravity.google)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)

[![Subagents](https://img.shields.io/badge/Subagentes-85%20Especialistas-orange?style=for-the-badge)](agents/README.md)
[![Skills](https://img.shields.io/badge/Skills-49%20Core%20%2B%2047%20Modulos-success?style=for-the-badge)](skills/README.md)
[![KiCad](https://img.shields.io/badge/CAD-KiCad%2010.0-314CB6?style=for-the-badge&logo=kicad&logoColor=white)](https://kicad.org)
[![Embedded](https://img.shields.io/badge/Firmware-ESP32%20%7C%20STM32%20%7C%20Arduino-00979D?style=for-the-badge)](skills/README.md#firmware-e-sistemas-embarcados-esp32-stm32-e-arduino)

<p>
  <a href="#-arquitetura-do-sistema">Arquitetura</a> •
  <a href="#-terminal-tema-e-painel-matinal">Terminal &amp; Boot</a> •
  <a href="#-orquestração-dinâmica-just-in-time-jit">Orquestração JIT</a> •
  <a href="#-firmware-e-microcontroladores">Firmware</a> •
  <a href="#-suíte-de-otimização-de-tokens">Otimização de Tokens</a> •
  <a href="#-bancada-3d-ferramentas-e-plugins">Bancada 3D &amp; Tools</a> •
  <a href="#-instalação-automática">Instalação</a>
</p>

</div>

---

## 🏛️ Arquitetura do Sistema

```text
┌────────────────────────────────────────────────────────────────────────────┐
│                                 GURI CORE                                  │
│           Tom de Voz Autêntico • Regras Anti-IA • Engenharia Direta        │
└─────────────────────────────────────┬──────────────────────────────────────┘
                                      │
          ┌───────────────────────────┼───────────────────────────┐
          ▼                           ▼                           ▼
┌───────────────────┐       ┌───────────────────┐       ┌───────────────────┐
│   ORQUESTRADOR    │       │   CATÁLOGO JIT    │       │  SUÍTE DE TOKENS  │
│   DINÂMICO JIT    │       │  85 SUBAGENTES    │       │     5 FRENTES     │
│  Triagem 3 Níveis │       │    Sob Demanda    │       │ AST/RTK/Headroom  │
└───────────────────┘       └───────────────────┘       └───────────────────┘
```

---

## 🎨 Terminal, Tema e Painel Matinal

A abertura via comando `guri` exibe o **banner oficial Truecolor 24-bit (144 colunas)** com identidade gaúcha + engenharia embarcada (GPIO/Timers baremetal, PWM 120 kHz, filtro RC, PLC Status, gráfico PID e osciloscópio senoidal), seguido do card **Rotina de Inicialização** em `Rich` (borda dupla e marcador tricolor RS) executando sync Git, workspace, `handoff.md` e resumo de **Horas & OSIs** em paralelo:

```text
╔═ ●●● ROTINA DE INICIALIZAÇÃO ════════════════════════════════════════════════════╗
║ ● Cérebro     Alinhado com origin/main (100%)                                    ║
║ ● Workspace   C:\Projetos_PCB\SPG-2026 (main | limpo)                            ║
║ ──────────────────────────────────────────────────────────────────────────────── ║
║ ● Handoff     Último registro (2026-12-11 14:27)                                 ║
║               → Próximo:  [ ] Validar ensaio de bancada                          ║
║ ──────────────────────────────────────────────────────────────────────────────── ║
║ ● OSIs        ███████░░░░░ 25.5/42.5h (60%)  |  Hoje: em aberto                  ║
║               ✓ Mês em dia (sem pendências anteriores)                           ║
╚══════════════════════════════════════════════════ Sex, 11/12 • 14:30  •  210 ms ═╝
```

### Atalhos Principais no PowerShell

| Comando | Função |
| :--- | :--- |
| `guri` | Executa banner oficial + rotina de inicialização (`boot.py`) e abre o Antigravity CLI (`agy`). |
| `guri-hoje` | Abre o **Painel Matinal** completo (`--fetch`, `--no-osis`, `--json`) com ambiente, handoff e tabela de OSIs. |
| `guri-horas` | Gestor e auditor de horas e OSIs na intranet (`--list`, `--tui`, `--weekly`, `--report`). |
| `guri-validar` | Executa `validate_repo.py` para checar sintaxe Python, `SKILL.md`, higiene e limite de `AGENTS.md`. |
| `guri-qet` / `guri-drawio` | Automação e auditoria de diagramas elétricos QElectroTech (`.qet`) e Draw.io (`.drawio`). |
| `opt.bat` / `sync.bat` | Suíte de otimização de tokens e sincronização Git limpa com `origin/main`. |

---

## ⚡ Orquestração Dinâmica Just-in-Time (JIT)

O sistema opera com uma régua de complexidade estrita para evitar poluição de contexto e consumo desnecessário de tokens:

| Nível | Escopo | Execução |
| :--- | :--- | :--- |
| **Nível 1** | Baixa complexidade | Respostas rápidas e ajustes pontuais resolvidos imediatamente sem disparar subagentes. |
| **Nível 2** | Média complexidade | Implementações estruturadas seguindo as [Skills Locais](skills/README.md) (`python-testing`, `git-workflow`, `search-first`). |
| **Nível 3** | Alta complexidade | Ativação isolada e temporária de especialistas do catálogo em segundo plano via `subagent-orchestrator-jit`. |

Consulte o [Catálogo Completo de Subagentes](agents/README.md) para ver todos os **85 especialistas** disponíveis.

---

## 🔌 Firmware e Microcontroladores

Padrões formais de engenharia para firmware embarcado de alta confiabilidade em C/C++:

* **Segurança de Memória (Zero Heap):** proibição de `malloc()` e `free()` no loop principal, adoção de contêineres estáticos via ETL (*Embedded Template Library*) e filas circulares (*Ring Buffers*).
* **Multi-Alvo com PlatformIO:** compilação unificada em `platformio.ini` para ESP32, STM32 e Arduino com flags estritas do GCC (`-Os -Wall -Wextra -fno-exceptions`).
* **Testes Unitários com Unity:** testes no computador de desenvolvimento (ambiente `native`) para lógica pura e na placa física via serial/SWD.

| Plataforma | Especialidades Integradas |
| :--- | :--- |
| **ESP32** | Gestão de tarefas FreeRTOS dual-core (`xTaskCreatePinnedToCore`), NimBLE para economia de RAM, instruções SIMD com `esp-dsp` e respeito aos strapping pins. |
| **STM32** | Transferências contínuas via DMA (ADC, UART, SPI), hierarquia NVIC, configuração de clocks (HSE/PLL) e gravação SWD. |
| **Arduino (AVR/SAMD)** | Preservação rigorosa de SRAM, literais na Flash via macro `F()` e `PROGMEM`, `ArduinoJson v7` em stack e multitarefa cooperativa sem bloqueio com `TaskScheduler`. |

---

## 🚀 Suíte de Otimização de Tokens

Construída em Python nativo sem dependências externas, economiza de **40% a 100%** de tokens em todas as entradas:

| # | Módulo | Função | Economia |
| :---: | :--- | :--- | :--- |
| 1 | **AST Repo-Map** (`repo_map.py`) | Extração sintática de assinaturas de código sem corpos de função | `█████░` **-85%** |
| 2 | **Log Filter** (`log_filter.py`) | Sanitização e descarte de ruído em saídas de testes e compilação | `████░░` **-70%** |
| 3 | **JSON Pruner** (`json_pruner.py`) | Poda de nulos e tabularização de dados de MCP | `████▌░` **-75%** |
| 4 | **Text Compressor** (`text_compressor.py`) | Poda semântica de clichês e redundâncias textuais | `███░░░` **-50%** |
| 5 | **Fact Cache** (`fact_cache.py`) | Cache relacional SQLite de especificações fixas | `██████` **100% (Zero Token)** |

```powershell
# Atalhos rapidos no terminal
opt.bat --path <pasta>                    # Gera Repo-Map comprimido
opt.bat --log <arquivo.log>               # Filtra saidas de erro e testes
opt.bat --cache-get <namespace> <chave>   # Consulta regras em cache (100% de economia)
sync.bat [mensagem]                       # Commita e sincroniza com o repositorio remoto
```

---

## 🛠️ Bancada 3D, Ferramentas e Plugins

| Recurso | Descrição |
| :--- | :--- |
| **FreeCAD MCP (Bancada 3D)** | Modelagem paramétrica passo a passo em `PartDesign` conectada via servidor MCP (`mcp_config.json`, gerado a partir de `mcp_config.example.json`, porta `9875`) ou via [tools/guri_cad.py](tools/guri_cad.py), mantendo arquivos nativos `.FCStd` e pranchas TechDraw. |
| **[tools/gdocs.py](tools/README.md)** | Cliente CLI para leitura e edição de documentos no Google Docs/Drive. |
| **[tools/guri_cad.py](tools/README.md)** | Cliente RPC e fallback headless (`FreeCADCmd.exe`) para FreeCAD. |
| **[tools/skill_router.py](tools/README.md)** | Roteador SQLite FTS5 por área/função para consultar sob demanda o acervo externo de 1.700+ skills (`~/.agents/skills_vault`). |
| **[AGENTS.md](AGENTS.md) & [rules/](rules/README.md)** | Fonte única de verdade para tom de voz, regras anti-IA, estratégia de pesquisa, padrões de hardware/CAD e rotina de encerramento. |
| **Plugins Ativos (`plugins/`)** | `google-antigravity-sdk`, `python_refactoring` e o plugin interno `swarm` em `config.json` (plugins de ciência instalados e desabilitados para economizar contexto). |

---

## 💻 Instalação Automática

Implanta o cérebro central, os **85 subagentes**, as **96 skills modulares** (49 core + 47 módulos) e todos os atalhos de terminal em qualquer máquina Windows:

### Instalação Direta via Web (PowerShell)

```powershell
irm https://raw.githubusercontent.com/kauan-barcellos/Guri/main/instalar_guri.ps1 | iex
```

### Instalação Local (repositório já clonado)

```powershell
.\instalar_guri.ps1
```

<details>
<summary><strong>O que o instalador automatiza (8 etapas)</strong></summary>

1. **Dependências essenciais:** valida Git, Python funcional (sem cair no stub da Microsoft Store) e instala automaticamente o Antigravity CLI (`agy`) se ainda não estiver presente.
2. **Cérebro central e Git:** registra `safe.directory` no Git global (evitando `dubious ownership`), conecta `$HOME\.gemini\config` à branch `main`, ativa `core.hooksPath` e protege o hostname local em `config.json`.
3. **Comandos globais:** instala os wrappers `guri` e `opt` no PATH do usuário.
4. **Perfil do PowerShell:** injeta as funções `guri` e `guri-salvar` e integra `guri_terminal.ps1` (Starship, Zoxide, fzf e atalhos `guri-*`) no `$PROFILE`.
5. **Stack Python, CLI moderna e Delta:** instala/atualiza bibliotecas TUI (`rich`, `textual`, `plotext`, `pyyaml`, `requests`, `dotenv`), as 13 ferramentas CLI via WinGet (`rg`, `fd`, `bat`, `eza`, `glow`, `gum`, `delta`, `gh`, `lazygit`, `starship`, `zoxide`, `fzf`, `uv`) e configura o `delta` como pager global do Git.
6. **Bancada 3D e FreeCAD MCP:** detecta o FreeCAD, adiciona ao PATH, instala o addon `FreeCADMCP`, ativa o auto-start do servidor RPC (porta `9875`) e registra o servidor no `mcp_config.json` local (template em `mcp_config.example.json`) com `uvx` dinâmico.
7. **Segundo Cérebro local:** inicializa `$HOME\Segundo_Cerebro` (ou `$env:SEGUNDO_CEREBRO_DIR`) com as 8 pastas padrão e arquivos-semente de `CLAUDE.md` e `Memoria/` sem sobrescrever notas existentes.
8. **Validação imediata:** executa o banner oficial e roda `validate_repo.py` para confirmar integridade do repositório.

</details>
