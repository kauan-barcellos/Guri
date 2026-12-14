"""Motor CLI do Segundo Cerebro (BM25 em texto simples, sem banco vetorial).

Comandos:
  search "<consulta>" [--top 5] [--folder <pasta>]
  capture "<titulo>" --text "<conteudo>" [--tags a,b]
  inbox
  decide --area "<area>" --decision "<decisao>" --reason "<motivo>"
  learn --area "<area>" --problem "<problema>" --solution "<solucao>"
  stats
"""

from __future__ import annotations

import argparse
import math
import os
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DEFAULT_VAULT = Path(
    os.environ.get("SEGUNDO_CEREBRO_DIR", str(Path.home() / "Segundo_Cerebro"))
)

_STOPWORDS = {
    "de", "da", "do", "das", "dos", "em", "no", "na", "nos", "nas", "um", "uma",
    "uns", "umas", "por", "para", "pra", "com", "sem", "que", "como", "qual",
    "quais", "onde", "quando", "sobre", "entre", "ate", "mais", "menos", "muito",
    "muitos", "isso", "isto", "esse", "essa", "este", "esta", "seu", "sua",
    "seus", "suas", "meu", "minha", "voce", "ele", "ela", "eles", "elas", "foi",
    "sao", "ser", "ter", "tem", "esta", "estao", "era", "the", "and", "for",
}


@dataclass
class BrainNote:
    rel_path: str
    full_path: Path
    title: str
    tags: list[str]
    resumo: str
    body: str
    raw_text: str


