# -*- coding: utf-8 -*-
"""
Banner de Inicialização do Guri + Abertura automática da janelinha do Mascote SVG
"""
import os
import sys
import random
import datetime
import subprocess
from pathlib import Path

# Cores ANSI
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
WHITE = "\033[97m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

FRASES = [
    "Vem devagarinho. Qual a boa de hoje?",
    "Fala comigo! Em que posso ajudar hoje?",
    "Bora resolver uns problemas?",
    "Tudo em ordem por aqui. Qual é a missão de hoje?",
    "Engenharia, código ou burocracia? Pode mandar qualquer um!"
]


def abrir_mascote_em_segundo_plano():
    """Abre a janelinha compacta do Mascote SVG sem atrasar a inicialização do agy."""
    if os.environ.get("GURI_SEM_MASCOTE") == "1" or "--sem-mascote" in sys.argv:
        return False

    script_ps1 = Path(__file__).resolve().parent.parent / "mascote" / "abrir_mascote.ps1"
    if not script_ps1.exists():
        return False

    roupa = os.environ.get("GURI_ROUPA", "boina")
    cmd = [
        "powershell",
        "-NoProfile",
        "-WindowStyle",
        "Hidden",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script_ps1),
        "-Modo",
        "janela",
        "-Roupa",
        roupa,
    ]
    try:
        flags = 0
        if os.name == "nt":
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            creationflags=flags,
            close_fds=True,
        )
        return True
    except Exception:
        return False


def gerar_banner(mascote_ativo=False):
    data_hoje = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    frase_sorteada = random.choice(FRASES)
    status_mascote = "Janelinha SVG ativa (127.0.0.1:4173)" if mascote_ativo else "Desativado nesta sessao"

    art = f"""
{CYAN}{BOLD}   ______  __  ______  ____
  / ____/ / / / / __ \\/  _/   {YELLOW}{BOLD}>> GURI • A mente que pensa{RESET}
{CYAN}{BOLD} / / __  / / / / /_/ // /     {WHITE}{BOLD}>> "{frase_sorteada}"{RESET}
{CYAN}{BOLD}/ /_/ / / /_/ / _, _// /      {DIM}-------------------------------------------------{RESET}
{CYAN}{BOLD}\\____/  \\____/_/ |_/___/      {GREEN}[+] Cérebro: {BOLD}Sincronizado via GitHub (Guri){RESET}
                              {GREEN}[+] Mascote: {BOLD}{status_mascote}{RESET}
                              {GREEN}[+] Status:  {BOLD}É só querer!{RESET}
                              {DIM}[+] Data:    {data_hoje}{RESET}
{DIM}════════════════════════════════════════════════════════════════════════════════════{RESET}
"""
    return art


def print_banner():
    ativo = abrir_mascote_em_segundo_plano()
    print(gerar_banner(mascote_ativo=ativo))


if __name__ == "__main__":
    print_banner()
