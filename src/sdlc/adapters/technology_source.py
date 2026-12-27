"""Explicit, policy-bound source probes; retrieved material is not trusted."""

from __future__ import annotations

import hashlib
import http.client
import json
import re
import socket
import stat
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from sdlc.core.learning import _unique_pairs
from sdlc.core.task import validate_task

MAX_BYTES = 4 * 1024 * 1024
TIMEOUT_SECONDS = 8
DEADLINE_SECONDS = 15
MAX_WATCH_SOURCES = 10
MAX_CONFIG_BYTES = 64 * 1024
MAX_EXCERPT_BYTES = 32 * 1024


def prepare_probe(task: Path, url: str, baseline: str | None):
    if task.is_symlink() or not task.is_dir():
        raise ValueError("invalid task directory")
    errors, _, manifest = validate_task(task)
    if errors or not isinstance(manifest, dict):
        raise ValueError("invalid task")
    if baseline is not None and (not isinstance(baseline, str) or not re.fullmatch(r"[0-9a-f]{64}", baseline)):
        raise ValueError("invalid baseline")
    if not isinstance(url, str):
        raise TypeError("invalid URL")
    target = urlsplit(url)
    if (target.scheme != "https" or not target.hostname or target.username is not None or
            target.password is not None or "?" in url or "#" in url or
            any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in url)):
        raise ValueError("invalid URL")
    port = target.port
    policy = manifest.get("autonomy") or {}
    origin = f"https://{target.netloc}"
    if policy.get("network_access") not in {"allowlisted", "required"} or origin not in policy.get(
        "network_allowlist", []
    ):
        raise ValueError("network policy denied source")
    return target, port


def start_deadline_guard(connection: http.client.HTTPSConnection, seconds: float):
    """Interrupt header/body reads even when a peer sends bytes continuously."""
    if connection.sock is None:
        raise OSError("connection has no socket")
    duplicate_fd = socket.dup(connection.sock.fileno())
    try:
        guard = socket.socket(fileno=duplicate_fd)
    except OSError:
        socket.close(duplicate_fd)
        raise
    expired = threading.Event()

    def interrupt() -> None:
        expired.set()
        try:
            guard.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    timer = threading.Timer(max(0, seconds), interrupt)
    timer.daemon = True
    try:
        timer.start()
    except RuntimeError as error:
        guard.close()
        raise OSError("cannot start source deadline guard") from error
    return guard, timer, expired


def probe_source(target, port: int | None, baseline: str | None, *, inspect: bool = False, offset: int = 0) -> dict:
    result = {"status": "error", "bytes": 0, "sha256": None, "http_status": None, "changed": None}
    if inspect:
        result.update({"untrusted": True, "content_status": "unavailable", "content_type": None, "excerpt": None,
                       "excerpt_offset": None, "next_offset": None})
    connection = None
    guard = None
    timer = None
    expired = threading.Event()
    size = 0
    excerpt = bytearray()
    prefix = bytearray()
    supported = False
    deadline = time.monotonic() + DEADLINE_SECONDS
    try:
        connection = http.client.HTTPSConnection(target.hostname, port, timeout=TIMEOUT_SECONDS)
        connection.connect()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError
        guard, timer, expired = start_deadline_guard(connection, remaining)
        connection.request("GET", target.path or "/", headers={"Accept-Encoding": "identity"})
        response = connection.getresponse()
        result["http_status"] = response.status
        if response.status != 200:
            result["status"] = {206: "partial", 401: "auth-failed", 403: "auth-failed",
                                429: "rate-limited"}.get(response.status, "error")
        else:
            if inspect:
                content_type = response.getheader("Content-Type", "")
                content_encoding = response.getheader("Content-Encoding", "")
                mime = content_type.split(";", 1)[0].strip().lower()
                charsets = re.findall(r"(?i)charset\s*=\s*[\"']?([a-z0-9_-]+)", content_type)
                supported = (mime in {"text/plain", "text/html", "application/json"} and
                             content_encoding.lower().strip() in {"", "identity"} and
                             len(charsets) <= 1 and (not charsets or charsets[0].lower() in {"utf-8", "utf8"}))
                if supported:
                    result["content_type"] = mime
            digest = hashlib.sha256()
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError
                if connection.sock is not None:
                    connection.sock.settimeout(min(TIMEOUT_SECONDS, remaining))
                chunk = response.read1(min(65536, MAX_BYTES + 1 - size))
                if not chunk:
                    incomplete = isinstance(response.length, int) and response.length > 0
                    result.update({"status": "partial" if incomplete else "ok" if size else "error",
                                   "bytes": size, "sha256": digest.hexdigest() if size and not incomplete else None})
                    break
                chunk_start = size
                size += len(chunk)
                if size > MAX_BYTES:
                    result.update({"status": "partial", "bytes": size})
                    break
                if inspect and supported and len(excerpt) < MAX_EXCERPT_BYTES:
                    start = max(0, offset - chunk_start)
                    if offset and start:
                        prefix.extend(chunk[:min(start, len(chunk))])
                        del prefix[:-3]
                    if start < len(chunk):
                        excerpt.extend(chunk[start:start + MAX_EXCERPT_BYTES - len(excerpt)])
                digest.update(chunk)
    except TimeoutError:
        result.update({"status": "timeout", "bytes": size})
    except http.client.IncompleteRead:
        result.update({"status": "partial", "bytes": size})
    except (OSError, http.client.HTTPException, UnicodeError, ValueError):
        result.update({"status": "timeout" if expired.is_set() else "unreachable", "bytes": size})
    finally:
        if timer is not None:
            timer.cancel()
            timer.join()
        cleanup_failed = False
        for resource in (connection, guard):
            if resource is not None:
                try:
                    resource.close()
                except OSError:
                    cleanup_failed = True
    if expired.is_set() or time.monotonic() > deadline:
        result.update({"status": "timeout", "bytes": size, "sha256": None})
    if cleanup_failed:
        result.update({"status": "error", "bytes": size, "sha256": None})
    if result["status"] == "ok" and baseline is not None:
        result["changed"] = result["sha256"] != baseline
    if inspect and result["status"] == "ok":
        if result["changed"] is True:
            result["content_status"] = "changed"
        elif not supported:
            result["content_status"] = "unsupported"
        elif offset >= size:
            result["content_status"] = "out-of-range"
        else:
            # An arbitrary byte offset may begin within a UTF-8 code point.
            leading = 0
            if offset:
                while leading < len(excerpt) and leading < 3 and 0x80 <= excerpt[leading] <= 0xBF:
                    leading += 1
            valid_boundary = True
            if leading:
                index = len(prefix) - 1
                while index >= 0 and 0x80 <= prefix[index] <= 0xBF:
                    index -= 1
                try:
                    valid_boundary = index >= 0 and len((prefix[index:] + excerpt[:leading]).decode("utf-8")) == 1
                except UnicodeDecodeError:
                    valid_boundary = False
            window = excerpt[leading:]
            consumed = len(window)
            try:
                text = window.decode("utf-8") if valid_boundary else None
            except UnicodeDecodeError as error:
                if (offset + len(excerpt) < size and error.reason == "unexpected end of data" and
                        error.end == len(window)):
                    consumed = error.start
                    text = window[:consumed].decode("utf-8")
                else:
                    text = None
            result["content_status"] = ("invalid-utf8" if text is None else
                                        "truncated" if offset or size > len(excerpt) else "complete")
            result["excerpt"] = text
            if text is not None:
                result["excerpt_offset"] = offset + leading
                next_offset = offset + leading + consumed
                result["next_offset"] = next_offset if next_offset < size else None
    return result


