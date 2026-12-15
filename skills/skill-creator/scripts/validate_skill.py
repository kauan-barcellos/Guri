"""Validador estrutural de skills do ecossistema Guri.

Verifica:
1. Presenca de SKILL.md e frontmatter YAML valido (name e description)
2. Consistencia entre nome da pasta e campo 'name' (kebab-case)
3. Qualidade da 'description' (comprimento minimo e presenca de gatilho de uso)
4. Orcamento de palavras do SKILL.md (Progressive Disclosure)
5. Regras de higiene/estilo do Guri (sem travessao no SKILL.md)
6. Sintaxe de eventuais scripts Python dentro da pasta scripts/
"""

import ast
import re
import sys
from pathlib import Path

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TRIGGER_HINTS = ("use ", "usar ", "quando ", "sempre que", "when ", "trigger")
NOOP_PHRASES = (
    "escreva codigo limpo",
    "escreva código limpo",
    "boas praticas gerais",
    "boas práticas gerais",
    "melhores praticas",
    "melhores práticas",
    "divisor de aguas",
    "divisor de águas",
    "game-changer",
    "vale ressaltar",
)
IDEAL_MAX_WORDS = 2000
HARD_MAX_WORDS = 4000


def parse_frontmatter(text: str) -> tuple[dict[str, str], str] | None:
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.DOTALL)
    if not match:
        return None
    raw_fm, body = match.group(1), match.group(2)
    fields: dict[str, str] = {}
    current_key: str | None = None
    buffer: list[str] = []

    for line in raw_fm.splitlines():
        key_match = re.match(r"^([a-zA-Z0-9_-]+):\s*(.*)$", line)
        if key_match and not line.startswith((" ", "\t")):
            if current_key is not None:
                fields[current_key] = " ".join(buffer).strip()
            current_key = key_match.group(1).strip()
            val = key_match.group(2).strip()
            buffer = [] if val in (">", ">-", "|", "|-") else [val.strip("\"'")]
        elif current_key is not None and line.strip():
            buffer.append(line.strip().strip("\"'"))

    if current_key is not None:
        fields[current_key] = " ".join(buffer).strip()

    return fields, body


def validate_skill_dir(skill_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not skill_dir.exists() or not skill_dir.is_dir():
        return [f"Diretorio nao encontrado: {skill_dir}"], warnings

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"SKILL.md ausente em: {skill_dir}"], warnings

    text = skill_md.read_text(encoding="utf-8", errors="replace")
    parsed = parse_frontmatter(text)
    if parsed is None:
        return ["Frontmatter YAML ausente ou malformado (esperado bloco --- ... ---)."], warnings

    fields, body = parsed
    name = fields.get("name", "")
    description = fields.get("description", "")

    if not name:
        errors.append("Campo 'name' ausente no frontmatter YAML.")
    else:
        if not KEBAB_RE.match(name):
            errors.append(f"Campo 'name' fora do padrao kebab-case: '{name}'.")
        if name != skill_dir.name:
            errors.append(f"Campo 'name' ('{name}') difere do nome da pasta ('{skill_dir.name}').")

    if not description:
        errors.append("Campo 'description' ausente no frontmatter YAML.")
    else:
        if len(description) < 35:
            warnings.append(f"Campo 'description' muito curto ({len(description)} chars). Detalhe quando acionar.")
        if not any(hint in description.lower() for hint in TRIGGER_HINTS):
            warnings.append("Campo 'description' sem gatilho explicito (ex: 'Use sempre que...').")

    words = len(body.split())
    if words == 0:
        errors.append("Corpo do SKILL.md esta vazio.")
    elif words > HARD_MAX_WORDS:
        errors.append(f"Corpo muito longo ({words} palavras, limite {HARD_MAX_WORDS}). Mova detalhes para references/.")
    elif words > IDEAL_MAX_WORDS:
        warnings.append(f"Corpo acima do ideal ({words} palavras; ideal <= {IDEAL_MAX_WORDS}). Considere references/.")

    if "\u2014" in text or "\u2013" in text:
        warnings.append("Travessao encontrado no SKILL.md (regra do Guri recomenda evitar travessoes).")

    low_body = body.lower()
    found_noops = [p for p in NOOP_PHRASES if p in low_body]
    if found_noops:
        warnings.append(f"Possiveis no-ops/cliches detectados ({', '.join(found_noops[:3])}). Considere cortar.")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.exists():
        for py_file in sorted(scripts_dir.rglob("*.py")):
            try:
                source = py_file.read_text(encoding="utf-8", errors="replace")
                ast.parse(source, filename=str(py_file))
            except SyntaxError as exc:
                errors.append(f"Erro de sintaxe em {py_file.name}: {exc}")

    return errors, warnings


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Uso: python validate_skill.py <caminho_da_pasta_da_skill>")
        return 2

    target = Path(argv[1]).resolve()
    errors, warnings = validate_skill_dir(target)

    print(f"=== VALIDATE SKILL: {target.name} ===")
    print(f"Caminho : {target}")
    print(f"Erros   : {len(errors)}")
    print(f"Avisos  : {len(warnings)}")

    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [FAIL] {e}")

    if errors:
        print("\nSTATUS: FALHOU")
        return 1

    print("\nSTATUS: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
