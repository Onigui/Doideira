import tempfile
import unittest
from pathlib import Path

from doideira.native_compare import OPERATIONS, compare_entry_word, compare_rows, read_reference
from doideira.ps2recomp_tools import RecompileError
from test_ps2_iso import make_test_elf


class NativeComparisonTests(unittest.TestCase):
    def setUp(self):
        self.operands = ("C_ONE", "C_NEGONE")
        self.expected = read_reference()[self.operands]

    def trace(self, *, register_change=None, memory_change=None):
        register_change = register_change or {}
        memory_change = memory_change or {}
        return "\n".join(
            f"DOIDEIRA_ALU {operation} {register_change.get(operation, value)} {memory_change.get(operation, value)}"
            for operation, value in self.expected.items()
        ).encode("ascii")

    def test_reference_preserves_all_192_hardware_results(self):
        cases = read_reference()
        self.assertEqual(len(cases), 12)
        self.assertEqual(sum(len(operations) for operations in cases.values()), 192)
        checks, divergence = compare_rows(self.expected, self.trace(), self.operands)
        self.assertIsNone(divergence)
        self.assertEqual(len(checks), len(OPERATIONS))

    def test_first_cpu_divergence_identifies_operation_and_values(self):
        wrong = "0" * 32
        output = self.trace(register_change={"and": wrong, "xor": wrong})
        checks, divergence = compare_rows(self.expected, output, self.operands)
        self.assertEqual([check["operation"] for check in checks], ["addu"])
        self.assertEqual(divergence["stage"], "cpu")
        self.assertEqual(divergence["operation"], "and")
        self.assertEqual(divergence["register"], wrong)
        self.assertEqual(divergence["expected"], self.expected["and"])

    def test_matching_register_and_wrong_memory_is_an_execution_divergence(self):
        output = self.trace(memory_change={"addu": "f" * 32})
        checks, divergence = compare_rows(self.expected, output, self.operands)
        self.assertFalse(checks)
        self.assertEqual(divergence["stage"], "execution")
        self.assertEqual(divergence["operation"], "addu")
        self.assertEqual(divergence["register"], divergence["expected"])

    def test_missing_operation_is_an_execution_divergence(self):
        checks, divergence = compare_rows(self.expected, b"unrecognized output\n", self.operands)
        self.assertFalse(checks)
        self.assertEqual(divergence["stage"], "execution")
        self.assertEqual(divergence["operation"], "addu")

    def test_modified_hardware_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            modified = Path(temp) / "modified.expected"
            modified.write_bytes(b"replacement data")
            with self.assertRaisesRegex(RecompileError, "SHA-256"):
                read_reference(modified)

    def test_entry_probe_detects_the_wrong_translated_word(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "boot.elf").write_bytes(make_test_elf())
            (root / "guest.cpp").write_text("// 0x100000: 0x80030034  lb $v1, 52($zero)\n", encoding="utf-8")
            probe = compare_entry_word(root, root)
            self.assertFalse(probe["matches"])
            self.assertEqual(probe["stage"], "translation")
            self.assertEqual(probe["entry"], "0x00100000")
            self.assertEqual(probe["expected"], "0x03e00008")
            self.assertEqual(probe["observed"], "0x80030034")
