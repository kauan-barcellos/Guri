# -*- coding: utf-8 -*-
"""
Converte a arte central (Chapeu + GURI + Lenco) de uma imagem de referencia
em half-blocks Unicode Truecolor (24-bit ANSI) e monta o banner.py completo
com os paineis tecnicos laterais em texto nitido (144 colunas).
"""

from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageEnhance

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_DIR = SCRIPT_DIR.parents[2]
DEFAULT_IMAGE = str(CONFIG_DIR / "assets" / "guri_banner.jpg")
DEFAULT_OUT = SCRIPT_DIR / "banner.py"

# Bounding box exata do bloco central (Chapeu + GURI + Lenco) na imagem 2000x1125
CROP_BOX = (598, 122, 1402, 1078)

# Larguras das 3 colunas: 47 + 1 + 54 + 1 + 41 = 144 colunas (respiro extra na esquerda)
LEFT_W = 47
CENTER_W = 54
RIGHT_W = 41
TOTAL_W = LEFT_W + 1 + CENTER_W + 1 + RIGHT_W  # 144

# ANSI helpers para os paineis laterais (melhor legibilidade em temas escuros)
RST = "\033[0m"
FRM = "\033[38;2;115;124;142m"   # Molduras e caixas
GRA = "\033[38;2;166;173;186m"   # Textos tecnicos (cinza claro legivel)
WHT = "\033[97m"
BWHT = "\033[1;97m"
CYN = "\033[96m"
YEL = "\033[93m"
BYEL = "\033[1;93m"
GRN = "\033[92m"
BGRN = "\033[1;92m"
RED = "\033[91m"


def _is_bg(r: int, g: int, b: int, threshold: int = 36) -> bool:
    return max(r, g, b) < threshold


def _strip_bottom_frame_line(im: Image.Image) -> Image.Image:
    """Remove os riscos cinza/brancos da moldura inferior e legenda, preservando o lenco vermelho."""
    px = im.load()
    w, h = im.size
    y_start = int(h * 0.84)
    for y in range(y_start, h):
        for x in range(w):
            r, g, b = px[x, y]
            # Na base so existe o lenco vermelho: qualquer pixel nao-avermelhado vira fundo
            if not (r > g + 35 and r > b + 35):
                px[x, y] = (14, 17, 22)
    return im


def _cartoonize(im: Image.Image) -> Image.Image:
    """Deixa a arte central com visual cartunesco: cores vivas, chapadas e contornos preservados."""
    im = ImageEnhance.Brightness(im).enhance(1.18)
    im = ImageEnhance.Color(im).enhance(1.48)
    im = ImageEnhance.Contrast(im).enhance(1.16)
    return im


