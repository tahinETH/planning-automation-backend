"""Unit tests for the balanced parallel pytest runner."""
from __future__ import annotations

import importlib.util
from pathlib import Path

RUNNER_PATH = Path(__file__).resolve().parents[1] / "scripts" / "run_tests.py"
_SPEC = importlib.util.spec_from_file_location("run_tests_script", RUNNER_PATH)
assert _SPEC and _SPEC.loader
run_tests = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(run_tests)


def test_resolve_workers_bounds_defaults_and_honors_overrides():
    assert run_tests.resolve_workers(None, {}, cpu_count=12) == 4
    assert run_tests.resolve_workers(None, {}, cpu_count=4) == 2
    assert run_tests.resolve_workers(None, {}, cpu_count=2) == 1
    assert run_tests.resolve_workers(None, {"PLANNING_PYTEST_WORKERS": "3"}, cpu_count=12) == 3
    assert run_tests.resolve_workers(6, {"PLANNING_PYTEST_WORKERS": "3"}, cpu_count=12) == 6


def test_balance_shards_distributes_heavy_modules_evenly():
    files = [
        "tests/test_shared_draft_reconciliation.py",
        "tests/test_delivery_reports.py",
        "tests/test_collaboration.py",
        "tests/test_handover.py",
        "tests/test_config.py",
        "tests/test_feedback.py",
    ]
    shards = run_tests.balance_shards(files, 2)
    assert len(shards) == 2
    flattened = sorted(item for shard in shards for item in shard)
    assert flattened == sorted(files)
    # The two heaviest modules must land in different shards.
    assert not (
        "tests/test_shared_draft_reconciliation.py" in shards[0]
        and "tests/test_delivery_reports.py" in shards[0]
    )
