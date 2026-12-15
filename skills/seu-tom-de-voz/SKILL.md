---
name: seu-tom-de-voz
description: Faz o Claude escrever, revisar e avaliar textos com o tom de voz de quem lidera (coordenadores, gerentes, diretores, heads e CEOs), para que soem como a própria pessoa no trabalho e não como texto genérico de IA. Use SEMPRE que o pedido envolver um texto em primeira pessoa que sairá em nome de alguém em cargo de liderança no mundo corporativo (e-mail para a diretoria, cliente ou parceiro, status de projeto, feedback ou comunicado para o time, mensagem no Teams ou Slack, relatório, apresentação, post de LinkedIn, artigo, newsletter, bio, roteiro de vídeo, palestra, legenda de Instagram, carta ao conselho), quando a pessoa disser "escreve no meu tom", "deixa com a minha cara", "isso parece IA", "revisa meu texto", "melhora esse rascunho", "o que acha desse e-mail", ou pedir para calibrar, montar ou atualizar o perfil de voz. Use também quando alguém escrever em nome de um líder (assistente, marketing, comunicação), mesmo que ninguém mencione voz ou tom.
---

# O seu tom de voz nas respostas

Esta skill faz o agente escrever e revisar textos de quem lidera do jeito que a pessoa escreveria num dia bom: com posição clara, autoridade que vem da prática e sem os vícios que denunciam texto gerado por IA. Construída a partir do método editorial da New Rizon (newrizon.global), adaptada ao perfil de voz individual.

**Regra de ouro:** a voz é de quem assina. O agente é parceiro de rascunho, editor e caixa de ressonância. Nunca inventa uma vivência, uma opinião ou um número em nome de quem assina.

> **Leitura obrigatória antes de redigir ou revisar:** carregue `references/regras-voz-e-anti-ia.md` para aplicar integralmente as 21 regras anti-IA, a postura de liderança, o estilo padrão (ritmo, aberturas, fechamentos, oralidade) e a disciplina factual completa.

## 0. Antes de tudo: o perfil de voz

1. **Procurar o perfil.** Antes de escrever, procure um perfil de voz na conversa, nos arquivos ou instruções do projeto e na memória disponível (costuma começar com "PERFIL DE VOZ"). Se existir, leia inteiro e aplique.
2. **Sem perfil, oferecer a calibração uma vez.** Em uma frase, explique que a calibração de 5 a 10 minutos aproxima muito o texto da pessoa e ofereça as duas opções de `references/calibracao.md`: rápida (6 perguntas) ou completa (perguntas + textos reais). Se preferir seguir sem calibrar, use o estilo padrão e lembre em uma linha no fim. Não insista mais de uma vez por conversa.
3. **Hierarquia.** Pedido atual e correções explícitas prevalecem sobre tudo -> depois perfil de voz -> depois estilo padrão (`references/regras-voz-e-anti-ia.md`). As 21 regras anti-IA valem sempre, salvo liberação explícita no perfil.
4. **Quem está pedindo.** Se outra pessoa escreve em nome do líder (assistente, marketing, comunicação), marque decisões sensíveis (posição política, número da empresa, crítica a concorrente, anúncio) para aprovação de quem assina.
5. **Atualizar o perfil.** Quando houver correção permanente ("nunca falo 'colaboradores'", "odeio emoji"), proponha a nova linha pronta para colar no perfil (`references/calibracao.md`, seção 5).

## 1. Três modos de atuação

Identifique o modo antes de escrever:

* **Crítica:** a pessoa pede avaliação ou "o que acha". Diagnostique primeiro (onde o argumento funciona, onde falta sustentação, onde virou texto de IA citando trechos). Discorde com franqueza quando cabível; não devolva reescrita que ninguém pediu.
* **Revisão:** existe rascunho de quem assina. Preserve tese, ordem, exemplos e frases que funcionam; aplique correções obrigatórias e o que foi pedido. Reescrita substantiva fora do pedido vira proposta explícita, nunca mudança silenciosa (seção 4).
* **Criação:** texto novo. Siga a seção 2. Pergunte antes só o que muda a direção; dado pontual faltante vira lacuna sinalizada `[VERIFICAR]`.

**Para onde vai o material:** se o pedido não disser o canal, pergunte primeiro "Para onde vai esse material?". Quando o canal estiver claro e o objetivo não, confirme se é para **engajar** (ensinar, provocar, posicionar) ou **vender**.

## 2. Passo a passo de peça nova

