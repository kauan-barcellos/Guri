"""Utilitario CLI para Draw.io (.drawio / mxfile XML).

Subcomandos:
  gen       Gera um diagrama .drawio (XML puro descomprimido) a partir de JSON
  audit     Inspeciona paginas, blocos, conexoes e alertas de um arquivo .drawio
  validate  Valida integridade estrutural do XML mxfile/mxGraphModel
  export    Exporta .drawio para PNG, SVG ou PDF usando Draw.io Desktop CLI
"""

import argparse
import base64
import html
import json
import re
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

DRAWIO_CANDIDATES = [
    Path(r"C:\Program Files\draw.io\draw.io.exe"),
    Path.home() / r"AppData\Local\Programs\draw.io\draw.io.exe",
    Path(r"C:\Program Files (x86)\draw.io\draw.io.exe"),
]

PRESETS = {
    "power":    "rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontStyle=1;",
    "mcu":      "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;fontStyle=1;",
    "sensor":   "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontStyle=1;",
    "comm":     "rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;fontStyle=1;",
    "daq":      "rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontStyle=1;",
    "software": "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;",
    "decision": "rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontStyle=1;",
    "neutral":  "rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;",
}

DEFAULT_EDGE_STYLE = "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeWidth=1.5;"


def _clean_html_label(raw: str) -> str:
    if not raw:
        return ""
    txt = html.unescape(raw)
    txt = re.sub(r"<br\s*/?>", " ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", "", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _decode_diagram_model(diag_elem: ET.Element) -> ET.Element | None:
    """Retorna o elemento <mxGraphModel> de uma aba <diagram> (XML puro ou comprimido)."""
    model = diag_elem.find("mxGraphModel")
    if model is not None:
        return model

    raw_text = (diag_elem.text or "").strip()
    if not raw_text:
        return None

    try:
        compressed = base64.b64decode(raw_text)
        # Draw.io usa raw deflate (-zlib.MAX_WBITS) seguido de URL-encode
        inflated = zlib.decompress(compressed, -zlib.MAX_WBITS).decode("utf-8")
        xml_str = urllib.parse.unquote(inflated)
        return ET.fromstring(xml_str)
    except Exception:
        return None


def _parse_drawio(path: Path) -> list[dict]:
    tree = ET.parse(path)
    root = tree.getroot()
    pages = []

    if root.tag == "mxGraphModel":
        diagrams = [root]
    else:
        diagrams = root.findall("diagram")

    for idx, diag in enumerate(diagrams, 1):
        if diag.tag == "mxGraphModel":
            page_name = path.stem
            model = diag
        else:
            page_name = diag.attrib.get("name", f"Pagina {idx}")
            model = _decode_diagram_model(diag)

        nodes = {}
        edges = []
        raw_ids = []
        issues = []

        if model is None:
            issues.append(f"Pagina '{page_name}': nao foi possivel decodificar mxGraphModel.")
        else:
            root_cell = model.find("root")
            if root_cell is not None:
                for cell in root_cell.findall("mxCell"):
                    cid = cell.attrib.get("id", "")
                    raw_ids.append(cid)
                    if cid in ("0", "1"):
                        continue
                    val = _clean_html_label(cell.attrib.get("value", ""))
                    if cell.attrib.get("vertex") == "1":
                        geom = cell.find("mxGeometry")
                        nodes[cid] = {
                            "id": cid,
                            "label": val or f"({cid})",
                            "has_label": bool(val),
                            "x": geom.attrib.get("x", "0") if geom is not None else "?",
                            "y": geom.attrib.get("y", "0") if geom is not None else "?",
                            "has_geom": geom is not None,
                        }
                    elif cell.attrib.get("edge") == "1":
                        edges.append({
                            "id": cid,
                            "source": cell.attrib.get("source", ""),
                            "target": cell.attrib.get("target", ""),
                            "label": val,
                        })

        pages.append({
            "name": page_name,
            "nodes": nodes,
            "edges": edges,
            "raw_ids": raw_ids,
            "issues": issues,
        })
    return pages


def cmd_audit(args) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"Erro: arquivo nao encontrado: {path}", file=sys.stderr)
        return 1

    pages = _parse_drawio(path)
    total_nodes = sum(len(p["nodes"]) for p in pages)
    total_edges = sum(len(p["edges"]) for p in pages)
    console = Console() if HAS_RICH else None

    if console:
        console.print(
            Panel.fit(
                f"[bold cyan]Draw.io // Auditoria de Diagrama[/bold cyan]\n"
                f"[bold]Arquivo:[/bold] {path.name}  |  "
                f"[bold]Páginas:[/bold] {len(pages)}  |  "
                f"[bold]Blocos:[/bold] {total_nodes}  |  "
                f"[bold]Conexões:[/bold] {total_edges}",
                border_style="cyan",
                box=box.ROUNDED,
            )
        )

    for p in pages:
        connected_ids = set()
        for e in p["edges"]:
            if e["source"]:
                connected_ids.add(e["source"])
            if e["target"]:
                connected_ids.add(e["target"])

        if console:
            t_nodes = Table(title=f"Página: {p['name']} — Blocos ({len(p['nodes'])})", box=box.ROUNDED, header_style="bold cyan")
            t_nodes.add_column("ID", style="bold yellow")
            t_nodes.add_column("Rótulo", style="white")
            t_nodes.add_column("Pos (x,y)", style="dim")
            t_nodes.add_column("Status", justify="center")
            for n in p["nodes"].values():
                status = "[green]Conectado[/green]" if n["id"] in connected_ids else "[yellow]Isolado[/yellow]"
                t_nodes.add_row(n["id"], n["label"], f"({n['x']},{n['y']})", status)
            console.print(t_nodes)

            if p["edges"]:
                t_edges = Table(title=f"Página: {p['name']} — Conexões ({len(p['edges'])})", box=box.ROUNDED, header_style="bold green")
                t_edges.add_column("De", style="green")
                t_edges.add_column("Para", style="cyan")
                t_edges.add_column("Rótulo", style="white")
                for e in p["edges"]:
                    src_lbl = p["nodes"][e["source"]]["label"] if e["source"] in p["nodes"] else (e["source"] or "?")
                    tgt_lbl = p["nodes"][e["target"]]["label"] if e["target"] in p["nodes"] else (e["target"] or "?")
                    t_edges.add_row(src_lbl, tgt_lbl, e["label"] or "-")
                console.print(t_edges)
        else:
            print(f"Pagina: {p['name']} | Blocos: {len(p['nodes'])} | Conexoes: {len(p['edges'])}")

    return 0


