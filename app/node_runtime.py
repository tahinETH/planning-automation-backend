"""Shared bounded Node.js runtime execution with SHA-256 manifest verification and worker pooling."""
from __future__ import annotations

import atexit
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import threading
import time
from typing import Any


class NodeRuntimeError(ValueError):
    def __init__(self, code: str, message: str, status: int = 503):
        super().__init__(message)
        self.code = code
        self.status = status


# Stat-keyed manifest verification cache: avoids re-reading and hashing 500+ KB
# bundles on every call while still immediately detecting any file modification.
_MANIFEST_CACHE_LOCK = threading.Lock()
_MANIFEST_CACHE: dict[tuple[str, int, int, int, int], str] = {}
_MANIFEST_CACHE_MAX = 64


def verify_runtime_manifest(runtime_path: Path) -> str:
    """Verify the shipped CJS bundle against its adjacent .cjs.json manifest."""
    try:
        manifest_path = runtime_path.with_suffix(".cjs.json")
        rt_stat = runtime_path.stat()
        mf_stat = manifest_path.stat()
        cache_key = (
            str(runtime_path.resolve()),
            rt_stat.st_mtime_ns,
            rt_stat.st_size,
            mf_stat.st_mtime_ns,
            mf_stat.st_size,
        )
        with _MANIFEST_CACHE_LOCK:
            cached = _MANIFEST_CACHE.get(cache_key)
        if cached is not None:
            return cached

        manifest = json.loads(manifest_path.read_text())
        engine = hashlib.sha256(runtime_path.read_bytes()).hexdigest()
        if engine != manifest["runtimeSha256"]:
            raise ValueError("runtime mismatch")

        with _MANIFEST_CACHE_LOCK:
            if len(_MANIFEST_CACHE) >= _MANIFEST_CACHE_MAX:
                _MANIFEST_CACHE.clear()
            _MANIFEST_CACHE[cache_key] = engine
        return engine
    except (OSError, ValueError, KeyError) as error:
        raise NodeRuntimeError("manifest", "Runtime manifest could not be verified.", 503) from error


_WORKER_HARNESS_JS = r"""
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createRequire } = require("node:module");

const MAX_CACHED_SCRIPTS = 8;
const scriptCache = new Map();

function loadCompiled(runtimePath, sha256) {
  let entry = scriptCache.get(sha256);
  if (entry) return entry;
  const code = fs.readFileSync(runtimePath, "utf8");
  const usesSyncStdin = /readFileSync\)?\(\s*0\b/.test(code);
  const usesAsyncStdin = !usesSyncStdin && code.includes("process.stdin");
  const script = usesAsyncStdin
    ? null
    : new vm.Script(
        `(function(exports, require, module, __filename, __dirname, process) {\n${code}\n})`,
        { filename: runtimePath },
      );
  entry = { script, usesAsyncStdin };
  if (scriptCache.size >= MAX_CACHED_SCRIPTS) {
    scriptCache.clear();
  }
  scriptCache.set(sha256, entry);
  return entry;
}

function handleLine(line) {
  if (!line) return;
  let req;
  try {
    req = JSON.parse(line);
  } catch {
    process.stdout.write(JSON.stringify({ ok: false, code: "protocol", error: "bad frame" }) + "\n");
    return;
  }
  const { runtimePath, sha256, payload, maxOutput } = req;
  try {
    const entry = loadCompiled(runtimePath, sha256);
    if (entry.usesAsyncStdin || !entry.script) {
      process.stdout.write(JSON.stringify({ ok: false, code: "fallback_subprocess" }) + "\n");
      return;
    }
    const baseRequire = createRequire(runtimePath);
    const inputBuf = Buffer.from(payload, "utf8");
    const chunks = [];
    let outBytes = 0;
    let exited = false;

    const fakeFs = Object.create(fs);
    fakeFs.readFileSync = function readFileSyncPatched(fd, ...rest) {
      if (fd === 0) {
        const encoding = typeof rest[0] === "string" ? rest[0] : rest[0]?.encoding;
        return encoding ? inputBuf.toString(encoding) : Buffer.from(inputBuf);
      }
      return fs.readFileSync(fd, ...rest);
    };

    const fakeStdout = {
      write(chunk, encoding) {
        if (exited) return true;
        const buf = Buffer.isBuffer(chunk)
          ? chunk
          : Buffer.from(String(chunk), typeof encoding === "string" ? encoding : "utf8");
        outBytes += buf.length;
        if (maxOutput && outBytes > maxOutput) {
          const err = new Error("output_limit");
          err.code = "OUTPUT_LIMIT";
          throw err;
        }
        chunks.push(buf);
        return true;
      },
    };

    const fakeStderr = {
      write() {
        return true;
      },
    };

    const fakeProcess = Object.create(process);
    Object.defineProperty(fakeProcess, "stdout", { value: fakeStdout, enumerable: true });
    Object.defineProperty(fakeProcess, "stderr", { value: fakeStderr, enumerable: true });
    Object.defineProperty(fakeProcess, "exitCode", { value: 0, writable: true, enumerable: true });
    Object.defineProperty(fakeProcess, "exit", {
      value(code = 0) {
        exited = true;
        fakeProcess.exitCode = code;
        const err = new Error(`process.exit(${code})`);
        err.code = code === 0 ? "EXIT_OK" : "EXIT_FAIL";
        throw err;
      },
      enumerable: true,
    });

    const fakeRequire = (spec) => {
      if (spec === "fs" || spec === "node:fs") return fakeFs;
      return baseRequire(spec);
    };

    const mod = { exports: {} };
    const ctx = vm.createContext({
      Buffer,
      URL,
      URLSearchParams,
      TextEncoder,
      TextDecoder,
      console,
      setTimeout,
      clearTimeout,
      setInterval,
      clearInterval,
      structuredClone,
      performance,
      crypto: globalThis.crypto,
    });
    const fn = entry.script.runInContext(ctx);
    try {
      fn(mod.exports, fakeRequire, mod, runtimePath, path.dirname(runtimePath), fakeProcess);
    } catch (innerErr) {
      if (innerErr?.code !== "EXIT_OK") throw innerErr;
    }
    if (fakeProcess.exitCode && fakeProcess.exitCode !== 0) {
      process.stdout.write(JSON.stringify({ ok: false, code: "exec", error: `exitCode=${fakeProcess.exitCode}` }) + "\n");
      return;
    }
    const output = Buffer.concat(chunks).toString("utf8");
    process.stdout.write(JSON.stringify({ ok: true, output }) + "\n");
  } catch (err) {
    const code = err?.code === "OUTPUT_LIMIT" ? "output_limit" : "exec";
    process.stdout.write(JSON.stringify({ ok: false, code, error: String(err?.message || err) }) + "\n");
  }
}

let pending = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => {
  pending += chunk;
  let newlineIdx;
  while ((newlineIdx = pending.indexOf("\n")) !== -1) {
    const line = pending.slice(0, newlineIdx);
    pending = pending.slice(newlineIdx + 1);
    handleLine(line);
  }
});
process.stdin.on("end", () => {
  if (pending.trim()) handleLine(pending);
});
"""

