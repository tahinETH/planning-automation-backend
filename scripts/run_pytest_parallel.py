#!/usr/bin/env python3
"""Run backend pytest suites in parallel isolated processes using Python stdlib only.

Each worker spawns an independent pytest process so tests/conftest.py allocates its own
isolated TemporaryDirectory (SQLite database + uploads directory) with zero cross-worker
state sharing and zero additional pip dependencies.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys
import time


BACKEND_ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = BACKEND_ROOT / "tests"

# Known heavy suites are weighted first for longest-processing-time (LPT) sharding so no
# single worker inherits two heavy suites when other cores sit idle.
_WEIGHT_MULTIPLIER: dict[str, float] = {
    "test_delivery_reports.py": 4.0,
    "test_shared_draft_reconciliation.py": 4.0,
    "test_collaboration.py": 3.5,
    "test_management_requests.py": 3.0,
    "test_cpm_wave1_wave2.py": 3.0,
    "test_cpm_wave3_filter.py": 2.5,
    "test_ravi.py": 2.0,
    "test_performance_release.py": 2.0,
}

_SUMMARY_RE = re.compile(r"(\d+)\s+passed")


def _estimate_weight(path: Path) -> float:
    size = float(path.stat().st_size) if path.exists() else 1.0
    return size * _WEIGHT_MULTIPLIER.get(path.name, 1.0)


def shard_test_files(files: list[Path], workers: int) -> list[list[Path]]:
    """Assign test files into balanced buckets using LPT scheduling."""
    if not files:
        return []
    bucket_count = max(1, min(workers, len(files)))
    buckets: list[list[Path]] = [[] for _ in range(bucket_count)]
    loads = [0.0] * bucket_count
    for path in sorted(files, key=lambda item: (-_estimate_weight(item), item.as_posix())):
        target = min(range(bucket_count), key=lambda idx: (loads[idx], len(buckets[idx])))
        buckets[target].append(path)
        loads[target] += _estimate_weight(path)
    return [sorted(bucket) for bucket in buckets if bucket]


def discover_test_files(paths: list[str]) -> list[Path]:
    if not paths:
        return sorted(TESTS_DIR.glob("test_*.py"))
    resolved: list[Path] = []
    for raw in paths:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = BACKEND_ROOT / candidate
        if candidate.is_dir():
            resolved.extend(sorted(candidate.glob("test_*.py")))
        else:
            resolved.append(candidate)
    return resolved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run backend pytest files in parallel isolated workers.")
    parser.add_argument(
        "-j",
        "--workers",
        type=int,
        default=max(1, min(12, os.cpu_count() or 4)),
        help="Maximum parallel pytest worker processes (default: min(12, cpu_count)).",
    )
    parser.add_argument("targets", nargs="*", help="Optional test files or directories (defaults to tests/test_*.py).")
    args, extra_pytest_args = parser.parse_known_args(argv)

    # Separate explicit pytest flags (e.g. -k, -m, -x) from file targets.
    targets: list[str] = []
    pytest_flags = list(extra_pytest_args)
    for item in args.targets:
        if item.startswith("-"):
            pytest_flags.append(item)
        else:
            targets.append(item)

    files = discover_test_files(targets)
    if not files:
        print("No test files found.", file=sys.stderr)
        return 2

    shards = shard_test_files(files, args.workers)
    env = os.environ.copy()
    env.pop("DEEPSEEK_API_KEY", None)

    started = time.perf_counter()

    def run_shard(shard: list[Path]) -> tuple[int, str, str, list[str]]:
        rel_paths = [str(p.relative_to(BACKEND_ROOT)) if p.is_relative_to(BACKEND_ROOT) else str(p) for p in shard]
        cmd = [sys.executable, "-m", "pytest", "-q", *pytest_flags, *rel_paths]
        completed = subprocess.run(cmd, cwd=BACKEND_ROOT, env=env, capture_output=True, text=True)
        return completed.returncode, completed.stdout, completed.stderr, rel_paths

    with ThreadPoolExecutor(max_workers=len(shards)) as executor:
        results = list(executor.map(run_shard, shards))

    elapsed = time.perf_counter() - started
    total_passed = 0
    exit_code = 0
    for rc, stdout, stderr, rel_paths in results:
        lines = [line for line in stdout.splitlines() if line.strip()]
        summary = lines[-1] if lines else ""
        match = _SUMMARY_RE.search(summary)
        if match:
            total_passed += int(match.group(1))
        if rc != 0:
            exit_code = rc
            print(f"=== FAILED SHARD ({', '.join(rel_paths)}) ===", file=sys.stderr)
            if stdout:
                print(stdout, file=sys.stderr)
            if stderr:
                print(stderr, file=sys.stderr)

    status = "passed" if exit_code == 0 else "FAILED"
    print(f"{total_passed} passed across {len(shards)} workers in {elapsed:.2f}s ({status})")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
