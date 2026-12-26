"""Unit tests for scripts/run_pytest_parallel.py sharding logic."""
from __future__ import annotations

from pathlib import Path
import importlib.util


def _load_runner():
    path = Path(__file__).resolve().parents[1] / "scripts" / "run_pytest_parallel.py"
    spec = importlib.util.spec_from_file_location("run_pytest_parallel", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_shard_test_files_balances_heavy_suites_across_workers(tmp_path: Path):
    runner = _load_runner()
    names = [
        "test_delivery_reports.py",
        "test_shared_draft_reconciliation.py",
        "test_collaboration.py",
        "test_small_a.py",
        "test_small_b.py",
        "test_small_c.py",
    ]
    files = []
    for name in names:
        p = tmp_path / name
        p.write_text("x" * (4000 if "small" not in name else 400), encoding="utf-8")
        files.append(p)

    shards = runner.shard_test_files(files, workers=3)
    assert len(shards) == 3
    # Every input file appears exactly once.
    flattened = [p.name for bucket in shards for p in bucket]
    assert sorted(flattened) == sorted(names)
    # The three heavy suites are placed on distinct workers.
    heavy = {"test_delivery_reports.py", "test_shared_draft_reconciliation.py", "test_collaboration.py"}
    for bucket in shards:
        assert sum(1 for p in bucket if p.name in heavy) == 1
