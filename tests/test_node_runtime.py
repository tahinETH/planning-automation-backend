from __future__ import annotations

import hashlib
import json
from pathlib import Path
import pytest

from app.node_runtime import NodeRuntimeError, run_node_runtime, verify_runtime_manifest


def _write_runtime(tmp_path: Path, script: str, *, manifest_hash: str | None = None) -> Path:
    runtime = tmp_path / "sample-runtime.cjs"
    runtime.write_text(script, encoding="utf-8")
    digest = manifest_hash if manifest_hash is not None else hashlib.sha256(runtime.read_bytes()).hexdigest()
    runtime.with_suffix(".cjs.json").write_text(json.dumps({"runtimeSha256": digest}), encoding="utf-8")
    return runtime


def test_run_node_runtime_verifies_manifest_sanitizes_env_and_parses_json(tmp_path, monkeypatch):
    monkeypatch.setenv("SENSITIVE_SECRET_TOKEN", "must-not-leak")
    runtime = _write_runtime(
        tmp_path,
        """
        let raw = "";
        process.stdin.on("data", chunk => raw += chunk);
        process.stdin.on("end", () => {
          const input = JSON.parse(raw);
          process.stdout.write(JSON.stringify({
            echo: input.value,
            tz: process.env.TZ,
            leaked: Boolean(process.env.SENSITIVE_SECRET_TOKEN),
          }));
        });
        """,
    )
    parsed, engine = run_node_runtime(
        runtime,
        {"value": "merhaba"},
        max_input=4096,
        max_output=4096,
        timeout=10,
        max_old_space_mb=128,
    )
    assert parsed == {"echo": "merhaba", "tz": "Europe/Istanbul", "leaked": False}
    assert engine == verify_runtime_manifest(runtime)


def test_run_node_runtime_rejects_manifest_mismatch(tmp_path):
    runtime = _write_runtime(tmp_path, "process.stdout.write('{}');", manifest_hash="0" * 64)
    with pytest.raises(NodeRuntimeError) as exc:
        run_node_runtime(runtime, {}, max_input=1024, max_output=1024, timeout=10)
    assert exc.value.code == "manifest"
    assert exc.value.status == 503


def test_run_node_runtime_rejects_input_and_output_size_limits(tmp_path):
    runtime = _write_runtime(
        tmp_path,
        "process.stdout.write(JSON.stringify({ pad: 'x'.repeat(200) }));",
    )
    with pytest.raises(NodeRuntimeError) as input_exc:
        run_node_runtime(runtime, {"big": "a" * 500}, max_input=64, max_output=1024, timeout=10)
    assert input_exc.value.code == "input_limit"
    assert input_exc.value.status == 413

    with pytest.raises(NodeRuntimeError) as output_exc:
        run_node_runtime(runtime, {}, max_input=1024, max_output=64, timeout=10)
    assert output_exc.value.code == "output_limit"
    assert output_exc.value.status == 503


def test_run_node_runtime_rejects_nan_payload(tmp_path):
    runtime = _write_runtime(tmp_path, "process.stdout.write('{}');")
    with pytest.raises(NodeRuntimeError) as exc:
        run_node_runtime(runtime, {"bad": float("nan")}, max_input=1024, max_output=1024, timeout=10)
    assert exc.value.code == "encode"
    assert exc.value.status == 422
