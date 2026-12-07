"""Transforma uma importação de PS2 em fontes C++ e evidências da tradução."""

import hashlib
import json
import re
import shutil
import tomllib
from pathlib import Path

from .ps2recomp_tools import EXE, REVISION, SOURCE_URL, RecompileError, prepare_tools, run_logged


SHA256 = re.compile(r"[0-9a-f]{64}")
GENERATED_SUFFIXES = {".cpp", ".h", ".hpp"}
REGISTRATION = "output/register_functions.cpp"
DECLARATIONS = "output/ps2_recompiled_functions.h"


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_import(directory: Path) -> dict:
    try:
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        disk_hash = manifest["disc"]["sha256"]
        boot_hash = manifest["boot"]["sha256"]
        if (
            manifest["schema_version"] != 1
            or manifest["console"] != "ps2"
            or manifest["boot"]["file"] != "boot.elf"
            or manifest["boot"]["format"] != "elf32-mips-le"
            or not SHA256.fullmatch(disk_hash)
            or not SHA256.fullmatch(boot_hash)
        ):
            raise ValueError
    except (ValueError, KeyError, TypeError) as error:
        raise RecompileError("Manifesto de importação inválido ou incompatível com o PS2.") from error
    return manifest


def configure(path: Path, has_map: bool) -> None:
    text = path.read_text(encoding="utf-8")
    map_name = "functions.csv" if has_map else ""
    text, changes = re.subn(
        r'^ghidra_output = ""$', f'ghidra_output = "{map_name}"\noutput_worker_threads = 1',
        text, flags=re.MULTILINE,
    )
    try:
        general = tomllib.loads(text)["general"]
        if changes != 1 or general["input"] != "boot.elf" or Path(general["output"]) != Path("output"):
            raise ValueError
    except (ValueError, KeyError, TypeError) as error:
        raise RecompileError("O analisador gerou uma configuração inesperada. Consulte analyzer.log.") from error
    path.write_text(text, encoding="utf-8", newline="\n")


def recompile_import(imported: Path, destination: Path, cache: Path, function_map: Path | None = None) -> dict:
    manifest = read_import(imported)
    source = imported / "boot.elf"
    boot_hash = manifest["boot"]["sha256"]
    if sha256_file(source) != boot_hash:
        raise RecompileError("O SHA-256 de boot.elf diverge da importação. Importe a ISO novamente.")
    if destination.exists():
        raise RecompileError("A pasta de saída já existe. Escolha uma pasta nova.")
    if function_map is not None and not function_map.is_file():
        raise RecompileError(f"Mapa de funções não encontrado: {function_map}")

    tools = prepare_tools(cache)
    analyzer = tools / ("ps2_analyzer" + EXE)
    recompiler = tools / ("ps2_recomp" + EXE)
    destination = destination.resolve()
    try:
        destination.mkdir()
    except FileExistsError as error:
        raise RecompileError("A pasta de saída já existe. Escolha uma pasta nova.") from error

    boot = destination / "boot.elf"
    shutil.copyfile(source, boot)
    if sha256_file(boot) != boot_hash:
        raise RecompileError("O ELF foi alterado durante a cópia. Importe a ISO novamente.")
    map_copy = destination / "functions.csv"
    if function_map is not None:
        shutil.copyfile(function_map, map_copy)

    configuration = destination / "recomp.toml"
    analysis_log = destination / "analyzer.log"
    recompile_log = destination / "recompiler.log"
    run_logged([str(analyzer), "boot.elf", configuration.name], destination, analysis_log)
    configure(configuration, function_map is not None)
    run_logged([str(recompiler), configuration.name], destination, recompile_log)
    if function_map is not None and not re.search(
        rb"ghidra-map - Loaded [1-9][0-9]* functions from Ghidra map", recompile_log.read_bytes()
    ):
        raise RecompileError("O PS2Recomp não aceitou funções do mapa. Consulte recompiler.log.")

    files = {
        path.relative_to(destination).as_posix(): sha256_file(path)
        for path in sorted((destination / "output").rglob("*"))
        if path.is_file() and path.suffix in GENERATED_SUFFIXES
    }
    if REGISTRATION not in files or DECLARATIONS not in files:
        raise RecompileError("O recompilador não gerou os arquivos de registro e declarações. Consulte recompiler.log.")
    log_text = recompile_log.read_text(encoding="utf-8", errors="replace")
    totals = re.search(r"^Warnings: (\d+), errors: (\d+)$", log_text, re.MULTILINE)

    report = {
        "schema_version": 1,
        "console": "ps2",
        "serial": manifest.get("serial"),
        "disc_sha256": manifest["disc"]["sha256"],
        "boot_sha256": boot_hash,
        "tools": {
            "repository": SOURCE_URL,
            "revision": REVISION,
            "analyzer_sha256": sha256_file(analyzer),
            "recompiler_sha256": sha256_file(recompiler),
        },
        "configuration": {"path": configuration.name, "sha256": sha256_file(configuration)},
        "function_map": {"path": map_copy.name, "sha256": sha256_file(map_copy)} if function_map else None,
        "logs": {"analyzer": analysis_log.name, "recompiler": recompile_log.name},
        "translator_diagnostics": {"warnings": int(totals[1]), "errors": int(totals[2])} if totals else None,
        "generated_sources": files,
    }
    pending = destination / "recompile.json.tmp"
    pending.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    pending.rename(destination / "recompile.json")
    return report
