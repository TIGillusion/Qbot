"""Regression: shared I_memory path must use an f-string in exists()."""
from __future__ import annotations

import ast
import os
import tempfile
import unittest
from pathlib import Path


def _shared_memory_exists_check_source() -> str:
    """Return the exact exists()-check line from Qbot.main."""
    source = Path("Qbot.py").read_text(encoding="utf-8")
    for line in source.splitlines():
        stripped = line.strip()
        if "I_memory.txt" in stripped and "os.path.exists" in stripped and "/all/" in stripped:
            return stripped
    raise AssertionError("shared I_memory exists() check not found in Qbot.py")


class SharedMemoryPathTests(unittest.TestCase):
    def test_exists_check_uses_fstring(self) -> None:
        line = _shared_memory_exists_check_source()
        self.assertIn(
            'os.path.exists(f"./user/{role}/all/I_memory.txt")',
            line,
            msg=f"missing f-string on exists() check: {line}",
        )
        module = ast.parse(f"{line}\n    pass\n")
        exists_calls = [
            node
            for node in ast.walk(module)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "exists"
        ]
        self.assertTrue(exists_calls, "no exists() call parsed")
        arg = exists_calls[0].args[0]
        self.assertIsInstance(arg, ast.JoinedStr, "exists() path is not an f-string")

    def test_literal_brace_path_does_not_match_role_file(self) -> None:
        """Demonstrate the pre-fix failure mode: literal '{role}' never hits the real file."""
        with tempfile.TemporaryDirectory() as tmp:
            role = "demo_role"
            real_dir = Path(tmp) / "user" / role / "all"
            real_dir.mkdir(parents=True)
            real_file = real_dir / "I_memory.txt"
            real_file.write_text("keep-me", encoding="utf-8")
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                broken = os.path.exists("./user/{role}/all/I_memory.txt")
                fixed = os.path.exists(f"./user/{role}/all/I_memory.txt")
            finally:
                os.chdir(cwd)
            self.assertFalse(broken)
            self.assertTrue(fixed)
            self.assertEqual(real_file.read_text(encoding="utf-8"), "keep-me")


if __name__ == "__main__":
    unittest.main()
