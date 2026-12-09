"""Utilitario CLI para QElectroTech (.qet e .elmt, schema v0.100.0).

Subcomandos:
  audit        Audita um projeto .qet (folios, BOM, lista de cabos ponto-a-ponto e alertas)
  search-elmt  Pesquisa simbolos na biblioteca local do QElectroTech
  inspect-elmt Inspeciona metadados e terminais de um arquivo .elmt
  gen-elmt     Gera um simbolo .elmt valido (v0.100.0) no grid de 10 px
"""

import argparse
import csv
import os
import sys
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

DEFAULT_QET_ELEMENTS = Path(r"C:\Program Files\QElectroTech\elements")


def _get_console():
    return Console() if HAS_RICH else None


def _extract_element_info(elem_node: ET.Element) -> dict:
    info = {}
    ei = elem_node.find("elementInformations")
    if ei is not None:
        for node in ei.findall("elementInformation"):
            name = node.attrib.get("name", "")
            val = (node.text or "").strip()
            if name and val:
                info[name] = val
    # Fallback para dynamic_texts se label estiver vazio
    if "label" not in info:
        dts = elem_node.find("dynamic_texts")
        if dts is not None:
            for dt in dts.findall("dynamic_text"):
                txt_node = dt.find("text")
                if txt_node is not None and (txt_node.text or "").strip():
                    val = txt_node.text.strip()
                    if val != "_":
                        info["label"] = val
                        break
    return info


def cmd_audit(args) -> int:
    qet_path = Path(args.file)
    if not qet_path.exists():
        print(f"Erro: arquivo nao encontrado: {qet_path}", file=sys.stderr)
        return 1

    tree = ET.parse(qet_path)
    root = tree.getroot()
    proj_title = root.attrib.get("title", qet_path.stem)
    proj_ver = root.attrib.get("version", "N/A")

    diagrams = root.findall("diagram")
    bom_rows = []
    wire_rows = []
    warnings = []

    for idx, diag in enumerate(diagrams, 1):
        folio_title = diag.attrib.get("title", f"Folio {idx}")
        folio_num = diag.attrib.get("folio", str(idx))

        # Mapa de terminal_id -> (tag_elemento, nome_terminal)
        term_map = {}
        elems_node = diag.find("elements")
        if elems_node is not None:
            for el in elems_node.findall("element"):
                info = _extract_element_info(el)
                el_type = el.attrib.get("type", "").split("/")[-1].replace(".elmt", "")
                tag = info.get("label") or info.get("designation") or f"({el_type})"
                if not info.get("label") and not info.get("designation"):
                    warnings.append(f"Folio {idx} ({folio_title}): elemento '{el_type}' sem TAG em ({el.attrib.get('x')},{el.attrib.get('y')})")

                bom_rows.append({
                    "folio": f"{idx} - {folio_title}",
                    "tag": tag,
                    "tipo": el_type,
                    "fabricante": info.get("manufacturer", ""),
                    "codigo": info.get("manufacturer_reference", ""),
                    "descricao": info.get("description", "") or info.get("comment", ""),
                })

                terms_node = el.find("terminals")
                if terms_node is not None:
                    for t in terms_node.findall("terminal"):
                        tid = t.attrib.get("id")
                        tname = t.attrib.get("name", "") or f"P{tid}"
                        if tid:
                            term_map[tid] = f"{tag}:{tname}"

        conds_node = diag.find("conductors")
        if conds_node is not None:
            for c in conds_node.findall("conductor"):
                t1 = c.attrib.get("terminal1", "")
                t2 = c.attrib.get("terminal2", "")
                num = c.attrib.get("num", "").strip()
                cable = c.attrib.get("cable", "").strip()
                sec = c.attrib.get("conductor_section", "").strip()
                color = c.attrib.get("conductor_color", "").strip()
                func = c.attrib.get("function", "").strip()
                wire_rows.append({
                    "folio": f"{idx} - {folio_title}",
                    "num": num or "-",
                    "de": term_map.get(t1, f"term:{t1}"),
                    "para": term_map.get(t2, f"term:{t2}"),
                    "cabo": cable,
                    "secao": sec,
                    "cor": color,
                    "funcao": func,
                })

    console = _get_console()
    if console:
        console.print(
            Panel.fit(
                f"[bold cyan]QElectroTech // Auditoria de Projeto[/bold cyan]\n"
                f"[bold]Projeto:[/bold] {proj_title} (v{proj_ver})  |  "
                f"[bold]Fólios:[/bold] {len(diagrams)}  |  "
                f"[bold]Elementos:[/bold] {len(bom_rows)}  |  "
                f"[bold]Condutores:[/bold] {len(wire_rows)}",
                border_style="cyan",
                box=box.ROUNDED,
            )
        )

        t_bom = Table(title="Componentes / BOM", box=box.ROUNDED, header_style="bold cyan")
        t_bom.add_column("Fólio", style="dim", max_width=20)
        t_bom.add_column("TAG", style="bold yellow")
        t_bom.add_column("Símbolo", style="white")
        t_bom.add_column("Fabricante / Código", style="cyan")
        t_bom.add_column("Descrição", style="dim white")
        for r in bom_rows[:50]:
            fab_cod = " / ".join(x for x in (r["fabricante"], r["codigo"]) if x)
            t_bom.add_row(r["folio"], r["tag"], r["tipo"], fab_cod, r["descricao"])
        console.print(t_bom)
        if len(bom_rows) > 50:
            console.print(f"[dim]... exibindo 50 de {len(bom_rows)} elementos (use --csv para exportar tudo).[/dim]")

        t_wire = Table(title="Lista de Fiação (Ponto-a-Ponto)", box=box.ROUNDED, header_style="bold green")
        t_wire.add_column("Fólio", style="dim", max_width=18)
        t_wire.add_column("Fio/Num", style="bold white")
        t_wire.add_column("De", style="green")
        t_wire.add_column("Para", style="cyan")
        t_wire.add_column("Cabo / Seção / Cor", style="dim")
        for w in wire_rows[:50]:
            spec = " | ".join(x for x in (w["cabo"], w["secao"], w["cor"]) if x)
            t_wire.add_row(w["folio"], w["num"], w["de"], w["para"], spec)
        console.print(t_wire)
        if len(wire_rows) > 50:
            console.print(f"[dim]... exibindo 50 de {len(wire_rows)} condutores (use --csv para exportar tudo).[/dim]")

        if warnings:
            console.print(f"\n[bold yellow]Alertas encontrados ({len(warnings)}):[/bold yellow]")
            for w in warnings[:10]:
                console.print(f"  * {w}")
            if len(warnings) > 10:
                console.print(f"  [dim]... e mais {len(warnings) - 10} alerta(s).[/dim]")
    else:
        print(f"Projeto: {proj_title} (v{proj_ver}) | Folios: {len(diagrams)} | Elementos: {len(bom_rows)} | Condutores: {len(wire_rows)}")

    if args.csv:
        out_dir = Path(args.csv)
        out_dir.mkdir(parents=True, exist_ok=True)
        bom_csv = out_dir / f"{qet_path.stem}_bom.csv"
        wire_csv = out_dir / f"{qet_path.stem}_wirelist.csv"
        with open(bom_csv, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["folio", "tag", "tipo", "fabricante", "codigo", "descricao"], delimiter=";")
            writer.writeheader()
            writer.writerows(bom_rows)
        with open(wire_csv, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["folio", "num", "de", "para", "cabo", "secao", "cor", "funcao"], delimiter=";")
            writer.writeheader()
            writer.writerows(wire_rows)
        print(f"CSV exportados: {bom_csv} e {wire_csv}")

    return 0


