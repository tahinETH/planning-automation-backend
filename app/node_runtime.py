"""Shared bounded Node.js runtime execution with SHA-256 manifest verification."""
from __future__ import annotations

import atexit
import hashlib
import json
import os
from pathlib import Path
import queue
import selectors
import struct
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


_ORIGINAL_SUBPROCESS_RUN = subprocess.run
_MANIFEST_CACHE_LOCK = threading.Lock()
_MANIFEST_CACHE: dict[tuple[str, int, int, int, int], str] = {}
_MAX_MANIFEST_CACHE = 32

_POOL_LOCK = threading.Lock()
_POOLS: dict[tuple[str, str, str, int], queue.LifoQueue[_NodeRuntimeWorker]] = {}
_ALL_WORKERS: set[_NodeRuntimeWorker] = set()
_MAX_WORKERS_PER_KEY = 4
_MAX_REQUESTS_PER_WORKER = 500
_REQUEST_HEADER_STRUCT = struct.Struct(">II")
_RESPONSE_HEADER_STRUCT = struct.Struct(">BI")

_WORKER_SCRIPT = r"""
const fs = require("node:fs");
const path = require("node:path");
const { PassThrough } = require("node:stream");
const vm = require("node:vm");

const bundlePath = path.resolve(process.argv[1]);
const bundleDir = path.dirname(bundlePath);
const code = fs.readFileSync(bundlePath, "utf8");
const wrapped = "(function(exports, require, module, __filename, __dirname, process) {\n" + code + "\n})";
const runBundle = new vm.Script(wrapped, { filename: bundlePath }).runInThisContext();

class BundleExit extends Error {
  constructor(code) {
    super("BundleExit");
    this.exitCode = code === undefined ? 0 : Number(code);
  }
}

function readExact(fd, length) {
  const buf = Buffer.allocUnsafe(length);
  let offset = 0;
  while (offset < length) {
    let n;
    try {
      n = fs.readSync(fd, buf, offset, length - offset, null);
    } catch (err) {
      if (err && err.code === "EAGAIN") continue;
      throw err;
    }
    if (n === 0) return null;
    offset += n;
  }
  return buf;
}

function writeAll(fd, buf) {
  let offset = 0;
  while (offset < buf.length) {
    try {
      offset += fs.writeSync(fd, buf, offset, buf.length - offset);
    } catch (err) {
      if (err && err.code === "EAGAIN") continue;
      throw err;
    }
  }
}

function sendFrame(statusByte, payloadBuf) {
  const header = Buffer.allocUnsafe(5);
  header.writeUInt8(statusByte, 0);
  header.writeUInt32BE(payloadBuf.length, 1);
  writeAll(1, header);
  if (payloadBuf.length > 0) writeAll(1, payloadBuf);
}

const origStdoutWrite = process.stdout.write.bind(process.stdout);

async function runLoop() {
  while (true) {
    const metaHeader = readExact(0, 8);
    if (!metaHeader) break;
    const maxOutput = metaHeader.readUInt32BE(0);
    const inputLen = metaHeader.readUInt32BE(4);
    const inputBuf = inputLen > 0 ? readExact(0, inputLen) : Buffer.alloc(0);
    if (inputBuf === null) break;

    const chunks = [];
    let totalOut = 0;
    let exceeded = false;
    let exited = false;
    let exitCode = 0;
    const captureWrite = (chunk, encoding, cb) => {
      if (!exited) {
        const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(String(chunk), typeof encoding === "string" ? encoding : "utf8");
        totalOut += buf.length;
        if (totalOut > maxOutput) {
          exceeded = true;
        } else if (!exceeded) {
          chunks.push(buf);
        }
      }
      if (typeof encoding === "function") encoding();
      else if (typeof cb === "function") cb();
      return true;
    };

    const fakeStdin = new PassThrough();
    let stdinUsed = false;
    const origOn = fakeStdin.on.bind(fakeStdin);
    const origOnce = fakeStdin.once.bind(fakeStdin);
    fakeStdin.on = (ev, fn) => { stdinUsed = true; return origOn(ev, fn); };
    fakeStdin.once = (ev, fn) => { stdinUsed = true; return origOnce(ev, fn); };

    const fakeStdout = Object.create(process.stdout);
    fakeStdout.write = captureWrite;

    const fakeProcess = Object.create(process);
    Object.defineProperty(fakeProcess, "stdin", { value: fakeStdin, configurable: true });
    Object.defineProperty(fakeProcess, "stdout", { value: fakeStdout, configurable: true });
    let localExitCode = 0;
    Object.defineProperty(fakeProcess, "exitCode", {
      get: () => (exited ? exitCode : localExitCode),
      set: (v) => { if (!exited) localExitCode = Number(v) || 0; },
      configurable: true,
    });
    fakeProcess.exit = (code = 0) => {
      if (!exited) {
        exited = true;
        exitCode = Number(code) || 0;
      }
      throw new BundleExit(exitCode);
    };

    const fakeFs = Object.create(fs);
    fakeFs.readFileSync = (fd, options) => {
      if (fd === 0) {
        if (options === undefined || options === null) return inputBuf;
        const enc = typeof options === "string" ? options : options.encoding;
        return enc ? inputBuf.toString(enc) : inputBuf;
      }
      return fs.readFileSync(fd, options);
    };
    const fakeRequire = (id) => (id === "node:fs" || id === "fs" ? fakeFs : require(id));
    const mod = { exports: {} };

    let failed = false;
    process.stdout.write = captureWrite;
    try {
      runBundle(mod.exports, fakeRequire, mod, bundlePath, bundleDir, fakeProcess);
      if (!exited && stdinUsed) {
        await new Promise((resolve, reject) => {
          origOnce("end", () => setImmediate(resolve));
          origOnce("error", reject);
          fakeStdin.write(inputBuf);
          fakeStdin.end();
        });
      }
      if ((exited && exitCode !== 0) || (!exited && localExitCode !== 0)) {
        failed = true;
      }
    } catch (err) {
      if (err instanceof BundleExit) {
        if (err.exitCode !== 0) failed = true;
      } else if (!exited) {
        failed = true;
      } else if (exitCode !== 0) {
        failed = true;
      }
    } finally {
      process.stdout.write = origStdoutWrite;
    }

    if (failed) {
      sendFrame(1, Buffer.alloc(0));
    } else if (exceeded) {
      sendFrame(2, Buffer.alloc(0));
    } else {
      sendFrame(0, Buffer.concat(chunks, totalOut));
    }
  }
}

runLoop().catch(() => process.exit(1));
"""