def image_to_halfblock_lines(image_path: str, target_w: int = CENTER_W) -> list[str]:
    im = Image.open(image_path).convert("RGB")
    im = im.crop(CROP_BOX)
    im = _strip_bottom_frame_line(im)
    im = _cartoonize(im)

    cw, ch = im.size
    target_h = int(round(target_w * (ch / cw)))
    if target_h % 2 == 1:
        target_h += 1

    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    im = ImageEnhance.Sharpness(im).enhance(1.5)
    # Quantiza para paleta reduzida (efeito cartoon / cores chapadas sem dither)
    im = im.quantize(colors=24, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    px = im.load()

    lines: list[str] = []
    for y in range(0, target_h, 2):
        parts: list[str] = []
        last_fg = None
        last_bg = None
        for x in range(target_w):
            rt, gt, bt = px[x, y]
            rb, gb, bb = px[x, y + 1]
            top_bg = _is_bg(rt, gt, bt)
            bot_bg = _is_bg(rb, gb, bb)

            if top_bg and bot_bg:
                if last_fg is not None or last_bg is not None:
                    parts.append(RST)
                    last_fg = None
                    last_bg = None
                parts.append(" ")
            elif not top_bg and bot_bg:
                fg = (rt, gt, bt)
                if last_bg is not None:
                    parts.append(RST)
                    last_bg = None
                    last_fg = None
                if fg != last_fg:
                    parts.append(f"\033[38;2;{rt};{gt};{bt}m")
                    last_fg = fg
                parts.append("▀")
            elif top_bg and not bot_bg:
                fg = (rb, gb, bb)
                if last_bg is not None:
                    parts.append(RST)
                    last_bg = None
                    last_fg = None
                if fg != last_fg:
                    parts.append(f"\033[38;2;{rb};{gb};{bb}m")
                    last_fg = fg
                parts.append("▄")
            else:
                fg = (rt, gt, bt)
                bg = (rb, gb, bb)
                if fg != last_fg:
                    parts.append(f"\033[38;2;{rt};{gt};{bt}m")
                    last_fg = fg
                if bg != last_bg:
                    parts.append(f"\033[48;2;{rb};{gb};{bb}m")
                    last_bg = bg
                parts.append("▀")

        if last_fg is not None or last_bg is not None:
            parts.append(RST)
        lines.append("".join(parts))

    return lines


def build_side_panels(num_rows: int) -> tuple[dict[int, tuple[str, int]], dict[int, tuple[str, int]]]:
    """Retorna mapas {linha: (texto_ansi, largura_visivel)} para esquerda e direita."""
    # Ancorados proporcionalmente ao centro (num_rows ~ 32)
    left_spec: list[tuple[int, str, int]] = [
        (7, f"  {GRA}// GPIO & TIMERS (BAREMETAL){RST}", 30),
        (8, f"  {CYN}#define{RST} {WHT}GPIO_PORTA_DIR{RST}  {YEL}0x40020000{RST}", 36),
        (9, f"  {CYN}#define{RST} {WHT}TIM2_CR1{RST}        {YEL}0x40000000{RST}", 36),
        (10, f"  {CYN}#define{RST} {WHT}ADC_CR2{RST}         {YEL}0x40012408{RST}", 36),
        (12, f"  {GRA}[REG] ISR_VEC: {WHT}0x0800F140{GRA} | SP: 0x20020000{RST}", 44),
        (13, f"  {GRA}[ADC] CH0: {GRN}3.24V{GRA} | CH1: {GRN}1.08V{GRA} (12-BIT){RST}", 40),
        (15, f"  {WHT}PWM DUTY CYCLE:{RST} {CYN}68.4%{RST} {GRA}[TIMER 2]{RST}", 33),
        (16, f"  {CYN}  ┌──┐  ┌──┐  ┌──┐  ┌──┐  ┌──┐{RST}", 32),
        (17, f"  {CYN}──┘  └──┘  └──┘  └──┘  └──┘  └───{RST} {GRA}[120 kHz]{RST}", 45),
        (19, f"  {GRA}[ {YEL}24VDC{GRA} ]─[ {WHT}R: 4k7{GRA} ]─┬─[ {WHT}C: 10uF{GRA} ]─[ {RED}GND{GRA} ]{RST}", 44),
        (20, f"                       {CYN}│{RST}", 24),
        (21, f"                   {CYN}[ ADC_0 ]{RST}", 28),
        (23, f"  {FRM}┌─────── {WHT}PLC STATUS{FRM} ───────┐{RST}", 30),
        (24, f"  {FRM}│{RST} RUN: {GRN}[■]{RST}  STOP: {GRA}[ ]{RST}      {FRM}│{RST}", 30),
        (25, f"  {FRM}│{RST} IN:  {WHT}01  02  03  04{RST}      {FRM}│{RST}", 30),
        (26, f"  {FRM}│{RST} OUT: {WHT}01  02  03  04{RST}      {FRM}│{RST}", 30),
        (27, f"  {FRM}└──────────────────────────┘{RST}", 30),
    ]

    right_spec: list[tuple[int, str, int]] = [
        (6, f"  {WHT}PV ▲{RST}      {YEL}╭──╮{RST}", 16),
        (7, f"  {FRM}   │{RST}     {YEL}╭╯  ╰╮{RST}   {GRN}╭─╮{RST}   {GRA}┄┄┄ Setpoint (SP){RST}", 43),
        (8, f"  {FRM}   │{RST}    {GRN}╭╯    ╰───╯ ╰─────────{RST}", 32),
        (9, f"  {FRM}   │{RST} {GRN}───╯{RST}", 11),
        (10, f"  {FRM}   └──────────────────────────▶ t{RST}", 35),
        (12, f"  {GRA}[ADC] 12-BIT RES | 0x0A2F -> {WHT}2607{RST}", 35),
        (13, f"  {GRA}[UART] 115200 8N1 [{GRN}RX: OK{GRA} | {GRN}TX: OK{GRA}]{RST}", 38),
        (14, f"  {GRA}[DAC] CONTROL: 4-20mA ({WHT}12.4 mA{GRA}){RST}", 34),
        (16, f"  {WHT}Oscilloscope / Filter:{RST}", 24),
        (17, f"  {CYN} ╭──╮    ╭──╮    ╭──╮    ╭──╮ {RST}", 32),
        (18, f"  {CYN}─╯  ╰────╯  ╰────╯  ╰────╯  ╰─{RST}", 32),
        (19, f"  {GRA}FC: 250 Hz | PASSBAND [{GRN}OK{GRA}]{RST}", 29),
        (21, f"  {WHT}KP:{RST} {CYN}2.45{RST} {FRM}|{RST} {WHT}KI:{RST} {CYN}0.12{RST} {FRM}|{RST} {WHT}KD:{RST} {CYN}0.85{RST}", 30),
        (22, f"  {BYEL}AUTO MODE [ACTIVE]{RST}", 20),
        (23, f"  {GRA}FREQUENCY: {WHT}60.0 Hz{RST}", 20),
    ]

    left_map = {row: (txt, vis_w) for row, txt, vis_w in left_spec if row < num_rows}
    right_map = {row: (txt, vis_w) for row, txt, vis_w in right_spec if row < num_rows}
    return left_map, right_map


def compose_banner_lines(image_path: str) -> list[str]:
    center_lines = image_to_halfblock_lines(image_path, target_w=CENTER_W)
    left_map, right_map = build_side_panels(len(center_lines))

    bar_top = "╔" + "═" * (TOTAL_W - 2) + "╗"
    bar_mid = "║" + " " * (TOTAL_W - 2) + "║"
    bar_bot = "╚" + "═" * (TOTAL_W - 2) + "╝"

    out: list[str] = [
        f"{FRM}{bar_top}",
        f"{bar_mid}",
        f"{bar_bot}{RST}",
        "",
    ]

    for idx, c_line in enumerate(center_lines):
        if idx in left_map:
            l_txt, l_w = left_map[idx]
            pad = max(0, LEFT_W - l_w)
            l_cell = l_txt + (" " * pad)
        else:
            l_cell = " " * LEFT_W

        r_cell = right_map[idx][0] if idx in right_map else ""
        out.append(f"{l_cell} {c_line} {r_cell}")

    out.extend(
        [
            "",
            f"{FRM}{bar_top}",
            f"{bar_mid}",
            f"{bar_bot}{RST}",
        ]
    )
    return out


def write_banner_py(image_path: str, out_path: Path) -> None:
    art_lines = compose_banner_lines(image_path)

    code = f'''# -*- coding: utf-8 -*-
"""
Banner de Inicializacao do Guri (Tema Gaucho + Engenharia Embarcada - Truecolor).
Gerado a partir da imagem de referencia via generate_banner_from_image.py.
Largura da moldura principal: {TOTAL_W} colunas.
"""

from __future__ import annotations

import datetime
import os
import random
import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

if os.name == "nt":
    os.system("")

RST = "\\033[0m"
CYN = "\\033[36m"
GRN = "\\033[32m"
GRA = "\\033[90m"
WHT = "\\033[97m"

BANNER_WIDTH = {TOTAL_W}

FRASES = [
    "Buenas, guri! Seja bem-vindo ao terminal do Rio Grande do Sul.",
    "Buenas, guri! Qual a boa de hoje na bancada?",
    "Buenas, guri! Engenharia, código ou burocracia? Pode mandar!",
    "Buenas, guri! Tudo em ordem por aqui. Qual é a missão de hoje?",
    "Buenas, guri! Vem devagarinho, bora resolver uns problemas.",
]

ART_LINES = {art_lines!r}


def gerar_banner() -> str:
    data_hoje = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    frase_sorteada = random.choice(FRASES)
    footer = [
        f"{{CYN}}[INFO]{{RST}} Carregando terminal gaúcho... {{GRN}}Pronto!{{RST}} {{GRA}}({{data_hoje}}){{RST}}",
        f"{{WHT}}{{frase_sorteada}}{{RST}}",
        "",
    ]
    return "\\n".join(ART_LINES + footer)


def print_banner(clear_screen: bool = False) -> None:
    if clear_screen:
        os.system("cls" if os.name == "nt" else "clear")
    print(gerar_banner())


if __name__ == "__main__":
    print_banner(clear_screen=False)
'''
    out_path.write_text(code, encoding="utf-8")
    print(f"OK: {out_path} gerado com {len(art_lines)} linhas ({TOTAL_W} colunas).")


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera banner.py Truecolor a partir de imagem")
    parser.add_argument("--image", default=DEFAULT_IMAGE, help="Caminho da imagem de origem")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Arquivo banner.py de destino")
    args = parser.parse_args()
    write_banner_py(args.image, Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