def cmd_technology_probe(args) -> int:
    try:
        target, port = prepare_probe(Path(args.path).expanduser(), args.url, args.baseline)
    except (TypeError, ValueError):
        print("Probe requires an allowlisted HTTPS URL and, if provided, a lowercase SHA-256 baseline.",
              file=sys.stderr)
        return 1
    result = probe_source(target, port, args.baseline)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


def cmd_technology_inspect(args) -> int:
    try:
        if not 0 <= args.offset < MAX_BYTES or (args.offset and args.expect is None):
            raise ValueError("invalid offset or missing expected fingerprint")
        target, port = prepare_probe(Path(args.path).expanduser(), args.url, args.expect)
    except (TypeError, ValueError):
        print("Inspect requires an allowlisted HTTPS URL and a valid offset and expected fingerprint.", file=sys.stderr)
        return 1
    result = probe_source(target, port, args.expect, inspect=True, offset=args.offset)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "ok" and result["content_status"] in {"complete", "truncated"} else 1


def cmd_technology_watch(args) -> int:
    root = Path(args.root).expanduser()
    config = Path(args.config).expanduser()
    try:
        if root.is_symlink() or not root.is_dir() or not stat.S_ISREG(config.lstat().st_mode):
            raise ValueError("invalid root or config")
        with config.open("rb") as stream:
            raw = stream.read(MAX_CONFIG_BYTES + 1)
        if len(raw) > MAX_CONFIG_BYTES:
            raise ValueError("config too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
        if (not isinstance(data, dict) or set(data) != {"version", "sources"} or
                type(data["version"]) is not int or data["version"] != 1 or
                not isinstance(data["sources"], list) or not 1 <= len(data["sources"]) <= MAX_WATCH_SOURCES):
            raise ValueError("invalid watch config")
        prepared = []
        seen = set()
        for source in data["sources"]:
            if not isinstance(source, dict) or set(source) not in (
                {"id", "task", "url"}, {"id", "task", "url", "baseline"}
            ):
                raise ValueError("invalid source")
            name, task_name, url = source["id"], source["task"], source["url"]
            if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name) or
                    name in seen or not isinstance(task_name, str) or
                    not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", task_name)):
                raise ValueError("invalid source id or task name")
            seen.add(name)
            baseline = source.get("baseline")
            prepare_probe(root / task_name, url, baseline)
            prepared.append((name, task_name, url, baseline))
    except (OSError, UnicodeError, TypeError, ValueError, RecursionError):
        print("Invalid watch configuration, task, or network policy; no sources were queried.", file=sys.stderr)
        return 1

    results = []
    for name, task_name, url, baseline in prepared:
        try:
            target, port = prepare_probe(root / task_name, url, baseline)
            result = probe_source(target, port, baseline)
        except (OSError, TypeError, ValueError):
            result = {"status": "error", "bytes": 0, "sha256": None, "http_status": None, "changed": None}
        results.append({"id": name, "task": task_name, **result})
    print(json.dumps({"sources": results}, ensure_ascii=False, indent=2))
    return int(any(item["status"] != "ok" for item in results))
