---
name: guri-core
description: >-
  Núcleo de inicialização, identidade visual, banner e stack de terminal do assistente Guri.
  Contém o script de inicialização do terminal (banner.py), a stack CLI moderna (terminal/),
  as frases descontraídas de boas-vindas e os comandos de inicialização para qualquer máquina.
---

# Guri Core: Inicialização, Identidade e Terminal

Este módulo é o coração do assistente **Guri**, responsável pela sua inicialização descontraída, exibição do banner no terminal, stack CLI moderna e sincronização entre máquinas.

---

## 🎨 1. O Banner do Terminal (`scripts/banner.py`)
Ao ser chamado, imprime o banner oficial gaúcho + engenharia embarcada em Truecolor 24-bit com half-blocks Unicode (144 colunas, centro cartunesco: chapéu, `GURI` tricolor e lenço vermelho; laterais nítidas com GPIO/Timers baremetal, PWM 120 kHz, filtro RC, PLC Status, gráfico PID com Setpoint e Osciloscópio senoidal) seguido da saudação `"Buenas, guri!"`.
* **Regeneração a partir de imagem:** `python scripts/generate_banner_from_image.py` (lê `assets/guri_banner.jpg` por padrão e regenera `scripts/banner.py`).
* **Atualização do README raiz:** `scripts/update_banner_readme.ps1` copia o banner para `assets/guri_banner.jpg` e substitui o banner antigo no `README.md` raiz.

---

## 🚀 2. Stack de Terminal Moderna (`terminal/`)
O módulo `terminal/guri_terminal.ps1` (carregado automaticamente pelo `$PROFILE` do PowerShell) integra:
* **Starship** (`terminal/starship.toml` com paleta ciano/verde do Guri, desativado automaticamente em `TERM=dumb`), **Zoxide** (`z` / `zi`), **Atuin** (`Ctrl+R`), **fzf** + **fd** + **bat** (`ff` com preview colorido e `ver`), **eza** (`ll`, `la`, `lt`), **Terminal-Icons**, **Glow** (`ler`), **Gum** (prompts e cards no shell), **Yazi** (`y` mudando o diretório ao sair), **Lazygit** (`lg`) e **GitHub CLI** (`gh`).
* **TUIs e Visual Python:** `rich`, `textual`, `plotext` e `textual-plotext`.
* **Atalhos do Guri:** `guri-hoje` (`--fetch`, `--no-osis`, `--json`) para o Painel Matinal e `guri-horas` (`--list`, `--tui`, `--weekly`, `--report`) para o gestor de horas e OSIs.
* **Fonte:** `CaskaydiaCove Nerd Font` configurada no Windows Terminal.
* **Delta** configurado globalmente no Git (`core.pager = delta`, lado a lado com numeração de linhas).

---

## ⚡ 3. Rotina de Inicialização (`scripts/boot.py`) e Execução

Ao rodar o comando `guri` (`guri.bat` ou `guri.ps1`), o script `scripts/boot.py` executa automaticamente antes de abrir o `agy`:
1. Exibe o banner (`banner.py`).
2. Sincroniza `$HOME\.gemini\config` com `origin/main` via `git pull --ff-only` (timeout de 5s para não travar offline).
3. Inspeciona o workspace atual (branch Git e arquivos pendentes).
4. Lê `.context/handoff.md` (se existir) e exibe bloqueios e próximo passo imediato.
5. Consulta o resumo de Horas & OSIs (via `morning_panel.py`, em paralelo e com timeout de 3s para não travar offline), exibindo barra semanal, pendências do mês e atividade com maior saldo direto no card de inicialização (`--no-osis` para pular).

Execução manual no Windows PowerShell:
```powershell
python "$HOME\.gemini\config\skills\guri-core\scripts\boot.py"; agy
```
Ou usar direto o atalho `guri` no terminal.
