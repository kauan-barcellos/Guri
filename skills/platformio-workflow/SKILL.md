---
name: platformio-workflow
description: >-
  Fluxo de trabalho de firmware com PlatformIO para ESP32, STM32 e Arduino.
  Use para configurar platformio.ini multi-alvo, rodar testes unitários com Unity (nativos ou na placa), compilar e inspecionar tamanho de memória.
---

# PlatformIO Multi-Target Workflow & Unity Testing

Mantenha a lógica de negócio desacoplada da HAL para compilar múltiplos alvos e rodar testes nativos sem hardware.

## 1. Estrutura `platformio.ini` (sem versões travadas antigas)
* Use seção `[common]` com flags base (`-Os -Wall -Wextra -fno-exceptions -fno-rtti`) e `lib_deps` compartilhados.
* **Evite travar versões antigas de plataforma:** consulte a versão atual instalada (`pio pkg search`) antes de fixar `platform = espressif32`, `ststm32` ou `atmelavr`.
* Defina um ambiente `[env:native]` (`platform = native`, `test_framework = unity`, `-std=c++17 -D UNIT_TEST`) para validar parsers, CRC, ring buffers e FSM no PC.
* Para ESP32, inclua `monitor_filters = esp32_exception_decoder, time, colorize`; para STM32, `upload_protocol = stlink` e `debug_tool = stlink`.

## 2. Testes com Unity
* **Nativos (PC):** `pio test -e native` (rápido, sem placa conectada).
* **On-target (placa):** `pio test -e <env>` (valida ADC, PWM e interrupções no hardware real).
* Organize cada suíte em `test/test_<modulo>/test_main.cpp` com `setUp`, `tearDown`, `UNITY_BEGIN()` e `return UNITY_END()`.

## 3. Comandos CLI
```powershell
pio run -e <env>                 # compilar
pio run -t upload -e <env>       # gravar
pio device monitor -e <env>      # monitor serial
pio test -e native               # testes unitários no host
pio run -t size -e <env>         # inspeção de Flash/RAM
pio check                        # análise estática
pio run -t clean                 # limpar build
```
