"""Regression tests for the persistent Node runtime worker pool and manifest cache."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import pytest

from app import node_runtime


def _write_bundle(tmp_path: Path, name: str, source: str) -> Path:
    bundle = tmp_path / f"{name}.cjs"
    bundle.write_text(source, encoding="utf-8")
    digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
    bundle.with_suffix(".cjs.json").write_text(json.dumps({"runtimeSha256": digest}), encoding="utf-8")
    return bundle


def test_worker_pool_matches_cold_subprocess_and_isolates_module_state(tmp_path: Path, monkeypatch):
    bundle = _write_bundle(
        tmp_path,
        "stateful-echo",
        """
        const fs = require("node:fs");
        let counter = 0;
        counter += 1;
        const payload = JSON.parse(fs.readFileSync(0, "utf8"));
        process.stdout.write(JSON.stringify({ counter, echo: payload.value, tz: process.env.TZ }));
        """,
    )
    monkeypatch.setenv("NODE_RUNTIME_POOL", "1")
    first, engine1 = node_runtime.run_node_runtime(bundle, {"value": "a"}, max_input=1024, max_output=1024, timeout=5)
    second, engine2 = node_runtime.run_node_runtime(bundle, {"value": "b"}, max_input=1024, max_output=1024, timeout=5)
    assert first == {"counter": 1, "echo": "a", "tz": "Europe/Istanbul"}
    assert second == {"counter": 1, "echo": "b", "tz": "Europe/Istanbul"}
    assert engine1 == engine2

    monkeypatch.setenv("NODE_RUNTIME_POOL", "0")
    cold, engine3 = node_runtime.run_node_runtime(bundle, {"value": "a"}, max_input=1024, max_output=1024, timeout=5)
    assert cold == first
    assert engine3 == engine1


def test_worker_pool_enforces_output_limit_and_recovers_after_timeout(tmp_path: Path, monkeypatch):
    bundle = _write_bundle(
        tmp_path,
        "bounded",
        """
        const fs = require("node:fs");
        const payload = JSON.parse(fs.readFileSync(0, "utf8"));
        if (payload.mode === "hang") { while (true) {} }
        if (payload.mode === "big") { process.stdout.write(JSON.stringify({ data: "x".repeat(500) })); }
        else { process.stdout.write(JSON.stringify({ ok: true })); }
        """,
    )
    monkeypatch.setenv("NODE_RUNTIME_POOL", "1")

    with pytest.raises(node_runtime.NodeRuntimeError) as limit_err:
        node_runtime.run_node_runtime(bundle, {"mode": "big"}, max_input=1024, max_output=100, timeout=5)
    assert limit_err.value.code == "output_limit"

    with pytest.raises(node_runtime.NodeRuntimeError) as timeout_err:
        node_runtime.run_node_runtime(bundle, {"mode": "hang"}, max_input=1024, max_output=1024, timeout=1)
    assert timeout_err.value.code == "exec"

    # Worker must respawn cleanly after timeout or output-limit rejection.
    result, _ = node_runtime.run_node_runtime(bundle, {"mode": "ok"}, max_input=1024, max_output=1024, timeout=5)
    assert result == {"ok": True}


def test_manifest_cache_invalidates_immediately_on_tampering(tmp_path: Path, monkeypatch):
    bundle = _write_bundle(
        tmp_path,
        "tamper",
        'const fs = require("node:fs"); fs.readFileSync(0, "utf8"); process.stdout.write(JSON.stringify({ ok: 1 }));',
    )
    monkeypatch.setenv("NODE_RUNTIME_POOL", "1")
    result, _ = node_runtime.run_node_runtime(bundle, {}, max_input=1024, max_output=1024, timeout=5)
    assert result == {"ok": 1}

    # Modify bundle without updating manifest; stat changes must bypass cache and fail verification.
    bundle.write_text('process.stdout.write(JSON.stringify({ ok: 2, extra: true }));', encoding="utf-8")
    with pytest.raises(node_runtime.NodeRuntimeError) as err:
        node_runtime.run_node_runtime(bundle, {}, max_input=1024, max_output=1024, timeout=5)
    assert err.value.code == "manifest"
