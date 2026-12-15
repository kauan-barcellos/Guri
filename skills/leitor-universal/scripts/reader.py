#!/usr/bin/env python3
"""Leitor Universal 100% Local: documentos (PDF/EPUB/CBZ/DOCX/TXT), imagens/mangas (OCR) e sites."""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
FITZ_EXTS = {".pdf", ".epub", ".xps", ".cbz"}
TEXT_EXTS = {".txt", ".md", ".csv", ".log"}
MIN_NATIVE_CHARS = 30
WEBTOON_SLICE_H = 3200
WEBTOON_OVERLAP = 120

_OCR_ENGINE = None


def natural_key(text: str) -> list[object]:
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", text)]


def parse_pages(spec: str | None, total: int) -> list[int]:
    if not spec:
        return list(range(total))
    selected: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start, end = int(start_s), int(end_s)
            if start < 1 or end < start:
                raise ValueError(f"Intervalo de paginas invalido: {part}")
            for p in range(start, min(end, total) + 1):
                selected.add(p - 1)
        else:
            p = int(part)
            if 1 <= p <= total:
                selected.add(p - 1)
    if not selected:
        raise ValueError(f"Nenhuma pagina valida selecionada em '{spec}' (total: {total}).")
    return sorted(selected)


def get_ocr():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as exc:
            raise RuntimeError(
                "rapidocr-onnxruntime nao instalado. Rode: python -m pip install rapidocr-onnxruntime"
            ) from exc
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def sort_ocr_boxes(items: list[tuple[list[list[float]], str, float]], mode: str) -> list[str]:
    """Ordena blocos de texto detectados conforme o modo de leitura."""
    parsed = []
    for box, text, _conf in items:
        xs = [pt[0] for pt in box]
        ys = [pt[1] for pt in box]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        cx = (x_min + x_max) / 2.0
        cy = (y_min + y_max) / 2.0
        h = max(y_max - y_min, 1.0)
        parsed.append({"cx": cx, "cy": cy, "y_min": y_min, "h": h, "text": text.strip()})

    if not parsed:
        return []

    if mode == "webtoon":
        parsed.sort(key=lambda b: (b["y_min"], b["cx"]))
        return [b["text"] for b in parsed if b["text"]]

    avg_h = sum(b["h"] for b in parsed) / len(parsed)
    row_tol = max(avg_h * (2.2 if mode == "manga" else 0.75), 18.0)

    parsed.sort(key=lambda b: b["cy"])
    bands: list[list[dict]] = []
    for item in parsed:
        if not bands or abs(item["cy"] - bands[-1][0]["cy"]) > row_tol:
            bands.append([item])
        else:
            bands[-1].append(item)

    ordered: list[str] = []
    for band in bands:
        band.sort(key=lambda b: -b["cx"] if mode == "manga" else b["cx"])
        ordered.extend(b["text"] for b in band if b["text"])
    return ordered


def ocr_pil_image(img, mode: str, min_conf: float) -> str:
    import numpy as np

    ocr = get_ocr()
    rgb = img.convert("RGB")
    w, h = rgb.size

    slices = []
    if mode == "webtoon" and h > WEBTOON_SLICE_H:
        y = 0
        while y < h:
            y_end = min(y + WEBTOON_SLICE_H, h)
            slices.append(rgb.crop((0, y, w, y_end)))
            if y_end == h:
                break
            y = y_end - WEBTOON_OVERLAP
    else:
        slices.append(rgb)

    lines: list[str] = []
    for piece in slices:
        result, _ = ocr(np.array(piece))
        if not result:
            continue
        filtered = [item for item in result if float(item[2]) >= min_conf]
        for line in sort_ocr_boxes(filtered, mode):
            if not lines or lines[-1] != line:
                lines.append(line)
    return "\n".join(lines).strip()


def read_images(paths: Iterable[Path], mode: str, min_conf: float, source_label: str) -> str:
    from PIL import Image

    img_list = sorted(paths, key=lambda p: natural_key(p.name))
    if not img_list:
        raise ValueError(f"Nenhuma imagem encontrada em: {source_label}")

    out = [f"# Leitura de Imagens ({mode})\n", f"- **Origem:** `{source_label}`", f"- **Total de imagens:** {len(img_list)}\n"]
    for idx, img_path in enumerate(img_list, 1):
        try:
            with Image.open(img_path) as img:
                text = ocr_pil_image(img, mode=mode, min_conf=min_conf)
        except Exception as exc:
            text = f"[Erro ao ler imagem {img_path.name}: {exc}]"
        out.append(f"## Imagem {idx}: {img_path.name}\n")
        out.append(text if text else "_(Nenhum texto detectado)_")
        out.append("")
    return "\n".join(out).strip() + "\n"


