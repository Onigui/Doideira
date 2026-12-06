"""Interface de linha de comando do Doideira."""

import argparse
import sys
from pathlib import Path

from .ps2_iso import IsoImportError, import_iso


def main() -> int:
    parser = argparse.ArgumentParser(prog="doideira", description="Ferramentas do Doideira")
    commands = parser.add_subparsers(dest="command", required=True)
    import_parser = commands.add_parser("import-iso", help="Importa uma imagem ISO de PS2")
    import_parser.add_argument("imagem", type=Path, help="Caminho da imagem ISO")
    import_parser.add_argument("destino", type=Path, help="Pasta nova para o ELF e o manifesto")
    args = parser.parse_args()

    try:
        manifest = import_iso(args.imagem, args.destino)
    except (IsoImportError, OSError) as error:
        print(f"Erro de importação: {error}", file=sys.stderr)
        return 1
    print(f"ELF extraído de {manifest['boot']['disc_path']}.")
    print(f"Manifesto: {args.destino / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
