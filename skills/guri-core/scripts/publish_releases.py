"""Publicador e atualizador UTF-8 (pt-BR) das Releases historicas do Guri no GitHub.

Usa JSON UTF-8 direto via `gh api` para evitar corrupcao de encoding ou escape de
crases no Windows PowerShell 5.1.
"""

import json
import subprocess
import sys

REPO = "kauan-barcellos/Guri"

RELEASES = [
    {
        "tag_name": "v1.0.0",
        "name": "v1.0.0: Nascimento do Guri, Tom de Voz e Hardware KiCad 10",
        "make_latest": "false",
        "body": (
            "### Marcos desta versão (17/11/2026)\n"
            "* Fundação do assistente **Guri** com regras permanentes de tom de voz direto e filtros anti-IA (`seu-tom-de-voz`).\n"
            "* Catálogo inicial de engenharia de hardware: KiCad 10, módulos COTS, regras DFM JLCPCB e ADRs.\n"
            "* Banner vetorial SVG e `README.md` estruturado com badges.\n"
            "* Skills de pesquisa web e análise prévia de prompts (DSPy, Fabric, Promptfoo).\n"
        ),
    },
    {
        "tag_name": "v1.1.0",
        "name": "v1.1.0: Orquestração JIT, 82 Subagentes, Tokens e Embarcados",
        "make_latest": "false",
        "body": (
            "### Marcos desta versão (18/11/2026)\n"
            "* Orquestrador dinâmico Just-in-Time (JIT) em 3 níveis de complexidade.\n"
            "* Catálogo inicial de 82 subagentes especialistas sob demanda (`agents/`).\n"
            "* Suíte dinâmica de otimização de tokens em 5 frentes (`opt.bat`).\n"
            "* Ecossistema e diretrizes de firmware embarcado para ESP32, STM32 e Arduino em C/C++.\n"
        ),
    },
    {
        "tag_name": "v1.2.0",
        "name": "v1.2.0: Gestor de OSIs, Bancada FreeCAD MCP e Instalador Universal",
        "make_latest": "false",
        "body": (
            "### Marcos desta versão (19/11 a 24/11/2026)\n"
            "* Adição do `osis-timesheet-manager` para auditoria diária/mensal e lançamento de horas na intranet.\n"
            "* Monitor de telemetria de tokens `guri-stats` e 11 novas skills de bancada, memória e handoff.\n"
            "* Integração ao vivo com FreeCAD MCP (`GuriBridge`), modelagem passo a passo, regras de roscas 3D, TechDraw `CoarseView` e fixadores COTS.\n"
            "* Instalador universal `instalar_guri.ps1` e rotina automatizada de sync.\n"
        ),
    },
    {
        "tag_name": "v1.3.0",
        "name": "v1.3.0: Roteador FTS5 (1.797 Skills), Google Workspace, Excel e WhisperX",
        "make_latest": "false",
        "body": (
            "### Marcos desta versão (02/12 a 07/12/2026)\n"
            "* `skill-vault-router` com busca SQLite FTS5 bilíngue sobre 1.797 skills externas e 85 subagentes.\n"
            "* Integração MCP oficial com Google Workspace (Docs, Drive, Sheets, Slides, Forms) e Excel.\n"
            "* Diretriz de escrita humana e padrão ABNT para documentos corporativos e técnicos.\n"
            "* Novas skills `organizador-documentos` (auditoria SHA-256) e `transcricao-audio-whisperx` (transcrição local com diarização).\n"
        ),
    },
    {
        "tag_name": "v1.4.0",
        "name": "v1.4.0: Stack CLI Moderna no Terminal",
        "make_latest": "false",
        "body": (
            "### Marcos desta versão (07/12/2026)\n"
            "* Módulo `guri_terminal.ps1` integrado ao PowerShell com tema oficial do Guri.\n"
            "* Stack completa: Starship, Zoxide, Atuin, fzf, fd, rg, bat (`ver`), delta, lazygit (`lg`), yazi (`y`), eza (`ll`/`la`/`lt`), glow (`ler`), gh, Terminal-Icons e CaskaydiaCove Nerd Font.\n"
        ),
    },
    {
        "tag_name": "v2.0.0",
        "name": "v2.0.0: Governança, Progressive Disclosure (44 Core), CI e Stack TUI",
        "make_latest": "true",
        "body": (
            "### Marcos desta versão (09/12/2026)\n"
            "* **Fonte Única de Verdade:** `AGENTS.md` enxuto (86/150 linhas) e `rules/diretrizes-gerais.md` sem duplicidade.\n"
            "* **Progressive Disclosure (-52% no boot):** redução de 91 para **44 skills core** no autoload, com 47 módulos versionados sob demanda (`skills/lgpd-audit/modules/` e `skills/skill-vault-router/modules/`).\n"
            "* **Qualidade Automatizada:** GitHub Actions CI (`validate_repo.py` e Gitleaks) e hook local `pre-commit` via `core.hooksPath`.\n"
            "* **Visual e TUIs no Terminal:** diretriz visual permanente, `osis_tracker.py` reescrito em `rich`, TUI interativa `guri-horas --tui` em `textual` e `plotext`, `gum` e instalador dedicado `instalar_stack_tui.ps1`.\n"
            "* **Higiene do Repositório:** remoção de binários CAD pesados de exemplo e blindagem do shell contra `TERM=dumb`.\n"
        ),
    },
]


def gh_api(method: str, endpoint: str, payload: dict | None = None) -> dict | list:
    cmd = ["gh", "api", "--method", method, endpoint]
    input_bytes = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        input_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    proc = subprocess.run(cmd, input=input_bytes, capture_output=True, check=True)
    return json.loads(proc.stdout.decode("utf-8"))


def main() -> int:
    existing = gh_api("GET", f"repos/{REPO}/releases")
    by_tag = {r["tag_name"]: r["id"] for r in existing}

    for rel in RELEASES:
        tag = rel["tag_name"]
        payload = {
            "tag_name": tag,
            "name": rel["name"],
            "body": rel["body"],
            "make_latest": rel["make_latest"],
        }
        if tag in by_tag:
            gh_api("PATCH", f"repos/{REPO}/releases/{by_tag[tag]}", payload)
            print(f"[OK] Atualizada: {tag}")
        else:
            gh_api("POST", f"repos/{REPO}/releases", payload)
            print(f"[OK] Criada: {tag}")

    # Auditoria pos-publicacao direto da API do GitHub
    print("\n=== AUDITORIA UTF-8 POS-PUBLICACAO ===")
    verified = gh_api("GET", f"repos/{REPO}/releases")
    bad_chars = ("\x07", "\x0b", "\r", "\t", "\ufffd")
    issues = 0
    for r in verified:
        text = r["name"] + "\n" + r["body"]
        found = [repr(ch) for ch in bad_chars if ch in text]
        status = "OK" if not found else f"ERRO ({', '.join(found)})"
        if found:
            issues += 1
        print(f"  {r['tag_name']:<7} | {status} | {r['name']}")

    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