def read_document(path: Path, pages_spec: str | None, mode: str, min_conf: float, force_ocr: bool) -> str:
    ext = path.suffix.lower()

    if ext in TEXT_EXTS:
        for enc in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                content = path.read_text(encoding=enc)
                return f"# {path.name}\n\n{content.strip()}\n"
            except UnicodeDecodeError:
                continue
        raise RuntimeError(f"Nao foi possivel decodificar o arquivo de texto: {path}")

    if ext == ".docx":
        import docx

        doc = docx.Document(str(path))
        parts = [f"# {path.name}\n"]
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            parts.append("")
            for row in table.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                parts.append("| " + " | ".join(cells) + " |")
        return "\n\n".join(parts).strip() + "\n"

    if ext in FITZ_EXTS:
        import fitz
        from PIL import Image

        with fitz.open(str(path)) as doc:
            if doc.needs_pass:
                raise RuntimeError("Documento protegido por senha. Forneca uma versao desbloqueada.")
            total = len(doc)
            indices = parse_pages(pages_spec, total)
            out = [
                f"# {path.name}\n",
                f"- **Paginas lidas:** {len(indices)} de {total}",
                f"- **Modo OCR:** `{mode}`\n",
            ]
            for idx in indices:
                page = doc[idx]
                text = "" if force_ocr else page.get_text("text").strip()
                used_ocr = False
                if len(text) < MIN_NATIVE_CHARS:
                    pix = page.get_pixmap(dpi=200, alpha=False)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    ocr_text = ocr_pil_image(img, mode=mode, min_conf=min_conf)
                    if ocr_text:
                        text = ocr_text
                        used_ocr = True
                tag = " (OCR)" if used_ocr else ""
                out.append(f"## Pagina {idx + 1}{tag}\n")
                out.append(text if text else "_(Pagina sem texto detectado)_")
                out.append("")
            return "\n".join(out).strip() + "\n"

    raise ValueError(f"Formato nao suportado: {ext}")


def extract_clean_html(html: str, url: str) -> tuple[str, str]:
    from html.parser import HTMLParser

    skip_tags = {"script", "style", "noscript", "nav", "footer", "header", "aside", "form", "iframe", "svg"}
    block_tags = {"h1", "h2", "h3", "h4", "p", "li", "blockquote", "pre"}

    class _CleanHTMLParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.skip_depth = 0
            self.in_title = False
            self.title_parts: list[str] = []
            self.tag_stack: list[str] = []
            self.buf: list[str] = []
            self.blocks: list[str] = []

        def _flush(self) -> None:
            txt = re.sub(r"\s+", " ", "".join(self.buf)).strip()
            self.buf.clear()
            if not txt:
                return
            current = self.tag_stack[-1] if self.tag_stack else "p"
            if current == "h1":
                self.blocks.append(f"# {txt}")
            elif current == "h2":
                self.blocks.append(f"## {txt}")
            elif current in ("h3", "h4"):
                self.blocks.append(f"### {txt}")
            elif current == "li":
                self.blocks.append(f"- {txt}")
            elif current == "blockquote":
                self.blocks.append(f"> {txt}")
            elif current == "pre":
                self.blocks.append(f"```\n{txt}\n```")
            else:
                self.blocks.append(txt)

        def handle_starttag(self, tag: str, attrs) -> None:
            t = tag.lower()
            if t in skip_tags:
                self.skip_depth += 1
                return
            if self.skip_depth:
                return
            if t == "title":
                self.in_title = True
            elif t in block_tags:
                self._flush()
                self.tag_stack.append(t)

        def handle_endtag(self, tag: str) -> None:
            t = tag.lower()
            if t in skip_tags and self.skip_depth:
                self.skip_depth -= 1
                return
            if self.skip_depth:
                return
            if t == "title":
                self.in_title = False
            elif t in block_tags:
                self._flush()
                if self.tag_stack and self.tag_stack[-1] == t:
                    self.tag_stack.pop()

        def handle_data(self, data: str) -> None:
            if self.skip_depth:
                return
            if self.in_title:
                self.title_parts.append(data)
            elif self.tag_stack or data.strip():
                self.buf.append(data)

    parser = _CleanHTMLParser()
    parser.feed(html)
    parser._flush()

    title = re.sub(r"\s+", " ", "".join(parser.title_parts)).strip() or url
    dedup: list[str] = []
    for b in parser.blocks:
        if not dedup or dedup[-1] != b:
            dedup.append(b)
    return title, "\n\n".join(dedup).strip()


