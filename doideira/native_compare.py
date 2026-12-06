"""Compara a ALU recompilada com vetores capturados num PS2 físico."""

import hashlib
import json
import re
import struct
from pathlib import Path

from .native_diagnostic import EE_PREFIX, execute_diagnostic, link_diagnostic, make_diagnostic_disc, verify_x64
from .ps2_iso import ELF_HEADER, PROGRAM_HEADER, IsoImportError, import_iso
from .ps2_recompile import recompile_import, sha256_file
from .ps2recomp_tools import REVISION, RecompileError


REFERENCE_REVISION = "97469ffbed8631277b94e28d01dabd702aa97ef3"
REFERENCE_SHA256 = "ca8e2f3e76df48f98b2ebc89b4d1181dd5b407e76e6bae642cfec5a933223c76"
REFERENCE_FILE = Path(__file__).resolve().parents[1] / "reference" / "ps2autotests" / "alu.expected"
OPERATIONS = (
    "addu", "and", "daddu", "dsllv", "dsrav", "dsrlv", "dsubu", "nor",
    "or", "sllv", "slt", "sltu", "srav", "srlv", "subu", "xor",
)
# Os quatro words em ordem de exibição, conforme PRINT_R de shared.h.
OPERANDS = {
    "C_ZERO": "00000000000000000000000000000000",
    "C_ONE": "00000000000000000000000000000001",
    "C_NEGONE": "ffffffffffffffffffffffffffffffff",
    "C_S16_MAX": "00000000000000000000000000007fff",
    "C_S16_MIN": "ffffffffffffffffffffffffffff8000",
    "C_S32_MAX": "0000000000000000000000007fffffff",
    "C_S32_MIN": "ffffffffffffffffffffffff80000000",
    "C_S64_MAX": "00000000000000007fffffffffffffff",
    "C_S64_MIN": "ffffffffffffffff8000000000000000",
    "C_GARBAGE1": "0000133a000013390000133800001337",
    "C_GARBAGE2": "deadbeecdeadbeeddeadbeeedeadbeef",
}
REFERENCE_ROW = re.compile(r"  (\w+) (C_\w+), (C_\w+): ((?:[0-9a-f]{8} ){3}[0-9a-f]{8})")
ACTUAL_ROW = re.compile(rb"DOIDEIRA_ALU (\w+) ([0-9a-f]{32}) ([0-9a-f]{32})")


def read_reference(path: Path = REFERENCE_FILE) -> dict[tuple[str, str], dict[str, str]]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REFERENCE_SHA256:
        raise RecompileError("A referência física do PS2 não confere com o SHA-256 fixado.")
    cases: dict[tuple[str, str], dict[str, str]] = {}
    for line in raw.decode("ascii").splitlines():
        match = REFERENCE_ROW.fullmatch(line)
        if match and match[1] in OPERATIONS:
            operation, left, right, result = match.groups()
            cases.setdefault((left, right), {})[operation] = result.replace(" ", "")
    if len(cases) != 12 or any(set(results) != set(OPERATIONS) for results in cases.values()):
        raise RecompileError("Referência incompleta para as operações selecionadas.")
    return cases


def compare_rows(expected: dict[str, str], output: bytes, operands: tuple[str, str]) -> tuple[list[dict], dict | None]:
    observed = {}
    for line in output.splitlines():
        if not line.startswith(b"DOIDEIRA_ALU "):
            continue
        match = ACTUAL_ROW.fullmatch(line)
        if match is None:
            return [], {"stage": "execution", "operands": operands, "detail": "Linha de saída ALU inválida."}
        operation, register, memory = (field.decode("ascii") for field in match.groups())
        if operation not in expected or operation in observed:
            return [], {"stage": "execution", "operands": operands, "operation": operation,
                        "detail": "Operação inesperada ou duplicada na saída."}
        observed[operation] = (register, memory)

    checks = []
    for operation in OPERATIONS:
        if operation not in observed:
            return checks, {"stage": "execution", "operation": operation, "operands": operands,
                            "detail": "O executor não registrou a operação."}
        register, memory = observed[operation]
        row = {"operation": operation, "operands": operands, "expected": expected[operation],
               "register": register, "memory": memory}
        if register != expected[operation]:
            return checks, {"stage": "cpu", **row}
        if memory != expected[operation]:
            return checks, {"stage": "execution", **row}
        checks.append(row)
    return checks, None


