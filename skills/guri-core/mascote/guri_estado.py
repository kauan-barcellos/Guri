import json
import sys
import time
from pathlib import Path


def main() -> int:
    estado = sys.argv[1] if len(sys.argv) > 1 else "ocioso"

    # Le o payload JSON enviado pelo hook do agy no stdin (se houver)
    payload = {}
    try:
        if not sys.stdin.isatty():
            bruto = sys.stdin.read().strip()
            if bruto:
                payload = json.loads(bruto)
    except Exception:
        payload = {}

    # Deteccao automatica de erro em PostToolUse
    if estado == "post_tool":
        texto = json.dumps(payload, ensure_ascii=False).lower()
        if any(tok in texto for tok in ('"iserror": true', '"error":', "exit code 1", "traceback")):
            estado = "erro"
        else:
            estado = "pensando"

    pasta_runtime = Path.home() / ".guri"
    pasta_runtime.mkdir(parents=True, exist_ok=True)
    arq_estado = pasta_runtime / "estado.json"
    tmp_estado = pasta_runtime / "estado.tmp"

    dados = {"estado": estado, "t": int(time.time())}
    tmp_estado.write_text(json.dumps(dados), encoding="utf-8")
    tmp_estado.replace(arq_estado)

    # Contrato obrigatorio de hooks do Antigravity CLI: JSON valido em stdout
    print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
