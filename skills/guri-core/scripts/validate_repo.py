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
FORBIDDEN_SUFFIXES = (".pyc", ".bak", ".tmp", ".db", ".db-shm", ".db-wal", ".sqlite", ".sqlite3", ".orig", ".swp", ".fcstd", ".step", ".stl", ".pem", ".key")
FORBIDDEN_NAMES = ("thumbs.db", ".ds_store", "auth.json", "mcp_config.json", "credentials.json", "token.json")
SECRET_CONTENT_RE = re.compile(
    r"(\bghp_[A-Za-z0-9]{20,}|\bhf_[A-Za-z0-9]{20,}|\bsk-[A-Za-z0-9]{20,}|\bAIza[0-9A-Za-z\-_]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
SECRET_IGNORE_WORDS = ("seu_token", "example", "placeholder", "dummy", "your_", "mock", "xxxx")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]+)?\)")


def is_forbidden_path(rel: str) -> str | None:
    """Retorna o motivo se o caminho relativo for proibido no Git, ou None."""
    norm = rel.replace("\\", "/").lower()
    parts = norm.split("/")
    base = parts[-1]
    if "__pycache__" in parts:
        return "cache Python (__pycache__)"
    if base == ".env" or (base.startswith(".env.") and base != ".env.example") or (base.endswith(".env") and not base.endswith(".env.example")):
        return "arquivo de credenciais (.env)"
    if base in FORBIDDEN_NAMES:
        return f"arquivo local/credencial ({base})"
    if base.endswith(FORBIDDEN_SUFFIXES) or ".bak." in base:
        return "arquivo temporario, backup, banco ou binario CAD"
    return None
INTERNAL_REF_RE = re.compile(
    r"`((?:rules|tools|skills|agents|\.context)/[A-Za-z0-9_./-]+|(?:opt|sync)\.bat|hooks\.json)`"
)


def get_tracked_files(staged_only: bool = False) -> list[str]:
    cmd = ["git", "-C", str(ROOT), "diff", "--cached", "--name-only", "--diff-filter=ACMR"] if staged_only else ["git", "-C", str(ROOT), "ls-files"]
    try:
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
        return [line.strip() for line in out.splitlines() if line.strip()]
    except Exception as exc:
        print(f"[WARN] Falha ao listar arquivos via Git ({exc}); usando varredura em disco.", file=sys.stderr)
        if staged_only:
            return []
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
            source = full.read_text(encoding="utf-8")
            ast.parse(source, filename=rel)
        except (SyntaxError, UnicodeDecodeError) as exc:
            errors.append(f"{rel}: {exc}")
    return errors


def check_silent_excepts(files: list[str]) -> list[str]:
    """Detecta except nu ou except Exception: pass em skills/ e tools/ (modo aviso)."""
    warns: list[str] = []
    for rel in files:
        if not rel.endswith(".py") or not rel.startswith(("skills/", "tools/")):
            continue
        full = ROOT / rel
        if not full.exists():
            continue
        try:
            src = full.read_text(encoding="utf-8")
            lines = src.splitlines()
            tree = ast.parse(src, filename=rel)
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                line_txt = lines[node.lineno - 1] if node.lineno - 1 < len(lines) else ""
                if "nosec" in line_txt.lower():
                    continue
                is_bare = node.type is None
                is_broad_pass = (
                    isinstance(node.type, ast.Name)
                    and node.type.id == "Exception"
                    and len(node.body) == 1
                    and isinstance(node.body[0], ast.Pass)
                )
                if is_bare or is_broad_pass:
                    warns.append(f"except silencioso em {rel}:{node.lineno}")
    return warns


def check_markdown_links() -> list[str]:
    broken: list[str] = []
    targets: list[Path] = [p for p in (ROOT / "AGENTS.md", ROOT / "README.md") if p.exists()]
    for folder in ("rules", "agents"):
        d = ROOT / folder
        if d.exists():
            targets.extend(sorted(d.glob("*.md")))
    for md in targets:
        txt = md.read_text(encoding="utf-8", errors="ignore")
        for m in MD_LINK_RE.finditer(txt):
            href = m.group(1).strip()
            if href.startswith(("http://", "https://", "mailto:", "file://", "#")):
                continue
            if not (md.parent / href).resolve().exists():
                broken.append(f"Link quebrado em {md.relative_to(ROOT).as_posix()} -> {href}")
    return broken


def check_boms(files: list[str]) -> list[str]:
    bom_warns: list[str] = []
    for rel in files:
        if not rel.endswith((".py", ".md", ".json", ".yml", ".yaml", ".psd1")):
            continue
        full = ROOT / rel
        if full.is_file():
            try:
                if full.read_bytes()[:3] == b"\xef\xbb\xbf":
                    bom_warns.append(f"BOM UTF-8 detectado em {rel}")
            except OSError:
                continue
    return bom_warns


def check_secrets_content(files: list[str]) -> list[str]:
    hits: list[str] = []
    for rel in files:
        if rel.endswith((".png", ".jpg", ".jpeg", ".webp", ".ico", ".pdf", ".db", ".sqlite", ".sqlite3")):
            continue
        full = ROOT / rel
        if not full.is_file() or full.stat().st_size > 500_000:
            continue
        try:
            txt = full.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for m in SECRET_CONTENT_RE.finditer(txt):
            ln = txt[: m.start()].count("\n") + 1
            line_low = txt.splitlines()[ln - 1].lower()
            if any(w in (rel.lower() + " " + line_low) for w in SECRET_IGNORE_WORDS):
                continue
            hits.append(f"Possivel segredo em {rel}:{ln}")
    return hits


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
        reason = is_forbidden_path(rel)
        if reason:
            issues.append(f"Arquivo proibido ({reason}): {rel}")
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
    staged_only = "--staged" in sys.argv[1:]
    tracked = get_tracked_files(staged_only=staged_only)
    if staged_only:
        py_errs = check_python_syntax(tracked)
        hygiene_errs = check_hygiene(tracked) + check_secrets_content(tracked)
        if py_errs or hygiene_errs:
            print("=== GURI REPO VALIDATOR (--staged) ===")
            for e in py_errs + hygiene_errs:
                print(f"  - {e}")
            return 1
        print(f"[OK] Validacao staged limpa ({len(tracked)} arquivo(s)).")
        return 0

    py_errs = check_python_syntax(tracked)
    skill_names, skill_errs, size_warns = check_skills_frontmatter()
    agents_lines, agents_text, budget_warns = check_agents_budget()
    drift_warns = check_drift(agents_text, skill_names) + check_markdown_links()
    bom_warns = check_boms(tracked)
    silent_warns = check_silent_excepts(tracked)
    hygiene_errs = check_hygiene(tracked) + check_secrets_content(tracked)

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
    print(f"Avisos BOM / except : {len(bom_warns)} / {len(silent_warns)}")
    print(f"Context Health Score: {score}/100")

    for w in budget_warns + drift_warns + size_warns + bom_warns:
        print(f"[WARN] {w}")
    for sw in silent_warns[:10]:
        print(f"[INFO] {sw}")
    if len(silent_warns) > 10:
        print(f"[INFO] ... (+{len(silent_warns) - 10} except silenciosos)")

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
