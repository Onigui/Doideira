import hashlib
import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pycdlib import PyCdlib

from doideira.ps2_iso import IsoImportError, import_iso


BOOT_CONFIG = b"BOOT2 = cdrom0:\\SLUS_123.45;1\r\nVER = 1.00\r\n"


def make_test_elf(*, machine=8, entry=0x100000, segment_offset=84):
    header = struct.pack(
        "<16sHHIIIIIHHHHHH",
        b"\x7fELF\x01\x01\x01".ljust(16, b"\0"),
        2, machine, 1, entry, 52, 0, 0, 52, 32, 1, 0, 0, 0,
    )
    # Um segmento executável de oito bytes com JR $ra e NOP.
    segment = struct.pack("<8I", 1, segment_offset, 0x100000, 0x100000, 8, 8, 5, 4)
    return header + segment + struct.pack("<II", 0x03E00008, 0)


def write_test_iso(image, config=BOOT_CONFIG, files=None):
    disc = PyCdlib()
    disc.new(interchange_level=3, vol_ident="DOIDEIRA_TEST")
    try:
        if config is not None:
            disc.add_fp(io.BytesIO(config), len(config), iso_path="/SYSTEM.CNF;1")
        if files is None:
            files = {"/SLUS_123.45;1": make_test_elf()}
        directories = set()
        for path, contents in files.items():
            parent = ""
            for name in path.split("/")[1:-1]:
                parent += "/" + name
                if parent not in directories:
                    disc.add_directory(iso_path=parent)
                    directories.add(parent)
            disc.add_fp(io.BytesIO(contents), len(contents), iso_path=path)
        disc.write(str(image))
    finally:
        disc.close()


class ImportIsoTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.image = self.root / "entrada de teste.iso"
        self.destination = self.root / "saída de teste"

    def make_iso(self, config=BOOT_CONFIG, files=None):
        write_test_iso(self.image, config, files)

    def assert_import_error(self, message):
        with self.assertRaisesRegex(IsoImportError, message):
            import_iso(self.image, self.destination)
        self.assertFalse(self.destination.exists())

    def test_extracts_elf_and_writes_reproducible_manifest(self):
        self.make_iso()
        manifest = import_iso(self.image, self.destination)
        self.assertEqual(manifest["console"], "ps2")
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(manifest["serial"], "SLUS-12345")
        self.assertEqual(manifest["disc"]["sha256"], hashlib.sha256(self.image.read_bytes()).hexdigest())
        self.assertEqual(manifest["boot"]["disc_path"], "/SLUS_123.45;1")
        self.assertEqual(manifest["boot"]["entry_point"], "0x00100000")
        boot = (self.destination / "boot.elf").read_bytes()
        self.assertEqual(boot, make_test_elf())
        self.assertEqual(manifest["boot"]["sha256"], hashlib.sha256(boot).hexdigest())
        self.assertEqual(json.loads((self.destination / "manifest.json").read_text("utf-8")), manifest)
        self.assertEqual(import_iso(self.image, self.root / "repetição"), manifest)

    def test_accepts_nested_case_insensitive_path_without_version(self):
        self.make_iso(b"boot2=CDROM0:/boot/diag.elf\n", {"/BOOT/DIAG.ELF;1": make_test_elf()})
        manifest = import_iso(self.image, self.destination)
        self.assertEqual(manifest["boot"]["disc_path"], "/BOOT/DIAG.ELF;1")
        self.assertIsNone(manifest["serial"])

    def test_selects_the_explicit_file_version(self):
        self.make_iso(
            b"BOOT2=cdrom0:/DIAG.ELF;2",
            {"/DIAG.ELF;1": b"old", "/DIAG.ELF;2": make_test_elf()},
        )
        self.assertEqual(import_iso(self.image, self.destination)["boot"]["disc_path"], "/DIAG.ELF;2")

    def test_rejects_ambiguous_file_version(self):
        self.make_iso(
            b"BOOT2=cdrom0:/DIAG.ELF",
            {"/DIAG.ELF;1": make_test_elf(), "/DIAG.ELF;2": make_test_elf()},
        )
        self.assert_import_error("Caminho ambíguo")

    def test_rejects_plain_input_as_unsupported(self):
        self.image.write_bytes(b"MComprHD")
        self.assert_import_error("Formato sem suporte")

    def test_rejects_invalid_iso_with_recognized_signature(self):
        self.image.write_bytes(b"\0" * (16 * 2048) + b"\x01CD001\x01")
        self.assert_import_error("Imagem ISO inválida")

    def test_rejects_disc_without_system_cnf(self):
        self.make_iso(config=None)
        self.assert_import_error("SYSTEM.CNF")

    def test_rejects_ps1_boot_key(self):
        self.make_iso(b"BOOT = cdrom:\\SLUS_123.45;1\r\n")
        self.assert_import_error("uma única entrada BOOT2")

    def test_rejects_duplicate_boot_keys(self):
        self.make_iso(BOOT_CONFIG + BOOT_CONFIG)
        self.assert_import_error("uma única entrada BOOT2")

    def test_rejects_parent_path_component(self):
        self.make_iso(b"BOOT2 = cdrom0:\\..\\SLUS_123.45;1\n")
        self.assert_import_error("caminho inválido")

    def test_rejects_boot_path_that_does_not_exist(self):
        self.make_iso(files={})
        self.assert_import_error("Caminho ausente")

    def test_rejects_invalid_elf_variants(self):
        for elf, message in (
            (b"\x7fELF", "truncado"),
            (make_test_elf(machine=3), "ELF MIPS"),
            (make_test_elf(segment_offset=1000), "Segmento carregável"),
            (make_test_elf(entry=0x102000), "Ponto de entrada"),
        ):
            with self.subTest(message=message):
                self.make_iso(files={"/SLUS_123.45;1": elf})
                self.assert_import_error(message)

    def test_leaves_existing_output_untouched(self):
        self.make_iso()
        self.destination.mkdir()
        existing = self.destination / "boot.elf"
        existing.write_bytes(b"arquivo anterior")
        with self.assertRaisesRegex(IsoImportError, "pasta de saída já existe"):
            import_iso(self.image, self.destination)
        self.assertEqual(existing.read_bytes(), b"arquivo anterior")
        self.assertFalse((self.destination / "manifest.json").exists())

    def test_removes_partial_output_after_io_failure(self):
        self.make_iso()
        with patch("doideira.ps2_iso.json.dump", side_effect=OSError("falha de gravação")):
            with self.assertRaisesRegex(OSError, "falha de gravação"):
                import_iso(self.image, self.destination)
        self.assertFalse(self.destination.exists())

    def test_command_line_success_and_error(self):
        self.make_iso()
        command = [sys.executable, "-X", "utf8", "-m", "doideira", "import-iso"]
        result = subprocess.run(
            [*command, str(self.image), str(self.destination)], capture_output=True, encoding="utf-8"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("manifest.json", result.stdout)
        result = subprocess.run(
            [*command, str(self.image), str(self.destination)], capture_output=True, encoding="utf-8"
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("pasta de saída já existe", result.stderr)


if __name__ == "__main__":
    unittest.main()
