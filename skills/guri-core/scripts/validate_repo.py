"""Validador automatizado do repositorio Guri (CLI local e CI).

Verifica:
1. Sintaxe de todos os scripts Python (.py)
2. Frontmatter YAML (name e description) de todas as skills/*/SKILL.md
3. Orcamento de contexto do AGENTS.md (limite recomendado: <= 150 linhas)
4. Higiene de arquivos rastreados (sem .env, backups ou caches)
"""

import os
import re
import sys
import py_compile
import subprocess
from pathlib import Path

# Localizado em skills/guri-core/scripts/validate_repo.py -> sobe 3 niveis ate a raiz do repo
ROOT = Path(__file__).resolve().parents[3]
AGENTS_MAX_LINES = 150
FORBIDDEN_PATTERNS = ("__pycache__", ".pyc", ".bak", ".tmp", "thumbs.db", ".ds_store")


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
    for rel in files:
        if rel.endswith(".py"):
            full = ROOT / rel
            if not full.exists():
                continue
            try:
                py_compile.compile(str(full), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(f"{rel}: {exc}")
    return errors


def check_skills_frontmatter() -> tuple[int, list[str]]:
    skills_dir = ROOT / "skills"
    if not skills_dir.exists():
        return 0, ["Diretorio skills/ nao encontrado."]

    count = 0
    errors = []
    for entry in sorted(skills_dir.iterdir()):
        if not entry.is_dir():
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.exists():
            errors.append(f"skills/{entry.name}: SKILL.md ausente")
            continue
        count += 1
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
        m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
        if not m:
            errors.append(f"skills/{entry.name}/SKILL.md: frontmatter YAML ausente")
            continue
        fm = m.group(1)
        has_name = bool(re.search(r"^name:\s*\S+", fm, re.MULTILINE))
        has_desc = bool(re.search(r"^description:\s*\S+", fm, re.MULTILINE))
        if not has_name:
            errors.append(f"skills/{entry.name}/SKILL.md: campo 'name' ausente no YAML")
        if not has_desc:
            errors.append(f"skills/{entry.name}/SKILL.md: campo 'description' ausente no YAML")
    return count, errors


def check_agents_budget() -> tuple[int, list[str]]:
    agents_md = ROOT / "AGENTS.md"
    if not agents_md.exists():
        return 0, ["AGENTS.md nao encontrado na raiz."]
    lines = len(agents_md.read_text(encoding="utf-8", errors="ignore").splitlines())
    warnings = []
    if lines > AGENTS_MAX_LINES:
        warnings.append(f"AGENTS.md tem {lines} linhas (limite recomendado: {AGENTS_MAX_LINES}).")
    return lines, warnings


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


def main() -> int:
    tracked = get_tracked_files()
    py_errs = check_python_syntax(tracked)
    skill_count, skill_errs = check_skills_frontmatter()
    agents_lines, budget_warns = check_agents_budget()
    hygiene_errs = check_hygiene(tracked)

    print("=== GURI REPO VALIDATOR ===")
    print(f"Arquivos rastreados : {len(tracked)}")
    print(f"Skills ativas       : {skill_count}")
    print(f"AGENTS.md           : {agents_lines}/{AGENTS_MAX_LINES} linhas")
    print(f"Erros Python        : {len(py_errs)}")
    print(f"Erros SKILL.md      : {len(skill_errs)}")
    print(f"Alertas de higiene  : {len(hygiene_errs)}")

    for w in budget_warns:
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
