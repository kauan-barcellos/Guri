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
Ao ser chamado, imprime o banner em arte ASCII estilizado em azul/ciano e verde, com o subtítulo **"GURI • A mente que pensa"**, o status **"É só querer!"** e frases descontraídas sorteadas.

---

## 🚀 2. Stack de Terminal Moderna (`terminal/`)
O módulo `terminal/guri_terminal.ps1` (carregado automaticamente pelo `$PROFILE` do PowerShell) integra:
* **Starship** (`terminal/starship.toml` com paleta ciano/verde do Guri, desativado automaticamente em `TERM=dumb`), **Zoxide** (`z` / `zi`), **Atuin** (`Ctrl+R`), **fzf** + **fd** + **bat** (`ff` com preview colorido e `ver`), **eza** (`ll`, `la`, `lt`), **Terminal-Icons**, **Glow** (`ler`), **Gum** (prompts e cards no shell), **Yazi** (`y` mudando o diretório ao sair), **Lazygit** (`lg`) e **GitHub CLI** (`gh`).
* **TUIs e Visual Python:** `rich`, `textual`, `plotext` e `textual-plotext`.
* **Atalhos do Guri:** `guri-horas` (`--list`, `--tui`, `--weekly`, `--report`) para o gestor de horas e OSIs.
* **Fonte:** `CaskaydiaCove Nerd Font` configurada no Windows Terminal.
* **Delta** configurado globalmente no Git (`core.pager = delta`, lado a lado com numeração de linhas).

---

## ⚡ 3. Rotina de Inicialização (`scripts/boot.py`) e Execução

Ao rodar o comando `guri` (`guri.bat` ou `guri.ps1`), o script `scripts/boot.py` executa automaticamente antes de abrir o `agy`:
1. Exibe o banner (`banner.py`).
2. Sincroniza `$HOME\.gemini\config` com `origin/main` via `git pull --ff-only` (timeout de 5s para não travar offline).
3. Inspeciona o workspace atual (branch Git e arquivos pendentes).
4. Lê `.context/handoff.md` (se existir) e exibe bloqueios e próximo passo imediato.

Execução manual no Windows PowerShell:
```powershell
python "$HOME\.gemini\config\skills\guri-core\scripts\boot.py"; agy
```
Ou usar direto o atalho `guri` no terminal.
