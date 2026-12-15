---
name: leitor-universal
description: >-
  Leitor 100% local e offline para documentos (PDF nativo ou escaneado, EPUB, CBZ, DOCX, TXT/MD),
  textos em imagens (mangas, webtoons, quadrinhos, capturas de tela e scans) e paginas web
  (texto corrido ou capitulos de manga online em imagens). Use sempre que o usuario pedir para
  ler, extrair texto, resumir ou converter para Markdown qualquer PDF, livro digital, imagem com
  texto, pagina/capitulo de manga ou artigo direto de um site sem depender de APIs externas.
  Nao use para busca aberta na web (use pesquisa-tavily ou pesquisa-brave) nem para inspecao
  de sinais DAQ/Catman (use leitor-catman ou data-quicklook).
---

# Leitor Universal (100% Local)

Extrai texto limpo em Markdown de documentos, imagens (com OCR local) e sites rodando tudo na maquina local, otimizado para PT-BR e ingles.

## 1. Quando Usar

* **Documentos:** PDF (com texto nativo ou escaneado), EPUB, CBZ, XPS, DOCX, TXT e Markdown.
* **Imagens e Mangas:** imagem unica (`.png`, `.jpg`, `.webp`) ou pasta inteira de capitulo, com ordenacao de leitura para texto padrao, manga (direita para esquerda) ou webtoon (tira vertical).
* **Sites:** paginas de artigos, wikis, novels ou leitores de manga online (via `requests` + `html.parser` nativo e fallback automatico para `Playwright` local).

## 2. Comando Principal

Execute o script unificado em `scripts/reader.py`. Ele detecta automaticamente se a entrada e arquivo, pasta de imagens ou URL:

```powershell
python "$HOME\.gemini\config\skills\leitor-universal\scripts\reader.py" "<caminho_ou_url>"
```

### Opcoes Disponiveis

| Flag | Descricao | Exemplo |
| :--- | :--- | :--- |
| `--mode` | Ordem de leitura em imagens/scans: `padrao` (E->D), `manga` (D->E) ou `webtoon` (vertical) | `--mode manga` |
| `--pages` | Intervalo de paginas para PDF/EPUB/CBZ (base 1) | `--pages 1-10,15` |
| `--force-ocr` | Forca OCR mesmo em PDFs que tenham camada de texto | `--force-ocr` |
| `--js` | Forca renderizacao com navegador local (Playwright) em sites dinamicos | `--js` |
| `--manga-web` | Extrai as imagens grandes do capitulo no site e aplica OCR local | `--manga-web --mode manga` |
| `--min-conf` | Confianca minima do OCR entre 0.0 e 1.0 (padrao `0.5`) | `--min-conf 0.45` |
| `--out` | Salva o resultado em arquivo `.md` em vez de jogar tudo no terminal | `--out capitulo01.md` |

## 3. Fluxo de Execucao por Cenario

1. **PDF, EPUB ou CBZ:**
   * Tenta extrair texto nativo via PyMuPDF (`fitz`).
   * Se a pagina tiver menos de 30 caracteres (scan ou manga em PDF/CBZ), renderiza a pagina em 200 DPI e roda OCR local (`RapidOCR`) automaticamente.
   * Para arquivos com mais de 20 paginas, use `--pages` ou `--out` para evitar estourar o contexto do chat.

2. **Imagem solta ou pasta de manga:**
   * Para manga japones/traduzido em paginas: passe `--mode manga` (le baloes de cima para baixo, priorizando direita para esquerda).
   * Para webtoon (imagens verticais muito compridas): passe `--mode webtoon` (fatia tiras acima de 3200 px automaticamente com sobreposicao para manter nitidez no OCR).
   * Se o OCR falhar em fontes muito estilizadas ou onomatopeias desenhadas, leia a imagem diretamente com a ferramenta nativa `read_file` como apoio visual.

3. **URL de site:**
   * Tenta primeiro leitura HTTP leve (`requests` + `html.parser` nativo) removendo menus, scripts e rodapes.
   * Se a pagina retornar pouco texto (site SPA/JavaScript) ou se `--js` for informado, aciona `Playwright` local (Chromium headless).
   * Em sites de manga online (onde o capitulo e uma sequencia de imagens), use `--manga-web` junto de `--mode manga` ou `--mode webtoon`: o script baixa as imagens de conteudo (`>= 350x350 px`) para pasta temporaria, roda OCR em ordem e apaga os temporarios ao final.

## 4. Casos de Borda e Limites

* **Sites com Cloudflare/CAPTCHA:** se um site bloquear o navegador headless com verificacao anti-bot ou CAPTCHA, pare e informe o usuario em vez de tentar burlar.
* **PDF protegido por senha:** o script retorna erro explicito; peca a senha ou versao desbloqueada ao usuario.
* **Pastas com muitos arquivos:** os nomes sao ordenados de forma natural (`pag_2.jpg` antes de `pag_10.jpg`).
* **Dependencias locais:** usa bibliotecas ja presentes no ambiente (`fitz`, `python-docx`, `requests`, `playwright`, `Pillow`, `html.parser`) mais `rapidocr-onnxruntime` (100% offline).

## 5. Criterio de Pronto

* O texto extraido sai em Markdown legivel, sem lixo de HTML nem caracteres corrompidos de encoding.
* Em PDFs longos ou capitulos extensos, o conteudo foi salvo com `--out` ou paginado sem truncamento silencioso.
* Em mangas/imagens, os dialogos respeitam a ordem de leitura do formato escolhido.
