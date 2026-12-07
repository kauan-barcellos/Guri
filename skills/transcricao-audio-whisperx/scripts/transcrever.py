import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path


def garantir_ffmpeg_no_path() -> str:
    """Garante que um executavel chamado ffmpeg.exe esteja disponivel no PATH sem sujar o repositorio."""
    ffmpeg_sistema = shutil.which("ffmpeg")
    if ffmpeg_sistema:
        return ffmpeg_sistema

    import imageio_ffmpeg

    origem = Path(imageio_ffmpeg.get_ffmpeg_exe())
    pasta_bin = Path.home() / "transcricao_audio" / "_bin"
    pasta_bin.mkdir(parents=True, exist_ok=True)
    destino = pasta_bin / "ffmpeg.exe"
    if not destino.exists():
        shutil.copy2(origem, destino)

    os.environ["PATH"] = str(pasta_bin) + os.pathsep + os.environ.get("PATH", "")
    return str(destino)


def formatar_mm_ss(segundos: float) -> str:
    total = max(0, int(segundos))
    horas = total // 3600
    minutos = (total % 3600) // 60
    segs = total % 60
    if horas > 0:
        return f"{horas:02d}:{minutos:02d}:{segs:02d}"
    return f"{minutos:02d}:{segs:02d}"


def formatar_srt_tempo(segundos: float) -> str:
    ms_total = max(0, int(round(segundos * 1000)))
    horas = ms_total // 3_600_000
    resto = ms_total % 3_600_000
    minutos = resto // 60_000
    resto %= 60_000
    segs = resto // 1000
    ms = resto % 1000
    return f"{horas:02d}:{minutos:02d}:{segs:02d},{ms:03d}"


