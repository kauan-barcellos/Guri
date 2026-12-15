"""Validador automatizado do repositorio Guri (CLI local e CI).

Verifica:
1. Sintaxe de todos os scripts Python (.py) via ast.parse (sem gerar .pyc)
2. Frontmatter YAML (name e description) e orcamento de palavras das skills/*/SKILL.md
3. Orcamento de contexto do AGENTS.md (limite recomendado: <= 150 linhas)
4. Anti-drift e grounding (skills orfas fora do AGENTS.md e caminhos quebrados)
5. Higiene de arquivos rastreados (sem .env, backups ou caches)
6. Context Health Score (0 a 100)
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AGENTS_MAX_LINES = 150
SKILL_IDEAL_WORDS = 2000
FORBIDDEN_PATTERNS = ("__pycache__", ".pyc", ".bak", ".tmp", "thumbs.db", ".ds_store")
INTERNAL_REF_RE = re.compile(
    r"`((?:rules|tools|skills|agents|\.context)/[A-Za-z0-9_./-]+|(?:opt|sync)\.bat|hooks\.json)`"
)


def get_tracked_files() -> list[str]:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return [line.strip() for line in out.splitlines() if line.strip()]
    except Exception:
        files = []
        for p in ROOT.rglob("*"):
            if p.is_file() and ".git" not in p.parts:
                files.append(p.relative_to(ROOT).as_posix())
        return files


def check_python_syntax(files: list[str]) -> list[str]:
    errors = []
    seen: set[str] = set()
    py_candidates = list(files)
    # Tambem checa scripts novos ainda nao rastreados em skills/ e tools/
    for folder in ("skills", "tools"):
        base = ROOT / folder
        if base.exists():
            for p in base.rglob("*.py"):
                py_candidates.append(p.relative_to(ROOT).as_posix())

    for rel in py_candidates:
        if not rel.endswith(".py") or rel in seen:
            continue
        seen.add(rel)
        full = ROOT / rel
        if not full.exists():
            continue
        try:
            source = full.read_text(encoding="utf-8", errors="replace")
            ast.parse(source, filename=rel)
        except SyntaxError as exc:
            errors.append(f"{rel}: {exc}")
    return errors


def check_skills_frontmatter() -> tuple[list[str], list[str], list[str]]:
    skills_dir = ROOT / "skills"
    if not skills_dir.exists():
        return [], ["Diretorio skills/ nao encontrado."], []

    names: list[str] = []
    errors: list[str] = []
    size_warns: list[str] = []
    for entry in sorted(skills_dir.iterdir()):
        if not entry.is_dir():
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.exists():
            errors.append(f"skills/{entry.name}: SKILL.md ausente")
            continue
        names.append(entry.name)
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
        m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.DOTALL)
        if not m:
            errors.append(f"skills/{entry.name}/SKILL.md: frontmatter YAML ausente")
            continue
        fm, body = m.group(1), m.group(2)
        if not re.search(r"^name:\s*\S+", fm, re.MULTILINE):
            errors.append(f"skills/{entry.name}/SKILL.md: campo 'name' ausente no YAML")
        if not re.search(r"^description:\s*\S+", fm, re.MULTILINE):
            errors.append(f"skills/{entry.name}/SKILL.md: campo 'description' ausente no YAML")
        words = len(body.split())
        if words > SKILL_IDEAL_WORDS:
            size_warns.append(f"skills/{entry.name}/SKILL.md tem {words} palavras (ideal <= {SKILL_IDEAL_WORDS})")
    return names, errors, size_warns


def check_agents_budget() -> tuple[int, str, list[str]]:
    agents_md = ROOT / "AGENTS.md"
    if not agents_md.exists():
        return 0, "", ["AGENTS.md nao encontrado na raiz."]
    text = agents_md.read_text(encoding="utf-8", errors="ignore")
    lines = len(text.splitlines())
    warnings = []
    if lines > AGENTS_MAX_LINES:
        warnings.append(f"AGENTS.md tem {lines} linhas (limite recomendado: {AGENTS_MAX_LINES}).")
    return lines, text, warnings


def check_drift(agents_text: str, skill_names: list[str]) -> list[str]:
    """Detecta skills ausentes do AGENTS.md e caminhos internos quebrados (grounding)."""
    drift: list[str] = []
    if not agents_text:
        return drift

    for name in skill_names:
        if f"`{name}`" not in agents_text and name not in agents_text:
            drift.append(f"Skill nao listada em AGENTS.md: {name}")

    checked_paths: set[str] = set()
    for match in INTERNAL_REF_RE.finditer(agents_text):
        rel = match.group(1).rstrip("/")
        if rel in checked_paths or "<" in rel:
            continue
        checked_paths.add(rel)
        if not (ROOT / rel).exists():
            drift.append(f"Caminho citado em AGENTS.md nao existe: {rel}")

    return drift


def check_hygiene(files: list[str]) -> list[str]:
    issues = []
    for rel in files:
        low = rel.lower()
        base = os.path.basename(low)
        if base == ".env" or (base.endswith(".env") and not base.endswith(".env.example")):
            issues.append(f"Possivel arquivo de credenciais rastreado: {rel}")
        elif any(pat in low for pat in FORBIDDEN_PATTERNS):
            issues.append(f"Arquivo temporario/cache rastreado: {rel}")
    return issues


def compute_health_score(
    py_errs: int,
    skill_errs: int,
    agents_lines: int,
    hygiene_errs: int,
    drift_warns: int,
    size_warns: int,
) -> int:
    score = 100
    score -= min(25, py_errs * 10)
    score -= min(20, skill_errs * 5)
    if agents_lines == 0 or agents_lines > AGENTS_MAX_LINES:
        score -= 15
    score -= min(15, hygiene_errs * 8)
    score -= min(15, drift_warns * 3)
    score -= min(10, size_warns * 2)
    return max(0, score)


def main() -> int:
    tracked = get_tracked_files()
    py_errs = check_python_syntax(tracked)
    skill_names, skill_errs, size_warns = check_skills_frontmatter()
    agents_lines, agents_text, budget_warns = check_agents_budget()
    drift_warns = check_drift(agents_text, skill_names)
    hygiene_errs = check_hygiene(tracked)

    score = compute_health_score(
        py_errs=len(py_errs),
        skill_errs=len(skill_errs),
        agents_lines=agents_lines,
        hygiene_errs=len(hygiene_errs),
        drift_warns=len(drift_warns),
        size_warns=len(size_warns),
    )

    print("=== GURI REPO VALIDATOR ===")
    print(f"Arquivos rastreados : {len(tracked)}")
    print(f"Skills ativas       : {len(skill_names)}")
    print(f"AGENTS.md           : {agents_lines}/{AGENTS_MAX_LINES} linhas")
    print(f"Erros Python        : {len(py_errs)}")
    print(f"Erros SKILL.md      : {len(skill_errs)}")
    print(f"Alertas de higiene  : {len(hygiene_errs)}")
    print(f"Alertas anti-drift  : {len(drift_warns)}")
    print(f"Alertas de tamanho  : {len(size_warns)}")
    print(f"Context Health Score: {score}/100")

    for w in budget_warns + drift_warns + size_warns:
        print(f"[WARN] {w}")

    all_errors = py_errs + skill_errs + hygiene_errs
    if all_errors:
        print("\nFALHAS ENCONTRADAS:")
        for e in all_errors:
            print(f"  - {e}")
        return 1

    print("\nSTATUS: OK (repositorio integro e dentro das diretrizes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
