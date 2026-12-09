import re
import sys
import time
from PIL import Image, ImageOps
from mlx_vlm import load, generate


def main():
    if len(sys.argv) < 3:
        print("Uso: python roda_mlx.py <entrada> <saida.svg> [temperatura=0.0] [dir_modelo=modelo]")
        sys.exit(1)

    src = sys.argv[1]
    out = sys.argv[2]
    temp = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    model_dir = sys.argv[4] if len(sys.argv) > 4 else "modelo"

    img = ImageOps.exif_transpose(Image.open(src))
    if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.getchannel("A"))
        img = bg

    img = ImageOps.pad(
        img.convert("RGB"),
        (2048, 2048),
        method=Image.Resampling.BICUBIC,
        color=(127, 127, 127),
    )

    t0 = time.time()
    model, processor = load(model_dir)
    t1 = time.time()

    r = generate(
        model,
        processor,
        prompt="<image> SVG:",
        image=[img],
        base_size=2048,
        image_size=2048,
        cropping=False,
        inference_mode=False,
        max_tokens=30000,
        temperature=temp,
    )
    t2 = time.time()

    match = re.search(r"<svg\b.*?</svg>", r.text, re.DOTALL)
    if not match:
        raise RuntimeError("Nenhum bloco <svg>...</svg> encontrado na saida do modelo.")

    svg = match.group()
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)

    print(f"carregou {t1 - t0:.1f}s | gerou {t2 - t1:.1f}s | salvo em {out}")


if __name__ == "__main__":
    main()