def normalize_text(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.lower()


def tokenize(text: str) -> list[str]:
    norm = normalize_text(text)
    tokens = re.findall(r"[a-z0-9]{2,}", norm)
    return [t for t in tokens if t not in _STOPWORDS]


def slugify(text: str) -> str:
    norm = normalize_text(text)
    slug = re.sub(r"[^a-z0-9]+", "-", norm).strip("-")
    return slug[:60] or "nota"


def parse_frontmatter(raw: str, fallback_title: str) -> tuple[str, list[str], str, str]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", raw, re.DOTALL)
    if not match:
        return fallback_title, [], "", raw

    fm_block = match.group(1)
    body = raw[match.end():]
    title = fallback_title
    tags: list[str] = []
    resumo = ""

    for line in fm_block.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip().lower()
        val = val.strip().strip('"').strip("'")
        if key in ("titulo", "title") and val:
            title = val
        elif key == "resumo" and val:
            resumo = val
        elif key == "tags" and val:
            cleaned = val.strip("[]")
            tags = [t.strip().strip('"').strip("'") for t in cleaned.split(",") if t.strip()]

    return title, tags, resumo, body


def load_notes(vault: Path, folder_filter: str | None = None) -> list[BrainNote]:
    notes: list[BrainNote] = []
    if not vault.exists():
        return notes

    for path in sorted(vault.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(vault).parts):
            continue
        rel = path.relative_to(vault).as_posix()
        if rel == "CLAUDE.md" or path.name.lower() == "readme.md":
            continue
        if folder_filter:
            top_folder = rel.split("/", 1)[0].lower()
            if top_folder != folder_filter.lower():
                continue
        raw = path.read_text(encoding="utf-8", errors="ignore")
        title, tags, resumo, body = parse_frontmatter(raw, path.stem)
        notes.append(
            BrainNote(
                rel_path=rel,
                full_path=path,
                title=title,
                tags=tags,
                resumo=resumo,
                body=body,
                raw_text=raw,
            )
        )
    return notes


def _extract_snippet(note: BrainNote, q_tokens: list[str], max_chars: int = 220) -> str:
    if note.resumo:
        return note.resumo[:max_chars]
    for line in note.body.splitlines():
        clean = line.strip()
        if not clean or clean.startswith("#"):
            continue
        norm_line = normalize_text(clean)
        if any(tok in norm_line for tok in q_tokens):
            return clean[:max_chars]
    first_lines = [ln.strip() for ln in note.body.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return (first_lines[0] if first_lines else "")[:max_chars]


def search_bm25(
    vault: Path,
    query: str,
    top_k: int = 5,
    folder_filter: str | None = None,
) -> list[tuple[float, BrainNote, str]]:
    """Busca BM25 pura em texto simples com peso extra para titulo, tags e resumo."""
    notes = load_notes(vault, folder_filter=folder_filter)
    q_tokens = tokenize(query)
    if not notes or not q_tokens:
        return []

    docs: list[list[str]] = []
    for n in notes:
        # Boost deterministico: titulo (3x), tags (3x), resumo (2x), corpo (1x)
        weighted = (
            tokenize(n.title) * 3
            + tokenize(" ".join(n.tags)) * 3
            + tokenize(n.resumo) * 2
            + tokenize(n.body)
        )
        docs.append(weighted)

    n_docs = len(docs)
    avgdl = sum(len(d) for d in docs) / max(1, n_docs)
    df: Counter[str] = Counter()
    for d in docs:
        for tok in set(d):
            df[tok] += 1

    k1, b = 1.5, 0.75
    scored: list[tuple[float, BrainNote, str]] = []

    for doc, note in zip(docs, notes):
        tf = Counter(doc)
        dl = len(doc)
        score = 0.0
        for tok in q_tokens:
            doc_freq = df.get(tok, 0)
            if doc_freq == 0:
                continue
            idf = math.log((n_docs - doc_freq + 0.5) / (doc_freq + 0.5) + 1.0)
            freq = tf.get(tok, 0)
            score += idf * (freq * (k1 + 1.0)) / (
                freq + k1 * (1.0 - b + b * dl / max(1.0, avgdl))
            )
        if score > 0:
            scored.append((round(score, 3), note, _extract_snippet(note, q_tokens)))

    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[:top_k]


def cmd_search(vault: Path, query: str, top_k: int, folder: str | None) -> int:
    results = search_bm25(vault, query, top_k=top_k, folder_filter=folder)
    if not results:
        print(f"Nenhum resultado encontrado no cofre ({vault}) para: '{query}'")
        return 0

    print(f"=== BUSCA BM25 | '{query}' ({len(results)} resultado(s)) ===")
    for idx, (score, note, snippet) in enumerate(results, start=1):
        tags_str = ", ".join(note.tags) if note.tags else "-"
        print(f"{idx}. ({note.rel_path})  [score={score:.2f}]")
        print(f"   Titulo : {note.title}")
        print(f"   Tags   : {tags_str}")
        print(f"   Resumo : {snippet}")
    return 0


def cmd_capture(vault: Path, title: str, text: str, tags: list[str], resumo: str | None) -> int:
    inbox_dir = vault / "00-Entrada"
    inbox_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    filename = f"{today}-{slugify(title)}.md"
    target = inbox_dir / filename
    counter = 2
    while target.exists():
        target = inbox_dir / f"{today}-{slugify(title)}-{counter}.md"
        counter += 1

    resumo_clean = resumo or text.strip().splitlines()[0][:160]
    tags_yaml = ", ".join(tags) if tags else "inbox"
    content = (
        f"---\n"
        f"titulo: {title}\n"
        f"data: {today}\n"
        f"tags: [{tags_yaml}]\n"
        f"resumo: {resumo_clean}\n"
        f"---\n\n"
        f"# {title}\n\n"
        f"{text.strip()}\n"
    )
    target.write_text(content, encoding="utf-8")
    print(f"Nota capturada em: 00-Entrada/{target.name}")
    return 0


def cmd_inbox(vault: Path) -> int:
    inbox_dir = vault / "00-Entrada"
    if not inbox_dir.exists():
        print("Pasta 00-Entrada/ nao encontrada.")
        return 0
    items = [p for p in sorted(inbox_dir.iterdir()) if p.is_file() and p.name.lower() != "readme.md"]
    if not items:
        print("00-Entrada/ esta vazia (nenhum item pendente para triagem).")
        return 0
    print(f"=== 00-Entrada ({len(items)} item(ns) pendente(s)) ===")
    for p in items:
        first_line = ""
        for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = ln.strip()
            if s and not s.startswith("---"):
                first_line = s[:100]
                break
        print(f"- {p.name}: {first_line}")
    return 0


def cmd_append_memory(vault: Path, filename: str, line: str) -> int:
    mem_file = vault / "Memoria" / filename
    mem_file.parent.mkdir(parents=True, exist_ok=True)
    if not mem_file.exists():
        mem_file.write_text(f"# {filename.replace('.md', '').capitalize()}\n\n", encoding="utf-8")
    with mem_file.open("a", encoding="utf-8") as fh:
        fh.write(f"- {line}\n")
    print(f"Registrado em Memoria/{filename}: {line}")
    return 0


def cmd_stats(vault: Path) -> int:
    if not vault.exists():
        print(f"Cofre nao encontrado em: {vault}")
        return 1

    claude_md = vault / "CLAUDE.md"
    claude_lines = len(claude_md.read_text(encoding="utf-8").splitlines()) if claude_md.exists() else 0

    by_folder: Counter[str] = Counter()
    total_notes = 0
    for path in vault.rglob("*.md"):
        rel = path.relative_to(vault).as_posix()
        if rel == "CLAUDE.md" or path.name.lower() == "readme.md":
            continue
        folder = rel.split("/", 1)[0] if "/" in rel else "(raiz)"
        by_folder[folder] += 1
        total_notes += 1

    inbox_dir = vault / "00-Entrada"
    inbox_pending = (
        len([p for p in inbox_dir.iterdir() if p.is_file() and p.name.lower() != "readme.md"])
        if inbox_dir.exists()
        else 0
    )

    print("=== SEGUNDO CEREBRO | STATUS DO COFRE ===")
    print(f"Caminho     : {vault}")
    print(f"CLAUDE.md   : {claude_lines}/200 linhas {'(OK)' if claude_lines <= 200 else '(ACIMA DO LIMITE!)'}")
    print(f"Total notas : {total_notes}")
    print(f"00-Entrada  : {inbox_pending} pendente(s)")
    if by_folder:
        print("Por pasta   :")
        for folder, count in sorted(by_folder.items()):
            print(f"  - {folder}/: {count}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CLI do Segundo Cerebro (Markdown + BM25)")
    parser.add_argument("--vault", default=str(DEFAULT_VAULT), help="Caminho raiz do cofre")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Busca BM25 em texto simples no cofre")
    p_search.add_argument("query", help="Pergunta ou palavras-chave")
    p_search.add_argument("--top", type=int, default=5, help="Numero maximo de notas")
    p_search.add_argument("--folder", default=None, help="Filtrar por subpasta (ex: Projetos)")

    p_cap = sub.add_parser("capture", help="Captura nota rapida em 00-Entrada/")
    p_cap.add_argument("title", help="Titulo curto da nota")
    p_cap.add_argument("--text", required=True, help="Conteudo da nota")
    p_cap.add_argument("--tags", default="", help="Tags separadas por virgula")
    p_cap.add_argument("--resumo", default=None, help="Resumo curto (1-2 linhas)")

    sub.add_parser("inbox", help="Lista itens pendentes em 00-Entrada/")

    p_dec = sub.add_parser("decide", help="Registra decisao em Memoria/decisoes.md")
    p_dec.add_argument("--area", required=True)
    p_dec.add_argument("--decision", required=True)
    p_dec.add_argument("--reason", required=True)

    p_lrn = sub.add_parser("learn", help="Registra aprendizado em Memoria/aprendizados.md")
    p_lrn.add_argument("--area", required=True)
    p_lrn.add_argument("--problem", required=True)
    p_lrn.add_argument("--solution", required=True)

    sub.add_parser("stats", help="Mostra saude e estatisticas do cofre")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    vault = Path(args.vault)
    today = date.today().isoformat()

    if args.command == "search":
        return cmd_search(vault, args.query, args.top, args.folder)
    if args.command == "capture":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        return cmd_capture(vault, args.title, args.text, tags, args.resumo)
    if args.command == "inbox":
        return cmd_inbox(vault)
    if args.command == "decide":
        line = f"{today} | [{args.area}] {args.decision} | {args.reason}"
        return cmd_append_memory(vault, "decisoes.md", line)
    if args.command == "learn":
        line = f"{today} | [{args.area}] {args.problem} | {args.solution}"
        return cmd_append_memory(vault, "aprendizados.md", line)
    if args.command == "stats":
        return cmd_stats(vault)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