_MAX_POOL_PER_KEY = 4
_MAX_WORKER_REQUESTS = 250
_ORIG_SUBPROCESS_RUN = subprocess.run


def _sanitized_node_env() -> dict[str, str]:
    # Fixed executable/entrypoint; never invoke a shell or inherit Node injection options.
    env = {key: value for key, value in os.environ.items() if key in {"PATH", "SYSTEMROOT"}}
    env["TZ"] = "Europe/Istanbul"
    return env


def _pool_enabled() -> bool:
    raw = os.environ.get("PLANNING_NODE_RUNTIME_POOL", "1").strip().lower()
    return raw not in {"0", "false", "off", "no"}


class _NodeRuntimeWorker:
    def __init__(self, node_binary: str, max_old_space_mb: int):
        self.key = (node_binary, max_old_space_mb)
        self.requests = 0
        self.proc = subprocess.Popen(
            [node_binary, f"--max-old-space-size={max_old_space_mb}", "-e", _WORKER_HARNESS_JS],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=_sanitized_node_env(),
        )
        self._buf = bytearray()

    def alive(self) -> bool:
        return self.proc.poll() is None

    def close(self) -> None:
        if self.proc.poll() is None:
            try:
                if self.proc.stdin:
                    self.proc.stdin.close()
            except OSError:
                pass
            try:
                self.proc.kill()
            except OSError:
                pass
            try:
                self.proc.wait(timeout=2)
            except subprocess.SubprocessError:
                pass

    def _read_line_with_timeout(self, timeout: float, max_frame_bytes: int) -> bytes:
        assert self.proc.stdout is not None
        fd = self.proc.stdout.fileno()
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as sel:
            sel.register(fd, selectors.EVENT_READ)
            while True:
                nl = self._buf.find(b"\n")
                if nl != -1:
                    line = bytes(self._buf[:nl])
                    del self._buf[: nl + 1]
                    return line
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Node runtime worker timed out")
                events = sel.select(remaining)
                if not events:
                    raise TimeoutError("Node runtime worker timed out")
                chunk = os.read(fd, 65536)
                if not chunk:
                    raise EOFError("Node runtime worker closed stdout")
                self._buf.extend(chunk)
                if len(self._buf) > max_frame_bytes:
                    raise NodeRuntimeError("output_limit", "Runtime output exceeds size limit.", 503)

    def execute(
        self,
        *,
        runtime_path: Path,
        sha256: str,
        payload_text: str,
        max_output: int,
        timeout: int,
    ) -> dict[str, Any]:
        assert self.proc.stdin is not None
        frame = (
            json.dumps(
                {
                    "runtimePath": str(runtime_path.resolve()),
                    "sha256": sha256,
                    "payload": payload_text,
                    "maxOutput": max_output,
                },
                ensure_ascii=False,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
        self.proc.stdin.write(frame)
        self.proc.stdin.flush()
        # JSON-escaped output frame can be larger than raw max_output; allow generous envelope cap.
        max_frame_bytes = max(max_output * 4 + 4096, 65536)
        raw_line = self._read_line_with_timeout(float(timeout), max_frame_bytes)
        self.requests += 1
        return json.loads(raw_line)


_POOL_LOCK = threading.Lock()
_POOL: dict[tuple[str, int], deque[_NodeRuntimeWorker]] = {}


def _checkout_worker(node_binary: str, max_old_space_mb: int) -> _NodeRuntimeWorker:
    key = (node_binary, max_old_space_mb)
    with _POOL_LOCK:
        bucket = _POOL.get(key)
        while bucket:
            worker = bucket.pop()
            if worker.alive() and worker.requests < _MAX_WORKER_REQUESTS:
                return worker
            worker.close()
    return _NodeRuntimeWorker(node_binary, max_old_space_mb)


def _checkin_worker(worker: _NodeRuntimeWorker) -> None:
    if not worker.alive() or worker.requests >= _MAX_WORKER_REQUESTS:
        worker.close()
        return
    with _POOL_LOCK:
        bucket = _POOL.setdefault(worker.key, deque())
        if len(bucket) < _MAX_POOL_PER_KEY:
            bucket.append(worker)
            return
    worker.close()


def close_node_runtime_pool() -> None:
    """Terminate all idle pooled Node runtime workers."""
    with _POOL_LOCK:
        buckets = list(_POOL.values())
        _POOL.clear()
    for bucket in buckets:
        while bucket:
            bucket.pop().close()


atexit.register(close_node_runtime_pool)


def _run_node_subprocess(
    runtime_path: Path,
    data: bytes,
    *,
    max_output: int,
    timeout: int,
    max_old_space_mb: int,
    bounded_stdout: bool,
) -> Any:
    env = _sanitized_node_env()
    command = [
        os.environ.get("DELIVERY_NODE_BINARY", "node"),
        f"--max-old-space-size={max_old_space_mb}",
        str(runtime_path),
    ]
    if bounded_stdout:
        # Only the verified collaboration bundle checks byte length before writing.
        raw = subprocess.run(
            command,
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            check=True,
            env=env,
        ).stdout
    else:
        with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
            subprocess.run(command, input=data, stdout=output, stderr=errors, timeout=timeout, check=True, env=env)
            output.seek(0)
            raw = output.read(max_output + 1)
    if len(raw) > max_output:
        raise NodeRuntimeError("output_limit", "Runtime output exceeds size limit.", 503)
    return json.loads(raw)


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
        payload_text = json.dumps(payload, ensure_ascii=ensure_ascii, allow_nan=False)
        data = payload_text.encode("utf-8")
    except (ValueError, TypeError) as error:
        raise NodeRuntimeError("encode", "Runtime payload contains invalid numeric data.", 422) from error
    if len(data) > max_input:
        raise NodeRuntimeError("input_limit", "Runtime input exceeds size limit.", 413)

    if _pool_enabled() and subprocess.run is _ORIG_SUBPROCESS_RUN:
        node_binary = os.environ.get("DELIVERY_NODE_BINARY", "node")
        worker: _NodeRuntimeWorker | None = None
        fallback_to_subprocess = False
        try:
            worker = _checkout_worker(node_binary, max_old_space_mb)
            response = worker.execute(
                runtime_path=runtime_path,
                sha256=engine,
                payload_text=payload_text,
                max_output=max_output,
                timeout=timeout,
            )
            _checkin_worker(worker)
            worker = None
            if response.get("ok") is True:
                raw_output = response["output"]
                if len(raw_output.encode("utf-8")) > max_output:
                    raise NodeRuntimeError("output_limit", "Runtime output exceeds size limit.", 503)
                return json.loads(raw_output), engine
            error_code = response.get("code")
            if error_code == "fallback_subprocess":
                fallback_to_subprocess = True
            elif error_code == "output_limit":
                raise NodeRuntimeError("output_limit", "Runtime output exceeds size limit.", 503)
            else:
                raise NodeRuntimeError("exec", "Runtime execution failed.", 503)
        except NodeRuntimeError:
            if worker is not None:
                worker.close()
            raise
        except (OSError, TimeoutError, EOFError, ValueError, KeyError) as error:
            if worker is not None:
                worker.close()
            raise NodeRuntimeError("exec", "Runtime execution failed.", 503) from error

        if not fallback_to_subprocess:
            raise NodeRuntimeError("exec", "Runtime execution failed.", 503)

    try:
        parsed = _run_node_subprocess(
            runtime_path,
            data,
            max_output=max_output,
            timeout=timeout,
            max_old_space_mb=max_old_space_mb,
            bounded_stdout=bounded_stdout,
        )
    except NodeRuntimeError:
        raise
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise NodeRuntimeError("exec", "Runtime execution failed.", 503) from error
    return parsed, engine
