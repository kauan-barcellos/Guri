---
name: drawio
description: >-
  Geracao programatica, auditoria, validacao e exportacao (PNG/SVG/PDF) de diagramas
  Draw.io (.drawio / mxfile XML). Use sempre que precisar criar ou analisar diagramas
  de blocos, arquiteturas de hardware/firmware, fluxogramas, topologias de bancada DAQ
  ou exportar arquivos .drawio via CLI local.
---

# Draw.io (diagrams.net): Geração, Auditoria e Exportação CLI

Esta skill padroniza a criação, validação, auditoria e exportação de diagramas `.drawio` usando o utilitário Python `scripts/drawio_tool.py` e o executável local instalado em `C:\Program Files\draw.io\draw.io.exe`.

---

## 1. Padrões de Engenharia para Diagramas `.drawio`
1. **XML Descomprimido (`mxfile` -> `diagram` -> `mxGraphModel`):** salvar sempre sem compressão base64/deflate para manter diff limpo no Git e edição direta por script.
2. **Grid de 10 px e Espaçamento:** alinhar coordenadas `(x, y)` e tamanhos `(w, h)` em múltiplos de 10 px, com folga mínima de 40 a 60 px entre blocos para evitar sobreposição de rótulos e setas.
3. **Arestas Ortogonais Limpas:** usar `edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;` como padrão.
4. **Paleta Semântica de Bancada (Presets em `drawio_tool.py`):**
   * `power`: alimentação, fontes, relés, potência (vermelho suave `#f8cecc` / `#b85450`)
   * `mcu`: microcontroladores, ESP32, STM32, CLP (azul `#dae8fc` / `#6c8ebf`)
   * `sensor`: sensores, células de carga, atuadores (verde `#d5e8d4` / `#82b366`)
   * `comm`: barramentos RS485, CAN, SPI, I2C, MUX, Ethernet (roxo `#e1d5e7` / `#9673a6`)
   * `daq`: aquisição LabJack, Catman, PC/software (amarelo `#fff2cc` / `#d6b656`)
   * `decision`: losango de decisão em fluxogramas (`rhombus`)
   * `neutral`: blocos genéricos ou anotações (`#f5f5f5` / `#666666`)

---

## 2. Comandos do Utilitário (`scripts/drawio_tool.py` / atalho `guri-drawio`)

```powershell
# 1. Gerar um diagrama .drawio a partir de especificacao JSON
guri-drawio gen "arquitetura.json" --out "arquitetura.drawio"

# 2. Auditar qualquer .drawio (suporta XML puro e comprimido deflate+base64)
guri-drawio audit "arquitetura.drawio"

# 3. Validar integridade estrutural (IDs duplicados, arestas quebradas, geometria)
guri-drawio validate "arquitetura.drawio"

# 4. Exportar para PNG (alta resolucao), SVG ou PDF via Draw.io Desktop CLI
guri-drawio export "arquitetura.drawio" --format png --scale 2
guri-drawio export "arquitetura.drawio" --format svg
guri-drawio export "arquitetura.drawio" --format pdf
```

---

## 3. Formato do JSON de Entrada (`gen`)

```json
{
  "title": "Arquitetura Bancada MAGPolvo",
  "direction": "LR",
  "nodes": [
    {"id": "psu", "label": "Fonte 24V DC", "preset": "power"},
    {"id": "mux", "label": "Placa MUX 16ch", "preset": "comm"},
    {"id": "daq", "label": "LabJack T7-PRO", "preset": "daq"},
    {"id": "pc",  "label": "PC Coleta (Python)", "preset": "mcu"}
  ],
  "edges": [
    {"from": "psu", "to": "mux", "label": "24V / GND"},
    {"from": "mux", "to": "daq", "label": "Sinal Analógico"},
    {"from": "daq", "to": "pc",  "label": "Ethernet / USB"}
  ]
}
```
*(Se `x`, `y`, `w`, `h` forem omitidos nos nós, o gerador calcula o layout automaticamente no grid de 10 px na direção `LR` ou `TB`.)*

---

## 4. Ecossistema e Referências Externas
* **`@drawio/mcp` (JGraph/draw.io):** servidor MCP oficial em Node.js para abrir e editar diagramas via XML, CSV ou Mermaid.
* **`XMCesari/drawpyo`:** biblioteca Python dedicada para geração programática avançada de `.drawio` (`pip install drawpyo`).
