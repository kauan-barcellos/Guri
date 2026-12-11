<p align="center">
  <img src="assets/guri_banner.jpg" alt="Guri Terminal Banner" width="100%">
</p>

<div align="center">

[![Status](https://img.shields.io/badge/Status-%C3%89%20s%C3%B3%20querer!-00C853?style=for-the-badge)](https://github.com/kauan-barcellos/Guri)
[![Language](https://img.shields.io/badge/Idioma-pt--BR-blue?style=for-the-badge)](https://github.com/kauan-barcellos/Guri)
[![Antigravity](https://img.shields.io/badge/Powered%20By-Antigravity%20CLI-blueviolet?style=for-the-badge)](https://antigravity.google)
[![Subagents](https://img.shields.io/badge/Subagentes-85%20Especialistas-orange?style=for-the-badge)](agents/README.md)
[![Skills](https://img.shields.io/badge/Skills-44%20Core%20%2B%2047%20Modulos-success?style=for-the-badge)](skills/README.md)
[![KiCad](https://img.shields.io/badge/CAD-KiCad%2010.0-314CB6?style=for-the-badge&logo=kicad&logoColor=white)](https://kicad.org)
[![Embedded](https://img.shields.io/badge/Firmware-ESP32%20%7C%20STM32%20%7C%20Arduino-00979D?style=for-the-badge)](skills/README.md#firmware-e-sistemas-embarcados-esp32-stm32-e-arduino)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)

</div>

---

# Guri: Assistente Pessoal e Engenheiro de Bancada

O **Guri** é a inteligência central e parceiro operacional para desenvolvimento de hardware (KiCad 10 + JLCPCB), desenvolvimento de firmware para microcontroladores (ESP32, STM32 e Arduino em C/C++), ensaios físicos e aquisição de dados (LabJack T7, HBM Catman), engenharia de software de alta performance, conformidade jurídica (LGPD) e automação de bancada.

---

## 🏛️ Arquitetura do Sistema

```text
┌────────────────────────────────────────────────────────────────────────┐
│                              GURI CORE                                 │
│          Tom de Voz Autêntico • Regras Anti-IA • Engenharia Direta     │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         ▼                         ▼                         ▼
┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
│  ORQUESTRADOR    │      │  CATÁLOGO JIT    │      │ SUÍTE DE TOKENS  │
│  DINÂMICO JIT    │      │  85 SUBAGENTES   │      │   5 FRENTES      │
│  Triagem 3 Níveis│      │  Sob Demanda     │      │ AST/RTK/Headroom │
└──────────────────┘      └──────────────────┘      └──────────────────┘
```

---

## ⚡ Orquestração Dinâmica Just-in-Time (JIT)

O sistema opera com uma régua de complexidade estrita para evitar poluição de contexto e consumo desnecessário de tokens:

* **Nível 1 (Baixa Complexidade):** Respostas rápidas e ajustes pontuais resolvidos imediatamente sem disparar subagentes.
* **Nível 2 (Média Complexidade):** Implementações estruturadas seguindo as [Skills Locais](skills/README.md) (`python-testing`, `git-workflow`, `search-first`).
* **Nível 3 (Alta Complexidade):** Ativação isolada e temporária de especialistas do catálogo em segundo plano via `subagent-orchestrator-jit`.

Consulte o [Catálogo Completo de Subagentes](agents/README.md) para ver todos os 85 especialistas disponíveis.

---

## 🔌 Firmware e Microcontroladores (ESP32, STM32 e Arduino em C/C++)

O Guri incorpora conhecimento formal e padrões de engenharia para desenvolvimento de firmware de alta confiabilidade:

* **Segurança de Memória (Zero Heap):** Proibição de `malloc()` e `free()` no loop principal, adoção de contêineres estáticos via ETL (Embedded Template Library) e filas circulares (Ring Buffers).
* **Multi-Alvo com PlatformIO:** Configuração unificada de compilação em `platformio.ini` para ESP32, STM32 e Arduino com flags estritas do GCC (`-Os -Wall -Wextra -fno-exceptions`).
* **Testes Unitários com Unity:** Execução de testes no computador de desenvolvimento (ambiente `native`) para lógica pura e na placa física via serial/SWD.
* **Especialistas por Plataforma:**
  - **ESP32:** Gestão de tarefas FreeRTOS dual-core (`xTaskCreatePinnedToCore`), NimBLE para economia de RAM, instruções SIMD com `esp-dsp` e respeito aos strapping pins.
  - **STM32:** Transferências contínuas via DMA (ADC, UART, SPI), hierarquia NVIC, configuração de clocks (HSE/PLL) e gravação SWD.
  - **Arduino (AVR/SAMD):** Preservação rigorosa de SRAM, literais na Flash via macro `F()` e `PROGMEM`, `ArduinoJson v7` em stack e multitarefa cooperativa sem bloqueio com `TaskScheduler`.

---

## 🚀 Suíte de Otimização de Tokens em 5 Frentes

Construída em Python nativo sem dependências externas, economiza de 40% a 100% de tokens em todas as entradas:

1. **AST Repo-Map (`repo_map.py`):** Extração sintática de assinaturas de código sem corpos de função (-85%).
2. **Log Filter (`log_filter.py`):** Sanitização e descarte de ruído em saídas de testes e compilação (-70%).
3. **JSON Pruner (`json_pruner.py`):** Poda de nulos e tabularização de dados de MCP (-75%).
4. **Text Compressor (`text_compressor.py`):** Poda semântica de clichês e redundâncias textuais (-50%).
5. **Fact Cache (`fact_cache.py`):** Cache relacional SQLite de especificações fixas (100% - Zero Token).

### Atalhos Rápidos no Terminal:
* `opt.bat --path <pasta>`: Gera Repo-Map comprimido.
* `opt.bat --log <arquivo.log>`: Filtra saídas de erro e testes.
* `opt.bat --cache-get <namespace> <chave>`: Consulta regras em cache com 100% de economia.
* `sync.bat [mensagem]`: Commita e sincroniza automaticamente com o repositório remoto.

---
---

## 🛠️ Bancada 3D (FreeCAD MCP), Ferramentas e Plugins

* **Modelagem Paramétrica FreeCAD:** Construção passo a passo em `PartDesign` conectada via servidor MCP (`mcp_config.json`, porta 9875) ou via orquestrador [tools/guri_cad.py](tools/guri_cad.py), mantendo arquivos nativos `.FCStd` e pranchas TechDraw.
* **Ferramentas Locais ([tools/README.md](tools/README.md)):**
  - `tools/gdocs.py`: cliente CLI para leitura e edição no Google Docs/Drive.
  - `tools/guri_cad.py`: cliente RPC e fallback headless (`FreeCADCmd.exe`) para FreeCAD.
  - `tools/skill_router.py`: roteador SQLite FTS5 por área/função para consultar sob demanda o acervo externo de 1.700+ skills (`~/.agents/skills_vault`).
* **Diretrizes Globais ([rules/README.md](rules/README.md)):** Ponto de entrada ativo em [AGENTS.md](AGENTS.md), consolidando tom de voz, regras anti-IA, estratégia de pesquisa, padrões de hardware/CAD e rotina de encerramento.
* **Plugins Ativos (`plugins/`):** `google-antigravity-sdk`, `python_refactoring` e o plugin interno `swarm` em `config.json` (os plugins de ciência permanecem instalados porém desabilitados para economizar contexto).

---

## 💻 Instalação Automática em Qualquer Máquina

Para implantar o Guri em um novo computador com Windows, configurando todo o cérebro central, os 85 subagentes, 91 skills modulares e os atalhos de terminal:

### Instalação Direta via Web (PowerShell)
Abra o PowerShell na máquina nova e execute o comando abaixo (sem necessidade de clonar manualmente):

```powershell
irm https://raw.githubusercontent.com/kauan-barcellos/Guri/main/instalar_guri.ps1 | iex
```

### Instalação Local (Repositório já clonado)
Caso já tenha clonado este repositório, basta executar na raiz do projeto:

```powershell
.\instalar_guri.ps1
```

### O que o instalador automatiza:
1. **Validação de ambiente:** Checa instalações ativas de Git e Python (sugerindo comandos via `winget` se faltar algo).
2. **Cérebro central:** Conecta `$HOME\.gemini\config` ao repositório remoto, sincronizando todo o catálogo em segundo plano.
3. **Identidade local:** Mantém o nome único do dispositivo em `config.json` e protege o arquivo contra conflitos em sincronizações futuras.
4. **Comandos globais:** Instala os wrappers `guri` e `opt` no PATH e injeta as funções de terminal no `$PROFILE`.
5. **Bancada 3D e FreeCAD MCP:** Detecta o FreeCAD, adiciona ao PATH, instala o addon `FreeCADMCP`, ativa o auto-start do servidor RPC (porta 9875) e registra o servidor no `mcp_config.json` para modelagem ao vivo passo a passo.
6. **Verificação imediata:** Executa o banner do Guri e valida os componentes.
