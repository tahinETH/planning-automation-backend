#!/usr/bin/env python3
"""Zero-dependency balanced parallel pytest runner for backend regression suites.

Each worker runs in its own Python process so conftest.py allocates an isolated
TemporaryDirectory SQLite database and upload directory per worker.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import time

BACKEND_ROOT = Path(__file__).resolve().parents[1]
MAX_DEFAULT_WORKERS = 4

# Approximate weights for known heavier test modules so shards finish together.
HEAVY_WEIGHTS = {
    "test_shared_draft_reconciliation.py": 8,
    "test_delivery_reports.py": 7,
    "test_collaboration.py": 6,
    "test_handover.py": 5,
    "test_management_requests.py": 5,
    "test_cpm_wave3_filter.py": 4,
    "test_cpm_wave1_wave2.py": 4,
    "test_ravi.py": 4,
    "test_data_package.py": 4,
    "test_piston_scenario_plan_export.py": 3,
}


def resolve_workers(requested: int | None = None, env: dict[str, str] | None = None, cpu_count: int | None = None) -> int:
    source_env = os.environ if env is None else env
    if requested is not None:
        return max(1, requested)
    raw = source_env.get("PLANNING_PYTEST_WORKERS", "").strip()
    if raw:
        try:
            parsed = int(raw)
            if parsed >= 1:
                return parsed
        except ValueError:
            pass
    cores = cpu_count if cpu_count is not None else (os.cpu_count() or 2)
    return min(MAX_DEFAULT_WORKERS, max(1, cores // 2))


def balance_shards(files: list[str], workers: int) -> list[list[str]]:
    """Greedy LPT (longest-processing-time-first) sharding across workers."""
    count = max(1, min(workers, len(files)))
    shards: list[list[str]] = [[] for _ in range(count)]
    loads = [0] * count
    ordered = sorted(
        files,
        key=lambda path: (-HEAVY_WEIGHTS.get(Path(path).name, 1), path),
    )
    for file_path in ordered:
        lightest = min(range(count), key=lambda idx: (loads[idx], len(shards[idx]), idx))
        shards[lightest].append(file_path)
        loads[lightest] += HEAVY_WEIGHTS.get(Path(file_path).name, 1)
    return [sorted(shard) for shard in shards if shard]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", "-n", type=int, default=None, help="Number of parallel pytest worker processes")
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER, help="Extra arguments forwarded to pytest")
    args = parser.parse_args(argv)

    extra = list(args.pytest_args)
    if extra and extra[0] == "--":
        extra = extra[1:]

    explicit_targets = [arg for arg in extra if not arg.startswith("-") and (BACKEND_ROOT / arg).exists()]
    if explicit_targets:
        test_files = explicit_targets
        pytest_flags = [arg for arg in extra if arg not in explicit_targets]
    else:
        test_files = sorted(str(p.relative_to(BACKEND_ROOT)) for p in (BACKEND_ROOT / "tests").glob("test_*.py"))
        pytest_flags = extra

    workers = resolve_workers(args.workers)
    if workers <= 1 or len(test_files) <= 1:
        cmd = [sys.executable, "-m", "pytest", "-q", *pytest_flags, *test_files]
        return subprocess.run(cmd, cwd=BACKEND_ROOT).returncode

    shards = balance_shards(test_files, workers)
    env = os.environ.copy()
    env.pop("DEEPSEEK_API_KEY", None)

    def run_shard(item: tuple[int, list[str]]) -> tuple[int, int, float, str, str]:
        idx, shard_files = item
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", *pytest_flags, *shard_files],
            cwd=BACKEND_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        return idx, proc.returncode, time.perf_counter() - t0, proc.stdout, proc.stderr

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=len(shards)) as pool:
        results = list(pool.map(run_shard, enumerate(shards, start=1)))
    elapsed = time.perf_counter() - started

    failed = 0
    for idx, rc, duration, stdout, stderr in results:
        summary_line = next((line for line in reversed(stdout.splitlines()) if line.strip()), "")
        print(f"[shard {idx}/{len(shards)}] rc={rc} ({duration:.1f}s) {summary_line}")
        if rc != 0:
            failed += 1
            if stdout:
                sys.stdout.write(stdout)
            if stderr:
                sys.stderr.write(stderr)

    print(f"Parallel pytest completed {len(test_files)} test modules across {len(shards)} shards in {elapsed:.1f}s.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
