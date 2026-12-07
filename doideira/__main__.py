"""Interface de linha de comando do Doideira."""

import argparse
import sys
from pathlib import Path

from .native_compare import compare_native
from .native_diagnostic import DEFAULT_EE_BIN, build_native_diagnostic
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
    diagnostic_parser = commands.add_parser("native-diagnostic", help="Compila e verifica o diagnóstico Windows x64")
    diagnostic_parser.add_argument("destino", type=Path, help="Pasta nova para o diagnóstico e seus logs")
    compare_parser = commands.add_parser("native-compare", help="Compara o diagnóstico com resultados do PS2 físico")
    compare_parser.add_argument("diagnostico", type=Path, help="Pasta criada pelo native-diagnostic")
    compare_parser.add_argument("destino", type=Path, help="Pasta nova para a comparação e seus logs")
    for command in (diagnostic_parser, compare_parser):
        command.add_argument("--ps2-bin", type=Path, default=DEFAULT_EE_BIN, help="Pasta ee/bin do PS2DEV")
        command.add_argument("--tool-cache", type=Path, default=DEFAULT_CACHE, help="Pasta de cache do PS2Recomp")
    args = parser.parse_args()

    try:
        if args.command == "import-iso":
            manifest = import_iso(args.imagem, args.destino)
            print(f"ELF extraído de {manifest['boot']['disc_path']}.")
            print(f"Manifesto: {args.destino / 'manifest.json'}")
        elif args.command == "recompile":
            report = recompile_import(args.importacao, args.destino, args.tool_cache, args.function_map)
            print(f"Fontes C++ geradas em {args.destino / 'output'}.")
            diagnostics = report["translator_diagnostics"]
            if diagnostics and diagnostics["errors"]:
                print(f"O tradutor registrou {diagnostics['errors']} erros. Consulte recompiler.log.", file=sys.stderr)
            print(f"Relatório: {args.destino / 'recompile.json'}")
        elif args.command == "native-diagnostic":
            result = build_native_diagnostic(args.destino, args.ps2_bin, args.tool_cache)
            print(f"Diagnóstico Windows x64 aprovado em {len(result['cases'])} casos.")
            print(f"Relatório: {args.destino / 'native-diagnostic.json'}")
        else:
            report = compare_native(args.diagnostico, args.destino, args.ps2_bin, args.tool_cache)
            print(f"Relatório: {args.destino / 'native-comparison.json'}")
            if divergence := report["first_divergence"]:
                print(f"Primeira divergência: {divergence}", file=sys.stderr)
                return 1
            print(f"{len(report['checks'])} resultados coincidem com a referência do PS2.")
    except (IsoImportError, RecompileError, OSError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
