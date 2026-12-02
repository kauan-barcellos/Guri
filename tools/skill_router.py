#!/usr/bin/env python3
"""
skill_router.py - Roteador e indexador SQLite FTS5 para o acervo off-context de skills (~/.agents/skills_vault).

Evita saturar o orcamento de contexto do Antigravity CLI mantendo apenas as skills core do Guri
no autoload e consultando o acervo externo sob demanda, filtrado por area/funcao e palavras-chave.

Uso:
  python skill_router.py --rebuild
  python skill_router.py --areas
  python skill_router.py --query "kubernetes helm" --top 5
  python skill_router.py --area devops --query "terraform aws" --top 3
"""

import argparse
import os
import re
import sqlite3
import sys
from pathlib import Path

HOME = Path.home()
DEFAULT_VAULT = HOME / ".agents" / "skills_vault"
DEFAULT_DB = HOME / ".agents" / "skills_vault_index.db"
GURI_SKILLS = HOME / ".gemini" / "config" / "skills"

AREA_RULES = [
    ("hardware-embedded", r"\b(kicad|pcb|stm32|esp32|arduino|firmware|embedded|freecad|cad|labjack|catman|fpga|verilog|vhdl|iot|plc|modbus|canbus|rtos|sensor|circuit|electronic)\b"),
    ("cloud-azure", r"\b(azure|entra|cosmosdb|eventhub|servicebus|keyvault|appconfiguration|foundry|bicep)\b"),
    ("cloud-aws-gcp", r"\b(aws|lambda|s3|ec2|cdk|cloudformation|gcp|bigquery|cloud-run|firebase|cloudflare|vercel|netlify|supabase|neon)\b"),
    ("devops-infra", r"\b(docker|kubernetes|k8s|helm|terraform|ansible|ci/cd|cicd|github-actions|gitlab|argocd|flux|gitops|istio|linkerd|prometheus|grafana|jaeger|nginx|linux|bash|powershell|tmux|observability|tracing|slo|incident)\b"),
    ("security-compliance", r"\b(security|pentest|owasp|xss|sqli|sqlmap|burp|metasploit|red-team|vulnerability|audit|sast|cve|auth|oauth|jwt|clerk|lgpd|gdpr|compliance|pci|threat|malware|forensics|reverse-engineer|hardening|secret|vault)\b"),
    ("frontend-web", r"\b(react|nextjs|next\.js|vue|svelte|angular|tailwind|css|html|frontend|shadcn|radix|threejs|d3|webgl|animation|animejs|remotion|astro|vite|webpack|browser|extension|pwa|dom)\b"),
    ("mobile", r"\b(flutter|dart|swift|swiftui|ios|xcode|android|kotlin|expo|react-native|mobile|jetpack|macos|hig-)\b"),
    ("backend-api", r"\b(fastapi|django|flask|express|nestjs|hono|graphql|grpc|trpc|rest|api|microservice|dotnet|asp\.net|spring|rails|laravel|golang|rust|elixir|scala|haskell|java|php|node|nodejs|queue|bullmq|temporal|inngest|saga|cqrs)\b"),
    ("database-data", r"\b(sql|postgres|postgresql|mysql|sqlite|mongodb|redis|clickhouse|snowflake|prisma|drizzle|dbt|airflow|spark|polars|pandas|vector|weaviate|embedding|rag|etl|migration|database|nosql)\b"),
    ("ai-ml-agents", r"\b(llm|agent|mcp|prompt|langchain|langgraph|crewai|pydantic-ai|hugging-face|huggingface|pytorch|scikit|mlops|fine-tun|lora|eval|voice-agent|speech|tts|stt|diffusion|fal-|comfyui|openai|gemini|claude|anthropic)\b"),
    ("testing-qa", r"\b(test|pytest|jest|vitest|playwright|cypress|selenium|puppeteer|appium|k6|tdd|e2e|unit-test|coverage|qa|debug|profil|benchmark|lint)\b"),
    ("design-ux", r"\b(ui|ux|design|figma|typography|color|accessibility|a11y|wcag|layout|wireframe|brand|logo|icon|svg|canvas|slides|ppt|presentation)\b"),
    ("business-marketing", r"\b(seo|cro|marketing|copywrit|email|newsletter|pricing|sales|crm|hubspot|stripe|shopify|ecommerce|lead|growth|analytics|ab-test|startup|product-manager|pitch|social|linkedin|twitter|youtube|instagram|content)\b"),
    ("automation-integrations", r"\b(n8n|zapier|make|slack|discord|telegram|whatsapp|notion|jira|linear|asana|trello|airtable|google-docs|gmail|calendar|odoo|salesforce|zendesk|scraper|firecrawl|apify|webhook)\b"),
    ("science-health-legal", r"\b(bio|genomic|chem|protein|alphafold|pubmed|arxiv|astropy|qiskit|health|medical|nutrition|fitness|legal|contract|law|advogado)\b"),
    ("docs-productivity", r"\b(doc|readme|wiki|changelog|markdown|pdf|docx|xlsx|pptx|git|commit|pr|review|refactor|clean-code|architecture|plan|spec|handoff|diary|obsidian)\b"),
]


def parse_frontmatter(text: str):
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    lines = parts[1].splitlines()
    fm = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", lines[i])
        if m:
            k, v = m.group(1), m.group(2).strip()
            if v in (">", ">-", "|", "|-", ""):
                buf = []
                i += 1
                while i < len(lines) and (lines[i].startswith("  ") or lines[i].startswith("\t") or lines[i].strip() == ""):
                    buf.append(lines[i].strip())
                    i += 1
                fm[k] = " ".join(x for x in buf if x).strip()
                continue
            fm[k] = v.strip('"').strip("'")
        i += 1
    return fm