def compare_entry_word(imported: Path, generated: Path) -> dict:
    elf = (imported / "boot.elf").read_bytes()
    _, _, _, _, entry, table, _, _, _, stride, count, *_ = ELF_HEADER.unpack_from(elf)
    expected = None
    for index in range(count):
        kind, offset, address, _, size, *_ = PROGRAM_HEADER.unpack_from(elf, table + index * stride)
        if kind == 1 and address <= entry and entry + 4 <= address + size:
            expected = struct.unpack_from("<I", elf, offset + entry - address)[0]
            break
    comment = re.compile(rf"// 0x0*{entry:x}: 0x([0-9a-f]+)\b", re.IGNORECASE)
    for source in sorted(generated.glob("*.cpp")):
        match = comment.search(source.read_text(encoding="utf-8"))
        if match and expected is not None:
            observed = int(match[1], 16)
            return {"stage": "translation", "entry": f"0x{entry:08x}", "source": source.name,
                    "expected": f"0x{expected:08x}", "observed": f"0x{observed:08x}",
                    "matches": expected == observed}
    raise RecompileError("Não foi possível localizar a instrução de entrada no ELF e no C++ gerado.")


def compare_native(diagnostic: Path, destination: Path, ps2_bin: Path, cache: Path) -> dict:
    diagnostic = diagnostic.resolve()
    destination = destination.resolve()
    try:
        destination.mkdir()
    except FileExistsError as error:
        raise RecompileError("A pasta de comparação já existe. Escolha uma pasta nova.") from error

    report = {
        "schema_version": 1, "ps2recomp_revision": REVISION,
        "reference": {"repository": "https://github.com/unknownbrackets/ps2autotests", "revision": REFERENCE_REVISION,
                      "path": "tests/cpu/ee/alu.expected", "sha256": REFERENCE_SHA256},
        "checks": [], "probes": {}, "first_divergence": None,
    }
    stage = "reference"
    try:
        cases = read_reference()
        stage = "execution"
        binary = diagnostic / "native" / "doideira-diagnostic.exe"
        proof = json.loads((diagnostic / "native-diagnostic.json").read_text(encoding="utf-8"))
        if sha256_file(binary) != proof["executable_sha256"] or (
            sha256_file(binary.with_name("boot.elf")) != proof["guest_elf_sha256"]
        ) or proof["ps2recomp_revision"] != REVISION:
            raise RecompileError("O executável ou ELF diverge do diagnóstico verificado.")
        report["diagnostic"] = {"executable_sha256": proof["executable_sha256"],
                                "guest_elf_sha256": proof["guest_elf_sha256"]}
        verify_x64(binary)
        with (destination / "native-compare.log").open("wb") as log:
            for operands, expected in cases.items():
                log.write(f"\n{operands[0]}, {operands[1]}\n".encode("ascii"))
                arguments = ["--alu", *(OPERANDS[name] for name in operands), OPERANDS["C_GARBAGE1"]]
                observed = execute_diagnostic(binary, arguments, log)
                if observed.returncode:
                    report["first_divergence"] = {"stage": "execution", "operands": operands,
                                                  "exit_code": observed.returncode}
                    break
                checks, divergence = compare_rows(expected, observed.stdout, operands)
                report["checks"].extend(checks)
                if divergence:
                    report["first_divergence"] = divergence
                    break

        if report["first_divergence"] is None:
            stage = "translation"
            nominal = compare_entry_word(diagnostic / "importado", diagnostic / "recompilado" / "output")
            report["probes"]["nominal_entry"] = nominal
            if not nominal["matches"]:
                report["first_divergence"] = nominal
            else:
                stage = "import"
                broken_image = destination / "truncated.iso"
                with (diagnostic / "diagnostic.iso").open("rb") as source:
                    broken_image.write_bytes(source.read(16 * 2048 + 7))
                try:
                    import_iso(broken_image, destination / "truncated-import")
                except IsoImportError as error:
                    report["probes"]["truncated_iso"] = {"stage": stage, "rejected": True, "detail": str(error)}
                else:
                    raise RecompileError("O importador aceitou uma ISO truncada.")

                stage = "preparation"
                layout = destination / "overlap"
                layout.mkdir()
                elf = layout / "overlap.elf"
                linker = ps2_bin.resolve() / (EE_PREFIX + "ld.bfd.exe")
                link_diagnostic(linker, elf, [diagnostic / "sum.o", diagnostic / "alu.o"], isolated_text=False)
                image = layout / "overlap.iso"
                make_diagnostic_disc(elf, image)
                stage = "import"
                import_iso(image, layout / "importado")
                stage = "translation"
                recompile_import(layout / "importado", layout / "recompilado", cache)
                report["probes"]["overlapping_sections"] = compare_entry_word(
                    layout / "importado", layout / "recompilado" / "output"
                )
    except (IsoImportError, OSError, ValueError, KeyError, struct.error) as error:
        report["first_divergence"] = {"stage": stage, "detail": str(error)}

    report["status"] = "passed" if report["first_divergence"] is None else "failed"
    pending = destination / "native-comparison.json.tmp"
    pending.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    pending.rename(destination / "native-comparison.json")
    return report
