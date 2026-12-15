# Decisoes Fora de Escopo (Out of Scope)

Registro de abordagens intencionalmente rejeitadas no repositorio Guri (`~/.gemini/config`) para evitar retrabalho ou reabertura de decisoes ja fechadas (inspirado em `mattpocock/skills/.out-of-scope/`).

---

## 1. Banco vetorial no Segundo Cerebro
* **Decisao:** NAO adotar embeddings/banco vetorial externo em `C:\Users\kauam.barcellos\Segundo_Cerebro`.
* **Motivo:** busca BM25 sobre Markdown puro e 100% local, deterministica, instantanea e sem dependencias pesadas.

## 2. Duplicar regras universais fora de `AGENTS.md`
* **Decisao:** NAO copiar regras gerais do `AGENTS.md` para multiplos arquivos em `rules/` ou `CLAUDE.md` paralelos.
* **Motivo:** evita drift entre arquivos e desperdicio de tokens no boot (`AGENTS.md` e a Fonte Unica de Verdade com teto <= 150 linhas).

## 3. Gerar `.pyc` durante validacao do repositorio
* **Decisao:** NAO usar `py_compile.compile` no `validate_repo.py`; usar `ast.parse`.
* **Motivo:** evita poluir o repo com `__pycache__` e permite rodar o validador mesmo em ambientes somente leitura.

## 4. Binarios pesados e modelos de IA gigantes no repo de configuracao
* **Decisao:** NAO versionar `.FCStd`, `.step`, `.stl`, videos, datasets ou pesos de modelos dentro de `~/.gemini/config`.
* **Motivo:** manter o sincronismo Git rapido e leve em maquinas com 8 GB de RAM / SSD limitado.
