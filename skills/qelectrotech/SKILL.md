---
name: qelectrotech
description: >-
  Automacao, auditoria de diagramas eletricos (.qet) e geracao de simbolos customizados (.elmt)
  no QElectroTech (schema XML v0.100.0). Use sempre que trabalhar com diagramas eletricos de
  paineis, chicotes, listas de cabos ponto-a-ponto, BOM eletrica ou criacao de simbolos
  para equipamentos de bancada no QElectroTech.
---

# QElectroTech: Auditoria de Diagramas (.qet) e Gerador de Símbolos (.elmt)

Esta skill padroniza a automação de projetos do **QElectroTech** (instalação padrão em `C:\Program Files\QElectroTech`, com 8.597 símbolos oficiais e schema XML `0.100.0`) usando o utilitário Python `scripts/qet_tool.py`.

---

## 1. Estrutura dos Arquivos QET (Referência Rápida)
* **Projetos (`.qet`):** XML autocontido com `<project>` -> `<diagram>` (1 por fólio) contendo `<elements>`, `<conductors>` (`terminal1` -> `terminal2`) e `<collection>` (cópia embutida dos `.elmt` via `embed://`).
* **Símbolos (`.elmt` v0.100.0):** XML com `<definition version="0.100.0" type="element" link_type="simple" width=".." height=".." hotspot_x=".." hotspot_y="..">`, `<uuid>`, `<names>` (`pt`/`en`) e `<description>` contendo primitivas (`<rect>`, `<line>`, `<text>`), `<dynamic_text text_from="ElementInfo">` (TAG `label`) e `<terminal name=".." x=".." y=".." orientation="n|s|e|w"/>` alinhados no **grid de 10 px**.
* **Coleção do Usuário (Windows):** `%APPDATA%\qet\elements\` (onde símbolos customizados `.elmt` ficam disponíveis direto no painel esquerdo do QET).

---

## 2. Regras de Engenharia para QElectroTech
1. **Reaproveitar antes de desenhar:** sempre buscar na biblioteca local de 8.597 símbolos (`search-elmt`) antes de criar um `.elmt` novo.
2. **Grid de 10 px obrigatório:** todos os terminais e bordas de caixa em `.elmt` devem ficar em múltiplos de 10 px para encaixe limpo dos condutores no QET.
3. **Orientação dos terminais:** `w` (esquerda), `e` (direita), `n` (topo), `s` (base), apontando sempre para fora da caixa do componente.
4. **Não editar `.qet` com ele aberto:** fechar o arquivo no QElectroTech antes de aplicar alterações em lote no XML para evitar sobrescrita ao salvar.

---

## 3. Comandos do Utilitário (`scripts/qet_tool.py`)

```powershell
# 1. Auditar um diagrama .qet (folios, componentes/BOM, lista de cabos ponto-a-ponto e alertas)
python "$HOME\.gemini\config\skills\qelectrotech\scripts\qet_tool.py" audit "C:\caminho\diagrama.qet"

# 2. Auditar e exportar BOM + lista de cabos em CSV (pronto para Excel)
python "$HOME\.gemini\config\skills\qelectrotech\scripts\qet_tool.py" audit "C:\caminho\diagrama.qet" --csv "C:\caminho\saida"

# 3. Buscar simbolos oficiais na instalacao local (8.597 .elmt)
python "$HOME\.gemini\config\skills\qelectrotech\scripts\qet_tool.py" search-elmt "contactor" --top 15

# 4. Inspecionar terminais e coordenadas de um simbolo .elmt
python "$HOME\.gemini\config\skills\qelectrotech\scripts\qet_tool.py" inspect-elmt "C:\Program Files\QElectroTech\elements\10_electric\10_allpole\110_network_supplies\3f_n_pe_pravy.elmt"

# 5. Gerar um simbolo customizado .elmt (v0.100.0) a partir da lista de pinos
python "$HOME\.gemini\config\skills\qelectrotech\scripts\qet_tool.py" gen-elmt `
  --name "Placa MUX 16ch" `
  --out "$env:APPDATA\qet\elements\placa_mux_16ch.elmt" `
  --left "24V,GND,TX,RX,EN" `
  --right "CH0,CH1,CH2,CH3,COM"
```

---

## 4. Ecossistema e Referências Externas
* **`qet-mcp`:** servidor MCP nativo em desenvolvimento nas versões `v0.200+` do QElectroTech.
* **`raulroda/qet_tb_generator-plugin`:** gerador de réguas de bornes em Python (`pip install qet-tb-generator`).
* **`acolomb/qet_terminal_tables`:** gerador de tabelas HTML de bornes a partir do banco SQLite exportado pelo QET.