def carregar_diarization_pipeline():
    try:
        from whisperx.diarize import DiarizationPipeline
        return DiarizationPipeline
    except ImportError:
        import whisperx
        return whisperx.DiarizationPipeline


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Transcricao de audio em portugues com timestamps exatos e diarizacao (WhisperX)."
    )
    parser.add_argument("audio", help="Caminho do arquivo de audio (mp3, wav, m4a, ogg, etc.)")
    parser.add_argument("--model", default="large-v3", help="Modelo Whisper (padrao: large-v3)")
    parser.add_argument("--language", default="pt", help="Idioma do audio (padrao: pt)")
    parser.add_argument("--min-speakers", type=int, default=2, help="Numero minimo de falantes (padrao: 2)")
    parser.add_argument("--max-speakers", type=int, default=4, help="Numero maximo de falantes (padrao: 4)")
    parser.add_argument("--batch-size", type=int, default=4, help="Batch size para CPU/GPU (padrao: 4)")
    parser.add_argument("--compute-type", default="int8", help="Tipo numerico (padrao: int8 para CPU)")
    parser.add_argument("--device", default="cpu", help="Dispositivo: cpu ou cuda (padrao: cpu)")
    parser.add_argument("--hf-token", default=None, help="Token Hugging Face (ou use variavel HF_TOKEN)")
    parser.add_argument(
        "--diarize-model",
        default="pyannote/speaker-diarization-community-1",
        help="Modelo pyannote (padrao: pyannote/speaker-diarization-community-1)",
    )
    parser.add_argument("--forcar", action="store_true", help="Ignora checkpoints salvos e refaz todas as etapas")
    parser.add_argument("--outdir", default=None, help="Pasta de saida (padrao: ./saida_transcricao)")
    args = parser.parse_args()

    audio_path = Path(args.audio).expanduser().resolve()
    if not audio_path.exists():
        print(f"Erro: arquivo de audio nao encontrado: {audio_path}", file=sys.stderr)
        return 1

    hf_token = args.hf_token or os.environ.get("HF_TOKEN")
    if not hf_token:
        print("Erro: informe o token Hugging Face via variavel HF_TOKEN ou --hf-token.", file=sys.stderr)
        return 1

    ffmpeg_path = garantir_ffmpeg_no_path()
    print(f"[0/4] FFmpeg pronto: {ffmpeg_path}", flush=True)

    # Evita WinError 1314 (symlinks sem privilegio no Windows) em downloads paralelos do Hugging Face
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    import huggingface_hub.file_download as _hf_fd
    _hf_fd.are_symlinks_supported = lambda cache_dir=None: False

    outdir = Path(args.outdir).expanduser().resolve() if args.outdir else (Path.cwd() / "saida_transcricao")
    outdir.mkdir(parents=True, exist_ok=True)
    stem = audio_path.stem

    import torch
    import whisperx

    inicio_total = time.time()

    # Valida acesso ao modelo de diarizacao logo no inicio (fail-fast)
    print(f"[0/4] Validando acesso ao modelo de diarizacao ({args.diarize_model})...", flush=True)
    DiarizationPipeline = carregar_diarization_pipeline()
    diarize_model = DiarizationPipeline(
        model_name=args.diarize_model,
        token=hf_token,
        device=args.device,
    )
    print("      Modelo de diarizacao pronto.", flush=True)

    audio = whisperx.load_audio(str(audio_path))
    ckpt_transc = outdir / f"{stem}_ckpt_transcricao.json"
    ckpt_align = outdir / f"{stem}_ckpt_alinhado.json"

    if ckpt_align.exists() and not args.forcar:
        print(f"[1/4] & [2/4] Carregando checkpoint alinhado salvo: {ckpt_align.name}", flush=True)
        result = json.loads(ckpt_align.read_text(encoding="utf-8"))
    else:
        if ckpt_transc.exists() and not args.forcar:
            print(f"[1/4] Carregando checkpoint de transcricao salvo: {ckpt_transc.name}", flush=True)
            result = json.loads(ckpt_transc.read_text(encoding="utf-8"))
        else:
            print(f"[1/4] Transcrevendo ({args.model}, {args.device}/{args.compute_type})...", flush=True)
            t0 = time.time()
            model = whisperx.load_model(
                args.model,
                args.device,
                compute_type=args.compute_type,
                language=args.language,
            )
            result = model.transcribe(audio, batch_size=args.batch_size, language=args.language)
            ckpt_transc.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"      Transcricao concluida em {time.time() - t0:.1f}s ({len(result.get('segments', []))} segmentos).", flush=True)

            del model
            if args.device == "cuda":
                torch.cuda.empty_cache()

        print("[2/4] Alinhando timestamps palavra por palavra...", flush=True)
        t0 = time.time()
        model_a, metadata = whisperx.load_align_model(language_code=args.language, device=args.device)
        result = whisperx.align(
            result["segments"],
            model_a,
            metadata,
            audio,
            args.device,
            return_char_alignments=False,
        )
        ckpt_align.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"      Alinhamento concluido em {time.time() - t0:.1f}s.", flush=True)

        del model_a
        if args.device == "cuda":
            torch.cuda.empty_cache()

    print(f"[3/4] Identificando falantes (min={args.min_speakers}, max={args.max_speakers})...", flush=True)
    t0 = time.time()
    diarize_kwargs = {"min_speakers": args.min_speakers, "max_speakers": args.max_speakers}
    if args.min_speakers == args.max_speakers:
        diarize_kwargs = {"num_speakers": args.min_speakers}
    diarize_segments = diarize_model(audio, **diarize_kwargs)
    result = whisperx.assign_word_speakers(diarize_segments, result)
    print(f"      Diarizacao concluida em {time.time() - t0:.1f}s.", flush=True)

    print("[4/4] Salvando arquivos de saida...", flush=True)
    segments = result.get("segments", [])

    json_path = outdir / f"{stem}_completo.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    txt_detalhado = outdir / f"{stem}_detalhado.txt"
    with txt_detalhado.open("w", encoding="utf-8") as f:
        for seg in segments:
            ini = formatar_mm_ss(seg.get("start", 0.0))
            fim = formatar_mm_ss(seg.get("end", 0.0))
            falante = seg.get("speaker", "DESCONHECIDO")
            texto = seg.get("text", "").strip()
            if texto:
                f.write(f"[{ini} - {fim}] {falante}: {texto}\n")

    txt_turnos = outdir / f"{stem}_transcricao.txt"
    turnos = []
    for seg in segments:
        texto = seg.get("text", "").strip()
        if not texto:
            continue
        falante = seg.get("speaker", "DESCONHECIDO")
        ini = seg.get("start", 0.0)
        fim = seg.get("end", 0.0)
        if turnos and turnos[-1]["speaker"] == falante and (ini - turnos[-1]["end"]) <= 2.0:
            turnos[-1]["end"] = fim
            turnos[-1]["text"] += " " + texto
        else:
            turnos.append({"speaker": falante, "start": ini, "end": fim, "text": texto})

    with txt_turnos.open("w", encoding="utf-8") as f:
        for t in turnos:
            ini = formatar_mm_ss(t["start"])
            fim = formatar_mm_ss(t["end"])
            f.write(f"[{ini} - {fim}] {t['speaker']}:\n{t['text']}\n\n")

    srt_path = outdir / f"{stem}.srt"
    with srt_path.open("w", encoding="utf-8") as f:
        for idx, seg in enumerate(segments, start=1):
            texto = seg.get("text", "").strip()
            if not texto:
                continue
            ini = formatar_srt_tempo(seg.get("start", 0.0))
            fim = formatar_srt_tempo(seg.get("end", 0.0))
            falante = seg.get("speaker", "DESCONHECIDO")
            f.write(f"{idx}\n{ini} --> {fim}\n[{falante}] {texto}\n\n")

    falantes_vistos = {}
    for seg in segments:
        spk = seg.get("speaker", "DESCONHECIDO")
        txt = seg.get("text", "").strip()
        if spk not in falantes_vistos and len(txt) >= 15:
            falantes_vistos[spk] = (formatar_mm_ss(seg.get("start", 0.0)), txt)

    print(f"\nConcluido em {time.time() - inicio_total:.1f}s!", flush=True)
    print(f"Arquivos gerados em: {outdir}")
    print(f" - {txt_turnos.name} (leitura por turno de fala)")
    print(f" - {txt_detalhado.name} (linha por segmento)")
    print(f" - {srt_path.name} (legenda com timestamps)")
    print(f" - {json_path.name} (JSON completo palavra a palavra)")
    print("\nAmostra para identificar cada falante:")
    for spk, (ts, trecho) in sorted(falantes_vistos.items()):
        print(f" - {spk} ({ts}): \"{trecho[:100]}\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
