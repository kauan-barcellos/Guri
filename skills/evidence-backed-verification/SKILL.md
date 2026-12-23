---
name: evidence-backed-verification
description: >-
  Protocolo de verificação empírica ("Deployed is not verified") para entregas de hardware (KiCad) e software/firmware.
  Use antes de declarar pronto qualquer bloco de circuito, layout, script ou módulo.
---

# Evidence-Backed Verification Protocol

Não declare conclusão sem comprovação objetiva e reproduzível. Escolha o bloco correspondente ao tipo de entrega.

## 1. Entregas de Hardware / PCB (KiCad)
1. **Elétrica (ERC):** `run_erc` com `0 erros` e `0 avisos`.
2. **Física e DFM (DRC):** `run_drc` com `0 violações`, `0 pads desconectados` e `0 áreas isoladas`.
3. **Visual (Previews):** rodar `generate_previews.py` e linkar os SVGs do projeto ativo (`<projeto>/docs/previews/pcb_top.svg`, `pcb_bottom.svg` e esquemático).

| Métrica | Valor Obtido | Status |
| :--- | :--- | :--- |
| Componentes ativos / passivos | N | Conforme BOM |
| Nets / airwires pendentes | 0 | 100% roteado |
| Folga DFM (< 0.15 mm) | 0 violações | JLCPCB OK |
| Furação e vias (>= 0.30 mm) | 0 erros de anel | OK |

## 2. Entregas de Software / Firmware / Scripts
1. **Execução / Build:** comando real rodado (ex.: `pytest`, `pio run`, `python script.py`, `validate_repo.py`) com código de saída `0`.
2. **Cobertura de borda:** ao menos o caso principal e um caso de erro/entrada inválida verificados.
3. **Escopo do diff:** `git diff --stat` confirmando que apenas os arquivos do pedido foram alterados (sem lixo temporário).
