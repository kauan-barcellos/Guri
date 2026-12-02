#!/usr/bin/env python3
r"""
Cliente CLI oficial para leitura e edicao de Google Docs via Google Docs API v1 e Drive API v3.

Suporta autenticacao via:
  1. OAuth 2.0 Desktop (credentials.json -> token.json)
  2. Conta de Servico (service_account.json)

As credenciais sao buscadas por padrao em:
  %USERPROFILE%\.gemini\gdocs\  (ou diretorio definido em GDOCS_CREDS_DIR)
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive.readonly",
]

DEFAULT_CREDS_DIR = Path.home() / ".gemini" / "gdocs"


def get_creds_dir() -> Path:
    env_dir = os.environ.get("GDOCS_CREDS_DIR")
    path = Path(env_dir) if env_dir else DEFAULT_CREDS_DIR
    path.mkdir(parents=True, exist_ok=True)
    return path


def extract_doc_id(doc_ref: str) -> str:
    match = re.search(r"/document/d/([a-zA-Z0-9_-]+)", doc_ref)
    if match:
        return match.group(1)
    return doc_ref.strip()


def get_credentials(force_login: bool = False):
    creds_dir = get_creds_dir()
    sa_path = creds_dir / "service_account.json"
    oauth_client_path = creds_dir / "credentials.json"
    token_path = creds_dir / "token.json"

    if sa_path.exists() and not force_login:
        return service_account.Credentials.from_service_account_file(
            str(sa_path), scopes=SCOPES
        )

    creds = None
    if token_path.exists() and not force_login:
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token and not force_login:
            creds.refresh(Request())
        else:
            if not oauth_client_path.exists():
                print(
                    f"[ERRO] Nenhuma credencial encontrada em: {creds_dir}\n"
                    f"Salve 'credentials.json' (OAuth Desktop) ou 'service_account.json' nessa pasta.",
                    file=sys.stderr,
                )
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(
                str(oauth_client_path), SCOPES
            )
            creds = flow.run_local_server(port=0)

        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds


def get_docs_service(force_login: bool = False):
    return build("docs", "v1", credentials=get_credentials(force_login=force_login))


def get_drive_service():
    return build("drive", "v3", credentials=get_credentials())


def _extract_paragraph_text(paragraph: dict) -> str:
    parts = []
    for elem in paragraph.get("elements", []):
        text_run = elem.get("textRun")
        if text_run and "content" in text_run:
            parts.append(text_run["content"])
    return "".join(parts)


def cmd_auth(args):
    creds = get_credentials(force_login=args.force)
    mode = "Service Account" if isinstance(creds, service_account.Credentials) else "OAuth 2.0"
    print(f"[OK] Autenticacao ativa ({mode}). Diretorio: {get_creds_dir()}")


def cmd_find(args):
    drive = get_drive_service()
    query = "mimeType='application/vnd.google-apps.document' and trashed=false"
    if args.query:
        safe_q = args.query.replace("'", "\\'")
        query += f" and name contains '{safe_q}'"

    res = (
        drive.files()
        .list(
            q=query,
            pageSize=args.limit,
            fields="files(id, name, modifiedTime, webViewLink)",
            orderBy="modifiedTime desc",
        )
        .execute()
    )
    files = res.get("files", [])
    if not files:
        print("Nenhum documento encontrado.")
        return

    for f in files:
        print(f"{f['id']} | {f.get('modifiedTime', '')} | {f['name']}")


def cmd_info(args):
    doc_id = extract_doc_id(args.doc)
    docs = get_docs_service()
    doc = docs.documents().get(documentId=doc_id).execute()

    content = doc.get("body", {}).get("content", [])
    end_index = content[-1].get("endIndex", 1) if content else 1

    print(f"Titulo: {doc.get('title')}")
    print(f"ID: {doc.get('documentId')}")
    print(f"Revisao: {doc.get('revisionId')}")
    print(f"Tamanho (endIndex): {end_index}")
    print("\nEstrutura (Titulos/Secoes):")
    found_headings = False
    for elem in content:
        para = elem.get("paragraph")
        if not para:
            continue
        style = para.get("paragraphStyle", {}).get("namedStyleType", "")
        if style.startswith("HEADING") or style == "TITLE" or style == "SUBTITLE":
            text = _extract_paragraph_text(para).strip()
            if text:
                found_headings = True
                print(
                    f"  [{elem.get('startIndex')}..{elem.get('endIndex')}] "
                    f"({style}) {text}"
                )
    if not found_headings:
        print("  (Nenhum cabecalho formatado encontrado)")


def cmd_read(args):
    doc_id = extract_doc_id(args.doc)
    docs = get_docs_service()
    doc = docs.documents().get(documentId=doc_id).execute()

    if args.json:
        print(json.dumps(doc, ensure_ascii=False, indent=2))
        return

    content = doc.get("body", {}).get("content", [])
    for elem in content:
        if "paragraph" in elem:
            text = _extract_paragraph_text(elem["paragraph"])
            if args.indexed:
                style = elem["paragraph"].get("paragraphStyle", {}).get("namedStyleType", "NORMAL_TEXT")
                clean = text.replace("\n", "\\n")
                print(f"[{elem.get('startIndex'):>5}..{elem.get('endIndex'):<5}] ({style}) {clean}")
            else:
                sys.stdout.write(text)
        elif "table" in elem:
            table = elem["table"]
            if args.indexed:
                print(f"[{elem.get('startIndex'):>5}..{elem.get('endIndex'):<5}] <TABLE {table.get('rows')}x{table.get('columns')}>")
            for r_idx, row in enumerate(table.get("tableRows", [])):
                row_cells = []
                for cell in row.get("tableCells", []):
                    cell_text = []
                    for c_elem in cell.get("content", []):
                        if "paragraph" in c_elem:
                            cell_text.append(_extract_paragraph_text(c_elem["paragraph"]).strip())
                    row_cells.append(" ".join(t for t in cell_text if t))
                print("| " + " | ".join(row_cells) + " |")


def _read_text_arg(text: str | None, file_path: str | None) -> str:
    if file_path:
        return Path(file_path).read_text(encoding="utf-8")
    if text is not None:
        return text.replace("\\n", "\n")
    print("[ERRO] Informe --text ou --file.", file=sys.stderr)
    sys.exit(1)


def cmd_append(args):
    doc_id = extract_doc_id(args.doc)
    text = _read_text_arg(args.text, args.file)
    docs = get_docs_service()

    doc = docs.documents().get(documentId=doc_id).execute()
    content = doc.get("body", {}).get("content", [])
    insert_index = max(1, (content[-1].get("endIndex", 2) - 1) if content else 1)

    requests = [{"insertText": {"location": {"index": insert_index}, "text": text}}]
    docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()
    print(f"[OK] Texto inserido no final (indice {insert_index}).")


def cmd_insert(args):
    doc_id = extract_doc_id(args.doc)
    text = _read_text_arg(args.text, args.file)
    docs = get_docs_service()

    requests = [{"insertText": {"location": {"index": args.index}, "text": text}}]
    docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()
    print(f"[OK] Texto inserido no indice {args.index}.")


def cmd_replace(args):
    doc_id = extract_doc_id(args.doc)
    docs = get_docs_service()

    requests = [
        {
            "replaceAllText": {
                "containsText": {"text": args.old, "matchCase": args.match_case},
                "replaceText": args.new.replace("\\n", "\n"),
            }
        }
    ]
    res = docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()
    changed = (
        res.get("replies", [{}])[0]
        .get("replaceAllText", {})
        .get("occurrencesChanged", 0)
    )
    print(f"[OK] Substituicoes aplicadas: {changed}.")


def cmd_delete(args):
    doc_id = extract_doc_id(args.doc)
    docs = get_docs_service()

    requests = [
        {
            "deleteContentRange": {
                "range": {"startIndex": args.start, "endIndex": args.end}
            }
        }
    ]
    docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()
    print(f"[OK] Intervalo [{args.start}..{args.end}] removido.")


def cmd_batch(args):
    doc_id = extract_doc_id(args.doc)
    payload = json.loads(Path(args.json).read_text(encoding="utf-8"))
    requests = payload["requests"] if isinstance(payload, dict) and "requests" in payload else payload
    docs = get_docs_service()
    res = docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()
    print(json.dumps(res, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="CLI oficial para Google Docs (Guri)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_auth = sub.add_parser("auth", help="Autentica ou valida credenciais")
    p_auth.add_argument("--force", action="store_true", help="Forca novo login OAuth")
    p_auth.set_defaults(func=cmd_auth)

    p_find = sub.add_parser("find", help="Busca documentos no Google Drive")
    p_find.add_argument("query", nargs="?", default="", help="Trecho do titulo")
    p_find.add_argument("--limit", type=int, default=15)
    p_find.set_defaults(func=cmd_find)

    p_info = sub.add_parser("info", help="Exibe metadados e estrutura de titulos")
    p_info.add_argument("doc", help="ID ou URL do Google Doc")
    p_info.set_defaults(func=cmd_info)

    p_read = sub.add_parser("read", help="Le o conteudo do documento")
    p_read.add_argument("doc", help="ID ou URL do Google Doc")
    p_read.add_argument("--indexed", action="store_true", help="Mostra indices de inicio e fim")
    p_read.add_argument("--json", action="store_true", help="Retorna JSON bruto da API")
    p_read.set_defaults(func=cmd_read)

    p_append = sub.add_parser("append", help="Adiciona texto ao final")
    p_append.add_argument("doc", help="ID ou URL do Google Doc")
    p_append.add_argument("--text", help="Texto a adicionar")
    p_append.add_argument("--file", help="Arquivo UTF-8 com texto")
    p_append.set_defaults(func=cmd_append)

    p_insert = sub.add_parser("insert", help="Insere texto em um indice especifico")
    p_insert.add_argument("doc", help="ID ou URL do Google Doc")
    p_insert.add_argument("--index", type=int, required=True)
    p_insert.add_argument("--text", help="Texto a inserir")
    p_insert.add_argument("--file", help="Arquivo UTF-8 com texto")
    p_insert.set_defaults(func=cmd_insert)

    p_replace = sub.add_parser("replace", help="Substitui texto no documento")
    p_replace.add_argument("doc", help="ID ou URL do Google Doc")
    p_replace.add_argument("--old", required=True, help="Texto atual")
    p_replace.add_argument("--new", required=True, help="Texto novo")
    p_replace.add_argument("--match-case", action="store_true")
    p_replace.set_defaults(func=cmd_replace)

    p_delete = sub.add_parser("delete", help="Remove trecho por indices")
    p_delete.add_argument("doc", help="ID ou URL do Google Doc")
    p_delete.add_argument("--start", type=int, required=True)
    p_delete.add_argument("--end", type=int, required=True)
    p_delete.set_defaults(func=cmd_delete)

    p_batch = sub.add_parser("batch", help="Executa batchUpdate JSON da Google Docs API")
    p_batch.add_argument("doc", help="ID ou URL do Google Doc")
    p_batch.add_argument("--json", required=True, help="Arquivo JSON com requests")
    p_batch.set_defaults(func=cmd_batch)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
