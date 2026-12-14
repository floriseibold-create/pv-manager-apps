from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COORD = ROOT / "custom_components" / "pv_manager" / "coordinator.py"
PHASE = ROOT / "custom_components" / "pv_manager" / "phase_control.py"


def test_output_context_calls_keep_kind_keyword_only():
    src = COORD.read_text(encoding="utf-8")
    tree = ast.parse(src)
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "_output_context":
            if len(node.args) > 1:
                bad.append(node.lineno)
    assert bad == [], f"_output_context called with positional keyword-only args at {bad}"


def test_phase_runtime_has_electrical_confirmation_slot():
    src = PHASE.read_text(encoding="utf-8")
    tree = ast.parse(src)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "PhaseSwitchRuntime")
    names = {n.target.id for n in cls.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
    assert "electrically_confirmed_phases" in names
