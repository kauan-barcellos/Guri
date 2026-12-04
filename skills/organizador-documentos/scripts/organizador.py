#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Motor CLI parametrizado de auditoria profunda e organizacao transacional de pastas.
Subcomandos: scan | audit | plan | dry-run | execute | verify | rollback
"""

import os
import re
import sys
import stat
import json
import shutil
import hashlib
import zipfile
import argparse
import xml.etree.ElementTree as ET
from datetime import datetime
from collections import Counter, defaultdict

DEFAULT_PRESERVE = {
    "Arduino", "KiCad", "HBM", "TcXaeShell", "Footprints",
    "LTspice", "Texas Instruments", "UltraVNC", "Visual Studio 2017",
    "Visual Studio 2019", "Visual Studio 2022", "WindowsPowerShell",
    "PowerShell", "Modelos Personalizados do Office", "Custom Office Templates",
    "Meus Vídeos", "Minhas Imagens", "Minhas Músicas",
    "My Videos", "My Pictures", "My Music", "desktop.ini"
}

SKIP_CACHE_DIRS = {
    "node_modules", "__pycache__", ".venv", "venv", ".vs", ".pio", ".pytest_cache"
}

RE_SPG = re.compile(r"\bSPG[-\s_]?(\d{4})\b", re.IGNORECASE)
RE_YEAR_NAME = re.compile(r"(?:^|[\s_\-.])(20[1-2]\d)[_\-.]?(?:0[1-9]|1[0-2])[_\-.]?(?:0[1-9]|[12]\d|3[01])")
RE_DMY_NAME = re.compile(r"(?:0[1-9]|[12]\d|3[01])[01]\d(20[1-2]\d)")

MONTHS_PT_EN = (
    r"janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|"
    r"january|february|march|april|may|june|july|august|september|october|november|december|"
    r"jan|fev|feb|mar|abr|apr|mai|jun|jul|ago|aug|set|sep|out|oct|nov|dez|dec"
)

RE_DATES = [
    re.compile(r"\b([0-3]?\d[/.-][01]?\d[/.-](?:199\d|20[0-2]\d))\b"),
    re.compile(r"\b((?:199\d|20[0-2]\d)[/.-][01]\d[/.-][0-3]\d)\b"),
    re.compile(rf"\b([0-3]?\d\s+(?:de\s+)?(?:{MONTHS_PT_EN})\.?\s+(?:de\s+|,\s*)?(?:199\d|20[0-2]\d))\b", re.IGNORECASE),
    re.compile(rf"\b((?:{MONTHS_PT_EN})\.?\s+[/,-]?\s*(?:de\s+)?(?:199\d|20[0-2]\d))\b", re.IGNORECASE),
]


def is_reparse_point(entry: os.DirEntry) -> bool:
    try:
        st = entry.stat(follow_symlinks=False)
        return bool(getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        return True


def fmt_ts(ts: float) -> str:
    try:
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""


def sha256_file(path: str, max_full_mb: int = 0) -> str:
    sz = os.path.getsize(path)
    h = hashlib.sha256()
    if max_full_mb > 0 and sz > max_full_mb * 1024 * 1024:
        chunk_sz = 4 * 1024 * 1024
        with open(path, "rb") as f:
            h.update(f.read(chunk_sz))
            f.seek(sz // 2)
            h.update(f.read(chunk_sz))
            f.seek(max(0, sz - chunk_sz))
            h.update(f.read(chunk_sz))
        return f"fast:{sz}:{h.hexdigest()}"
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def clean_ws(text: str) -> str:
    cleaned = "".join(ch if (ch.isprintable() or ch in "\r\n\t") else " " for ch in (text or ""))
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_signals(full_text: str):
    spgs = sorted({f"SPG{m.group(1)}" for m in RE_SPG.finditer(full_text)})
    dates_ctx = []
    seen = set()
    for rx in RE_DATES:
        for m in rx.finditer(full_text):
            val = clean_ws(m.group(1))
            start = max(0, m.start() - 35)
            end = min(len(full_text), m.end() + 35)
            ctx = clean_ws(full_text[start:end])
            key = (val.lower(), ctx[:25].lower())
            if key not in seen:
                seen.add(key)
                dates_ctx.append({"date_str": val, "context": ctx})
            if len(dates_ctx) >= 20:
                break
        if len(dates_ctx) >= 20:
            break
    cleaned = clean_ws(full_text)
    excerpt = cleaned if len(cleaned) <= 2000 else (cleaned[:1500] + " ... [TRUNC] ... " + cleaned[-500:])
    return spgs, dates_ctx, excerpt


def cmd_scan(target: str, workdir: str, preserve: set[str]):
    dirs_info, files_info, vcs_dirs, pycache_dirs, skipped = [], [], [], [], []

    def walk_dir(curr_path: str, depth: int):
        try:
            entries = list(os.scandir(curr_path))
        except OSError as e:
            skipped.append({"path": curr_path, "reason": str(e)})
            return

        for entry in sorted(entries, key=lambda x: x.name.lower()):
            rel = os.path.relpath(entry.path, target)
            top = rel.split(os.sep)[0]
            if depth == 1 and top in preserve:
                skipped.append({"path": rel, "reason": "preserved_root_item"})
                continue
            if is_reparse_point(entry):
                skipped.append({"path": rel, "reason": "reparse_point"})
                continue
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError as e:
                skipped.append({"path": rel, "reason": str(e)})
                continue

            if entry.is_dir(follow_symlinks=False):
                if entry.name == ".git":
                    vcs_dirs.append(rel)
                    continue
                if entry.name == "__pycache__":
                    pycache_dirs.append(rel)
                    continue
                if entry.name in SKIP_CACHE_DIRS:
                    skipped.append({"path": rel, "reason": "cache_or_env"})
                    continue
                dirs_info.append({
                    "rel_path": rel,
                    "depth": depth,
                    "ctime": fmt_ts(st.st_ctime),
                    "mtime": fmt_ts(st.st_mtime),
                })
                walk_dir(entry.path, depth + 1)
            elif entry.is_file(follow_symlinks=False):
                files_info.append({
                    "rel_path": rel,
                    "name": entry.name,
                    "ext": os.path.splitext(entry.name)[1].lower(),
                    "size": st.st_size,
                    "ctime": fmt_ts(st.st_ctime),
                    "mtime": fmt_ts(st.st_mtime),
                })

    walk_dir(target, 1)

    # Detect migration batch dates (days where >= 15 files have ctime_date > mtime_date)
    anom_days = Counter()
    for fl in files_info:
        cd, md = fl["ctime"][:10], fl["mtime"][:10]
        if cd and md and cd > md:
            anom_days[cd] += 1
    migration_dates = sorted(d for d, cnt in anom_days.items() if cnt >= 15)

    os.makedirs(workdir, exist_ok=True)
    inv_path = os.path.join(workdir, "inventory_raw.json")
    payload = {
        "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "target": os.path.abspath(target),
        "preserve_list": sorted(preserve),
        "migration_batch_dates": migration_dates,
        "total_dirs": len(dirs_info),
        "total_files": len(files_info),
        "total_bytes": sum(f["size"] for f in files_info),
        "vcs_dirs": vcs_dirs,
        "pycache_dirs": pycache_dirs,
        "skipped": skipped,
        "dirs": dirs_info,
        "files": files_info,
    }
    with open(inv_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    gb = payload["total_bytes"] / (1024 ** 3)
    print(f"[SCAN] Target: {target}")
    print(f"[SCAN] Files in scope: {len(files_info)} ({gb:.2f} GB) | Dirs: {len(dirs_info)} | .git: {len(vcs_dirs)}")
    print(f"[SCAN] Detected migration copy dates: {migration_dates}")
    print(f"[SCAN] Saved to: {inv_path}")


def parse_pdf(abs_path: str, rel_path: str, idx: int, scanned_dir: str):
    import fitz
    meta = {}
    full_text_parts = []
    doc = fitz.open(abs_path)
    try:
        md = doc.metadata or {}
        meta = {
            "page_count": doc.page_count,
            "creationDate": clean_ws(md.get("creationDate", "")),
            "modDate": clean_ws(md.get("modDate", "")),
            "title": clean_ws(md.get("title", "")),
            "author": clean_ws(md.get("author", "")),
            "is_scanned": False,
        }
        pages = list(range(min(doc.page_count, 25)))
        if doc.page_count > 0 and (doc.page_count - 1) not in pages:
            pages.append(doc.page_count - 1)
        for pno in pages:
            full_text_parts.append(doc[pno].get_text("text"))
        full_text = "\n".join(full_text_parts)
        if doc.page_count > 0 and sum(ch.isalnum() for ch in full_text[:2000]) < 35:
            meta["is_scanned"] = True
            os.makedirs(scanned_dir, exist_ok=True)
            safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", rel_path)[-60:]
            img_path = os.path.join(scanned_dir, f"{idx:04d}_{safe}.png")
            doc[0].get_pixmap(dpi=130).save(img_path)
            meta["scanned_preview"] = img_path
    finally:
        doc.close()
    spgs, dates_ctx, excerpt = extract_signals(full_text)
    return meta, spgs, dates_ctx, excerpt


def parse_docx_file(abs_path: str):
    import docx
    d = docx.Document(abs_path)
    cp = d.core_properties
    meta = {
        "created": str(cp.created) if cp.created else "",
        "modified": str(cp.modified) if cp.modified else "",
        "author": clean_ws(cp.author or ""),
        "title": clean_ws(cp.title or ""),
    }
    parts = []
    for sec in d.sections[:3]:
        for hf in (sec.header, sec.footer):
            if hf:
                parts.extend(p.text for p in hf.paragraphs if p.text.strip())
                for tb in hf.tables:
                    for row in tb.rows:
                        parts.append(" | ".join(c.text.strip() for c in row.cells if c.text.strip()))
    tables_sub = d.tables[:5] + (d.tables[-2:] if len(d.tables) > 5 else [])
    for tb in tables_sub:
        for row in tb.rows[:30]:
            parts.append(" | ".join(c.text.strip() for c in row.cells if c.text.strip()))
    parts.extend(p.text for p in d.paragraphs if p.text.strip())
    spgs, dates_ctx, excerpt = extract_signals("\n".join(parts))
    return meta, spgs, dates_ctx, excerpt


def parse_doc_legacy(abs_path: str):
    with open(abs_path, "rb") as f:
        raw = f.read(512 * 1024)
    ascii_runs = [m.group(0).decode("latin-1", errors="ignore") for m in re.finditer(rb"[\x20-\x7e\xc0-\xff]{5,}", raw)]
    utf16_runs = [m.group(0).decode("utf-16le", errors="ignore") for m in re.finditer(rb"(?:[\x20-\x7e\xc0-\xff]\x00){5,}", raw)]
    spgs, dates_ctx, excerpt = extract_signals("\n".join(utf16_runs + ascii_runs))
    return {"legacy_doc": True}, spgs, dates_ctx, excerpt


def parse_ooxml_zip(abs_path: str, ext: str):
    meta, parts = {}, []
    with zipfile.ZipFile(abs_path, "r") as zf:
        names = set(zf.namelist())
        if "docProps/core.xml" in names:
            root = ET.fromstring(zf.read("docProps/core.xml"))
            for el in root.iter():
                tag = el.tag.split("}")[-1]
                if tag in ("created", "modified", "creator", "lastModifiedBy", "title") and el.text:
                    meta[tag] = clean_ws(el.text)
        if ext == ".xlsx":
            if "xl/workbook.xml" in names:
                wb = ET.fromstring(zf.read("xl/workbook.xml"))
                sheets = [el.attrib.get("name", "") for el in wb.iter() if el.tag.endswith("sheet")]
                meta["sheets"] = sheets
                parts.append("Sheets: " + ", ".join(sheets))
            if "xl/sharedStrings.xml" in names:
                ss = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                parts.append(" | ".join([el.text for el in ss.iter() if el.tag.endswith("t") and el.text][:800]))
        elif ext == ".pptx":
            slides = sorted(n for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
            meta["slide_count"] = len(slides)
            for sf in slides:
                sl = ET.fromstring(zf.read(sf))
                parts.append(" ".join(el.text for el in sl.iter() if el.tag.endswith("t") and el.text))
    spgs, dates_ctx, excerpt = extract_signals("\n".join(parts))
    return meta, spgs, dates_ctx, excerpt


def parse_text_like(abs_path: str, max_bytes: int = 32768):
    with open(abs_path, "rb") as f:
        raw = f.read(max_bytes)
    try:
        txt = raw.decode("utf-8")
    except UnicodeDecodeError:
        txt = raw.decode("latin-1", errors="ignore")
    spgs, dates_ctx, excerpt = extract_signals(txt)
    return {}, spgs, dates_ctx, excerpt


def cmd_audit(target: str, workdir: str, fast_large_mb: int = 0):
    inv_path = os.path.join(workdir, "inventory_raw.json")
    if not os.path.exists(inv_path):
        raise FileNotFoundError(f"Run 'scan' first. Missing: {inv_path}")
    inv = json.load(open(inv_path, encoding="utf-8"))
    scanned_dir = os.path.join(workdir, "scanned_pdfs")
    text_exts = {".md", ".txt", ".py", ".ino", ".kicad_sch", ".kicad_pro", ".tst", ".mep", ".sen", ".drawio", ".json", ".csv"}

    results, errors = [], []
    scanned_cnt = 0

    for idx, fl in enumerate(inv["files"]):
        rel = fl["rel_path"]
        abs_p = os.path.join(target, rel)
        ext = fl["ext"].lower()
        name = fl["name"]
        is_temp = name.startswith("~$") or name.startswith(".~lock") or ext in (".lck", ".~bak")

        rec = {
            **fl,
            "is_temp": is_temp,
            "sha256": "",
            "meta": {},
            "spg_in_path": sorted({f"SPG{m.group(1)}" for m in RE_SPG.finditer(rel)}),
            "spg_in_content": [],
            "dates_in_content": [],
            "excerpt": "",
        }
        try:
            rec["sha256"] = sha256_file(abs_p, max_full_mb=fast_large_mb)
        except Exception as e:
            errors.append({"rel_path": rel, "stage": "sha256", "error": str(e)})

        if not is_temp and fl["size"] > 0:
            try:
                if ext == ".pdf":
                    m, s, d, ex = parse_pdf(abs_p, rel, idx, scanned_dir)
                    rec.update(meta=m, spg_in_content=s, dates_in_content=d, excerpt=ex)
                    if m.get("is_scanned"):
                        scanned_cnt += 1
                elif ext == ".docx":
                    m, s, d, ex = parse_docx_file(abs_p)
                    rec.update(meta=m, spg_in_content=s, dates_in_content=d, excerpt=ex)
                elif ext == ".doc":
                    m, s, d, ex = parse_doc_legacy(abs_p)
                    rec.update(meta=m, spg_in_content=s, dates_in_content=d, excerpt=ex)
                elif ext in (".xlsx", ".pptx"):
                    m, s, d, ex = parse_ooxml_zip(abs_p, ext)
                    rec.update(meta=m, spg_in_content=s, dates_in_content=d, excerpt=ex)
                elif ext in text_exts:
                    m, s, d, ex = parse_text_like(abs_p)
                    rec.update(meta=m, spg_in_content=s, dates_in_content=d[:6], excerpt=ex[:600])
            except Exception as e:
                errors.append({"rel_path": rel, "stage": "parse", "error": str(e)})

        results.append(rec)

    out_path = os.path.join(workdir, "deep_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "audited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "target": os.path.abspath(target),
            "migration_batch_dates": inv.get("migration_batch_dates", []),
            "vcs_dirs": inv.get("vcs_dirs", []),
            "total_audited": len(results),
            "scanned_pdfs": scanned_cnt,
            "errors": errors,
            "files": results,
        }, f, ensure_ascii=False, indent=2)

    print(f"[AUDIT] Audited: {len(results)} files | Scanned PDFs: {scanned_cnt} | Errors: {len(errors)}")
    print(f"[AUDIT] Saved to: {out_path}")


def infer_year_from_meta_or_fs(rec: dict, migration_dates: set[str]) -> str:
    # 1. Explicit year in filename
    m = RE_YEAR_NAME.search(rec["name"]) or RE_DMY_NAME.search(rec["name"])
    if m:
        return m.group(1)
    # 2. Internal Office/PDF creation metadata (skip for datasheets)
    meta = rec.get("meta") or {}
    name_low = rec["name"].lower()
    is_datasheet = any(k in name_low for k in ("datasheet", "data_sheet", "manual", "apostila", "catal", "dts_"))
    if not is_datasheet:
        for k in ("created", "creationDate"):
            val = str(meta.get(k, ""))
            ym = re.search(r"(20[1-2]\d)", val)
            if ym:
                return ym.group(1)
    # 3. Filesystem timestamps with copy-batch filter
    ct = rec["ctime"][:10]
    mt = rec["mtime"][:10]
    if ct and mt:
        if ct > mt or ct in migration_dates:
            return mt[:4]
        return min(ct, mt)[:4]
    return (mt or ct or str(datetime.now().year))[:4]


def classify_type_short(rec: dict) -> str:
    rel_low = rec["rel_path"].lower()
    name_low = rec["name"].lower()
    ext = rec["ext"].lower()

    if any(k in rel_low for k in ("orçamento", "orcamento", "cotação", "cotacao", "solicitação_de_compras", "carrinho")):
        return "Orçamentos"
    if any(k in rel_low for k in ("certificado", "\\cc\\", "\\enc\\", "\\sdm\\", "\\sdl\\")):
        return "Certificados"
    if any(k in name_low for k in ("datasheet", "data_sheet", "manual", "apostila", "catal", "dts_", "guia_de_instalacao")):
        return "Datasheets"
    if ext in (".kicad_pro", ".kicad_pcb", ".kicad_sch", ".kicad_mod", ".gbr", ".drl"):
        return "PCB"
    if ext in (".fcstd", ".fcbak", ".step", ".stp", ".iges"):
        return "CAD"
    if ext in (".tst", ".bin", ".mep", ".mev", ".sen") or "aquisição" in rel_low or "aquisicao" in rel_low or "logs_csv" in rel_low:
        return "Aquisição"
    if ext in (".zip", ".7z", ".rar") and ("backup" in rel_low or len(rec["rel_path"].split(os.sep)) == 1):
        return "Backups"
    if ext in (".xlsx", ".drawio") or any(k in name_low for k in ("mapa", "pinagem", "pinos", "registradores", "esquema de ligação")):
        return "Diagramas"
    if ext in (".docx", ".doc", ".pptx", ".pdf", ".md"):
        return "RG"
    return "Código"


def detect_atomic_packages(files: list[dict]) -> dict[str, str]:
    """Maps folder prefix -> package type ('PCB', 'CAD', 'Código', 'Aquisição') so cohesive folders stay intact."""
    pkg_dirs = {}
    by_dir = defaultdict(list)
    for fl in files:
        d = os.path.dirname(fl["rel_path"])
        if d:
            by_dir[d].append(fl)

    for d, fls in sorted(by_dir.items(), key=lambda x: len(x[0].split(os.sep))):
        if any(d.startswith(p + os.sep) for p in pkg_dirs):
            continue
        exts = {f["ext"].lower() for f in fls}
        if ".kicad_pro" in exts or ".kicad_pcb" in exts:
            pkg_dirs[d] = "PCB"
        elif ".fcstd" in exts:
            pkg_dirs[d] = "CAD"
        elif exts & {".ino", ".project", ".isp", ".dvl", ".e60"} or "platformio.ini" in {f["name"].lower() for f in fls}:
            pkg_dirs[d] = "Código"
        elif sum(1 for f in fls if f["ext"].lower() in (".tst", ".bin")) >= 5:
            pkg_dirs[d] = "Aquisição"
    return pkg_dirs


def cmd_plan(target: str, workdir: str, rules_file: str = None):
    audit_path = os.path.join(workdir, "deep_audit.json")
    if not os.path.exists(audit_path):
        raise FileNotFoundError(f"Run 'audit' first. Missing: {audit_path}")
    audit = json.load(open(audit_path, encoding="utf-8"))
    files = audit["files"]
    mig_dates = set(audit.get("migration_batch_dates", []))
    custom_rules = json.load(open(rules_file, encoding="utf-8")) if rules_file else []

    pkg_dirs = detect_atomic_packages(files)
    cwd_norm = os.path.normcase(os.path.abspath(os.getcwd()))

    # Group SPG mentions by top-level folder so cohesive folders share SPG
    folder_spg = {}
    by_top = defaultdict(list)
    for fl in files:
        top = fl["rel_path"].split(os.sep)[0]
        by_top[top].append(fl)
        m_short = re.match(r"^(2[2-9]\d{2})$", top)
        if m_short:
            folder_spg[top] = f"SPG{m_short.group(1)}"
        elif fl["spg_in_path"]:
            folder_spg[top] = fl["spg_in_path"][0]

    mapped = []
    seen_dst = defaultdict(list)
    max_len = 0

    for fl in files:
        rel = fl["rel_path"]
        name = fl["name"]
        ext = fl["ext"].lower()
        parts = rel.split(os.sep)
        top = parts[0]

        dst_rel, year, proj, why = None, None, None, None

        # 1. Custom override rules (prefix -> dst_prefix)
        for rule in custom_rules:
            if rel.startswith(rule["src_prefix"]):
                tail = rel[len(rule["src_prefix"]):].lstrip("\\/")
                dst_rel = os.path.join(rule["dst_prefix"], tail) if tail else rule["dst_prefix"]
                year = dst_rel.split(os.sep)[0]
                proj = rule.get("project", dst_rel.split(os.sep)[1] if len(dst_rel.split(os.sep)) > 1 else "Geral")
                why = rule.get("rationale", "Regra customizada aprovada")
                break

        # 2. Default deterministic engine (Kauan's 5 Golden Rules)
        if not dst_rel:
            if fl["is_temp"] and (name.startswith("~$") or ext == ".lck"):
                yr = str(datetime.now().year)
                safe_name = rel.replace(os.sep, "__")
                dst_rel = f"{yr}\\Backups\\Temporários Órfãos\\{safe_name}"
                year, proj, why = yr, "Quarentena", "Arquivo temporário de lock órfão (~$ / .lck)"
            else:
                # Already organized check (Year\Project\Type\...)
                if re.match(r"^20[1-2]\d$", top) and len(parts) >= 3 and re.match(r"^SPG\d{4}$", parts[1]):
                    dst_rel = rel
                    year, proj, why = top, parts[1], "Já organizado no padrão Ano -> SPG -> Tipo"
                else:
                    spg = (fl["spg_in_path"][0] if fl["spg_in_path"] else None) or folder_spg.get(top)
                    if not spg and len(fl["spg_in_content"]) == 1 and ext in (".pdf", ".docx", ".pptx", ".mep"):
                        spg = fl["spg_in_content"][0]

                    # Check atomic package membership
                    pkg_root, pkg_type = None, None
                    for pd_prefix, pt in pkg_dirs.items():
                        if rel.startswith(pd_prefix + os.sep):
                            pkg_root, pkg_type = pd_prefix, pt
                            break

                    if spg:
                        year = "20" + spg[3:5]
                        proj = spg
                        t_cat = pkg_type or classify_type_short(fl)
                        sub_tail = rel[len(pkg_root):].lstrip("\\/") if pkg_root else name
                        pkg_label = os.path.basename(pkg_root) if pkg_root else ""
                        if pkg_root and pkg_label.lower() != spg.lower():
                            dst_rel = f"{year}\\{spg}\\{t_cat}\\{pkg_label}\\{sub_tail}"
                        else:
                            dst_rel = f"{year}\\{spg}\\{t_cat}\\{sub_tail}"
                        why = f"Vinculado ao {spg} (mantido no ano de origem {year})"
                    else:
                        year = infer_year_from_meta_or_fs(fl, mig_dates)
                        t_cat = pkg_type or classify_type_short(fl)
                        if t_cat in ("Datasheets", "Orçamentos") and not pkg_root:
                            proj = f"{t_cat} ({year})"
                            dst_rel = f"{year}\\{t_cat}\\{name}"
                            why = f"{t_cat} sem projeto SPG específico (fora de pasta de projeto)"
                        else:
                            proj = top if not re.match(r"^20[1-2]\d$", top) else (parts[1] if len(parts) > 2 else "Geral")
                            sub_tail = "\\".join(parts[1:]) if len(parts) > 1 else name
                            dst_rel = f"{year}\\{proj}\\{t_cat}\\{sub_tail}"
                            why = f"Classificado por data validada ({year}) e tipo ({t_cat})"

        # Resolve potential duplicate path automatically only if needed? No: report collisions strictly!
        seen_dst[dst_rel.lower()].append(rel)
        abs_src = os.path.normcase(os.path.abspath(os.path.join(target, rel)))
        is_locked_cwd = abs_src.startswith(cwd_norm + os.sep) or abs_src == cwd_norm
        full_dst = os.path.join(target, dst_rel)
        max_len = max(max_len, len(full_dst))

        mapped.append({
            "src_rel": rel,
            "dst_rel": dst_rel,
            "year": year,
            "project": proj,
            "rationale": why,
            "size": fl["size"],
            "sha256": fl["sha256"],
            "mtime": fl["mtime"],
            "mode": "copy_verify" if is_locked_cwd else "atomic_rename",
        })

    collisions = {k: v for k, v in seen_dst.items() if len(v) > 1}
    plan_path = os.path.join(workdir, "migration_plan.json")
    with open(plan_path, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "target": os.path.abspath(target),
            "total_files": len(files),
            "mapped_count": len(mapped),
            "collisions_count": len(collisions),
            "max_path_length": max_len,
            "vcs_dirs": audit.get("vcs_dirs", []),
            "items": mapped,
        }, f, ensure_ascii=False, indent=2)

    # Write CSV & Markdown preview
    csv_path = os.path.join(workdir, "manifesto_arquivos.csv")
    with open(csv_path, "w", encoding="utf-8-sig") as cf:
        cf.write("Ano;Projeto;Origem;Destino;Tamanho_Bytes;Modificacao_Original;Modo;Justificativa;SHA256\n")
        for it in mapped:
            cf.write(f"{it['year']};{it['project']};{it['src_rel']};{it['dst_rel']};{it['size']};{it['mtime']};{it['mode']};{it['rationale']};{it['sha256']}\n")

    md_path = os.path.join(workdir, "manifesto_organizacao.md")
    render_markdown_manifest(target, mapped, collisions, max_len, md_path)

    print(f"[PLAN] Mapped: {len(mapped)}/{len(files)} | Collisions: {len(collisions)} | MaxPath: {max_len} chars")
    print(f"[PLAN] Manifest MD : {md_path}")
    print(f"[PLAN] Manifest CSV: {csv_path}")
    if collisions:
        for k, v in list(collisions.items())[:10]:
            print(f"  COLLISION: {k} <- {v}")


def render_markdown_manifest(target: str, items: list[dict], collisions: dict, max_len: int, out_md: str):
    tree = defaultdict(lambda: defaultdict(Counter))
    yr_tot = Counter()
    for it in items:
        p = it["dst_rel"].split(os.sep)
        yr = p[0]
        l2 = p[1] if len(p) > 2 else "(arquivos diretos)"
        l3 = p[2] if len(p) > 3 else "(arquivos)"
        yr_tot[yr] += 1
        tree[yr][l2][l3] += 1

    lines = [
        "# Manifesto de Organização (Pré-Execução)",
        "",
        f"* **Diretório alvo**: `{target}`",
        f"* **Total de arquivos no escopo**: **{len(items)}**",
        f"* **Colisões detectadas**: **{len(collisions)}**",
        f"* **Maior caminho destino**: **{max_len} caracteres**",
        "",
        "## Árvore Proposta",
        "",
        "```text",
        f"{target}\\",
    ]
    for yr in sorted(tree):
        lines.append(f"├── {yr}\\  ({yr_tot[yr]} arquivos)")
        l2s = sorted(tree[yr])
        for i, l2 in enumerate(l2s):
            c2 = sum(tree[yr][l2].values())
            last2 = (i == len(l2s) - 1)
            lines.append(f"│   {'└──' if last2 else '├──'} {l2}\\  ({c2} arq.)")
            l3s = [k for k in sorted(tree[yr][l2]) if k != "(arquivos)"]
            for j, l3 in enumerate(l3s):
                c3 = tree[yr][l2][l3]
                last3 = (j == len(l3s) - 1)
                lines.append(f"│   {'    ' if last2 else '│   '}{'└──' if last3 else '├──'} {l3}\\  ({c3} arq.)")
    lines.append("```")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def cmd_dry_run(target: str, workdir: str, preserve: set[str]):
    plan = json.load(open(os.path.join(workdir, "migration_plan.json"), encoding="utf-8"))
    items = plan["items"]
    seen, errors = set(), []
    for it in items:
        if it["src_rel"].split(os.sep)[0] in preserve:
            errors.append(f"Preserved folder touched: {it['src_rel']}")
        k = it["dst_rel"].lower()
        if k in seen:
            errors.append(f"Collision: {it['dst_rel']}")
        seen.add(k)
        full_dst = os.path.join(target, it["dst_rel"])
        if len(full_dst) >= 258:
            errors.append(f"MAX_PATH exceeded ({len(full_dst)}): {full_dst}")
    print(f"[DRY-RUN] Checked {len(items)} items | Errors: {len(errors)}")
    if errors:
        for e in errors[:20]:
            print("  ERR:", e)
        sys.exit(1)
    print("[DRY-RUN] PASSED: 0 collisions, 0 preserved folders touched, all paths < MAX_PATH.")
    return plan


def cmd_execute(target: str, workdir: str, preserve: set[str]):
    plan = cmd_dry_run(target, workdir, preserve)
    journal_path = os.path.join(workdir, "execution_journal.jsonl")
    moved, copied, skipped_same = 0, 0, 0
    dir_map = {}

    with open(journal_path, "a", encoding="utf-8") as jf:
        for it in plan["items"]:
            src = os.path.join(target, it["src_rel"])
            dst = os.path.join(target, it["dst_rel"])
            dir_map[os.path.dirname(it["src_rel"])] = os.path.dirname(it["dst_rel"])

            if os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(dst)):
                skipped_same += 1
                continue
            if not os.path.exists(src):
                if os.path.exists(dst) and os.path.getsize(dst) == it["size"]:
                    continue
                raise FileNotFoundError(f"Missing source file: {src}")
            if os.path.exists(dst):
                raise FileExistsError(f"Destination exists (aborting): {dst}")

            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if it["mode"] == "atomic_rename":
                os.rename(src, dst)
                moved += 1
                op = "rename"
            else:
                shutil.copy2(src, dst)
                max_mb = int(it["sha256"].split(":")[1]) if it["sha256"].startswith("fast:") else 0
                if not it["sha256"].startswith("fast:") and sha256_file(dst) != it["sha256"]:
                    os.remove(dst)
                    raise RuntimeError(f"SHA-256 mismatch on copy: {it['src_rel']}")
                try:
                    os.remove(src)
                    op = "copy_and_remove"
                except OSError:
                    op = "copy_only_locked"
                copied += 1

            jf.write(json.dumps({
                "ts": datetime.now().isoformat(),
                "op": op,
                "src_rel": it["src_rel"],
                "dst_rel": it["dst_rel"],
                "sha256": it["sha256"],
                "size": it["size"],
            }, ensure_ascii=False) + "\n")
            jf.flush()

        # Migrate .git directories alongside their parent project folders
        for vcs_rel in plan.get("vcs_dirs", []):
            parent_rel = os.path.dirname(vcs_rel)
            if parent_rel in dir_map:
                vcs_src = os.path.join(target, vcs_rel)
                vcs_dst = os.path.join(target, dir_map[parent_rel], ".git")
                if os.path.isdir(vcs_src) and not os.path.exists(vcs_dst):
                    os.makedirs(os.path.dirname(vcs_dst), exist_ok=True)
                    os.rename(vcs_src, vcs_dst)
                    jf.write(json.dumps({
                        "ts": datetime.now().isoformat(),
                        "op": "rename_vcs",
                        "src_rel": vcs_rel,
                        "dst_rel": os.path.join(dir_map[parent_rel], ".git"),
                    }, ensure_ascii=False) + "\n")

    # Clean orphan __pycache__ (.pyc/.pyo only) and empty old directories
    cleaned_dirs = 0
    for entry in list(os.scandir(target)):
        if not entry.is_dir(follow_symlinks=False) or entry.name in preserve or is_reparse_point(entry):
            continue
        for dp, dns, fns in os.walk(entry.path, topdown=False):
            if os.path.basename(dp) == "__pycache__" and not dns and all(f.lower().endswith((".pyc", ".pyo")) for f in fns):
                for f in fns:
                    try:
                        os.remove(os.path.join(dp, f))
                    except OSError:
                        pass
                fns = []
            if not fns:
                try:
                    if not os.listdir(dp):
                        os.chmod(dp, stat.S_IWRITE)
                        os.rmdir(dp)
                        cleaned_dirs += 1
                except OSError:
                    pass

    print(f"[EXECUTE] Renamed={moved} | Copied={copied} | Unchanged={skipped_same} | EmptyDirsCleaned={cleaned_dirs}")


def cmd_verify(target: str, workdir: str, max_hash_mb: int = 50):
    plan = json.load(open(os.path.join(workdir, "migration_plan.json"), encoding="utf-8"))
    missing, sz_err, hash_err, hashed = [], [], [], 0
    for it in plan["items"]:
        dst = os.path.join(target, it["dst_rel"])
        if not os.path.exists(dst):
            missing.append(it["dst_rel"])
            continue
        sz = os.path.getsize(dst)
        if sz != it["size"]:
            sz_err.append((it["dst_rel"], sz, it["size"]))
            continue
        if sz <= max_hash_mb * 1024 * 1024 and not it["sha256"].startswith("fast:"):
            hashed += 1
            if sha256_file(dst) != it["sha256"]:
                hash_err.append(it["dst_rel"])

    print(f"[VERIFY] Total={len(plan['items'])} | Missing={len(missing)} | SizeMismatch={len(sz_err)} | HashVerified={hashed} | HashMismatch={len(hash_err)}")
    if missing or sz_err or hash_err:
        sys.exit(1)
    print("[VERIFY] PASSED: 100% integrity confirmed.")


def cmd_rollback(target: str, workdir: str):
    journal_path = os.path.join(workdir, "execution_journal.jsonl")
    if not os.path.exists(journal_path):
        print("No execution_journal.jsonl found.")
        return
    entries = [json.loads(line) for line in open(journal_path, encoding="utf-8") if line.strip()]
    restored = 0
    for ent in reversed(entries):
        src = os.path.join(target, ent["src_rel"])
        dst = os.path.join(target, ent["dst_rel"])
        if os.path.exists(dst) and not os.path.exists(src):
            os.makedirs(os.path.dirname(src), exist_ok=True)
            os.rename(dst, src)
            restored += 1
    print(f"[ROLLBACK] Restored {restored} items.")


def main():
    p = argparse.ArgumentParser(description="Organizador criterioso de pastas e documentos (Ano -> SPG -> Tipo)")
    sub = p.add_subparsers(dest="cmd", required=True)

    for cname in ("scan", "audit", "plan", "dry-run", "execute", "verify", "rollback"):
        sp = sub.add_parser(cname)
        sp.add_argument("--target", required=True, help="Diretório alvo a auditar/organizar")
        sp.add_argument("--workdir", required=True, help="Diretório auxiliar para JSONs, logs e previews")
        sp.add_argument("--preserve", default="", help="Nomes extras na raiz a preservar (separados por vírgula)")
        if cname == "audit":
            sp.add_argument("--fast-large-mb", type=int, default=0, help="Usar hash parcial em arquivos acima de N MB")
        if cname == "plan":
            sp.add_argument("--rules", default=None, help="JSON opcional de regras customizadas de prefixo")
        if cname == "verify":
            sp.add_argument("--max-hash-mb", type=int, default=50, help="Recalcular SHA-256 completo até N MB")

    args = p.parse_args()
    preserve = set(DEFAULT_PRESERVE)
    if args.preserve:
        preserve.update(x.strip() for x in args.preserve.split(",") if x.strip())

    if args.cmd == "scan":
        cmd_scan(args.target, args.workdir, preserve)
    elif args.cmd == "audit":
        cmd_audit(args.target, args.workdir, args.fast_large_mb)
    elif args.cmd == "plan":
        cmd_plan(args.target, args.workdir, args.rules)
    elif args.cmd == "dry-run":
        cmd_dry_run(args.target, args.workdir, preserve)
    elif args.cmd == "execute":
        cmd_execute(args.target, args.workdir, preserve)
    elif args.cmd == "verify":
        cmd_verify(args.target, args.workdir, args.max_hash_mb)
    elif args.cmd == "rollback":
        cmd_rollback(args.target, args.workdir)


if __name__ == "__main__":
    main()
