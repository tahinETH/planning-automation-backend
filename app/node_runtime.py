"""Shared bounded Node.js runtime execution with SHA-256 manifest verification."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any


class NodeRuntimeError(ValueError):
    def __init__(self, code: str, message: str, status: int = 503):
        super().__init__(message)
        self.code = code
        self.status = status


def verify_runtime_manifest(runtime_path: Path) -> str:
    """Verify the shipped CJS bundle against its adjacent .cjs.json manifest."""
    try:
        manifest = json.loads(runtime_path.with_suffix(".cjs.json").read_text())
        engine = hashlib.sha256(runtime_path.read_bytes()).hexdigest()
        if engine != manifest["runtimeSha256"]:
            raise ValueError("runtime mismatch")
        return engine
    except (OSError, ValueError, KeyError) as error:
        raise NodeRuntimeError("manifest", "Runtime manifest could not be verified.", 503) from error


def run_node_runtime(
    runtime_path: Path,
    payload: Any,
    *,
    max_input: int,
    max_output: int,
    timeout: int,
    max_old_space_mb: int = 512,
    ensure_ascii: bool = False,
    bounded_stdout: bool = False,
) -> tuple[Any, str]:
    """Execute a verified Node runtime bundle with strict env, size, and timeout limits."""
    engine = verify_runtime_manifest(runtime_path)
    try:
        data = json.dumps(payload, ensure_ascii=ensure_ascii, allow_nan=False).encode()
    except (ValueError, TypeError) as error:
        raise NodeRuntimeError("encode", "Runtime payload contains invalid numeric data.", 422) from error
    if len(data) > max_input:
        raise NodeRuntimeError("input_limit", "Runtime input exceeds size limit.", 413)
    # Fixed executable/entrypoint; never invoke a shell or inherit Node injection options.
    env = {key: value for key, value in os.environ.items() if key in {"PATH", "SYSTEMROOT"}}
    env["TZ"] = "Europe/Istanbul"
    command = [os.environ.get("DELIVERY_NODE_BINARY", "node"), f"--max-old-space-size={max_old_space_mb}", str(runtime_path)]
    try:
        if bounded_stdout:
            # Only the verified collaboration bundle checks byte length before writing.
            raw = subprocess.run(command, input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 timeout=timeout, check=True, env=env).stdout
        else:
            with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
                subprocess.run(command, input=data, stdout=output, stderr=errors, timeout=timeout, check=True, env=env)
                output.seek(0)
                raw = output.read(max_output + 1)
        if len(raw) > max_output:
            raise NodeRuntimeError("output_limit", "Runtime output exceeds size limit.", 503)
        parsed = json.loads(raw)
    except NodeRuntimeError:
        raise
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise NodeRuntimeError("exec", "Runtime execution failed.", 503) from error
    return parsed, engine
