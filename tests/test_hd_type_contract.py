"""Execute the application's real HD structure function without external dependencies.

Tests load actual source functions and constants by AST. No implementation copy,
ephemeris installation, fake chart engine, or HTTP server is required.
"""
from __future__ import annotations

import ast
from pathlib import Path
import unittest
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "automind" / "resonance" / "human_design.py"
FUNCTIONS = {"gate_center", "activations", "structure"}
CONSTANTS = {"CENTER_GATES", "CHANNELS", "GATE_NAMES"}


def live_structure():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"), filename=str(SOURCE))
    selected = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in FUNCTIONS:
            selected.append(node)
        elif isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in CONSTANTS
            for target in node.targets
        ):
            selected.append(node)
    names = {
        node.name for node in selected
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    values = {
        target.id for node in selected if isinstance(node, ast.Assign)
        for target in node.targets if isinstance(target, ast.Name)
    }
    if names != FUNCTIONS or values != CONSTANTS:
        raise AssertionError(
            f"HD source changed: missing functions {FUNCTIONS - names} "
            f"or constants {CONSTANTS - values}"
        )
    module = ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[]))
    namespace: dict[str, Any] = {"Any": Any}
    exec(compile(module, str(SOURCE), "exec"), namespace)
    return namespace["structure"]


def fixture(left: int, right: int) -> dict:
    def layer():
        return {"Sun": {"gate": left, "line": 1},
                "Earth": {"gate": right, "line": 2}}
    return {"personality": layer(), "design": layer()}


class HumanDesignTypeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.structure = staticmethod(live_structure())

    def assert_type(self, left, right, expected_type, expected_authority):
        result = self.structure(fixture(left, right))
        self.assertEqual(result["type"], expected_type, f"{left}-{right}")
        self.assertEqual(result["authority"], expected_authority, f"{left}-{right}")
        self.assertEqual(result["profile"], "1 / 1")
        self.assertEqual(len(result["activations"]), 4)

    def test_sacral_to_throat_is_manifesting_generator(self):
        self.assert_type(20, 34, "Manifesting Generator", "Sacral")

    def test_sacral_without_throat_motor_is_generator(self):
        self.assert_type(5, 15, "Generator", "Sacral")

    def test_non_sacral_motor_to_throat_is_manifestor(self):
        self.assert_type(21, 45, "Manifestor", "Ego")

    def test_defined_nonmotor_to_throat_is_projector(self):
        self.assert_type(1, 8, "Projector", "Self-projected")

    def test_without_complete_channel_is_reflector(self):
        self.assert_type(1, 2, "Reflector", "Lunar / reflector timing")


if __name__ == "__main__":
    unittest.main()
