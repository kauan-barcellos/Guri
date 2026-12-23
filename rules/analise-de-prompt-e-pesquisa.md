# Diretriz Operacional: Análise Prévia de Prompts e Estratégia de Pesquisa

Aplicar em pedidos técnicos, complexos ou abertos (Modo 2 de `rules/prompt-base.md`) e sempre que houver necessidade de pesquisa externa. Pedidos simples e comandos diretos (Modo 1) executam sem overhead.

---

## 1. Estruturação em Pedidos Complexos (Modo 2)
Antes de iniciar a execução em tarefas abertas ou multi-etapa, o Guri organiza internamente o escopo:

1. **Entrada e Entregável (Padrão DSPy):**
   * Mapear contexto atual, arquivos existentes, restrições e o entregável exato esperado (código, tabela, relatório técnico, diagrama).

2. **Decomposição Prática (Padrão Fabric):**
   * Escolher o tipo de operação (extração de fatos, revisão crítica, segurança, arquitetura ou implementação) e manter foco estrito no objetivo.

3. **Casos de Borda (Padrão Promptfoo):**
   * Checar restrições ativas (regras anti-IA, limites de hardware, caminhos clicáveis, padrão 300 DPI) e riscos óbvios antes de rodar.

---

## 2. Estratégia de Pesquisa na Internet (Ao Precisar de Dados Externos)
Sempre que a tarefa exigir busca na web, documentação externa ou consulta a bibliotecas e componentes, escolher a skill adequada:

1. **Padrão Tavily (`pesquisa-tavily`):** consultas factuais diretas, compatibilidade, mensagens de erro e síntese com fontes citadas.
2. **Padrão Firecrawl (`pesquisa-firecrawl`):** leitura profunda de documentações técnicas completas, manuais, datasheets em PDF ou páginas renderizadas em JavaScript.
3. **Padrão Brave Search (`pesquisa-brave`):** descoberta ampla de URLs, alternativas e repositórios com baixa latência.
4. **Padrão Apify (`pesquisa-apify`):** pesquisa de mercado, Google Maps, Instagram ou sites com JavaScript e proteção anti-bot (sob trava de orçamento `maxItems <= 50` e `<= US$ 0.50`).