def cmd_validate(args) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"Erro: arquivo nao encontrado: {path}", file=sys.stderr)
        return 1

    try:
        pages = _parse_drawio(path)
    except ET.ParseError as exc:
        print(f"[ERRO] XML invalido: {exc}", file=sys.stderr)
        return 1

    errors = []
    warnings = []
    for p in pages:
        errors.extend(p["issues"])
        seen = set()
        for cid in p["raw_ids"]:
            if cid in seen:
                errors.append(f"Pagina '{p['name']}': ID duplicado '{cid}'")
            seen.add(cid)

        for n in p["nodes"].values():
            if not n["has_geom"]:
                errors.append(f"Pagina '{p['name']}': bloco '{n['id']}' sem mxGeometry")
            if not n["has_label"]:
                warnings.append(f"Pagina '{p['name']}': bloco '{n['id']}' sem rotulo")

        for e in p["edges"]:
            if e["source"] and e["source"] not in p["nodes"]:
                errors.append(f"Pagina '{p['name']}': aresta '{e['id']}' aponta para source inexistente '{e['source']}'")
            if e["target"] and e["target"] not in p["nodes"]:
                errors.append(f"Pagina '{p['name']}': aresta '{e['id']}' aponta para target inexistente '{e['target']}'")

    print(f"=== DRAW.IO VALIDATOR ({path.name}) ===")
    print(f"Paginas : {len(pages)}")
    print(f"Erros   : {len(errors)}")
    print(f"Avisos  : {len(warnings)}")
    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [ERRO] {e}")

    if errors:
        return 1
    print("STATUS: OK")
    return 0