def cmd_search_elmt(args) -> int:
    base = Path(args.elements_dir)
    if not base.exists():
        print(f"Erro: pasta de elementos nao encontrada: {base}", file=sys.stderr)
        return 1

    term = args.query.lower()
    matches = []
    for dp, _, files in os.walk(base):
        for fn in files:
            if not fn.endswith(".elmt"):
                continue
            rel = Path(dp, fn).relative_to(base).as_posix()
            if term in rel.lower():
                matches.append(rel)
                if len(matches) >= args.top:
                    break
        if len(matches) >= args.top:
            break

    console = _get_console()
    if console:
        table = Table(title=f"Busca na Biblioteca QET ('{args.query}')", box=box.ROUNDED, header_style="bold cyan")
        table.add_column("#", style="dim", width=4)
        table.add_column("Caminho Relativo (.elmt)", style="white")
        for i, m in enumerate(matches, 1):
            table.add_row(str(i), m)
        console.print(table)
    else:
        for m in matches:
            print(m)
    return 0


def cmd_inspect_elmt(args) -> int:
    p = Path(args.file)
    if not p.exists():
        print(f"Erro: arquivo nao encontrado: {p}", file=sys.stderr)
        return 1

    tree = ET.parse(p)
    root = tree.getroot()
    names = {n.attrib.get("lang", "?"): (n.text or "").strip() for n in root.findall("./names/name")}
    terms = root.findall("./description/terminal")

    console = _get_console()
    if console:
        console.print(
            Panel.fit(
                f"[bold cyan]{p.name}[/bold cyan]  (v{root.attrib.get('version')})\n"
                f"[bold]Dimensões:[/bold] {root.attrib.get('width')}x{root.attrib.get('height')} px  |  "
                f"[bold]Hotspot:[/bold] ({root.attrib.get('hotspot_x')}, {root.attrib.get('hotspot_y')})\n"
                f"[bold]Nomes:[/bold] pt='{names.get('pt', '-')}' | en='{names.get('en', '-')}'",
                border_style="cyan",
                box=box.ROUNDED,
            )
        )
        t = Table(title=f"Terminais ({len(terms)})", box=box.ROUNDED, header_style="bold green")
        t.add_column("Nome", style="bold yellow")
        t.add_column("X", justify="right")
        t.add_column("Y", justify="right")
        t.add_column("Orientação", justify="center")
        t.add_column("Tipo")
        for node in terms:
            t.add_row(
                node.attrib.get("name", ""),
                node.attrib.get("x", ""),
                node.attrib.get("y", ""),
                node.attrib.get("orientation", ""),
                node.attrib.get("type", "Generic"),
            )
        console.print(t)
    else:
        print(p.name, root.attrib, "terminals:", len(terms))
    return 0