def classify_area(name: str, desc: str) -> str:
    haystack = f"{name} {desc}".lower()
    for area, pattern in AREA_RULES:
        if re.search(pattern, haystack):
            return area
    return "geral"


def rebuild_index(vault_dir: Path, db_path: Path):
    if not vault_dir.exists():
        print(f"[ERRO] Vault nao encontrado: {vault_dir}", file=sys.stderr)
        sys.exit(1)

    core_names = {p.name for p in GURI_SKILLS.iterdir() if p.is_dir()} if GURI_SKILLS.exists() else set()

    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE skills (
            name TEXT PRIMARY KEY,
            area TEXT NOT NULL,
            description TEXT NOT NULL,
            path TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE VIRTUAL TABLE skills_fts USING fts5(
            name, area, description,
            tokenize='unicode61 remove_diacritics 2'
        )
    """)

    count = 0
    skipped_core = 0
    for d in sorted(vault_dir.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir():
            continue
        if d.name in core_names:
            skipped_core += 1
            continue
        skill_md = d / "SKILL.md"
        if not skill_md.exists():
            continue
        try:
            txt = skill_md.read_text(encoding="utf-8", errors="replace")[:4000]
            fm = parse_frontmatter(txt)
            name = fm.get("name") or d.name
            desc = fm.get("description") or ""
            if not desc:
                # fallback: first non-empty non-heading line after frontmatter
                body = txt.split("---", 2)[-1] if txt.startswith("---") else txt
                for line in body.splitlines():
                    line = line.strip()
                    if line and not line.startswith("#"):
                        desc = line[:240]
                        break
            area = classify_area(d.name, desc)
            cur.execute(
                "INSERT OR REPLACE INTO skills (name, area, description, path) VALUES (?, ?, ?, ?)",
                (d.name, area, desc[:500], str(skill_md)),
            )
            cur.execute(
                "INSERT INTO skills_fts (name, area, description) VALUES (?, ?, ?)",
                (d.name, area, desc[:500]),
            )
            count += 1
        except Exception:
            continue

    conn.commit()
    conn.close()
    print(f"[OK] Indice reconstruido: {count} skills indexadas ({skipped_core} duplicatas do core Guri ignoradas) -> {db_path}")


def list_areas(db_path: Path):
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute("SELECT area, COUNT(*) as c FROM skills GROUP BY area ORDER BY c DESC").fetchall()
    conn.close()
    total = sum(r[1] for r in rows)
    print(f"Total no vault: {total} skills distribuidas em {len(rows)} areas:\n")
    for area, c in rows:
        print(f"  {area:<25} {c:>4}")


def sanitize_fts_query(q: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9_]+", q.lower())
    if not tokens:
        return ""
    return " OR ".join(f"{t}*" for t in tokens)


def search_skills(db_path: Path, query: str, area: str | None, top: int):
    conn = sqlite3.connect(str(db_path))
    fts_q = sanitize_fts_query(query)
    rows = []

    if fts_q:
        if area:
            rows = conn.execute(
                """
                SELECT s.name, s.area, s.description, s.path, bm25(skills_fts) AS score
                FROM skills_fts
                JOIN skills s ON s.name = skills_fts.name
                WHERE skills_fts MATCH ? AND s.area = ?
                ORDER BY score
                LIMIT ?
                """,
                (fts_q, area, top),
            ).fetchall()
        if not rows:
            rows = conn.execute(
                """
                SELECT s.name, s.area, s.description, s.path, bm25(skills_fts) AS score
                FROM skills_fts
                JOIN skills s ON s.name = skills_fts.name
                WHERE skills_fts MATCH ?
                ORDER BY score
                LIMIT ?
                """,
                (fts_q, top),
            ).fetchall()
    elif area:
        rows = conn.execute(
            "SELECT name, area, description, path, 0.0 FROM skills WHERE area = ? ORDER BY name LIMIT ?",
            (area, top),
        ).fetchall()

    conn.close()

    if not rows:
        print("Nenhuma skill encontrada para essa consulta.")
        return

    for idx, (name, r_area, desc, path, _) in enumerate(rows, 1):
        short_desc = desc[:180] + ("..." if len(desc) > 180 else "")
        print(f"{idx}. [{r_area}] {name}")
        print(f"   Desc: {short_desc}")
        print(f"   Path: {path}")


def main():
    parser = argparse.ArgumentParser(description="Roteador FTS5 do acervo externo de skills (~/.agents/skills_vault)")
    parser.add_argument("--vault", type=Path, default=DEFAULT_VAULT, help="Pasta do acervo de skills")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Caminho do banco SQLite FTS5")
    parser.add_argument("--rebuild", action="store_true", help="Reconstruir indice do vault")
    parser.add_argument("--areas", action="store_true", help="Listar areas e contagem de skills")
    parser.add_argument("--area", type=str, default=None, help="Filtrar busca por area especifica")
    parser.add_argument("--query", "-q", type=str, default="", help="Palavras-chave da busca")
    parser.add_argument("--top", "-n", type=int, default=5, help="Numero maximo de candidatos (padrao: 5)")
    args = parser.parse_args()

    if args.rebuild or not args.db.exists():
        rebuild_index(args.vault, args.db)
        if not args.areas and not args.query and not args.area:
            return

    if args.areas:
        list_areas(args.db)
        return

    if args.query or args.area:
        search_skills(args.db, args.query, args.area, args.top)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
