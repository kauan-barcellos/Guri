---
name: ponytail
description: >-
  Disciplina de codigo minimo sem cortar seguranca (Escada de 7 Degraus do Ponytail).
  Acionamento automatico obrigatorio sempre que for escrever codigo novo, refatorar, ajustar,
  otimizar ou revisar qualquer codigo, script ou diff (mesmo sem o usuario citar o nome ponytail),
  evitando over-engineering, dependencias desnecessarias e codigo inchado.
---

# Ponytail (Codigo Minimo Sem Cortar Seguranca)

Regra central: o melhor codigo e o que nao precisou ser escrito. Antes de criar arquivos, classes ou instalar bibliotecas, suba a **Escada de 7 Degraus** e pare no primeiro degrau que resolve o problema.

---

## 1. A Escada de 7 Degraus (Obrigatoria Antes de Codar)

Percorra na ordem e pare assim que a resposta for **sim**:

| Degrau | Pergunta | Acao se SIM |
| :--- | :--- | :--- |
| **1** | Isso precisa mesmo existir agora? | Nao implemente (YAGNI). |
| **2** | Ja existe algo no projeto que faz isso (ou quase isso)? | Reaproveite ou estenda o que ja existe. |
| **3** | A biblioteca padrao da linguagem resolve? | Use `stdlib` (ex: `pathlib`, `json`, `urllib`, `sqlite3`). |
| **4** | Recurso nativo da plataforma/browser/SO resolve? | Use nativo (ex: `<input type="date">`, CSS grid, CLI existente). |
| **5** | Uma dependencia ja instalada no projeto resolve? | Reutilize a dependencia existente, sem `npm/pip install`. |
| **6** | Cabe em 1 linha legivel ou em um helper simples? | Escreva a forma direta sem abstrair demais. |
| **7** | So se nenhum acima resolver: | Escreva o **minimo de codigo** claro que funciona. |

---

## 2. Zona Protegida e Mudancas Cirurgicas (Nunca Cortar)

Minimalismo **nunca** autoriza remover protecoes reais. Mantenha sempre:
- **Validacao de entradas** externas (usuario, API, arquivos, argumentos CLI).
- **Tratamento de erro** onde ha risco de crash silencioso ou perda de dados.
- **Seguranca** (autenticacao, autorizacao, sanitizacao, segredos em variaveis de ambiente).
- **Acessibilidade** (em interfaces) e **testes da logica de risco**.

### Regra de Mudancas Cirurgicas (Karpathy)
Ao editar codigo existente:
- Toque apenas nas linhas necessarias para o pedido; nao refatore nem reformate codigo ou comentarios adjacentes que funcionam.
- Limpe apenas imports, variaveis ou helpers que **sua** alteracao deixou orfaos (mencione codigo morto pre-existente sem apagar por conta propria).
- Referencia quantitativa: funcoes curtas (`<= 50` linhas quando natural), aninhamento maximo de 4 niveis e preferencia por dados imutaveis quando evitar efeito colateral.

---

## 3. Niveis de Rigor e Modos de Uso

- **`lite` (padrao recomendado):** aplica a Escada de 7 Degraus em toda implementacao nova sem engessar o estilo da resposta.
- **`full`:** corte agressivo de abstracoes especulativas, wrappers de 1 uso e dependencias extras.
- **`review` (diff atual / `uncommitted`):** revisa mudancas recentes e lista o que simplificar ou apagar.
- **`audit` (repositorio inteiro):** varredura estrutural ordenada por severidade.

### Formato de Saida em `review` e `audit`
Agrupe os achados nesta ordem exata:
1. **Corrigir agora:** bugs reais, falhas de seguranca, perda de dados.
2. **Corrigir logo:** complexidade alta, duplicacao evidente, acoplamento fragil.
3. **Pode esperar:** melhorias menores de clareza ou organizacao.
4. **Pode apagar sem perder nada:** codigo morto, wrappers inuteis, dependencias sobrando.

Para cada item, informe em 1 linha: **onde esta**, **o que quebra/incha** e **a correcao minima**.

---

## 4. Fechamento Curto (Quando Aplicar em Implementacao)

Ao concluir uma implementacao sob o modo `ponytail`, feche com 1 ou 2 linhas objetivas:
- **Reaproveitado / Evitado:** o que foi reusado ou qual dependencia/codigo foi evitado.
- **Fora do escopo / Nao verificado:** o que ficou de fora ou depende de teste manual/ambiente.
