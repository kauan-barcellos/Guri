---
name: unlimited-svg
description: >-
  Vetorizacao local de imagens raster (logos, graficos, diagramas, desenhos tecnicos e fotos) para SVG editavel usando o modelo aberto Unlimited-SVG do Baidu (licenca MIT).
  Use quando precisar converter imagens PNG/JPG em SVG limpo com camadas separadas e texto editavel, rodar inferencia local (Mac Apple Silicon via MLX 8-bit ou Windows/Linux com GPU NVIDIA) ou vetorizar logos para serigrafia de PCB no KiCad.
---

# Unlimited-SVG (Vetorizacao Local de Imagens para SVG)

Modelo aberto e gratuito do Baidu (licenca MIT, liberado para uso comercial/empresarial) que redesenha imagens raster como arquivos SVG vetoriais nitidos em qualquer escala, com partes/camadas separadas e texto editavel. Roda 100% local, sem nuvem.

* **Repositorio oficial (Baidu):** `https://github.com/baidu/Unlimited-SVG`
* **Conversao da comunidade para Mac (Apple Silicon / MLX 8-bit, licenca MIT):** `pranavkarra/Unlimited-SVG-MLX-8bit` (Hugging Face)
* **Referencia do guia testado:** `@eduardocavalcanti` (teste em 03/12/2026)

---

## 1. Requisitos de Hardware e Ambiente

### Windows ou Linux com GPU NVIDIA
* Usar o repositorio oficial do Baidu (`https://github.com/baidu/Unlimited-SVG`), scripts `infer_hf.py` (Hugging Face) ou `infer_vllm.py` (vLLM).

### Mac com Apple Silicon (M1 ou superior)
* **Memoria RAM:** 16 GB ou mais (o modelo ocupa ~3,9 GB em disco e usa ~11 GB de RAM durante a inferencia).
* **Gerenciador Python:** `uv` (`https://docs.astral.sh/uv/`).
* **Quantizacao obrigatoria:** usar a versao **8-bit** (`Unlimited-SVG-MLX-8bit`). As versoes de 4-bit e 6-bit entram em loop de repeticao.

---

## 2. Instalacao (Mac / MLX 8-bit, uma vez so)

```bash
mkdir svg && cd svg
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python "mlx-vlm==0.8.1" huggingface_hub pillow
uvx --from huggingface-hub hf download pranavkarra/Unlimited-SVG-MLX-8bit --local-dir modelo
```

---

## 3. Como Rodar

O script pronto para Mac/MLX esta em `scripts/roda_mlx.py` (salve na pasta do modelo ou ajuste o caminho da pasta `modelo`).

```bash
# Logos, graficos, diagramas e desenhos tecnicos (temperatura 0.0, deterministico):
.venv/bin/python scripts/roda_mlx.py meu-logo.jpg meu-logo.svg

# Fotos (temperatura 0.6, evita loop de repeticao):
.venv/bin/python scripts/roda_mlx.py foto.jpg foto.svg 0.6
```

### Detalhes Criticos de Pre-processamento e Inferencia
1. **Orientacao EXIF:** aplicar `ImageOps.exif_transpose` antes de processar.
2. **Transparencia:** se a imagem tiver canal alpha (`RGBA`, `LA`, `PA` ou `transparency` em `img.info`), compor sobre fundo branco `(255, 255, 255)`.
3. **Redimensionamento/Padding:** enquadrar para `(2048, 2048)` com `ImageOps.pad(..., method=Image.Resampling.BICUBIC, color=(127, 127, 127))`.
4. **Prompt e geracao:** `prompt="<image> SVG:"`, `base_size=2048`, `image_size=2048`, `cropping=False`, `inference_mode=False`, `max_tokens=30000`.
5. **Extracao do XML:** capturar o bloco com regex `r"<svg\b.*?</svg>"` (`re.DOTALL`).

---

## 4. Edicao e Aplicacoes Praticas

* **Visualizacao:** abrir o `.svg` direto no navegador.
* **Edicao:** Figma, Illustrator, Inkscape (gratuito) ou editor de texto comum (troca de cores e textos direto no XML).
* **Uso na bancada / projetos:**
  * Vetorizar logos em baixa resolucao (ex: recebidos via WhatsApp) para importar em serigrafia de PCB no KiCad (`import_svg_logo`).
  * Converter diagramas tecnicos, esquemas e graficos raster em vetores limpos para relatorios e manuais.

---

## 5. Benchmarks de Referencia e Limitacoes ("Pe no Chao")

### Tempos observados (Mac Apple Silicon, 8-bit)
* **Primeiro carregamento:** ~4,4 s (carregamentos seguintes: 1 a 2 s).
* **Logo 320 px:** 1,7 s (simbolo e texto separados em partes editaveis).
* **Arte de post (1080 x 1350):** 5,7 s (8 blocos de texto editaveis).
* **Foto pessoal:** 48 s (29 camadas nomeadas: rosto, olhos, barba, etc.).

### Cuidados obrigatorios
* **Fotos viram ilustracao/caricatura**, nao copia fotografica fiel.
* **Textos em artes:** a fonte pode ser substituida por Arial e alguns espacos entre palavras podem sumir. Sempre revisar o texto antes de mandar para grafica ou documento final.
* **Temperatura em fotos:** sem passar `0.6`, fotos tendem a entrar em loop de repeticao.
* **Versao MLX:** e uma conversao da comunidade, nao mantida oficialmente pelo Baidu. Usar apenas 8-bit.