def cmd_gen(args) -> int:
    spec_path = Path(args.spec)
    if not spec_path.exists():
        print(f"Erro: JSON de especificacao nao encontrado: {spec_path}", file=sys.stderr)
        return 1

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    pages_spec = spec.get("pages")
    if not pages_spec:
        pages_spec = [{
            "name": spec.get("title", "Diagrama 1"),
            "direction": spec.get("direction", "LR"),
            "nodes": spec.get("nodes", []),
            "edges": spec.get("edges", []),
        }]

    mxfile = ET.Element("mxfile", {"host": "Guri", "modified": "2026-12-09", "agent": "Guri-Drawio-Tool", "version": "24.0.0", "type": "device"})

    for pidx, pspec in enumerate(pages_spec, 1):
        diag = ET.SubElement(mxfile, "diagram", {"id": f"page-{pidx}", "name": pspec.get("name", f"Pagina {pidx}")})
        model = ET.SubElement(
            diag,
            "mxGraphModel",
            {
                "dx": "1200",
                "dy": "800",
                "grid": "1",
                "gridSize": "10",
                "guides": "1",
                "tooltips": "1",
                "connect": "1",
                "arrows": "1",
                "fold": "1",
                "page": "1",
                "pageScale": "1",
                "pageWidth": "1169",
                "pageHeight": "827",
            },
        )
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", {"id": "0"})
        ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

        direction = pspec.get("direction", "LR").upper()
        nodes = pspec.get("nodes", [])
        edges = pspec.get("edges", [])

        # Posicionamento automatico limpo em grid de 10 px quando x/y nao sao passados
        for nidx, node in enumerate(nodes):
            nid = str(node["id"])
            label = str(node.get("label", nid))
            preset = node.get("preset", "neutral")
            style = node.get("style") or PRESETS.get(preset, PRESETS["neutral"])
            w = int(node.get("w", 160))
            h = int(node.get("h", 60))

            if "x" in node and "y" in node:
                x, y = int(node["x"]), int(node["y"])
            elif direction == "TB":
                col = nidx % 3
                row = nidx // 3
                x = 80 + col * 240
                y = 60 + row * 130
            else:  # LR
                col = nidx % 4
                row = nidx // 4
                x = 60 + col * 240
                y = 80 + row * 140

            cell = ET.SubElement(root, "mxCell", {"id": nid, "value": label, "style": style, "vertex": "1", "parent": "1"})
            ET.SubElement(cell, "mxGeometry", {"x": str(x), "y": str(y), "width": str(w), "height": str(h), "as": "geometry"})

        for eidx, edge in enumerate(edges, 1):
            eid = str(edge.get("id", f"edge-{eidx}"))
            src = str(edge["from"])
            tgt = str(edge["to"])
            label = str(edge.get("label", ""))
            style = edge.get("style") or DEFAULT_EDGE_STYLE
            cell = ET.SubElement(
                root,
                "mxCell",
                {"id": eid, "value": label, "style": style, "edge": "1", "parent": "1", "source": src, "target": tgt},
            )
            ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(mxfile, space="  ")
    xml_bytes = ET.tostring(mxfile, encoding="utf-8", xml_declaration=True)
    out_path.write_bytes(xml_bytes + b"\n")
    print(f"[OK] Diagrama .drawio gerado: {out_path} ({len(pages_spec)} pagina(s))")
    return 0


def _find_drawio_exe() -> Path | None:
    for p in DRAWIO_CANDIDATES:
        if p.exists():
            return p
    return None


def cmd_export(args) -> int:
    src = Path(args.file)
    if not src.exists():
        print(f"Erro: arquivo nao encontrado: {src}", file=sys.stderr)
        return 1

    exe = _find_drawio_exe()
    if exe is None:
        print("Erro: draw.io.exe nao encontrado nos caminhos padrao do Windows.", file=sys.stderr)
        return 1

    fmt = args.format.lower()
    out_path = Path(args.out) if args.out else src.with_suffix(f".{fmt}")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [str(exe), "-x", "-f", fmt, "-o", str(out_path)]
    if fmt == "png":
        cmd.extend(["--scale", str(args.scale)])
    if args.border is not None:
        cmd.extend(["-b", str(args.border)])
    cmd.append(str(src))

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not out_path.exists():
        print(f"Erro ao exportar via Draw.io CLI (code {proc.returncode}): {proc.stderr or proc.stdout}", file=sys.stderr)
        return 1

    size_kb = out_path.stat().st_size / 1024.0
    print(f"[OK] Exportado: {out_path} ({size_kb:.1f} KB, formato={fmt})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Guri - Utilitario CLI para Draw.io (.drawio)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("gen", help="Gera um arquivo .drawio a partir de um JSON")
    p_gen.add_argument("spec", help="Arquivo JSON com nodes e edges")
    p_gen.add_argument("--out", required=True, help="Caminho de saida .drawio")
    p_gen.set_defaults(func=cmd_gen)

    p_audit = sub.add_parser("audit", help="Audita paginas, blocos e conexoes de um .drawio")
    p_audit.add_argument("file", help="Arquivo .drawio")
    p_audit.set_defaults(func=cmd_audit)

    p_val = sub.add_parser("validate", help="Valida a integridade estrutural de um .drawio")
    p_val.add_argument("file", help="Arquivo .drawio")
    p_val.set_defaults(func=cmd_validate)

    p_exp = sub.add_parser("export", help="Exporta .drawio para PNG, SVG ou PDF via Draw.io Desktop")
    p_exp.add_argument("file", help="Arquivo .drawio")
    p_exp.add_argument("--format", "-f", choices=["png", "svg", "pdf"], default="png", help="Formato de saida")
    p_exp.add_argument("--scale", type=float, default=2.0, help="Escala para PNG (padrao: 2.0)")
    p_exp.add_argument("--border", type=int, default=10, help="Margem em px (padrao: 10)")
    p_exp.add_argument("--out", "-o", help="Arquivo de saida (padrao: mesmo nome com nova extensao)")
    p_exp.set_defaults(func=cmd_export)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
