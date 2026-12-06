"""Importação de imagens ISO 9660 de PS2, sem executar o código extraído."""

import hashlib
import io
import json
import os
import re
import shutil
import struct
import tempfile
from pathlib import Path
from typing import BinaryIO

from pycdlib import PyCdlib
from pycdlib.pycdlibexception import PyCdlibException


class IsoImportError(ValueError):
    """A imagem ou o destino não atende aos requisitos de importação."""


SECTOR_SIZE = 2048
SYSTEM_CNF_LIMIT = 64 * 1024
ELF_HEADER = struct.Struct("<16sHHIIIIIHHHHHH")
PROGRAM_HEADER = struct.Struct("<8I")
DISC_PATH_COMPONENT = re.compile(r"[A-Za-z0-9_.+-]+(?:;[0-9]+)?", re.ASCII)
DISC_SERIAL = re.compile(r"([A-Z]{4})_([0-9]{3})\.([0-9]{2})", re.ASCII)


def boot_components(config: bytes) -> list[str]:
    entries = []
    for line in config.decode("ascii", errors="replace").splitlines():
        key, separator, value = line.partition("=")
        if separator and key.strip().upper() == "BOOT2":
            entries.append(value.strip())
    if len(entries) != 1:
        raise IsoImportError("SYSTEM.CNF precisa conter uma única entrada BOOT2 de PS2.")

    device, separator, path = entries[0].partition(":")
    if not separator or device.lower() != "cdrom0" or not path.startswith(("\\", "/")):
        raise IsoImportError("BOOT2 precisa apontar para um caminho absoluto em cdrom0:.")
    components = path.replace("\\", "/")[1:].split("/")
    if any(part in (".", "..") or not DISC_PATH_COMPONENT.fullmatch(part) for part in components):
        raise IsoImportError("BOOT2 contém um caminho inválido.")
    if any(";" in part for part in components[:-1]):
        raise IsoImportError("BOOT2 contém uma versão de arquivo no nome de um diretório.")
    return components


def find_disc_path(disc: PyCdlib, components: list[str]) -> str:
    parent = "/"
    for index, component in enumerate(components):
        need_directory = index < len(components) - 1
        names = set()
        for record in disc.list_children(iso_path=parent):
            if record.is_dot() or record.is_dotdot() or record.is_dir() != need_directory:
                continue
            name = record.file_identifier().decode("ascii", errors="replace")
            candidate = name if ";" in component else name.partition(";")[0]
            if candidate.upper() == component.upper():
                names.add(name)
        if len(names) != 1:
            problem = "ausente" if not names else "ambíguo"
            raise IsoImportError(f"Caminho {problem} na imagem ISO: {parent}{component}")
        parent = f"{parent}{names.pop()}" + ("/" if need_directory else "")
    return parent


def disc_file_size(disc: PyCdlib, path: str) -> int:
    record = disc.get_record(iso_path=path)
    size = 0
    while record is not None:
        size += record.data_length
        record = record.data_continuation
    return size


def validate_elf(executable: BinaryIO, size: int) -> int:
    executable.seek(0)
    header = executable.read(ELF_HEADER.size)
    if len(header) != ELF_HEADER.size:
        raise IsoImportError("ELF de inicialização truncado.")
    ident, kind, machine, version, entry, table, _, _, header_size, row_size, count, *_ = (
        ELF_HEADER.unpack(header)
    )
    # ELF32, little-endian, versão 1, ET_EXEC e EM_MIPS.
    if ident[:7] != b"\x7fELF\x01\x01\x01" or (kind, machine, version) != (2, 8, 1):
        raise IsoImportError("BOOT2 precisa apontar para um executável ELF MIPS de 32 bits little-endian.")
    if (
        header_size != ELF_HEADER.size
        or row_size != PROGRAM_HEADER.size
        or not 0 < count < 0xFFFF
        or table < header_size
        or table + count * row_size > size
    ):
        raise IsoImportError("Tabela de segmentos ELF inválida ou truncada.")

    executable.seek(table)
    entry_found = False
    for _ in range(count):
        kind, offset, address, _, file_size, memory_size, flags, _ = PROGRAM_HEADER.unpack(
            executable.read(row_size)
        )
        if kind != 1:  # PT_LOAD
            continue
        if file_size > memory_size or offset + file_size > size or address + memory_size > 2**32:
            raise IsoImportError("Segmento carregável ELF inválido ou fora dos limites do arquivo.")
        if flags & 1 and address <= entry and entry + 4 <= address + file_size:
            entry_found = True
    if entry % 4 or not entry_found:
        raise IsoImportError("Ponto de entrada ELF fora dos segmentos executáveis ou desalinhado.")
    return entry