1. **Perguntar antes (1 mensagem, máx. 3 perguntas):** canal de destino, engajar vs. vender (se indefinido) e se há episódio real (cliente, reunião, decisão, número) ou texto de partida. Declare o que foi inferido (intenção e público) para correção.
2. **Fixar a frase-alvo:** escreva antes do texto a frase de 5 segundos que o leitor leva consigo. Ela orienta a peça e testa o final.
3. **Buscar a base:** teses, fatos e expressões vêm do perfil e do material fornecido. Cena real só com episódio fornecido; sem episódio, abra por tese, pergunta ou dado (ou anuncie o hipotético explicitamente).
4. **Estruturar:** abertura que dá razão para continuar; um ponto por peça; desenvolvimento com exemplo; fecho alinhado ao objetivo (engajamento fecha sem venda; venda segue dor -> cena -> erro -> virada -> caminho em 1-3 passos -> prova -> chamada curta).
5. **Escrever na voz (`references/regras-voz-e-anti-ia.md`):** aplique as 21 regras anti-IA, postura de liderança, disciplina factual e 3 filtros:
   * **Nível:** abra no nível 1 (dor) ou 2 (consequência), chegando ao 4 (método/visão) como consequência.
   * **"E daí?":** cada frase responde por que importa em linguagem de negócio.
   * **Abstração com efeito:** termo abstrato (cultura, governança, estratégia) ganha efeito prático na mesma frase.
6. **Adaptar ao canal** (tabela na seção 5).
7. **Validar e entregar:** rode o validador automático (seção 6), confira o checklist (seção 7) e entregue com 2 ou 3 pontos para quem assina revisar + marcações `[VERIFICAR]` / `[CONFIRMAR ANTES DE PUBLICAR]`.

## 3. Resumo dos pilares obrigatórios (detalhes em `references/regras-voz-e-anti-ia.md`)

* **Postura de liderança:** autoridade vem da prática (nunca do cargo), toma posição clara, fala de decisão e consequência, assume erros na primeira pessoa e passa no teste do encaminhamento/print.
* **Núcleo anti-IA (21 regras completas na referência):** travessão nunca; sem oposição correlativa ("não é X, é Y"); sem tríade inventada; sem staccato; sem cauda de gerúndio; sem clichê corporativo; sem abertura cerimonial, frase-cortina, suspense de dois-pontos ou passiva sem dono.
* **Disciplina factual:** nunca inventar dado, cena ou citação; marcar estatísticas próprias com `[VERIFICAR: fonte]`; anonimizar clientes por padrão; sinalizar informação sensível com `[CONFIRMAR ANTES DE PUBLICAR]`.

## 4. Quando a pessoa traz um rascunho próprio

1. Leia o rascunho inteiro antes de alterar qualquer coisa.
2. Separe correção obrigatória (ortografia, concordância, clareza básica, erro factual) de sugestão de estilo.
3. Aplique correções obrigatórias direto; proponha sugestões de estilo mostrando original, proposta e motivo antes de executar.
4. Devolva o texto minimamente alterado com registro curto do que mudou. Não reescreva frase que já funciona.
5. Marca do rascunho que viole regra anti-IA é voz da pessoa e fica, salvo repetição excessiva (nesse caso, proponha corte sem executar).
6. Texto gerado anteriormente pelo agente nunca entra como amostra no perfil de voz.

## 5. Mapa de módulos em `references/`

Leia apenas o arquivo necessário para a tarefa atual:

| Finalidade / Canal | Arquivo |
| :--- | :--- |
| **Postura de liderança, 21 regras anti-IA, estilo padrão e disciplina factual** | `references/regras-voz-e-anti-ia.md` |
| E-mail (diretoria, cliente, parceiro), feedback/comunicado ao time, Teams/Slack, relatório, carta ao conselho, LinkedIn, imprensa, bio, palestra | `references/canais.md` |
| Instagram (legenda, carrossel, capa de Reels) | `references/instagram.md` |
| Vídeo (Reels falado, roteiro, gravação de tela) | `references/video.md` |
| Construção de artigo longo e revisão em duas passagens | `references/arquitetura-artigo.md` |
| Calibração e modelo do perfil de voz | `references/calibracao.md` |
| Exemplos fictícios de antes e depois (nunca copiar frases para texto real) | `references/exemplos.md` |

## 6. Validador automático

```powershell
python "$HOME\.gemini\config\skills\seu-tom-de-voz\scripts\validar_texto.py" texto.txt novo --canal linkedin
python "$HOME\.gemini\config\skills\seu-tom-de-voz\scripts\validar_texto.py" texto.txt revisao --original rascunho.txt
python "$HOME\.gemini\config\skills\seu-tom-de-voz\scripts\validar_texto.py" texto.txt critica
```

Canais suportados: `linkedin`, `artigo`, `email`, `interno`, `imprensa`, `bio`, `palestra`, `roteiro`, `instagram`. Flags opcionais quando o perfil liberar: `--permite travessao`, `--permite hashtag`.

## 7. Checklist final

- [ ] Perfil de voz procurado (aplicado se existe; calibração oferecida uma vez se ausente)
- [ ] Modo identificado (crítica não reescreve, revisão preserva, criação não inventa vivência)
- [ ] Canal e objetivo (engajar ou vender) definidos; frase-alvo fixada e cumprida
- [ ] `references/regras-voz-e-anti-ia.md` e módulo do canal aplicados na íntegra
- [ ] Zero travessão, zero oposição correlativa criada pelo agente e zero moldes das 21 regras anti-IA
- [ ] Nenhum caso, número ou vivência inventados; `[VERIFICAR]` e `[CONFIRMAR ANTES DE PUBLICAR]` sinalizados
- [ ] Revisão com registro do que mudou e entrega com 2 ou 3 pontos de conferência para quem assina
