"""Interface de linha de comando do Doideira."""

import argparse
import sys
from pathlib import Path

from .ps2_iso import IsoImportError, import_iso
from .ps2_recompile import recompile_import
from .ps2recomp_tools import DEFAULT_CACHE, RecompileError


def main() -> int:
    parser = argparse.ArgumentParser(prog="doideira", description="Ferramentas do Doideira")
    commands = parser.add_subparsers(dest="command", required=True)
    import_parser = commands.add_parser("import-iso", help="Importa uma imagem ISO de PS2")
    import_parser.add_argument("imagem", type=Path, help="Caminho da imagem ISO")
    import_parser.add_argument("destino", type=Path, help="Pasta nova para o ELF e o manifesto")
    recompile_parser = commands.add_parser("recompile", help="Traduz um ELF importado para C++")
    recompile_parser.add_argument("importacao", type=Path, help="Pasta criada pelo comando import-iso")
    recompile_parser.add_argument("destino", type=Path, help="Pasta nova para C++, configuração e logs")
    recompile_parser.add_argument("--tool-cache", type=Path, default=DEFAULT_CACHE, help="Pasta de cache do PS2Recomp")
    recompile_parser.add_argument("--function-map", type=Path, help="CSV de funções exportado pelo Ghidra")
    args = parser.parse_args()

    try:
        if args.command == "import-iso":
            manifest = import_iso(args.imagem, args.destino)
            print(f"ELF extraído de {manifest['boot']['disc_path']}.")
            print(f"Manifesto: {args.destino / 'manifest.json'}")
        else:
            recompile_import(args.importacao, args.destino, args.tool_cache, args.function_map)
            print(f"Fontes C++ geradas em {args.destino / 'output'}.")
            print(f"Relatório: {args.destino / 'recompile.json'}")
    except (IsoImportError, RecompileError, OSError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
