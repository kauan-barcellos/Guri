**[Guri](../README.md)** > **Rules**

# Diretrizes Globais Permanentes (Rules)

> [!IMPORTANT]
> O ponto de entrada injetado automaticamente pelo Antigravity CLI em todas as sessões é o [AGENTS.md](../AGENTS.md) na raiz do repositório. Os arquivos nesta pasta (`rules/`) mantêm a especificação modular detalhada de cada diretriz e devem permanecer sincronizados com o `AGENTS.md`.

---

## Índice de Diretrizes

| Diretriz | Arquivo | Finalidade Operacional |
| :--- | :--- | :--- |
| **Ponto de Entrada Global (Ativo)** | [AGENTS.md](../AGENTS.md) | Consolida todas as regras abaixo no arquivo carregado automaticamente pelo Antigravity CLI. |
| **Identidade e Papel Geral** | [diretrizes-gerais.md](diretrizes-gerais.md) | Define o Guri como parceiro polivalente de bancada (hardware, FreeCAD, software, DAQ, jurídico e rotina). |
| **Tom de Voz e Regras Anti-IA** | [seu-tom-de-voz.md](seu-tom-de-voz.md) | Elimina travessões, clichês de IA, oposições correlativas e aberturas robóticas. Linguagem natural e direta. |
| **Análise Prévia de Prompts e Busca** | [analise-de-prompt-e-pesquisa.md](analise-de-prompt-e-pesquisa.md) | Protocolo de engenharia de prompt (DSPy, Fabric, Promptfoo) e seleção de busca externa (Tavily, Firecrawl, Brave). |
| **Escrita MCP Google e Office** | [mcp-escrita-google-office.md](mcp-escrita-google-office.md) | Diretrizes para criação e edição segura de documentos, planilhas e apresentações via servidores MCP (Google Workspace e Excel). |
| **Rotina de Inicialização** | [rotina-inicializacao.md](rotina-inicializacao.md) | Procedimento automático no comando `guri`: banner, sync do cérebro (`git pull --ff-only`), status do workspace e leitura de `.context/handoff.md`. |
| **Auto-Checkpoint por Marcos** | [rotina-checkpoint-marcos.md](rotina-checkpoint-marcos.md) | Salvamento automático sem aprovação prévia ao concluir marcos (commit/push do cérebro e atualização de `.context/handoff.md`). |
| **Rotina de Encerramento e Sync** | [rotina-sync-encerramento.md](rotina-sync-encerramento.md) | Procedimento de limpeza (`workspace-janitor`), passagem de turno (`session-handoff`) e sincronização remota. |

---

## Como as Regras Governam o Sistema
1. **Injeção Automática:** O arquivo [AGENTS.md](../AGENTS.md) é carregado em todas as sessões pelo Antigravity CLI. Sempre que alterar uma regra detalhada em `rules/`, reflita o resumo correspondente no `AGENTS.md`.
2. **Defesa do Usuário:** Nenhuma instrução genérica do modelo sobrepõe as restrições anti-IA, de segurança ou de engenharia definidas nestes arquivos.
