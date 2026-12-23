---
name: kicad10-pcb-designer
description: >-
  Hub operacional de KiCad 10.0 via KiCad MCP Server para esquemáticos, roteamento, ERC/DRC e exportação JLCPCB.
  Use ao adicionar componentes, conectar pinos, rotear trilhas, resolver erros de ERC/DRC ou gerar pacote de fabricação.
---

# KiCad 10.0 & JLCPCB (Operação MCP)

Use as skills irmãs sob demanda para não duplicar regras:
* **Topologia e regras DFM (COTS vs discreto, ergonomia):** `kicad10-hardware-design`.
* **Ciclo de vida e custo JLCPCB/LCSC (513k peças offline):** `bom-lifecycle-auditor`.
* **Largura de trilha, folga 3W e retorno de terra:** `kicad-regime-classifier`.
* **Pinagem e strapping pins de MCU:** `embedded-pinout-planner`.

---

## 1. Eficiência no KiCad MCP
1. Consulte o schema da ferramenta em caso de dúvida antes de chamar; abra o projeto com `open_project(filename: "<projeto>/<nome>.kicad_pro")` e salve com `save_board(force: true)`.
2. **SWIG vs IPC (regra prática KiCad 10):** com os editores fechados (`swig`), rode `set_design_rules`, `create_netclass`, `sync_schematic_to_board`, `autoroute`, `add_schematic_text`, `batch_set_schematic_property_positions`, `refill_zones` e `save_board`. Não rode `sync_schematic_to_board` com o Editor de PCB aberto sem reverter/reabrir depois.
3. **Contorno da placa:** use `replace_board_outline` (ex.: `rounded_rectangle`) em vez de chamar `set_board_size` várias vezes, pois `set_board_size` acumula retângulos sobrepostos em `Edge.Cuts` e gera `invalid_outline`.
4. **Netclasses e paridade de nomes:** labels locais recebem prefixo `/` na netlist enquanto `global_label` e símbolos `power:*` não recebem; após `sync`, `autoroute` ou renomeio de redes, reconfira e persista as netclasses no `.kicad_pro`. Ao trocar símbolos com `replace_schematic_component`, revalide rotação e `mirror`.
5. Prefira chamadas em lote (`batch_add_components`, `batch_add_and_connect`, `batch_move_components`, `batch_set_schematic_property_positions`) para reduzir turnos.
6. Rode `run_erc` após mexer no esquemático e `run_drc(refillZones: true, schematicParity: true)` após mexer na placa; execute `refill_zones` + `save_board(force: true)` **antes** de exportar SVGs ou Gerbers.
7. Desacoplamento: capacitor de 100 nF a menos de 2.0 mm de cada VDD/VCC, em topologia *flow-through*.
8. Meta de entrega: `0` erros no ERC e `0` erros, `0` desconectados e `0` avisos cosméticos (`silk_overlap`, `silk_over_copper`, `track_dangling`, `net_conflict`, `extra_footprint`) no DRC.

## 2. Roteamento e FreeRouting
1. **Manual primeiro:** trilhas de alimentação grossas (0.5 mm a 1.0 mm), diodos TVS na entrada do conector, cristal com *guard ring* e pares diferenciais (USB/RS485).
2. **Autoroteamento:** apenas para barramentos secundários não críticos via `autoroute`.
3. **Pós-autoroteamento:** `refill_zones` e `run_drc` garantindo clearance mínimo de 0.15 mm.

## 3. Inspeção Visual
* Rode `python .agents/scripts/generate_previews.py` e forneça links para `<projeto>/docs/previews/pcb_top.svg`, `pcb_bottom.svg` e o SVG do esquemático gerado no projeto ativo.

## 4. Heurísticas de ERC
* **"Pin connected to other pins, but not driven":** inserir `power:PWR_FLAG` no nó de alimentação.
* **"Pin not connected":** usar `add_no_connect` em pinos intencionalmente livres.
* **"Different nets connected to the same pin":** separar ou renomear os rótulos em conflito.

## 5. Heurísticas de DRC
* **"Clearance violation" (< 0.15 mm):** deslocar segmento com `modify_trace` ou re-rotear em 45°.
* **"Unconnected items":** completar rota com `route_trace` ou rodar `refill_zones`.
* **"Courtyard overlap" (< 0.25 mm):** reposicionar com `move_component`.
* **"Annular width violation" (< 0.15 mm):** usar via padrão 0.60 mm / furo 0.30 mm.

## 6. Notas por Subcircuito
* **Reguladores (COTS primeiro conforme `kicad10-hardware-design`):** quando um conversor DC-DC discreto for inevitável, mantenha o loop `Cin -> SW -> L -> Cout` compacto em `F.Cu`, nó `SW` mínimo e `FB` curto longe do indutor. Para LDOs, cole `Cin`/`Cout` nos pinos com vias térmicas no GND.
* **Cristais (HSE/LSE):** até 5 mm do MCU, anel de guarda aterrado, sem trilhas de sinal por baixo.
* **ESD/TVS:** imediatamente na entrada do conector, *in-line flow-through* (sem stubs), mínimo 2 vias de GND.
* **Barramentos:** I2C com pull-ups (2.2k a 4.7k) junto ao mestre; SPI com folga 3W no SCK e série 22R a 33R; entradas digitais com RC + TVS.

## 7. Exportação JLCPCB
1. `refill_zones`, `save_board(force: true)` e `run_drc` com 0 violações.
2. Exportar para `fabrication/`: `export_gerbers` e `export_drill` (`gerbers/`), `export_bom` (`assembly/bom.csv`), `export_pos` (`assembly/positions.csv`), `export_sch_pdf` e `export_pcb_pdf` (`pdf/`).
