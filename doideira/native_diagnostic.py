"""Constrói e verifica o primeiro diagnóstico nativo de PS2 para Windows x64."""

import io
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

from pycdlib import PyCdlib

from .ps2_iso import ELF_HEADER, PROGRAM_HEADER, import_iso
from .ps2_recompile import recompile_import, sha256_file
from .ps2recomp_tools import DEFAULT_CACHE, REVISION, RecompileError, build_environment, run_logged


DIAGNOSTIC_SOURCE = Path(__file__).resolve().parents[1] / "native" / "diagnostic"
EE_PREFIX = "mips64r5900el-ps2-elf-"
DEFAULT_EE_BIN = Path(os.environ["PS2DEV"]) / "ee" / "bin" if "PS2DEV" in os.environ else (
    DEFAULT_CACHE / "ps2dev" / "v2.0.0" / "ee" / "bin"
)


def make_diagnostic_disc(elf: Path, image: Path) -> None:
    disc = PyCdlib()
    disc.new(interchange_level=3, vol_ident="DOIDEIRA_DIAG")
    try:
        config = b"BOOT2 = cdrom0:\\DIAG.ELF;1\r\n"
        disc.add_fp(io.BytesIO(config), len(config), iso_path="/SYSTEM.CNF;1")
        disc.add_file(str(elf), iso_path="/DIAG.ELF;1")
        disc.write(str(image))
    finally:
        disc.close()


def verify_x64(executable: Path) -> None:
    with executable.open("rb") as stream:
        header = stream.read(64)
        if len(header) == 64 and header.startswith(b"MZ"):
            stream.seek(struct.unpack_from("<I", header, 60)[0])
            signature_and_machine = stream.read(6)
            if signature_and_machine == b"PE\0\0\x64\x86":
                return
    raise RecompileError("O executável gerado não é um PE x64 do Windows.")


def execute_diagnostic(binary: Path, arguments: list[str], output, elf: str = "boot.elf") -> subprocess.CompletedProcess:
    # O processo precisa rodar mesmo sem o compilador e o PS2DEV no PATH.
    windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    environment = {**os.environ, "PATH": str(windows / "System32")}
    try:
        run = subprocess.run(
            [str(binary), elf, *arguments], cwd=binary.parent, env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30,
        )
    except subprocess.TimeoutExpired as error:
        output.write(error.stdout or b"")
        raise RecompileError(f"O diagnóstico excedeu o tempo de execução. Consulte {output.name}.") from error
    output.write(run.stdout)
    return run


def verify_execution(binary: Path, log: Path) -> list[dict]:
    checks = []
    with log.open("wb") as output:
        for limit in (0, 7, 12, 65535):
            expected = limit * (limit + 1) // 2
            run = execute_diagnostic(binary, [str(limit)], output)
            expected_line = f"DOIDEIRA_RESULT limit={limit} return={expected} memory={expected}"
            if run.returncode or expected_line.encode("ascii") not in run.stdout.splitlines():
                raise RecompileError(f"Resultado incorreto para limite {limit}. Consulte {log}.")
            checks.append({"limit": limit, "return": expected, "memory": expected})
    return checks


def verify_overlay_reservations(binary: Path, log: Path) -> None:
    elf = (binary.parent / "boot.elf").read_bytes()
    fields = list(ELF_HEADER.unpack_from(elf))
    table_end = fields[5] + fields[9] * fields[10]
    # O linker alinha o primeiro segmento a 4 KiB e deixa espaço após a tabela.
    if any(elf[table_end:table_end + PROGRAM_HEADER.size]):
        raise RecompileError("O ELF de diagnóstico não tem espaço para o segmento de teste.")
    fields[10] += 1
    probe = binary.parent / "overlay-test.elf"
    with log.open("wb") as output:
        try:
            for file_size in (0, 4):
                payload = bytearray(elf)
                ELF_HEADER.pack_into(payload, 0, *fields)
                PROGRAM_HEADER.pack_into(payload, table_end, 1, 0, 0x05000000, 0x05000000, file_size, 256, 7, 128)
                probe.write_bytes(payload)
                result = execute_diagnostic(binary, ["--load-only"], output, probe.name)
                if file_size == 0 and (result.returncode or b"DOIDEIRA_ELF_LOADED" not in result.stdout):
                    raise RecompileError(f"O carregador recusou a reserva vazia. Consulte {log}.")
                if file_size != 0 and (not result.returncode or b"exceeds RDRAM bounds" not in result.stdout):
                    raise RecompileError(f"O carregador não identificou o segmento inválido. Consulte {log}.")
        finally:
            probe.unlink(missing_ok=True)


