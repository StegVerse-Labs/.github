"""declared-tasks.yaml is readable by the merge gate and names commands that exist."""
from __future__ import annotations

import importlib.util
import re
import shlex
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "declared-tasks.yaml").read_text(encoding="utf-8")


def load_gate():
    spec = importlib.util.spec_from_file_location(
        "stegverse_merge_gate", ROOT / ".github" / "merge-gate" / "stegverse_merge_gate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DeclaredTasksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = load_gate().declared_task_commands(TEXT)

    def test_the_gate_reads_every_declared_task_once(self):
        names = re.findall(r"^  ([A-Za-z0-9_.-]+):\s*$", TEXT, re.M)
        self.assertTrue(names)
        self.assertEqual([name for name, _ in self.tasks], names)
        self.assertEqual(len(names), len(set(names)))

    def test_every_command_and_input_exists(self):
        for name, command in self.tasks:
            argv = shlex.split(command)
            self.assertEqual(argv[0], "python", name)
            if argv[1:3] == ["-m", "unittest"]:
                paths = [module.replace(".", "/") + ".py" for module in argv[3:]]
            else:
                paths = [argv[1]]
            self.assertTrue(paths, name)
            for path in paths:
                self.assertTrue((ROOT / path).is_file(), f"{name}: {path}")
        for path in re.findall(r"^      - (.+)$", TEXT, re.M):
            self.assertTrue((ROOT / path).exists(), path)

    def test_the_disposition_check_can_refuse(self):
        """Without --strict that validator only audits and always exits 0."""
        self.assertIn("--strict", dict(self.tasks)["task_record_actionable_disposition"])


if __name__ == "__main__":
    unittest.main()
