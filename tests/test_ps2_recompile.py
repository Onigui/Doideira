import hashlib
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from doideira.ps2_recompile import recompile_import
from doideira.ps2recomp_tools import EXE, REVISION, TOOL_NAMES, RecompileError
from test_ps2_iso import make_test_elf, write_test_iso


MAP_CONTENT = "Name,Start,End,Size\nentry_test,0x00100000,0x00100008,8\n"


class RecompileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.imported = self.root / "importado"
        self.imported.mkdir()
        self.destination = self.root / "traduzido"
        self.tools = self.root / "tools"
        self.tools.mkdir()
        for binary in TOOL_NAMES:
            (self.tools / (binary + EXE)).write_bytes(binary.encode("ascii"))
        elf = make_test_elf()
        (self.imported / "boot.elf").write_bytes(elf)
        self.manifest = {
            "schema_version": 1, "console": "ps2", "disc": {"sha256": "7" * 64},
            "boot": {"file": "boot.elf", "format": "elf32-mips-le", "sha256": hashlib.sha256(elf).hexdigest()},
        }
        (self.imported / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        prepare = patch("doideira.ps2_recompile.prepare_tools", return_value=self.tools)
        self.prepare = prepare.start()
        self.addCleanup(prepare.stop)

    def fake_tool(self, command, directory, log):
        if Path(command[0]).stem == "ps2_analyzer":
            self.assertEqual(command[1:], ["boot.elf", "recomp.toml"])
            (directory / "recomp.toml").write_text(
                '[general]\ninput = "boot.elf"\noutput = "./output/"\nghidra_output = ""\n',
                encoding="utf-8",
            )
            log.write_text("analysis complete\n", encoding="utf-8")
        else:
            self.assertEqual(command[1:], ["recomp.toml"])
            output = directory / "output"
            output.mkdir()
            (output / "register_functions.cpp").write_text("// registration\n", encoding="utf-8")
            (output / "ps2_recompiled_functions.h").write_text("// declarations\n", encoding="utf-8")
            log.write_text(
                "Warnings: 3, errors: 2\n[info] ghidra-map - Loaded 1 functions from Ghidra map\n",
                encoding="utf-8",
            )

    def test_records_stable_hashes_and_copies_function_map(self):
        map_path = self.root / "mapa do usuário.csv"
        map_path.write_text(MAP_CONTENT, encoding="utf-8")
        with patch("doideira.ps2_recompile.run_logged", side_effect=self.fake_tool):
            report = recompile_import(self.imported, self.destination, self.root, map_path)
            repeated = recompile_import(self.imported, self.root / "repetido", self.root, map_path)
        self.assertEqual(report, repeated)
        self.assertEqual(report["tools"]["revision"], REVISION)
        self.assertEqual(report["boot_sha256"], self.manifest["boot"]["sha256"])
        self.assertEqual(report["translator_diagnostics"], {"warnings": 3, "errors": 2})
        self.assertEqual((self.destination / "functions.csv").read_bytes(), map_path.read_bytes())
        configuration = tomllib.loads((self.destination / "recomp.toml").read_text("utf-8"))
        self.assertEqual(configuration["general"]["ghidra_output"], "functions.csv")
        self.assertEqual(report, json.loads((self.destination / "recompile.json").read_text("utf-8")))

    def test_refuses_changed_elf_without_preparing_tools(self):
        (self.imported / "boot.elf").write_bytes(b"changed")
        with self.assertRaisesRegex(RecompileError, "SHA-256"):
            recompile_import(self.imported, self.destination, self.root)
        self.prepare.assert_not_called()
        self.assertFalse(self.destination.exists())

    def test_refuses_non_ps2_manifest_without_preparing_tools(self):
        self.manifest["console"] = "other"
        (self.imported / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        with self.assertRaisesRegex(RecompileError, "Manifesto"):
            recompile_import(self.imported, self.destination, self.root)
        self.prepare.assert_not_called()

    def test_keeps_log_and_omits_completion_report_on_tool_failure(self):
        def fail_after_analysis(command, directory, log):
            if Path(command[0]).stem == "ps2_recomp":
                log.write_text("translation failed", encoding="utf-8")
                raise RecompileError("exit 1")
            self.fake_tool(command, directory, log)

        with patch("doideira.ps2_recompile.run_logged", side_effect=fail_after_analysis):
            with self.assertRaisesRegex(RecompileError, "exit 1"):
                recompile_import(self.imported, self.destination, self.root)
        self.assertEqual((self.destination / "recompiler.log").read_text("utf-8"), "translation failed")
        self.assertFalse((self.destination / "recompile.json").exists())


@unittest.skipUnless(os.environ.get("DOIDEIRA_RECOMP_TEST_CACHE"), "requer build real do PS2Recomp")
class RealRecompileTest(unittest.TestCase):
    def test_import_and_real_recompile_twice(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / "desenvolvimento.iso"
            write_test_iso(image)
            imported = root / "importado"
            mapping = root / "mapa.csv"
            mapping.write_text(MAP_CONTENT, encoding="utf-8")
            cli = [sys.executable, "-X", "utf8", "-m", "doideira"]
            subprocess.run([*cli, "import-iso", str(image), str(imported)], check=True)
            reports = []
            for folder in (root / "recompilação 1", root / "recompilação 2"):
                process = subprocess.run(
                    [*cli, "recompile", str(imported), str(folder), "--function-map", str(mapping),
                     "--tool-cache", os.environ["DOIDEIRA_RECOMP_TEST_CACHE"]],
                    capture_output=True, encoding="utf-8",
                )
                self.assertEqual(process.returncode, 0, process.stderr)
                reports.append(json.loads((folder / "recompile.json").read_text("utf-8")))
                self.assertIn("Generated functions: 1", (folder / "recompiler.log").read_text("utf-8"))
            self.assertEqual(reports[0], reports[1])
            self.assertTrue(any("entry_test" in file for file in reports[0]["generated_sources"]))
