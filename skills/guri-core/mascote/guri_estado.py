import json
import sys
import time
from pathlib import Path


def main() -> int:
    modo = sys.argv[1] if len(sys.argv) > 1 else "ocioso"

    payload = {}
    try:
        if not sys.stdin.isatty():
            bruto = sys.stdin.read().strip()
            if bruto:
                payload = json.loads(bruto)
    except Exception:
        payload = {}

    estado = modo
    saida = {}

    if modo == "post_tool":
        erro = payload.get("error")
        estado = "erro" if erro else "trabalhando"
    elif modo == "stop":
        motivo = str(payload.get("terminationReason", "")).upper()
        erro = payload.get("error")
        estado = "erro" if (erro or motivo == "ERROR") else "pronto"
        saida = {"decision": "stop"}

    pasta_runtime = Path.home() / ".guri"
    pasta_runtime.mkdir(parents=True, exist_ok=True)
    arq_estado = pasta_runtime / "estado.json"
    tmp_estado = pasta_runtime / "estado.tmp"

    dados = {"estado": estado, "t": int(time.time())}
    tmp_estado.write_text(json.dumps(dados), encoding="utf-8")
    tmp_estado.replace(arq_estado)

    print(json.dumps(saida))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
