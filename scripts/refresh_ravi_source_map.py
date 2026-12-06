#!/usr/bin/env python3
"""Deterministically refresh or verify app/ravi/knowledge/source-map.json.

Usage:
    python scripts/refresh_ravi_source_map.py          # regenerate source-map.json
    python scripts/refresh_ravi_source_map.py --check  # fail if source-map.json is stale
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = BACKEND_ROOT / "app" / "ravi" / "knowledge"
TOPICS_PATH = KNOWLEDGE_DIR / "topics.json"
SOURCE_MAP_PATH = KNOWLEDGE_DIR / "source-map.json"

FRONTEND_ROOTS = ("app", "components", "features", "lib", "scripts")
FRONTEND_EXTENSIONS = {".ts", ".tsx", ".css"}
DUPLICATE_COPY_RE = re.compile(r" \d+\.")
TS_SYMBOL_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
    r"(?:function|const|let|var|class|interface|type|enum)\s+([A-Za-z_][A-Za-z0-9_]*)",
    re.MULTILINE,
)
TS_IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]"""
)
ROUTE_DECORATOR_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _find_frontend_root() -> Path | None:
    override = os.environ.get("FRONTEND_DIR")
    if override:
        candidate = Path(override).resolve()
        return candidate if candidate.is_dir() else None
    parent = BACKEND_ROOT.parent
    for name in ("planning-automation-frontend", "frontend"):
        candidate = parent / name
        if (candidate / "package.json").is_file() and (candidate / "lib").is_dir():
            return candidate
    return None


def _python_module_entry(path: Path) -> dict:
    raw = path.read_bytes()
    source = raw.decode("utf-8")
    tree = ast.parse(source, filename=str(path))

    symbols: list[dict] = []
    dependencies: set[str] = set()
    endpoints: list[dict] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                dependencies.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level
            dependencies.add(f"{prefix}{node.module or ''}")

    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.append({
                "name": node.name,
                "line": node.lineno,
                "endLine": getattr(node, "end_lineno", node.lineno),
            })
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    if (
                        isinstance(dec, ast.Call)
                        and isinstance(dec.func, ast.Attribute)
                        and dec.func.attr.lower() in ROUTE_DECORATOR_METHODS
                        and dec.args
                        and isinstance(dec.args[0], ast.Constant)
                        and isinstance(dec.args[0].value, str)
                    ):
                        endpoints.append({
                            "method": dec.func.attr.upper(),
                            "path": dec.args[0].value,
                            "line": dec.lineno,
                        })

    return {
        "sha256": _sha256_bytes(raw),
        "lines": len(source.splitlines()),
        "symbols": symbols,
        "dependencies": sorted(dependencies),
        "endpoints": endpoints,
        "source": source,
    }


def _frontend_module_entry(path: Path) -> dict:
    raw = path.read_bytes()
    source = raw.decode("utf-8")
    symbols: list[dict] = []
    dependencies: list[str] = []

    if path.suffix in {".ts", ".tsx"}:
        for index, line in enumerate(source.splitlines(), start=1):
            match = TS_SYMBOL_RE.match(line)
            if match:
                symbols.append({"name": match.group(1), "line": index})
        dependencies = sorted(set(TS_IMPORT_RE.findall(source)))

    return {
        "sha256": _sha256_bytes(raw),
        "lines": len(source.splitlines()),
        "symbols": symbols,
        "dependencies": dependencies,
        "endpoints": [],
        "source": source,
    }


def _iter_frontend_files(frontend_root: Path) -> list[tuple[str, Path]]:
    found: list[tuple[str, Path]] = []
    for root_name in FRONTEND_ROOTS:
        root_dir = frontend_root / root_name
        if not root_dir.is_dir():
            continue
        for path in sorted(root_dir.rglob("*")):
            if not path.is_file() or path.suffix not in FRONTEND_EXTENSIONS:
                continue
            rel_posix = path.relative_to(frontend_root).as_posix()
            if "/generated/" in rel_posix or DUPLICATE_COPY_RE.search(path.name):
                continue
            found.append((f"frontend/{rel_posix}", path))
    proxy_path = frontend_root / "proxy.ts"
    if proxy_path.is_file():
        found.append(("frontend/proxy.ts", proxy_path))
    return sorted(found, key=lambda pair: pair[0])


def build_source_map(frontend_root: Path | None = None) -> dict:
    existing = json.loads(SOURCE_MAP_PATH.read_text(encoding="utf-8")) if SOURCE_MAP_PATH.exists() else {}
    modules: dict[str, dict] = {}

    for path in sorted((BACKEND_ROOT / "app").rglob("*.py")):
        if DUPLICATE_COPY_RE.search(path.name):
            continue
        key = f"backend/{path.relative_to(BACKEND_ROOT).as_posix()}"
        modules[key] = _python_module_entry(path)

    assets = dict(existing.get("assets") or {})
    if frontend_root is not None:
        for key, path in _iter_frontend_files(frontend_root):
            modules[key] = _frontend_module_entry(path)
        raven = frontend_root / "public" / "ravi" / "raven.png"
        if raven.is_file():
            raw = raven.read_bytes()
            assets["frontend/public/ravi/raven.png"] = {
                "sha256": _sha256_bytes(raw),
                "bytes": len(raw),
            }
    else:
        for key, value in (existing.get("modules") or {}).items():
            if key.startswith("frontend/"):
                modules[key] = value

    return {
        "schemaVersion": 1,
        "topicsSha256": _sha256_bytes(TOPICS_PATH.read_bytes()),
        "modules": dict(sorted(modules.items())),
        "assets": dict(sorted(assets.items())),
    }


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    check_only = "--check" in args
    frontend_root = _find_frontend_root()
    payload = build_source_map(frontend_root)
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if check_only:
        current = SOURCE_MAP_PATH.read_text(encoding="utf-8") if SOURCE_MAP_PATH.exists() else ""
        if current != serialized:
            print(
                "Ravi source-map.json is stale. Refresh with: python scripts/refresh_ravi_source_map.py",
                file=sys.stderr,
            )
            return 1
        return 0
    SOURCE_MAP_PATH.write_text(serialized, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
