import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Substitui SPEAKER_00/01/02 pelos nomes reais nos arquivos de transcricao."
    )
    parser.add_argument("pasta_saida", help="Pasta onde estao os arquivos .txt, .srt e .json")
    parser.add_argument(
        "--mapa",
        nargs="+",
        required=True,
        help="Pares no formato SPEAKER_00=Nome1 SPEAKER_01=Nome2 SPEAKER_02=Nome3",
    )
    args = parser.parse_args()

    pasta = Path(args.pasta_saida).expanduser().resolve()
    mapeamento = {}
    for item in args.mapa:
        if "=" not in item:
            raise ValueError(f"Formato invalido '{item}'. Use CHAVE=Valor.")
        chave, valor = item.split("=", 1)
        mapeamento[chave.strip()] = valor.strip()

    extensoes = {".txt", ".srt", ".json"}
    alterados = 0
    for arq in sorted(pasta.iterdir()):
        if arq.is_file() and arq.suffix.lower() in extensoes:
            conteudo = arq.read_text(encoding="utf-8")
            novo = conteudo
            for chave, valor in mapeamento.items():
                novo = novo.replace(chave, valor)
            if novo != conteudo:
                arq.write_text(novo, encoding="utf-8")
                alterados += 1
                print(f"Atualizado: {arq.name}")

    print(f"Total de arquivos atualizados: {alterados}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