def fetch_web_playwright(url: str, capture_images: bool) -> tuple[str, list[bytes]]:
    from playwright.sync_api import sync_playwright

    img_blobs: list[bytes] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=35000)
        page.wait_for_timeout(2000)

        if capture_images:
            # Rola a pagina para disparar lazy-loading de capitulos de manga/webtoon
            page.evaluate(
                """async () => {
                    for (let y = 0; y < document.body.scrollHeight; y += 900) {
                        window.scrollTo(0, y);
                        await new Promise(r => setTimeout(r, 180));
                    }
                    window.scrollTo(0, 0);
                }"""
            )
            page.wait_for_timeout(1500)
            img_urls = page.evaluate(
                """() => Array.from(document.querySelectorAll('img'))
                    .filter(i => (i.naturalWidth || i.width) >= 350 && (i.naturalHeight || i.height) >= 350)
                    .map(i => i.currentSrc || i.src)
                    .filter(Boolean)"""
            )
            seen = set()
            for src in img_urls:
                full = urljoin(url, src)
                if full in seen:
                    continue
                seen.add(full)
                resp = context.request.get(full, timeout=20000)
                if resp.ok:
                    img_blobs.append(resp.body())

        html = page.content()
        browser.close()
    return html, img_blobs


def read_web(url: str, force_js: bool, manga_web: bool, mode: str, min_conf: float) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"URL invalida: {url}")

    title, text = url, ""
    img_blobs: list[bytes] = []

    if not force_js and not manga_web:
        import requests

        resp = requests.get(
            url,
            timeout=20,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or "utf-8"
        title, text = extract_clean_html(resp.text, url)

    if manga_web or force_js or len(text) < 200:
        html, img_blobs = fetch_web_playwright(url, capture_images=manga_web)
        if not manga_web:
            title, text = extract_clean_html(html, url)

    if manga_web:
        if not img_blobs:
            raise RuntimeError("Nenhuma imagem grande (>= 350x350) encontrada na pagina.")
        with tempfile.TemporaryDirectory(prefix="leitor_manga_") as tmpdir:
            tmp_paths = []
            for idx, blob in enumerate(img_blobs, 1):
                p = Path(tmpdir) / f"pag_{idx:03d}.png"
                p.write_bytes(blob)
                tmp_paths.append(p)
            return read_images(tmp_paths, mode=mode, min_conf=min_conf, source_label=url)

    return f"# {title}\n\n- **URL:** {url}\n\n{text if text else '_(Nenhum texto extraido)_'}\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Leitor Universal 100% local (documentos, imagens/mangas e sites).")
    parser.add_argument("target", help="Caminho de arquivo, pasta de imagens ou URL (http/https).")
    parser.add_argument("--mode", choices=["padrao", "manga", "webtoon"], default="padrao", help="Ordem de leitura para OCR.")
    parser.add_argument("--pages", default=None, help="Intervalo de paginas para PDF/EPUB/CBZ (ex: 1-5,8).")
    parser.add_argument("--force-ocr", action="store_true", help="Forca OCR em todas as paginas de PDF.")
    parser.add_argument("--js", action="store_true", help="Forca renderizacao JS com Playwright local.")
    parser.add_argument("--manga-web", action="store_true", help="Captura imagens de capitulo de manga no site e roda OCR.")
    parser.add_argument("--min-conf", type=float, default=0.5, help="Confianca minima do OCR (0.0 a 1.0).")
    parser.add_argument("--out", default=None, help="Arquivo .md de saida (opcional).")
    args = parser.parse_args()

    if not (0.0 <= args.min_conf <= 1.0):
        print("Erro: --min-conf deve ficar entre 0.0 e 1.0.", file=sys.stderr)
        return 2

    target = args.target.strip()
    try:
        if target.startswith(("http://", "https://")):
            result = read_web(target, force_js=args.js, manga_web=args.manga_web, mode=args.mode, min_conf=args.min_conf)
        else:
            path = Path(target).expanduser().resolve()
            if not path.exists():
                print(f"Erro: caminho nao encontrado: {path}", file=sys.stderr)
                return 2
            if path.is_dir():
                imgs = [p for p in path.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
                result = read_images(imgs, mode=args.mode, min_conf=args.min_conf, source_label=str(path))
            elif path.suffix.lower() in IMAGE_EXTS:
                result = read_images([path], mode=args.mode, min_conf=args.min_conf, source_label=str(path))
            else:
                result = read_document(
                    path,
                    pages_spec=args.pages,
                    mode=args.mode,
                    min_conf=args.min_conf,
                    force_ocr=args.force_ocr,
                )
    except Exception as exc:
        print(f"Erro na leitura: {exc}", file=sys.stderr)
        return 1

    if args.out:
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(result, encoding="utf-8")
        print(f"Leitura salva em: {out_path} ({len(result)} caracteres)")
    else:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