def _split_pins(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


def cmd_gen_elmt(args) -> int:
    left_pins = _split_pins(args.left)
    right_pins = _split_pins(args.right)
    top_pins = _split_pins(args.top)
    bottom_pins = _split_pins(args.bottom)

    if not any((left_pins, right_pins, top_pins, bottom_pins)):
        print("Erro: informe ao menos um pino (--left, --right, --top ou --bottom).", file=sys.stderr)
        return 1

    pitch = 20  # Multiplo de 10 px (grid oficial QET)
    max_side = max(len(left_pins), len(right_pins), 1)
    max_tb = max(len(top_pins), len(bottom_pins), 1)

    box_w = max(100, (max_tb + 1) * pitch)
    # Garantir multiplo de 20 para centralizacao limpa no grid de 10 px
    if box_w % 20 != 0:
        box_w += 10
    box_h = max(60, (max_side + 1) * pitch)
    if box_h % 20 != 0:
        box_h += 10

    x0 = -(box_w // 2)
    y0 = -(box_h // 2)

    total_w = box_w + 40
    total_h = box_h + 40
    hot_x = total_w // 2
    hot_y = total_h // 2

    root = ET.Element(
        "definition",
        {
            "version": "0.100.0",
            "type": "element",
            "link_type": "simple",
            "width": str(total_w),
            "height": str(total_h),
            "hotspot_x": str(hot_x),
            "hotspot_y": str(hot_y),
        },
    )

    ET.SubElement(root, "uuid", {"uuid": f"{{{uuid.uuid4()}}}"})
    names = ET.SubElement(root, "names")
    n_pt = ET.SubElement(names, "name", {"lang": "pt"})
    n_pt.text = args.name
    n_en = ET.SubElement(names, "name", {"lang": "en"})
    n_en.text = args.name

    ei = ET.SubElement(root, "elementInformations")
    if args.manufacturer:
        m_node = ET.SubElement(ei, "elementInformation", {"show": "1", "name": "manufacturer"})
        m_node.text = args.manufacturer
    if args.code:
        c_node = ET.SubElement(ei, "elementInformation", {"show": "1", "name": "manufacturer_reference"})
        c_node.text = args.code

    info = ET.SubElement(root, "informations")
    info.text = "Gerado automaticamente pelo Guri (skill qelectrotech)"

    desc = ET.SubElement(root, "description")

    # Caixa principal do componente
    ET.SubElement(
        desc,
        "rect",
        {
            "x": str(x0),
            "y": str(y0),
            "width": str(box_w),
            "height": str(box_h),
            "rx": "0",
            "ry": "0",
            "antialias": "false",
            "style": "line-style:normal;line-weight:normal;filling:none;color:black",
        },
    )

    # Titulo interno do bloco
    ET.SubElement(
        desc,
        "text",
        {
            "x": str(x0 + 6),
            "y": str(y0 + 12),
            "text": args.name,
            "rotation": "0",
            "color": "#000000",
            "font": "Liberation Sans,8,-1,5,75,0,0,0,0,0,Bold",
        },
    )

    # TAG dinamica acima da caixa
    dt = ET.SubElement(
        desc,
        "dynamic_text",
        {
            "x": str(x0),
            "y": str(y0 - 22),
            "z": "1",
            "text_width": "-1",
            "Halignment": "AlignLeft",
            "Valignment": "AlignTop",
            "frame": "false",
            "rotation": "0",
            "keep_visual_rotation": "true",
            "text_from": "ElementInfo",
            "uuid": f"{{{uuid.uuid4()}}}",
            "font": "Liberation Sans,9,-1,5,50,0,0,0,0,0,Regular",
        },
    )
    dt_txt = ET.SubElement(dt, "text")
    dt_txt.text = "_"
    dt_info = ET.SubElement(dt, "info_name")
    dt_info.text = "label"

    def _add_pin(pin_name: str, tx: int, ty: int, lx1: int, ly1: int, lx2: int, ly2: int, orient: str, text_x: int, text_y: int):
        ET.SubElement(
            desc,
            "line",
            {
                "x1": str(lx1),
                "y1": str(ly1),
                "x2": str(lx2),
                "y2": str(ly2),
                "end1": "none",
                "end2": "none",
                "length1": "1.5",
                "length2": "1.5",
                "antialias": "false",
                "style": "line-style:normal;line-weight:normal;filling:none;color:black",
            },
        )
        ET.SubElement(
            desc,
            "text",
            {
                "x": str(text_x),
                "y": str(text_y),
                "text": pin_name,
                "rotation": "0",
                "color": "#000000",
                "font": "Liberation Sans,7,-1,5,50,0,0,0,0,0,Regular",
            },
        )
        ET.SubElement(
            desc,
            "terminal",
            {
                "uuid": f"{{{uuid.uuid4()}}}",
                "name": pin_name,
                "x": str(tx),
                "y": str(ty),
                "orientation": orient,
                "type": "Generic",
            },
        )

    for i, pin in enumerate(left_pins):
        py = y0 + pitch * (i + 1)
        _add_pin(pin, x0 - 10, py, x0 - 10, py, x0, py, "w", x0 + 4, py + 3)

    for i, pin in enumerate(right_pins):
        py = y0 + pitch * (i + 1)
        _add_pin(pin, x0 + box_w + 10, py, x0 + box_w, py, x0 + box_w + 10, py, "e", x0 + box_w - 28, py + 3)

    for i, pin in enumerate(top_pins):
        px = x0 + pitch * (i + 1)
        _add_pin(pin, px, y0 - 10, px, y0 - 10, px, y0, "n", px - 8, y0 + 18)

    for i, pin in enumerate(bottom_pins):
        px = x0 + pitch * (i + 1)
        _add_pin(pin, px, y0 + box_h + 10, px, y0 + box_h, px, y0 + box_h + 10, "s", px - 8, y0 + box_h - 6)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="    ")
    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=False)
    out_path.write_bytes(xml_bytes + b"\n")

    total_pins = len(left_pins) + len(right_pins) + len(top_pins) + len(bottom_pins)
    print(f"[OK] Simbolo .elmt gerado: {out_path} ({total_w}x{total_h} px, {total_pins} terminais, schema v0.100.0)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Guri - Utilitario CLI para QElectroTech (.qet / .elmt)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_audit = sub.add_parser("audit", help="Audita um projeto .qet e exibe BOM + lista de cabos")
    p_audit.add_argument("file", help="Caminho para o arquivo .qet")
    p_audit.add_argument("--csv", help="Pasta opcional para exportar BOM e lista de cabos em CSV")
    p_audit.set_defaults(func=cmd_audit)

    p_search = sub.add_parser("search-elmt", help="Busca simbolos .elmt na biblioteca local do QET")
    p_search.add_argument("query", help="Termo de busca (ex: contactor, relay, terminal, plc)")
    p_search.add_argument("--top", type=int, default=15, help="Numero maximo de resultados")
    p_search.add_argument("--elements-dir", default=str(DEFAULT_QET_ELEMENTS), help="Pasta de elementos do QET")
    p_search.set_defaults(func=cmd_search_elmt)

    p_insp = sub.add_parser("inspect-elmt", help="Inspeciona um arquivo .elmt e lista seus terminais")
    p_insp.add_argument("file", help="Caminho para o arquivo .elmt")
    p_insp.set_defaults(func=cmd_inspect_elmt)

    p_gen = sub.add_parser("gen-elmt", help="Gera um simbolo .elmt (v0.100.0) no grid de 10 px")
    p_gen.add_argument("--name", required=True, help="Nome do componente")
    p_gen.add_argument("--out", required=True, help="Caminho de saida do arquivo .elmt")
    p_gen.add_argument("--left", help="Pinos a esquerda separados por virgula (ex: 24V,GND,TX,RX)")
    p_gen.add_argument("--right", help="Pinos a direita separados por virgula")
    p_gen.add_argument("--top", help="Pinos no topo separados por virgula")
    p_gen.add_argument("--bottom", help="Pinos na base separados por virgula")
    p_gen.add_argument("--manufacturer", default="", help="Fabricante opcional")
    p_gen.add_argument("--code", default="", help="Codigo do fabricante opcional")
    p_gen.set_defaults(func=cmd_gen_elmt)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
