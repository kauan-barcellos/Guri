import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse


PASTA_MASCOTE = Path(__file__).resolve().parent
ARQ_HTML = PASTA_MASCOTE / "guri.html"
ARQ_ESTADO = Path.home() / ".guri" / "estado.json"


class MascoteHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return  # silencioso

    def _enviar(self, status: int, content_type: str, body: bytes):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        rota = urlparse(self.path).path
        if rota in ("/", "/guri.html", "/bolt.html"):
            if ARQ_HTML.exists():
                self._enviar(200, "text/html; charset=utf-8", ARQ_HTML.read_bytes())
            else:
                self._enviar(404, "text/plain; charset=utf-8", b"guri.html nao encontrado")
            return

        if rota == "/estado.json":
            if ARQ_ESTADO.exists():
                self._enviar(200, "application/json; charset=utf-8", ARQ_ESTADO.read_bytes())
            else:
                padrao = json.dumps({"estado": "ocioso", "t": int(time.time())}).encode("utf-8")
                self._enviar(200, "application/json; charset=utf-8", padrao)
            return

        self._enviar(404, "text/plain; charset=utf-8", b"Not found")


def main():
    parser = argparse.ArgumentParser(description="Servidor local do Mascote SVG do Guri.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4173)
    args = parser.parse_args()

    ARQ_ESTADO.parent.mkdir(parents=True, exist_ok=True)
    if not ARQ_ESTADO.exists():
        ARQ_ESTADO.write_text(json.dumps({"estado": "ocioso", "t": int(time.time())}), encoding="utf-8")

    server = HTTPServer((args.host, args.port), MascoteHandler)
    print(f"Mascote Guri ativo em http://{args.host}:{args.port}/guri.html?janela", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