def _pool_enabled() -> bool:
    raw = os.environ.get("NODE_RUNTIME_POOL", "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _sanitized_node_env() -> dict[str, str]:
    # Fixed executable/entrypoint; never invoke a shell or inherit Node injection options.
    env = {key: value for key, value in os.environ.items() if key in {"PATH", "SYSTEMROOT"}}
    env["TZ"] = "Europe/Istanbul"
    return env


def verify_runtime_manifest(runtime_path: Path) -> str:
    """Verify the shipped CJS bundle against its adjacent .cjs.json manifest."""
    try:
        manifest_path = runtime_path.with_suffix(".cjs.json")
        bundle_stat = runtime_path.stat()
        manifest_stat = manifest_path.stat()
        cache_key = (
            str(runtime_path.resolve()),
            bundle_stat.st_mtime_ns,
            bundle_stat.st_size,
            manifest_stat.st_mtime_ns,
            manifest_stat.st_size,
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
            if len(_MANIFEST_CACHE) >= _MAX_MANIFEST_CACHE:
                _MANIFEST_CACHE.clear()
            _MANIFEST_CACHE[cache_key] = engine
        return engine
    except (OSError, ValueError, KeyError) as error:
        raise NodeRuntimeError("manifest", "Runtime manifest could not be verified.", 503) from error


def _read_exact_with_timeout(fd: int, length: int, deadline: float) -> bytes:
    if length == 0:
        return b""
    chunks: list[bytes] = []
    remaining = length
    selector = selectors.DefaultSelector()
    selector.register(fd, selectors.EVENT_READ)
    try:
        while remaining > 0:
            wait = deadline - time.monotonic()
            if wait <= 0:
                raise TimeoutError("Node runtime worker timed out")
            events = selector.select(wait)
            if not events:
                raise TimeoutError("Node runtime worker timed out")
            piece = os.read(fd, remaining)
            if not piece:
                raise EOFError("Node runtime worker closed stdout unexpectedly")
            chunks.append(piece)
            remaining -= len(piece)
    finally:
        selector.close()
    return b"".join(chunks)


def _write_all_with_timeout(fd: int, data: bytes, deadline: float) -> None:
    view = memoryview(data)
    written = 0
    total = len(data)
    selector = selectors.DefaultSelector()
    selector.register(fd, selectors.EVENT_WRITE)
    try:
        while written < total:
            wait = deadline - time.monotonic()
            if wait <= 0:
                raise TimeoutError("Node runtime worker timed out writing input")
            events = selector.select(wait)
            if not events:
                raise TimeoutError("Node runtime worker timed out writing input")
            n = os.write(fd, view[written:])
            if n <= 0:
                raise BrokenPipeError("Node runtime worker closed stdin")
            written += n
    finally:
        selector.close()


class _NodeRuntimeWorker:
    def __init__(self, runtime_path: Path, node_binary: str, max_old_space_mb: int) -> None:
        command = [
            node_binary,
            f"--max-old-space-size={max_old_space_mb}",
            "-e",
            _WORKER_SCRIPT,
            str(runtime_path),
        ]
        self.proc = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=_sanitized_node_env(),
            bufsize=0,
        )
        self.requests = 0
        self.closed = False
        with _POOL_LOCK:
            _ALL_WORKERS.add(self)

    def alive(self) -> bool:
        return not self.closed and self.proc.poll() is None

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        with _POOL_LOCK:
            _ALL_WORKERS.discard(self)
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except OSError:
            pass
        try:
            if self.proc.stdout:
                self.proc.stdout.close()
        except OSError:
            pass
        if self.proc.poll() is None:
            try:
                self.proc.kill()
                self.proc.wait(timeout=2)
            except (OSError, subprocess.SubprocessError):
                pass

    def execute(self, data: bytes, *, max_output: int, timeout: int) -> bytes:
        if not self.alive() or self.proc.stdin is None or self.proc.stdout is None:
            raise EOFError("Worker is not running")
        deadline = time.monotonic() + timeout
        header = _REQUEST_HEADER_STRUCT.pack(max_output, len(data))
        _write_all_with_timeout(self.proc.stdin.fileno(), header + data, deadline)
        resp_header = _read_exact_with_timeout(self.proc.stdout.fileno(), _RESPONSE_HEADER_STRUCT.size, deadline)
        status_byte, body_len = _RESPONSE_HEADER_STRUCT.unpack(resp_header)
        if status_byte == 2 or body_len > max_output:
            if body_len > 0 and body_len <= max_output:
                _read_exact_with_timeout(self.proc.stdout.fileno(), body_len, deadline)
            raise NodeRuntimeError("output_limit", "Runtime output exceeds size limit.", 503)
        if status_byte != 0:
            raise RuntimeError("Runtime bundle raised an unhandled exception")
        body = _read_exact_with_timeout(self.proc.stdout.fileno(), body_len, deadline)
        self.requests += 1
        return body


def _get_pool(key: tuple[str, str, str, int]) -> queue.LifoQueue[_NodeRuntimeWorker]:
    with _POOL_LOCK:
        pool = _POOLS.get(key)
        if pool is None:
            pool = queue.LifoQueue(maxsize=_MAX_WORKERS_PER_KEY)
            _POOLS[key] = pool
        return pool


def _close_all_workers() -> None:
    with _POOL_LOCK:
        workers = list(_ALL_WORKERS)
        _POOLS.clear()
    for worker in workers:
        worker.close()


atexit.register(_close_all_workers)


def _run_via_worker_pool(
    runtime_path: Path,
    engine: str,
    node_binary: str,
    max_old_space_mb: int,
    data: bytes,
    *,
    max_output: int,
    timeout: int,
) -> bytes:
    key = (str(runtime_path.resolve()), engine, node_binary, max_old_space_mb)
    pool = _get_pool(key)
    worker: _NodeRuntimeWorker | None = None
    reused = False
    while True:
        try:
            candidate = pool.get_nowait()
        except queue.Empty:
            break
        if candidate.alive() and candidate.requests < _MAX_REQUESTS_PER_WORKER:
            worker = candidate
            reused = True
            break
        candidate.close()

    if worker is None:
        worker = _NodeRuntimeWorker(runtime_path, node_binary, max_old_space_mb)

    try:
        raw = worker.execute(data, max_output=max_output, timeout=timeout)
    except NodeRuntimeError:
        # Output-limit errors leave the framing stream cleanly aligned only if status_byte == 2
        # with 0 body; close to guarantee a fresh state for subsequent callers.
        worker.close()
        raise
    except (OSError, TimeoutError, EOFError, RuntimeError):
        worker.close()
        if reused:
            # A previously idle worker may have died externally; retry once on a fresh worker.
            fresh = _NodeRuntimeWorker(runtime_path, node_binary, max_old_space_mb)
            try:
                raw = fresh.execute(data, max_output=max_output, timeout=timeout)
            except NodeRuntimeError:
                fresh.close()
                raise
            except (OSError, TimeoutError, EOFError, RuntimeError) as error:
                fresh.close()
                raise NodeRuntimeError("exec", "Runtime execution failed.", 503) from error
            worker = fresh
        else:
            raise NodeRuntimeError("exec", "Runtime execution failed.", 503)

    if worker.alive() and worker.requests < _MAX_REQUESTS_PER_WORKER:
        try:
            pool.put_nowait(worker)
        except queue.Full:
            worker.close()
    else:
        worker.close()
    return raw


def _run_via_subprocess(
    runtime_path: Path,
    node_binary: str,
    max_old_space_mb: int,
    data: bytes,
    *,
    max_output: int,
    timeout: int,
    bounded_stdout: bool,
) -> bytes:
    env = _sanitized_node_env()
    command = [node_binary, f"--max-old-space-size={max_old_space_mb}", str(runtime_path)]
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
    return raw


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
    node_binary = os.environ.get("DELIVERY_NODE_BINARY", "node")
    use_pool = _pool_enabled() and subprocess.run is _ORIGINAL_SUBPROCESS_RUN
    try:
        if use_pool:
            raw = _run_via_worker_pool(
                runtime_path,
                engine,
                node_binary,
                max_old_space_mb,
                data,
                max_output=max_output,
                timeout=timeout,
            )
        else:
            raw = _run_via_subprocess(
                runtime_path,
                node_binary,
                max_old_space_mb,
                data,
                max_output=max_output,
                timeout=timeout,
                bounded_stdout=bounded_stdout,
            )
        parsed = json.loads(raw)
    except NodeRuntimeError:
        raise
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise NodeRuntimeError("exec", "Runtime execution failed.", 503) from error
    return parsed, engine
