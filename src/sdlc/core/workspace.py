"""Filesystem and process boundary for managed harness write tools."""

import json
import os
import selectors
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path

UTILITIES = (
    "/bin/bash", "/bin/sh", "/bin/cat", "/bin/chmod", "/bin/ls", "/bin/mkdir", "/bin/mv", "/bin/rm",
    "/usr/bin/awk", "/usr/bin/cmp", "/usr/bin/diff", "/usr/bin/find", "/usr/bin/grep", "/usr/bin/head",
    "/usr/bin/mktemp", "/usr/bin/printf", "/usr/bin/sed", "/usr/bin/sort", "/usr/bin/tail",
    "/usr/bin/stat", "/usr/bin/touch", "/usr/bin/tr", "/usr/bin/uniq", "/usr/bin/wc",
)


def workspace_paths(project: Path, task: Path, policy: dict) -> tuple[Path, ...]:
    roots = []
    for entry in policy["filesystem_scope"]:
        path = task if entry == "task workspace" else (project / entry).resolve()
        if Path(entry).is_absolute() or not path.is_relative_to(project) or not path.is_dir():
            raise ValueError(f"filesystem_scope must name existing project directories: {entry!r}")
        if path not in roots:
            roots.append(path)
    return tuple(roots)


def check_hard_links(scopes: tuple[Path, ...], denied_dirs: tuple[Path, ...] = ()) -> None:
    def raise_error(error: OSError) -> None:
        raise error

    for scope in scopes:
        if any(scope.is_relative_to(denied) for denied in denied_dirs):
            continue
        for directory, dirs, files in os.walk(scope, onerror=raise_error):
            dirs[:] = [name for name in dirs if Path(directory) / name not in denied_dirs]
            for name in files:
                path = Path(directory) / name
                if path.lstat().st_nlink > 1:
                    raise ValueError(f"scope contains a hard link: {path.relative_to(scope)}")


def filters(kind: str, paths) -> str:
    return " ".join(f"({kind} {json.dumps(str(path), ensure_ascii=False)})" for path in paths)


