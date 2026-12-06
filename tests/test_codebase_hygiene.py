"""Static hygiene guards that fail loudly when common agent mistakes return."""
from __future__ import annotations

import ast
import json
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
APP_DIR = BACKEND_ROOT / "app"


def _app_python_files() -> list[Path]:
    return sorted(APP_DIR.rglob("*.py"))


def _sibling_frontend_root() -> Path | None:
    parent = BACKEND_ROOT.parent
    for name in ("planning-automation-frontend", "frontend"):
        candidate = parent / name
        if (candidate / "package.json").is_file() and (candidate / "data").is_dir():
            return candidate
    return None


def test_no_duplicate_top_level_definitions_or_bare_excepts_in_app():
    redefined: list[str] = []
    bare_excepts: list[str] = []
    for path in _app_python_files():
        rel = path.relative_to(BACKEND_ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        seen: dict[str, int] = {}
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name in seen:
                    redefined.append(f"{rel}: '{node.name}' defined at L{seen[node.name]} and L{node.lineno}")
                seen[node.name] = node.lineno
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                bare_excepts.append(f"{rel}:{node.lineno}")
    assert not redefined, "Duplicate top-level definitions found:\n" + "\n".join(redefined)
    assert not bare_excepts, "Bare except blocks found:\n" + "\n".join(bare_excepts)


def test_no_unused_top_level_imports_in_app():
    unused: list[str] = []
    for path in _app_python_files():
        rel = path.relative_to(BACKEND_ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        exported = set()
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "__all__" and isinstance(node.value, (ast.List, ast.Tuple)):
                        for elt in node.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                exported.add(elt.value)
        used_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                used_names.add(node.id)
            elif isinstance(node, ast.Attribute):
                used_names.add(node.attr)
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]
                    if name not in used_names and name not in exported:
                        unused.append(f"{rel}:{node.lineno} unused import '{name}'")
            elif isinstance(node, ast.ImportFrom):
                if node.module == "__future__":
                    continue
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    name = alias.asname or alias.name
                    if name not in used_names and name not in exported:
                        unused.append(f"{rel}:{node.lineno} unused import '{name}' from '{node.module}'")
    assert not unused, "Unused top-level imports found:\n" + "\n".join(unused)


def test_node_runtime_bundles_run_only_through_shared_runner():
    offenders: list[str] = []
    for path in _app_python_files():
        rel = path.relative_to(BACKEND_ROOT).as_posix()
        if rel == "app/node_runtime.py":
            continue
        text = path.read_text(encoding="utf-8")
        if "-runtime.cjs" in text and "subprocess.run" in text:
            offenders.append(rel)
    assert not offenders, (
        "Modules invoking Node runtime bundles directly instead of app.node_runtime.run_node_runtime: "
        + ", ".join(offenders)
    )


def test_product_weights_match_sibling_frontend_when_present():
    frontend_root = _sibling_frontend_root()
    if frontend_root is None:
        return
    backend_weights = json.loads((APP_DIR / "product-weights.json").read_text(encoding="utf-8"))
    frontend_weights = json.loads((frontend_root / "data" / "product-weights.json").read_text(encoding="utf-8"))
    assert backend_weights == frontend_weights, (
        "app/product-weights.json drifted from sibling frontend data/product-weights.json"
    )