def import_iso(image: Path, destination: Path) -> dict:
    """Extrai o ELF para uma pasta nova e retorna o manifesto gravado nela."""
    with image.open("rb") as source, tempfile.TemporaryFile() as executable:
        initial_stat = os.fstat(source.fileno())
        source.seek(16 * SECTOR_SIZE + 1)
        if source.read(5) != b"CD001":
            raise IsoImportError("Formato sem suporte. Use uma imagem ISO 9660 com setores de 2048 bytes.")
        source.seek(0)
        disc = PyCdlib()
        try:
            disc.open_fp(source)
        except PyCdlibException as error:
            raise IsoImportError(f"Imagem ISO inválida: {error}") from error
        try:
            config_path = find_disc_path(disc, ["SYSTEM.CNF"])
            config_size = disc_file_size(disc, config_path)
            if config_size > SYSTEM_CNF_LIMIT:
                raise IsoImportError("SYSTEM.CNF excede 64 KiB.")
            config = io.BytesIO()
            disc.get_file_from_iso_fp(config, iso_path=config_path)
            if config.tell() != config_size:
                raise IsoImportError("SYSTEM.CNF está truncado na imagem ISO.")
            boot_path = find_disc_path(disc, boot_components(config.getvalue()))
            expected_elf_size = disc_file_size(disc, boot_path)
            if expected_elf_size > initial_stat.st_size:
                raise IsoImportError("O tamanho do ELF excede o da imagem ISO.")
            disc.get_file_from_iso_fp(executable, iso_path=boot_path)
            elf_size = executable.tell()
            if elf_size != expected_elf_size:
                raise IsoImportError("O executável de inicialização está truncado na imagem ISO.")
        except PyCdlibException as error:
            raise IsoImportError(f"Não foi possível ler o conteúdo da ISO: {error}") from error
        finally:
            disc.close()

        entry = validate_elf(executable, elf_size)
        executable.seek(0)
        elf_hash = hashlib.file_digest(executable, "sha256").hexdigest()
        source.seek(0)
        disc_hash = hashlib.file_digest(source, "sha256").hexdigest()
        final_stat = os.fstat(source.fileno())
        if (initial_stat.st_size, initial_stat.st_mtime_ns) != (
            final_stat.st_size, final_stat.st_mtime_ns
        ):
            raise IsoImportError("A imagem foi alterada durante a importação. Tente novamente.")

        serial_match = DISC_SERIAL.fullmatch(boot_path.rsplit("/", 1)[-1].partition(";")[0].upper())
        serial = None
        if serial_match:
            prefix, first_digits, last_digits = serial_match.groups()
            serial = f"{prefix}-{first_digits}{last_digits}"
        manifest = {
            "schema_version": 1,
            "console": "ps2",
            "serial": serial,
            "disc": {"format": "iso9660", "size_bytes": final_stat.st_size, "sha256": disc_hash},
            "boot": {
                "disc_path": boot_path,
                "file": "boot.elf",
                "format": "elf32-mips-le",
                "size_bytes": elf_size,
                "sha256": elf_hash,
                "entry_point": f"0x{entry:08x}",
            },
        }
        executable.seek(0)
        write_output(destination, executable, manifest)
    return manifest


def write_output(destination: Path, executable: BinaryIO, manifest: dict) -> None:
    try:
        destination.mkdir()
    except FileExistsError as error:
        raise IsoImportError("A pasta de saída já existe. Escolha uma pasta nova.") from error

    boot = destination / "boot.elf"
    pending = destination / "manifest.json.tmp"
    try:
        with boot.open("xb") as target:
            shutil.copyfileobj(executable, target)
        with pending.open("x", encoding="utf-8", newline="\n") as target:
            json.dump(manifest, target, indent=2, ensure_ascii=False)
            target.write("\n")
        pending.rename(destination / "manifest.json")
    except OSError:
        pending.unlink(missing_ok=True)
        boot.unlink(missing_ok=True)
        destination.rmdir()
        raise