class Workspace:
    def __init__(
        self, root: Path, project: Path, task: Path, plugin: Path, scopes: tuple[Path, ...], deadline: float,
        protected_dirs: tuple[str, ...] = (), protected_files: tuple[str, ...] = (),
    ):
        self.denied_dirs = (project / ".git", *(project / name for name in protected_dirs),
                            project / ".sdlc-runtime", task / ".sdlc-cycle", plugin)
        check_hard_links(scopes, self.denied_dirs)
        if (task / "task.json").stat().st_nlink != 1:
            raise ValueError("the managed task manifest must not have hard links")
        self.project = project
        self.task = task
        self.scopes = scopes
        self.deadline = deadline
        self.serial = threading.Lock()
        self.state = threading.Lock()
        self.process: subprocess.Popen | None = None
        self.closed = False
        self.scratch = root / "shell"
        self.scratch.mkdir()
        self.profile = root / "workspace.sb"
        # Harness adapters pass harness-specific names as project-relative paths.
        protected = self.denied_dirs
        files = (task / "task.json", *(project / name for name in protected_files))
        denied = f"{filters('subpath', protected)} {filters('literal', files)}"
        readable = filters("subpath", ("/System", "/usr/lib", "/usr/share", "/bin", "/usr/bin", *scopes, self.scratch))
        writable = filters("subpath", (*scopes, self.scratch))
        other_tasks = (
            f"(require-all {filters('subpath', (project / 'work',))} "
            f"(require-not {filters('subpath', (task,))}))"
        )
        self.profile.write_text(
            '(version 1)\n(allow default)\n(deny network*)\n(deny signal)\n(deny process-info*)\n(deny file-link)\n'
            '(deny process-exec)\n'
            f'(allow process-exec {filters("literal", UTILITIES)})\n'
            '(deny file-map-executable)\n'
            '(allow file-map-executable (subpath "/System") (subpath "/usr/lib") (subpath "/bin") (subpath "/usr/bin"))\n'
            '(deny file-read-data)\n'
            f'(allow file-read-data (literal "/") (literal "/dev/null") (literal "/dev/urandom") {readable})\n'
            '(deny file-write*)\n'
            f'(allow file-write* (literal "/dev/null") {writable})\n'
            f'(deny file-write* {denied} {other_tasks})\n'
            f'(deny file-write-unlink {filters("literal", (project, task))})\n'
            f'(deny file-read-data {denied} {other_tasks})\n',
            encoding="utf-8",
        )

    def close(self) -> None:
        with self.state:
            self.closed = True
            process = self.process
            if process is not None:
                self.kill_group(process)
        if process is not None:
            process.wait()

    @staticmethod
    def kill_group(process: subprocess.Popen) -> None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def execute(self, request: dict) -> dict:
        check_hard_links(self.scopes, self.denied_dirs)
        if request.get("operation") == "edit":
            filename = request.get("path")
            content = request.get("text")
            if not isinstance(filename, str) or not filename or not isinstance(content, str):
                raise ValueError("edit requires a project-relative path and text")
            if Path(filename).is_absolute():
                raise ValueError("edit requires a project-relative path")
            target = (self.project / filename).resolve()
            if not any(target.is_relative_to(scope) for scope in self.scopes):
                raise ValueError("edit path is outside filesystem_scope")
            if target.exists() and not target.is_file():
                raise ValueError("edit target must be a regular file")
            command = (
                'tmp=$(/usr/bin/mktemp "${1%/*}/.sdlc-edit.XXXXXX") || exit; '
                'trap \'/bin/rm -f "$tmp"\' EXIT; '
                'if [ -f "$1" ]; then mode=$(/usr/bin/stat -f %Lp "$1") && /bin/chmod "$mode" "$tmp" || exit; fi; '
                '/bin/cat > "$tmp" && /bin/mv -f "$tmp" "$1"'
            )
            return self.run(command, target.parent, [str(target)], content.encode())
        if request.get("operation") == "shell":
            command = request.get("command")
            requested = request.get("cwd", ".")
            if not isinstance(command, str) or not command or not isinstance(requested, str):
                raise ValueError("shell requires a command and a project-relative cwd")
            if Path(requested).is_absolute():
                raise ValueError("shell cwd must be project-relative")
            cwd = self.scopes[0] if requested == "." else (self.project / requested).resolve()
            if not cwd.is_dir() or not any(cwd.is_relative_to(scope) for scope in self.scopes):
                raise ValueError("shell cwd is outside filesystem_scope")
            return self.run(command, cwd, [], b"")
        raise ValueError("unknown workspace operation")

    def run(self, command: str, cwd: Path, args: list[str], data: bytes) -> dict:
        with self.serial, tempfile.TemporaryFile() as stdin:
            with self.state:
                end = self.deadline
                if self.closed or end <= time.monotonic():
                    raise ValueError("managed session is closed or its deadline expired")
                stdin.write(data)
                stdin.seek(0)
                process = subprocess.Popen(
                    ["/usr/bin/sandbox-exec", "-f", str(self.profile), "/bin/bash", "--noprofile", "--norc",
                     "-c", command, "sdlc-shell", *args],
                    cwd=cwd, env={"PATH": "/usr/bin:/bin", "SHELL": "/bin/bash",
                                  "HOME": str(self.scratch), "TMPDIR": str(self.scratch)},
                    stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True,
                )
                self.process = process
            assert process.stdout is not None
            try:
                output = bytearray()
                with selectors.DefaultSelector() as selector:
                    selector.register(process.stdout, selectors.EVENT_READ)
                    while time.monotonic() < end and selector.select(max(0, end - time.monotonic())):
                        chunk = os.read(process.stdout.fileno(), min(8192, 65537 - len(output)))
                        if not chunk:
                            try:
                                code = process.wait(timeout=max(0, end - time.monotonic()))
                            except subprocess.TimeoutExpired:
                                break
                            return {"exit_code": code, "output": output.decode(errors="replace")}
                        output.extend(chunk)
                        if len(output) > 65536:
                            return {"exit_code": 125, "output": "Shell output exceeded 64 KiB"}
                return {"exit_code": 124, "output": "Workspace command deadline expired"}
            finally:
                self.kill_group(process)
                process.wait()
                process.stdout.close()
                with self.state:
                    self.process = None