def link_diagnostic(linker: Path, elf: Path, objects: list[Path], *, isolated_text: bool) -> None:
    command = [str(linker), "-m", "elf32lr5900", "-EL", "-Ttext-segment=0x00100000"]
    if isolated_text:
        # O script padrão do linker dá a .reginfo e a .text o mesmo endereço sem -Ttext.
        command.append("-Ttext=0x00101000")
    run_logged([*command, "-e", "_start", "-o", elf.name, *(str(path) for path in objects)],
               elf.parent, elf.parent / "guest-build.log")


def build_native_diagnostic(destination: Path, ps2_bin: Path, cache: Path) -> dict:
    if os.name != "nt":
        raise RecompileError("O diagnóstico nativo desta etapa precisa ser construído e executado no Windows x64.")
    environment = build_environment()
    cmake = shutil.which("cmake", path=environment["PATH"])
    if cmake is None:
        raise RecompileError("O diagnóstico precisa de CMake e de um compilador C++20 para Windows x64.")
    assembler = ps2_bin.resolve() / (EE_PREFIX + "as.exe")
    linker = ps2_bin.resolve() / (EE_PREFIX + "ld.bfd.exe")
    if not assembler.is_file() or not linker.is_file():
        raise RecompileError("Informe em --ps2-bin a pasta ee/bin do PS2DEV para Windows.")

    destination = destination.resolve()
    try:
        destination.mkdir()
    except FileExistsError as error:
        raise RecompileError("A pasta do diagnóstico já existe. Escolha uma pasta nova.") from error
    guest_log = destination / "guest-build.log"
    elf = destination / "diagnostic.elf"
    objects = [destination / "sum.o", destination / "alu.o"]
    for obj in objects:
        source = DIAGNOSTIC_SOURCE / obj.with_suffix(".s").name
        run_logged([str(assembler), "-EL", "-32", "--gdwarf-2", "-o", obj.name, str(source)],
                   destination, guest_log)
    link_diagnostic(linker, elf, objects, isolated_text=True)

    image = destination / "diagnostic.iso"
    imported = destination / "importado"
    translated = destination / "recompilado"
    make_diagnostic_disc(elf, image)
    import_iso(image, imported)
    recompile_import(imported, translated, cache)

    build = destination / "build"
    package = destination / "native"
    native_log = destination / "native-build.log"
    commands = [
        [cmake, "-S", str(DIAGNOSTIC_SOURCE), "-B", str(build), "-DCMAKE_BUILD_TYPE=Release",
         f"-DPS2RECOMP_REVISION={REVISION}", f"-DDOIDEIRA_GENERATED={(translated / 'output').as_posix()}"],
        [cmake, "--build", str(build), "--config", "Release", "--parallel", "6", "--target", "doideira-diagnostic"],
        [cmake, "--install", str(build), "--config", "Release", "--component", "doideira-diagnostic",
         "--prefix", str(package)],
    ]
    for command in commands:
        run_logged(command, destination, native_log, environment)

    binary = package / "doideira-diagnostic.exe"
    shutil.copyfile(translated / "boot.elf", package / "boot.elf")
    verify_x64(binary)
    cases = verify_execution(binary, destination / "native-run.log")
    verify_overlay_reservations(binary, destination / "native-loader.log")
    rpc_log = destination / "native-rpc.log"
    with rpc_log.open("wb") as output:
        rpc_binding = execute_diagnostic(binary, ["--rpc-bind"], output)
    if rpc_binding.returncode or b"DOIDEIRA_RPC_BIND_PASSED" not in rpc_binding.stdout.splitlines():
        raise RecompileError(f"O teste do registro RPC do EE falhou. Consulte {rpc_log}.")
    result = {
        "machine": "windows-x64",
        "executable": "native/doideira-diagnostic.exe",
        "executable_sha256": sha256_file(binary),
        "guest_elf_sha256": sha256_file(elf),
        "ps2recomp_revision": REVISION,
        "cases": cases,
        "loader_overlay_reservation_test": "passed",
        "iop_ee_rpc_binding_test": "passed",
    }
    (destination / "native-diagnostic.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result
