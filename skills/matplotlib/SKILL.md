---
name: matplotlib
description: Biblioteca de gráficos estáticos de baixo nível em Python. Use quando precisar de controle fino sobre eixos, layouts multi-painel, anotações ou exportação PNG/PDF/SVG em 300 DPI para relatórios e artigos.
---

# Matplotlib (Padrões Rápidos)

Aplique a API orientada a objetos (`fig, ax = plt.subplots(...)`) e evite depender do estado global de `pyplot`.

## Padrões de Bancada
* **Exportação:** `fig.savefig("saida.png", dpi=300, bbox_inches="tight", facecolor="white")` (300 DPI para relatórios/impressão, 150 DPI para web, PDF/SVG para vetorial).
* **Layout:** prefira `constrained_layout=True` para evitar sobreposição de rótulos.
* **Colormaps:** use `viridis`/`cividis` (sequencial, daltonismo), `coolwarm`/`RdBu` (divergente) e `tab10` (categórico). Evite `jet`.
* **Performance e memória:** use `rasterized=True` em séries muito densas e feche figuras com `plt.close(fig)` em loops.
* **Ambiente:** instale conforme o gerenciador do projeto (`pip install matplotlib` ou `uv add matplotlib`). Widgets em Jupyter exigem `ipympl`.

## Scripts e Referências (Sob Demanda)
Consulte apenas o arquivo necessário:
* `scripts/plot_template.py`: template base de tipos comuns de gráfico.
* `scripts/style_configurator.py`: gerador de stylesheet customizado.
* `references/plot_types.md`: catálogo completo de tipos de gráfico.
* `references/styling_guide.md`: guia de cores, estilos e colormaps.
* `references/api_reference.md`: referência de classes e métodos.
* `references/common_issues.md`: diagnóstico de erros comuns (fontes, backends, DPI).
