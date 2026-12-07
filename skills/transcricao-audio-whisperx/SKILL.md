---
name: transcricao-audio-whisperx
description: >-
  Transcricao local gratuita de audios longos em portugues com timestamps exatos palavra a palavra e separacao de falantes (diarizacao) usando WhisperX e pyannote.
  Use sempre que o usuario precisar transcrever reunioes, entrevistas, consultas ou gravacoes com varias pessoas identificando quem falou cada frase e em qual minuto/segundo.
---

# Transcricao de Audio com Diarizacao (WhisperX + pyannote)

Esta skill padroniza a transcricao local 100% gratuita de audios (MP3, WAV, M4A, OGG, MP4, etc.) com:
1. **Transcricao de alta precisao** (`faster-whisper` / `large-v3` ou `large-v3-turbo`).
2. **Timestamps exatos palavra a palavra** (alinhamento fonetico `wav2vec2` em portugues).
3. **Separacao de falantes (diarizacao)** com `pyannote/speaker-diarization-community-1`.
4. **Checkpoints automaticos** em JSON apos cada etapa para nunca perder processamento longo.

Os scripts prontos ficam em `scripts/transcrever.py` e `scripts/renomear_falantes.py`.

---

## 1. Pre-requisitos (Setup unico por maquina)

### Ambiente Python 3.11 isolado (recomendado no Windows)
Bibliotecas de audio (`pyannote.audio`, `ctranslate2`, `av`) funcionam de forma estavel em Python 3.11. Use `uv` para criar um ambiente isolado sem alterar o Python do sistema:

```powershell
# 1. Instalar uv (se ainda nao tiver)
py -3.13 -m pip install --user uv

# 2. Criar venv Python 3.11 isolado
New-Item -ItemType Directory -Force -Path "$HOME\transcricao_audio" | Out-Null
py -3.13 -m uv venv "$HOME\transcricao_audio\.venv" --python 3.11

# 3. Instalar WhisperX + FFmpeg embutido (sem precisar de admin/winget)
py -3.13 -m uv pip install --python "$HOME\transcricao_audio\.venv\Scripts\python.exe" whisperx imageio-ffmpeg
```

### Token gratuito do Hugging Face (apenas para diarizacao)
A transcricao roda sem token, mas os modelos de diarizacao da `pyannote` sao gratuitos com aceite de termos (*gated models*):
1. Criar conta gratuita em https://huggingface.co/join
2. Aceitar os termos nas paginas abaixo (liberacao instantanea; Company pode ser `Personal` e Website `https://github.com`):
   * https://huggingface.co/pyannote/speaker-diarization-community-1
   * https://huggingface.co/pyannote/speaker-diarization-3.1
   * https://huggingface.co/pyannote/segmentation-3.0
3. Gerar um token do tipo **Read** em https://huggingface.co/settings/tokens (`hf_...`).

**Regra de seguranca:** nunca salve o token `hf_...` dentro de scripts, arquivos de configuracao ou repositorios Git. Passe sempre pela variavel de ambiente `$env:HF_TOKEN` na sessao atual.

---

## 2. Como Executar

### Passo 1: Transcrever e diarizar
Defina o token na sessao e execute `scripts/transcrever.py`:

```powershell
$env:HF_TOKEN = "hf_SEU_TOKEN_AQUI"
& "$HOME\transcricao_audio\.venv\Scripts\python.exe" "$HOME\.gemini\config\skills\transcricao-audio-whisperx\scripts\transcrever.py" "CAMINHO_DO_AUDIO.mp3" --model large-v3 --language pt --min-speakers 3 --max-speakers 3 --device cpu --compute-type int8 --batch-size 4 --outdir "$HOME\transcricao_audio\saida"
```

#### Parametros uteis
* `--min-speakers N --max-speakers N`: se souber o numero exato de pessoas, passe o mesmo valor nos dois (o script usa `num_speakers=N` e melhora bastante a precisao). Se nao souber, use faixa (ex.: `--min-speakers 2 --max-speakers 5`).
* `--model`:
  * `large-v3`: maxima precisao em portugues (~25 min em CPU para 24 min de audio).
  * `large-v3-turbo` ou `medium`: mais rapido em CPU quando houver pressa.
* `--device cuda --compute-type float16 --batch-size 16`: usar se a maquina tiver GPU NVIDIA com CUDA.
* `--forcar`: ignora checkpoints salvos (`*_ckpt_transcricao.json` e `*_ckpt_alinhado.json`) e refaz do zero.

### Arquivos gerados na pasta `--outdir`
* `<nome>_transcricao.txt`: leitura limpa agrupada por turno de fala (`[MM:SS - MM:SS] SPEAKER_XX:`).
* `<nome>_detalhado.txt`: linha por segmento original.
* `<nome>.srt`: legenda sincronizada com timestamps exatos.
* `<nome>_completo.json`: JSON completo com timestamps palavra a palavra.

No final, o script imprime automaticamente uma amostra da primeira fala de cada `SPEAKER_XX` para facilitar a identificacao das pessoas.

---

## 3. Passo 2: Substituir `SPEAKER_XX` pelos nomes reais

Apos identificar quem e cada falante pelas amostras:

```powershell
& "$HOME\transcricao_audio\.venv\Scripts\python.exe" "$HOME\.gemini\config\skills\transcricao-audio-whisperx\scripts\renomear_falantes.py" "$HOME\transcricao_audio\saida" --mapa "SPEAKER_00=Nome1" "SPEAKER_01=Nome2" "SPEAKER_02=Nome3"
```

---

## 4. Armadilhas do Windows ja Resolvidas nos Scripts

1. **`WinError 1314` (symlinks sem privilegio no Windows):** o script faz fallback de `huggingface_hub.file_download.are_symlinks_supported` para `False`, evitando falha ao baixar modelos em paralelo sem Modo Desenvolvedor.
2. **Falta de `ffmpeg` no PATH:** o script extrai o executavel de `imageio-ffmpeg`, copia para `_bin/ffmpeg.exe` e injeta no `PATH` da sessao automaticamente.
3. **API do `whisperx >= 3.8` e `pyannote-audio >= 4.x`:** o script usa `token=` (em vez do antigo `use_auth_token=`) e valida o acesso ao modelo de diarizacao logo no inicio (*fail-fast*) antes de gastar tempo na transcricao.
4. **Warning de `torchcodec`:** ao importar `pyannote.audio 4.x` no Windows sem DLLs compartilhadas do FFmpeg, aparece um aviso sobre `libtorchcodec`. Ele e inofensivo porque o `WhisperX` ja passa o audio decodificado em memoria como tensor (`waveform` + `sample_rate`).
5. **Nomes com acento no caminho do audio:** se houver qualquer problema com caracteres especiais no caminho original, copie temporariamente o audio para um nome ASCII simples (ex.: `audio_entrada.mp3`) antes de rodar.
