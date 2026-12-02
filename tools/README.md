**[Guri](../README.md)** > **Tools**

# Ferramentas Locais de Bancada (`tools/`)

Scripts utilitários em Python integrados ao ecossistema do Guri para automação de documentos e modelagem CAD.

---

## Inventário de Ferramentas

| Ferramenta | Arquivo | Finalidade |
| :--- | :--- | :--- |
| **Cliente Google Docs / Drive** | [gdocs.py](gdocs.py) | Leitura, criação e edição de documentos via Google Docs API v1 e Drive API v3 (OAuth 2.0 Desktop ou Conta de Serviço em `%USERPROFILE%\.gemini\gdocs\`). |
| **Orquestrador FreeCAD 3D** | [guri_cad.py](guri_cad.py) | Cliente RPC (porta 9875) para modelagem passo a passo ao vivo na GUI do FreeCAD, com fallback automático para compilação headless via `FreeCADCmd.exe`. |
| **Roteador de Skills Externas** | [skill_router.py](skill_router.py) | Indexador e buscador SQLite FTS5 por área/função sobre `~/.agents/skills_vault` (`--rebuild`, `--areas`, `--area <x> --query <y> --top 3`). |

---

## Utilitários na Raiz do Repositório

| Atalho | Arquivo | Finalidade |
| :--- | :--- | :--- |
| **Otimizador de Tokens** | [opt.bat](../opt.bat) | Wrapper para `skills/token-optimization/scripts/token_optimizer` (`repo_map`, `log_filter`, `json_pruner`, `text_compressor`, `fact_cache`). |
| **Sincronização Git** | [sync.bat](../sync.bat) | Adiciona alterações, faz commit e envia o cérebro do Guri para `origin main`. |
| **Instalador Universal** | [instalar_guri.ps1](../instalar_guri.ps1) | Configura uma nova máquina Windows com o repositório, atalhos de terminal e integração FreeCAD MCP. |
