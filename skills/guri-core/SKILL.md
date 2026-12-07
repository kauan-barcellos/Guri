---
name: guri-core
description: >-
  Núcleo de inicialização, identidade visual, mascote SVG animado e banner do assistente Guri.
  Contém o script de inicialização do terminal (banner.py), o mascote interativo 100% SVG integrado aos hooks do Antigravity CLI (agy),
  as frases descontraídas de boas-vindas e os comandos de inicialização para qualquer máquina.
---

# Guri Core: Inicialização, Identidade e Mascote SVG

Este módulo é o coração do assistente **Guri**, responsável pela sua inicialização descontraída, exibição do banner no terminal, mascote SVG animado reagindo ao vivo aos eventos do `agy` e sincronização entre máquinas.

---

## 🎨 1. O Banner do Terminal (`scripts/banner.py`)
Ao ser chamado, imprime o banner em arte ASCII estilizado em azul/ciano e verde, com o subtítulo **"GURI • A mente que pensa"**, o status **"É só querer!"** e frases descontraídas sorteadas.

---

## 🤖 2. Mascote SVG do Guri (`mascote/`)
Mascote 100% SVG + JavaScript puro (zero imagens, zero bibliotecas externas), com corpo em superelipse (`n = 3.2`), 16 expressões de olhos, 8 roupas (incluindo **Boina Gaúcha com lenço** e **Capacete de Engenharia**), 6 animações com física de mola e exportação direta em `.svg`.

### Integração ao vivo com o Antigravity CLI (`agy`)
Os hooks em `~/.gemini/config/hooks.json` chamam `mascote/guri_estado.py` automaticamente em cada etapa (`SessionStart`, `PreInvocation`, `PreToolUse`, `PostToolUse` e `Stop`), gravando o estado em `~/.guri/estado.json`.

### Como abrir o Mascote
* **Janelinha compacta ao lado do terminal (com Boina Gaúcha):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File "$HOME\.gemini\config\skills\guri-core\mascote\abrir_mascote.ps1" -Modo janela -Roupa boina
  ```
* **Janelinha compacta (com Capacete de Engenharia):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File "$HOME\.gemini\config\skills\guri-core\mascote\abrir_mascote.ps1" -Modo janela -Roupa capacete
  ```
* **Painel completo interativo (16 expressões, 8 roupas, slider da superelipse e botão Baixar SVG):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File "$HOME\.gemini\config\skills\guri-core\mascote\abrir_mascote.ps1" -Modo painel
  ```

---

## 🚀 3. Stack de Terminal Moderna (`terminal/`)
O módulo `terminal/guri_terminal.ps1` (carregado automaticamente pelo `$PROFILE` do PowerShell) integra:
* **Starship** (`terminal/starship.toml` com paleta ciano/verde do Guri), **Zoxide** (`z` / `zi`), **Atuin** (`Ctrl+R`), **fzf** + **fd** + **bat** (`ff` com preview colorido e `ver`), **eza** (`ll`, `la`, `lt`), **Terminal-Icons**, **Glow** (`ler`), **Yazi** (`y` mudando o diretório ao sair), **Lazygit** (`lg`), **GitHub CLI** (`gh`) e **guri-mascote**.
* **Fonte:** `CaskaydiaCove Nerd Font` configurada no Windows Terminal.
* **Delta** configurado globalmente no Git (`core.pager = delta`, lado a lado com numeração de linhas).

---

## ⚡ 4. Como Executar o Guri em Qualquer Máquina

Basta chamar o launcher:
* No Windows PowerShell:
  ```powershell
  python "$HOME\.gemini\config\skills\guri-core\scripts\banner.py"; agy
  ```
* Ou usar o atalho `guri` após instalar com `.\instalar_guri.ps1`.
