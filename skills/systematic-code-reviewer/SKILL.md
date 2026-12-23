---
name: systematic-code-reviewer
description: >-
  Revisor critico adversarial de codigo, scripts e configuracoes antes do commit.
  Use ao finalizar qualquer implementacao para auditar casos de borda, complexidade, vazamento de recursos e seguranca.
---

# Systematic & Adversarial Code Reviewer

Esta skill define o protocolo de auto-auditoria crítica que o agente deve aplicar sobre qualquer código, script ou diff gerado antes de submetê-lo ou apresentá-lo como concluído.

---

## 1. A Matriz de Revisao (Minimalismo + 5 Pilares)

Antes dos 5 pilares de risco, aplique o **Pilar 0 (Escada de 7 Degraus do `ponytail`)**: verifique se o codigo novo precisa existir, se ja existe no projeto, se `stdlib`/recurso nativo/dependencia instalada resolve, ou se pode ser reduzido sem cortar validacao, tratamento de erro ou seguranca.

Todo diff gerado deve ser inspecionado ativamente contra as categorias de vulnerabilidade e debito tecnico:

| Pilar | Foco de Inspecao | Sintomas Criticos a Corrigir |
| :--- | :--- | :--- |
| **0. Minimalismo (`ponytail`)** | Reuso e corte de excesso | Dependencia nova desnecessaria, wrapper de 1 uso, codigo morto, reimplementacao de `stdlib` ou de componente ja existente no projeto. |
| **1. Casos de Borda e Entradas** | Validacao de limites e tipos | Falta de verificacao de `None`/nulo, listas vazias, divisoes por zero, strings com caracteres especiais. |
| **2. Concorrencia e Processos** | Isolamento e travamentos | Processos sem `timeout`, locks sem context manager (`with`), variaveis compartilhadas nao thread-safe. |
| **3. Recursos do Sistema** | Ciclo de vida de I/O | Arquivos, sockets ou conexoes de banco de dados sem fechamento garantido no bloco `finally`. |
| **4. Complexidade e Design** | Principio da Responsabilidade Unica | Funcoes acumulando multiplas responsabilidades (*god functions*), aninhamento de `if/else` superior a 4 niveis (alinhado com `ponytail`). |
| **5. Seguranca e Robustez** | Superficie de ataque | Execucao de shell sem escape seguro, injecao de comandos, caminhos com concatenacao manual de strings. |

---

## 2. Protocolo de Acao Pre-Commit

1. **Auto-Critica Ativa:** Nao pergunte "o que esta certo?", mas sim: *"Se este codigo falhar em producao daqui a 3 meses, qual sera a causa raiz?"* e *"O que da para apagar aqui sem perder nada?"*.
2. **Revisao Multiperspectiva (para mudancas criticas/extensas):** quando o diff envolver multiplas camadas (API, banco, hardware, seguranca), divida a revisao em 4 lentes (em paralelo via subagentes quando justificar): **Factual/Contrato**, **Seguranca**, **Minimalismo/Redundancia** e **Consistencia/Surgical Diff** (toda linha alterada rastreia diretamente ao pedido?).
3. **Correcao Silenciosa:** Se um caso de borda ou excesso for detectado durante a revisao, refatore imediatamente o codigo antes de entregar ao usuario.
4. **Resumo Executivo:** Classifique pendencias em **Corrigir agora / Corrigir logo / Pode esperar / Pode apagar**, e informe as protecoes adicionadas (ex: `✓ Inserido timeout de 15s e reaproveitado helper existente`).
