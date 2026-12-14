---
name: brandon-chat-analyzer
description: >-
  Analisador comportamental de conversas exportadas (WhatsApp) no modelo hibrido
  inspirado no What Brandon Thinks. Usa scripts Python deterministicos para parse,
  mascaramento PII, amostragem temporal uniforme, estatisticas Q1-Q4 e validacao
  de citacoes literais, enquanto o proprio agente executa os 3 passes cognitivos
  (Forense, Juiz com Counter-reads e Persona) sem necessidade de API key externa.
---

# Brandon Chat Analyzer (Modo Hibrido Local)

Esta skill executa analise comportamental estruturada de historicos de conversa exportados do WhatsApp (`.txt`), combinando processamento deterministico em Python com inferencia multi-pass executada pelo proprio agente.

---

## 1. Arquitetura do Fluxo Hibrido (Sem API Key Externa)

```text
[1. --prepare]         Python sanitiza PII, agrupa turnos, calcula Q1->Q4 e amostra fatias
       │
       ▼
[2. Pass 1 + Pass 2]   Agente analisa o bundle e gera JSON (Scorecard, Exhibits, Counter-reads)
       │
       ▼
[3. --validate-render] Python confere cada msg_id e citacao literal no chat original e renderiza
       │
       ▼
[4. --retrieve]        (Opcional) BM25 recupera Top-K sessoes para responder perguntas (Ask Brandon)
```

---

## 2. Procedimento Obrigatorio de Execucao

### Etapa 1: Preparar Bundle Deterministico
```powershell
python "$HOME\.gemini\config\skills\brandon-chat-analyzer\scripts\run_brandon.py" "<caminho_chat.txt>" --context <contexto> --prepare "<bundle.json>"
```
Contextos suportados: `dating`, `situationship`, `ex`, `friends_group`, `family`, `work`.

### Etapa 2: Executar os 3 Passes Internamente (Agente)
Ler `<bundle.json>` e produzir um arquivo `<agent_output.json>` seguindo `expected_agent_output_schema`, aplicando rigorosamente as **4 travas cognitivas**:
1. **Trava Longitudinal:** todo `Exhibit` deve citar `session_ids` com pelo menos 2 sessoes distintas.
2. **Trava de Evidencias:** `quote_exact` deve ser copia literal exata de uma mensagem do chat com seu `msg_id` real.
3. **Trava Anti-Vies (*Counter-read*):** todo `Exhibit` precisa de `alternative_interpretation` defendendo a hipotese benigna mais plausivel para o mesmo fato.
4. **Trava de Incerteza:** usar `confidence: "ambiguous"` sempre que houver sinais conflitantes.
5. **Camada de Persona:** manter tom direto, lucido e sem bajulacao nos textos (`headline`, `opening_read`, `exhibit_commentaries`, `closing_advice`), sem alterar numeros, notas ou citacoes literais.

### Etapa 3: Validar Citacoes e Renderizar Relatorio
```powershell
python "$HOME\.gemini\config\skills\brandon-chat-analyzer\scripts\run_brandon.py" "<caminho_chat.txt>" --validate-render "<agent_output.json>"
```
* Se o validador reportar qualquer `Exhibit` rejeitado por divergencia de `msg_id` ou citação, corrigir antes de entregar ao usuario.

### Etapa 4: Follow-up Ancorado (Ask Brandon)
Quando o usuario fizer perguntas especificas sobre o historico apos o relatorio:
```powershell
python "$HOME\.gemini\config\skills\brandon-chat-analyzer\scripts\run_brandon.py" "<caminho_chat.txt>" --retrieve "<pergunta do usuario>"
```
Responder ancorado nos trechos recuperados pelo BM25 e no relatorio ja validado.

---

## 3. Regras de Privacidade e Higiene

* Salvar arquivos intermediarios (`bundle.json`, `agent_output.json`) apenas em pasta temporaria/scratch da sessao; nunca commitar historicos pessoais de conversa em repositorios Git.
* Nunca expor URLs, e-mails ou telefones originais (o parser mascara automaticamente como `[URL]`, `[EMAIL]`, `[PHONE]`).
