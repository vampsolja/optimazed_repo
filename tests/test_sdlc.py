import contextlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc import cli as sdlc


def make_task(directory: Path, task_id: str = "demo") -> Path:
    output = directory / task_id
    sdlc.create_task(output, task_id, "Demo task", "owner", "low", today="2026-11-30")
    return output


def update_manifest(task_dir: Path, mutate) -> None:
    path = task_dir / "task.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def close_all_gates(task_dir: Path) -> None:
    evidence = {
        "intake": "task-contract.md: criteria",
        "design": "design.md: decision",
        "plan": "task-contract.md: plan",
        "implementation": "decision-log.md: diff/commit",
        "verification": "eval-plan.md: results",
        "review": "risk-register.md: findings",
        "release": "release-checklist.md: checks",
    }

    def mutate(data):
        for gate, value in evidence.items():
            data["gates"][gate] = {
                "status": "pass",
                "owner": "owner",
                "evidence": value,
            }

    update_manifest(task_dir, mutate)


class SdlcTests(unittest.TestCase):
    def test_validate_accepts_system_card_headings_from_release_1_0(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            card = task / "system-card.md"
            body = """# Original system card

## Идентификация
## Назначение и границы
## Данные
## Модель и tools
## Оценка
## Human oversight
## Security и privacy
## Эксплуатация
"""
            card.write_text(body, encoding="utf-8")
            self.assertEqual(sdlc.validate_task(task)[0], [])
            card.write_text(body.replace("## Эксплуатация", "### Эксплуатация"), encoding="utf-8")
            self.assertTrue(any("missing heading ## Operations" in error for error in sdlc.validate_task(task)[0]))

    def test_test_evidence_preserves_literal_separator_in_command(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            completed = unittest.mock.Mock(returncode=0)
            with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch.object(
                sdlc.subprocess, "run", return_value=completed
            ) as run:
                self.assertEqual(sdlc.main([
                    "evidence", "test", "--label", "separator", "--revision", "rev", str(task), "--", "--",
                ]), 0)
            run.assert_called_once_with(["--"], check=False)

    @unittest.skipUnless(os.name == "posix", "requires POSIX byte arguments")
    def test_evidence_records_non_utf8_command_argument(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            source = str(Path(__file__).resolve().parents[1] / "src")
            process = subprocess.run([os.fsencode(sys.executable), b"-m", b"sdlc", b"evidence", b"test",
                                      b"--label", b"bytes", b"--revision", b"rev", os.fsencode(task),
                                      b"--", os.fsencode(sys.executable), b"-c", b"pass", b"\xff"],
                                     env={**os.environ, "PYTHONPATH": source}, capture_output=True, check=False)
            self.assertEqual(process.returncode, 0, process.stderr)
            record, = task.glob("test-evidence-*.json")
            payload = json.loads(record.read_text(encoding="utf-8"))
            self.assertEqual(os.fsencode(payload["command_argv"][-1]), b"\xff")

    def test_review_packet_limits_fields_and_filters_tests_by_exact_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            for index, (revision, exit_code) in enumerate((("abc", 0), ("abc", 7), ("abcd", 0))):
                (task / f"test-evidence-{index}.json").write_text(json.dumps({
                    "kind": "test", "revision": revision, "label": "unit", "exit_code": exit_code,
                    "recorded_at": "2026-01-01T00:00:00+00:00", "extra": "private output",
                }), encoding="utf-8")
            (task / "review-evidence-ignored.json").write_text("private review", encoding="utf-8")
            invalid = task / "test-evidence-invalid-fields.json"
            invalid.write_text('{"revision": "stale", "exit_code": true}', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(sdlc.main(["review-packet", str(task), "--revision", "abc"]), 0)
            packet = json.loads(output.getvalue())
            self.assertEqual(set(packet), {"packet_version", "task_id", "revision", "current_gates", "tests"})
            self.assertEqual(packet["revision"], "abc")
            self.assertEqual(packet["current_gates"]["review"], "pending")
            self.assertEqual([test["exit_code"] for test in packet["tests"]], [0, 7])
            self.assertTrue(all(set(test) == {"label", "exit_code", "recorded_at"} for test in packet["tests"]))
            self.assertEqual(manifest.read_bytes(), original)

            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(sdlc.main(["review-packet", str(task), "--revision", "unknown"]), 0)
            self.assertEqual(json.loads(output.getvalue())["tests"], [])

            invalid.write_text('{"revision": "abc", "exit_code": true}', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["review-packet", str(task), "--revision", "abc"]), 1)
            self.assertEqual(output.getvalue(), "")
            invalid.write_text("[]", encoding="utf-8")
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["review-packet", str(task), "--revision", "abc"]), 1)
            self.assertEqual(output.getvalue(), "")

    def test_review_packet_rejects_ambiguous_or_missing_test_evidence_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            record = task / "test-evidence-ambiguous.json"
            valid = {
                "kind": "test", "revision": "rev", "label": "unit", "exit_code": 7,
                "recorded_at": "2026-01-01T00:00:00+00:00", "source": "caller-reported",
            }
            original = json.dumps(valid)
            malformed = {
                duplicate: original[:-1] + ", " + duplicate + "}"
                for duplicate in ('"exit_code": 0', '"revision": "stale"', '"source": "executed"')
            }
            malformed["missing exit code"] = json.dumps({key: value for key, value in valid.items() if key != "exit_code"})
            for case, content in malformed.items():
                with self.subTest(case=case):
                    record.write_text(content, encoding="utf-8")
                    output = io.StringIO()
                    errors = io.StringIO()
                    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                        code = sdlc.main(["review-packet", str(task), "--revision", "rev"])
                    self.assertEqual(code, 1)
                    self.assertEqual(output.getvalue(), "")
                    self.assertIn("invalid test evidence in test-evidence-ambiguous.json", errors.getvalue())
                    self.assertEqual(record.read_text(encoding="utf-8"), content)

    def test_evidence_records_test_results_and_review_without_changing_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):
                for code in (0, 7):
                    result = sdlc.main([
                        "evidence", "test", "--label", f"run-{code}", "--revision", "abc123", str(task), "--",
                        sys.executable, "-c", f"raise SystemExit({code})",
                    ])
                    self.assertEqual(result, code)
                with unittest.mock.patch("sys.stdin", io.StringIO("No findings.\nWindows unverified.\n")):
                    result = sdlc.main([
                        "evidence", "review", str(task), "--reviewer", "independent-model", "--revision", "abc123",
                    ])
                self.assertEqual(result, 0)

            tests = [json.loads(path.read_text(encoding="utf-8")) for path in task.glob("test-evidence-*.json")]
            self.assertCountEqual(
                [(entry["label"], entry["exit_code"], entry["revision"]) for entry in tests],
                [("run-0", 0, "abc123"), ("run-7", 7, "abc123")],
            )
            (review_path,) = task.glob("review-evidence-*.json")
            review = json.loads(review_path.read_text(encoding="utf-8"))
            self.assertEqual(review["reviewer"], "independent-model")
            self.assertEqual(review["revision"], "abc123")
            self.assertEqual(review["report"], "No findings.\nWindows unverified.\n")
            self.assertEqual(manifest.read_bytes(), original)

    def test_evidence_rejects_empty_review_and_does_not_run_on_invalid_task(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = make_task(root)
            marker = root / "ran"
            with contextlib.redirect_stderr(io.StringIO()), unittest.mock.patch("sys.stdin", io.StringIO("  \n")):
                self.assertEqual(sdlc.main([
                    "evidence", "review", str(task), "--reviewer", "model", "--revision", "abc123",
                ]), 1)
                self.assertEqual(sdlc.main([
                    "evidence", "test", "--label", "invalid", "--revision", "abc123", str(root / "missing"), "--",
                    sys.executable, "-c", f"from pathlib import Path; Path({str(marker)!r}).touch()",
                ]), 1)
            self.assertFalse(marker.exists())
            self.assertEqual(list(task.glob("*-evidence-*.json")), [])

    def test_gate_command_records_owner_decision_and_updates_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            before = json.loads((task / "task.json").read_text(encoding="utf-8"))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(
                    [
                        "gate", str(task), "intake", "--status", "pass",
                        "--owner", "owner", "--evidence", "task-contract.md: criteria",
                    ]
                )
            self.assertEqual(code, 0)
            self.assertIn("intake=pass", stdout.getvalue())
            after = json.loads((task / "task.json").read_text(encoding="utf-8"))
            self.assertEqual(
                after["gates"]["intake"],
                {"status": "pass", "owner": "owner", "evidence": "task-contract.md: criteria"},
            )
            self.assertEqual(after["gates"]["design"], before["gates"]["design"])
            self.assertEqual(after["updated_at"], sdlc.date.today().isoformat())

    def test_gate_command_waiver_requires_reason_and_supports_json(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = sdlc.main(
                    [
                        "gate", str(task), "release", "--status", "waived",
                        "--owner", "owner", "--evidence", "release-checklist.md: owner",
                    ]
                )
            self.assertEqual(code, 1)
            self.assertIn("reason is empty", stderr.getvalue())
            self.assertEqual(manifest.read_bytes(), original)

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(
                    [
                        "gate", str(task), "release", "--status", "waived",
                        "--owner", "owner", "--evidence", "release-checklist.md: owner",
                        "--reason", "synthetic task", "--json",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["gate"], "release")
            self.assertEqual(payload["status"], "waived")
            self.assertEqual(payload["updated_at"], sdlc.date.today().isoformat())
            updated = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(updated["gates"]["release"]["reason"], "synthetic task")

    def test_gate_command_rejects_invalid_decision_without_changing_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            cases = [
                ["gate", str(task), "intake", "--status", "pass", "--owner", "owner"],
                [
                    "gate", str(task), "intake", "--status", "pass",
                    "--owner", "owner", "--evidence", "design.md: decision",
                ],
                [
                    "gate", str(task), "release", "--status", "pass",
                    "--owner", "owner", "--evidence", "release-checklist.md: checks",
                ],
            ]
            for argv in cases:
                with (
                    self.subTest(argv=argv),
                    contextlib.redirect_stdout(io.StringIO()),
                    contextlib.redirect_stderr(io.StringIO()),
                ):
                    self.assertEqual(sdlc.main(argv), 1)
                self.assertEqual(manifest.read_bytes(), original)

    def test_gate_command_keeps_high_risk_release_blocked_without_approval_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            update_manifest(task, lambda data: data.__setitem__("risk_level", "high"))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = sdlc.main(
                    [
                        "gate", str(task), "release", "--status", "waived",
                        "--owner", "owner", "--evidence", "release-checklist.md: checks",
                        "--reason", "high risk test",
                    ]
                )
            self.assertEqual(code, 1)
            self.assertIn("human autonomy approval evidence", stderr.getvalue())
            self.assertEqual(manifest.read_bytes(), original)

    def test_gate_command_refuses_task_with_existing_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            update_manifest(task, lambda data: data.pop("autonomy"))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = sdlc.main(
                    [
                        "gate", str(task), "intake", "--status", "pass",
                        "--owner", "owner", "--evidence", "task-contract.md: criteria",
                    ]
                )
            self.assertEqual(code, 1)
            self.assertIn("fix validation errors first", stderr.getvalue())
            self.assertEqual(manifest.read_bytes(), original)

    def test_concurrent_gate_decisions_are_serialized(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            entered = threading.Event()
            release = threading.Event()
            finished = threading.Event()
            calls = 0
            original = sdlc.tempfile.NamedTemporaryFile

            def hooked(*args, **kwargs):
                nonlocal calls
                calls += 1
                if calls == 1:
                    entered.set()
                    release.wait(2)
                return original(*args, **kwargs)

            codes = {}

            def run(name, gate, evidence):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    codes[name] = sdlc.main(
                        [
                            "gate", str(task), gate, "--status", "pass",
                            "--owner", "owner", "--evidence", evidence,
                        ]
                    )
                if name == "second":
                    finished.set()

            with (
                unittest.mock.patch.object(sdlc.tempfile, "NamedTemporaryFile", hooked),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                first = threading.Thread(
                    target=run, args=("first", "intake", "task-contract.md: criteria")
                )
                second = threading.Thread(
                    target=run, args=("second", "design", "design.md: decision")
                )
                first.start()
                try:
                    self.assertTrue(entered.wait(2))
                    second.start()
                    self.assertFalse(
                        finished.wait(0.3),
                        "second gate decision completed while the first was writing",
                    )
                finally:
                    release.set()
                    first.join(2)
                    second.join(2)
            manifest = json.loads((task / "task.json").read_text(encoding="utf-8"))
            self.assertEqual(codes, {"first": 0, "second": 0})
            self.assertEqual(manifest["gates"]["intake"]["status"], "pass")
            self.assertEqual(manifest["gates"]["design"]["status"], "pass")
            self.assertFalse((task / sdlc.GATE_LOCK).exists())

    def test_gate_command_times_out_without_removing_foreign_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            lock = task / sdlc.GATE_LOCK
            lock.mkdir()
            stderr = io.StringIO()
            with (
                unittest.mock.patch.object(sdlc.time, "monotonic", side_effect=[0, 10]),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(stderr),
            ):
                code = sdlc.main(
                    [
                        "gate", str(task), "intake", "--status", "pass",
                        "--owner", "owner", "--evidence", "task-contract.md: criteria",
                    ]
                )
            self.assertEqual(code, 1)
            self.assertIn("locked by another process", stderr.getvalue())
            self.assertEqual(manifest.read_bytes(), original)
            self.assertTrue(lock.is_dir())

    def test_gate_command_write_failure_preserves_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task = make_task(Path(directory))
            manifest = task / "task.json"
            original = manifest.read_bytes()
            stderr = io.StringIO()
            with unittest.mock.patch.object(
                sdlc.tempfile, "NamedTemporaryFile", side_effect=OSError("disk full")
            ):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                    code = sdlc.main(
                        [
                            "gate", str(task), "intake", "--status", "pass",
                            "--owner", "owner", "--evidence", "task-contract.md: criteria",
                        ]
                    )
            self.assertEqual(code, 1)
            self.assertIn("Cannot record gate decision: disk full", stderr.getvalue())
            self.assertEqual(manifest.read_bytes(), original)
            self.assertFalse((task / sdlc.GATE_LOCK).exists())

    def test_creation_failure_preserves_unrelated_files_added_to_new_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "task"
            original_open = Path.open

            def fail(path, *args, **kwargs):
                if path == output / "task-contract.md":
                    (output / "notes.txt").write_text("User notes\n", encoding="utf-8")
                    raise OSError("simulated artifact failure")
                return original_open(path, *args, **kwargs)

            with unittest.mock.patch.object(Path, "open", fail), self.assertRaises(OSError):
                sdlc.create_task(output, "task", "Task", "owner")
            self.assertEqual((output / "notes.txt").read_text(), "User notes\n")
            self.assertFalse((output / "task.json").exists())

    def test_creation_failure_removes_only_a_new_empty_workspace(self):
        for existed in (False, True):
            with self.subTest(existed=existed), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "task"
                if existed:
                    output.mkdir()
                    (output / ".DS_Store").write_bytes(b"User metadata")
                original_open = Path.open

                def fail(path, *args, output=output, original_open=original_open, **kwargs):
                    if path == output / "task-contract.md":
                        raise OSError("simulated artifact failure")
                    return original_open(path, *args, **kwargs)

                with unittest.mock.patch.object(Path, "open", fail), self.assertRaises(OSError):
                    sdlc.create_task(output, "task", "Task", "owner")
                if existed:
                    self.assertEqual((output / ".DS_Store").read_bytes(), b"User metadata")
                    self.assertEqual(list(output.iterdir()), [output / ".DS_Store"])
                else:
                    self.assertFalse(output.exists())

    def test_rollback_preserves_edited_replaced_and_symlinked_artifacts(self):
        for change in ("edited", "replaced", "symlinked"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                output = root / "task"
                sentinel = root / "keep.txt"
                sentinel.write_bytes(b"User data")
                original_open = Path.open
                expected = b""

                def fail(
                    path, *args, output=output, change=change, sentinel=sentinel,
                    original_open=original_open, **kwargs,
                ):
                    nonlocal expected
                    if path == output / "task-contract.md":
                        manifest = output / "task.json"
                        expected = manifest.read_bytes()
                        if change == "edited":
                            expected = b"User edits"
                            manifest.write_bytes(expected)
                        elif change == "replaced":
                            manifest.rename(output / "saved-original.json")
                            manifest.write_bytes(expected)
                        else:
                            manifest.unlink()
                            manifest.symlink_to(sentinel)
                            expected = b"User data"
                        raise OSError("simulated artifact failure")
                    return original_open(path, *args, **kwargs)

                with unittest.mock.patch.object(Path, "open", fail), self.assertRaises(OSError):
                    sdlc.create_task(output, "task", "Task", "owner")
                self.assertEqual((output / "task.json").read_bytes(), expected)
                self.assertEqual(sentinel.read_bytes(), b"User data")
                if change == "symlinked":
                    self.assertTrue((output / "task.json").is_symlink())

    def test_exclusive_creation_preserves_colliding_files_and_symlinks(self):
        for symlink in (False, True):
            with self.subTest(symlink=symlink), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                output = root / "task"
                sentinel = root / "keep.txt"
                sentinel.write_bytes(b"User content")
                original_open = Path.open

                def collide(
                    path, *args, output=output, symlink=symlink, sentinel=sentinel,
                    original_open=original_open, **kwargs,
                ):
                    if path == output / "task-contract.md":
                        if symlink:
                            path.symlink_to(sentinel)
                        else:
                            with original_open(path, "wb") as handle:
                                handle.write(b"User content")
                    return original_open(path, *args, **kwargs)

                with (
                    unittest.mock.patch.object(Path, "open", collide),
                    self.assertRaises(FileExistsError),
                ):
                    sdlc.create_task(output, "task", "Task", "owner")
                self.assertEqual((output / "task-contract.md").read_bytes(), b"User content")
                self.assertEqual(sentinel.read_bytes(), b"User content")
                self.assertFalse((output / "task.json").exists())

    def test_rollback_preserves_a_replaced_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "task"
            original_open = Path.open

            def fail(path, *args, **kwargs):
                if path == output / "task-contract.md":
                    output.rename(root / "relocated")
                    output.mkdir()
                    (output / "task.json").write_bytes(b"Foreign workspace")
                    raise OSError("simulated artifact failure")
                return original_open(path, *args, **kwargs)

            with unittest.mock.patch.object(Path, "open", fail), self.assertRaises(OSError):
                sdlc.create_task(output, "task", "Task", "owner")
            self.assertEqual((output / "task.json").read_bytes(), b"Foreign workspace")
            self.assertTrue((root / "relocated/task.json").is_file())

    def test_partial_failed_write_is_preserved_for_review(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "task"
            original_open = Path.open

            @contextlib.contextmanager
            def fail(path, *args, **kwargs):
                with original_open(path, *args, **kwargs) as handle:
                    if path == output / "task.json" and args == ("xb",):
                        wrapper = unittest.mock.Mock(wraps=handle)

                        def write(payload):
                            handle.write(payload[:4])
                            raise OSError("simulated partial write")

                        wrapper.write.side_effect = write
                        yield wrapper
                    else:
                        yield handle

            with unittest.mock.patch.object(Path, "open", fail), self.assertRaises(OSError):
                sdlc.create_task(output, "task", "Task", "owner")
            self.assertEqual((output / "task.json").read_bytes(), b'{\n  ')

    def test_rollback_does_not_remove_directory_replaced_during_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "task"
            original_open = Path.open
            original_unlink = Path.unlink

            def fail(path, *args, **kwargs):
                if path == output / "task-contract.md":
                    raise OSError("simulated artifact failure")
                return original_open(path, *args, **kwargs)

            def replace_directory(path, *args, **kwargs):
                result = original_unlink(path, *args, **kwargs)
                if path == output / "task.json":
                    output.rename(root / "relocated")
                    output.mkdir()
                return result

            with (
                unittest.mock.patch.object(Path, "open", fail),
                unittest.mock.patch.object(Path, "unlink", replace_directory),
                self.assertRaises(OSError),
            ):
                sdlc.create_task(output, "task", "Task", "owner")
            self.assertTrue(output.is_dir())
            self.assertTrue((root / "relocated").is_dir())

    def test_create_task_writes_manifest_and_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            manifest = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["id"], "demo")
            self.assertEqual(manifest["stage"], "intake")
            self.assertEqual(set(manifest["gates"]), set(sdlc.GATES))
            for artifact in sdlc.ARTIFACTS:
                self.assertTrue((task_dir / artifact).is_file(), artifact)

    def test_new_task_has_warnings_but_no_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            errors, warnings, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])
            self.assertIn("gate intake is pending", warnings)

    def test_task_schema_matches_generated_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.validate_manifest_schema(manifest, task_dir / "task.json"), [])

    def test_schema_rejects_unknown_properties(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["unexpected"] = True
                data["gates"]["intake"]["extra"] = "x"

            update_manifest(task_dir, mutate)
            errors = sdlc.validate_manifest_schema(
                sdlc.load_manifest(task_dir), task_dir / "task.json"
            )
            self.assertTrue(any("$.unexpected is not an allowed property" in error for error in errors))
            self.assertTrue(
                any("$.gates.intake.extra is not an allowed property" in error for error in errors)
            )

    def test_schema_rejects_invalid_types_ranges_and_arrays(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["title"] = 42
                data["autonomy"]["max_steps"] = 0
                data["autonomy"]["filesystem_scope"] = []
                data["autonomy"]["network_allowlist"] = [1]

            update_manifest(task_dir, mutate)
            errors = sdlc.validate_manifest_schema(
                sdlc.load_manifest(task_dir), task_dir / "task.json"
            )
            self.assertTrue(any("$.title must be string" in error for error in errors))
            self.assertTrue(any("$.autonomy.max_steps must be >= 1" in error for error in errors))
            self.assertTrue(any("$.autonomy.filesystem_scope must have at least 1 item" in error for error in errors))
            self.assertTrue(any("$.autonomy.network_allowlist[0] must be string" in error for error in errors))

    def test_duplicate_gate_status_cannot_make_task_ready_or_be_rewritten(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            close_all_gates(task_dir)
            manifest = task_dir / "task.json"
            raw = manifest.read_text(encoding="utf-8")
            token = '"release": {\n      "status": "pass"'
            self.assertIn(token, raw)
            duplicate = raw.replace(token, '"release": {\n      "status": "fail",\n      "status": "pass"', 1)
            manifest.write_text(duplicate, encoding="utf-8")

            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 1)
            payload = json.loads(output.getvalue())
            self.assertFalse(payload["ready"])
            self.assertTrue(any("duplicate JSON key" in error for error in payload["errors"]))

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main([
                    "gate", str(task_dir), "release", "--status", "pass",
                    "--owner", "owner", "--evidence", "release-checklist.md: checks",
                ])
            self.assertEqual(code, 1)
            self.assertEqual(manifest.read_text(encoding="utf-8"), duplicate)

    def test_schema_allows_legacy_manifest_without_autonomy(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.validate_manifest_schema(manifest, task_dir / "task.json"), [])
            errors, warnings, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])
            self.assertTrue(any("schema v1" in warning for warning in warnings))

    def test_migrated_manifest_matches_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            with contextlib.redirect_stdout(io.StringIO()):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 0)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.validate_manifest_schema(manifest, task_dir / "task.json"), [])
            self.assertFalse((task_dir / sdlc.GATE_LOCK).exists())

    def test_missing_task_schema_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            missing = Path(directory) / "missing.schema.json"
            with unittest.mock.patch.object(sdlc, "TASK_SCHEMA", missing):
                errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("cannot load task schema" in error for error in errors))

    def test_autonomy_defaults_are_conservative_and_machine_checkable(self):
        with tempfile.TemporaryDirectory() as directory:
            low_task = make_task(Path(directory), "low-task")
            sdlc.create_task(Path(directory) / "high-task", "high-task", "High task", "owner", "high")
            low = json.loads((low_task / "task.json").read_text(encoding="utf-8"))["autonomy"]
            high = json.loads((Path(directory) / "high-task" / "task.json").read_text(encoding="utf-8"))["autonomy"]
            self.assertEqual(low["level"], "approve")
            self.assertEqual(high["level"], "suggest")
            self.assertEqual(low["network_access"], "disabled")
            self.assertEqual(low["filesystem_scope"], ["task workspace"])
            self.assertIn("## Kill switch and recovery", (low_task / "autonomy-plan.md").read_text())

    def test_high_risk_release_requires_human_approval_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = Path(directory) / "high-task"
            sdlc.create_task(task_dir, "high-task", "High task", "owner", "high")
            close_all_gates(task_dir)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("high-risk release decision requires human autonomy approval evidence" in error for error in errors))

            def approve(data):
                data["autonomy"]["human_approver"] = "review-owner"
                data["autonomy"]["approval_evidence"] = "approval record: R-123"

            update_manifest(task_dir, approve)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])

    def test_high_risk_release_waiver_also_requires_human_approval_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = Path(directory) / "high-task"
            sdlc.create_task(task_dir, "high-task", "High task", "owner", "high")
            close_all_gates(task_dir)

            def waive_release(data):
                data["gates"]["release"] = {
                    "status": "waived",
                    "owner": "owner",
                    "evidence": "release-checklist.md: deployment not in scope",
                    "reason": "No deployment in this task",
                }

            update_manifest(task_dir, waive_release)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("high-risk release decision requires human autonomy approval evidence" in error for error in errors))

    def test_autonomous_level_requires_explicit_approval_even_for_low_risk(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["autonomy"]["level"] = "autonomous"

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("requires human approval evidence" in error for error in errors))

    def test_network_allowlist_required_when_network_enabled(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["autonomy"]["network_access"] = "allowlisted"

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("network allowlist is required" in error for error in errors))

    def test_migrate_v1_adds_conservative_autonomy_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 0)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(manifest["schema_version"], sdlc.SCHEMA_VERSION)
            self.assertEqual(manifest["autonomy"]["level"], "approve")
            self.assertTrue((task_dir / "autonomy-plan.md").is_file())
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])

    def test_pass_gate_requires_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"].update({"status": "pass", "owner": "owner"})

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("evidence is empty" in error for error in errors))

    def test_pass_gate_rejects_null_owner_and_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"] = {"status": "pass", "owner": None, "evidence": None}

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("owner is empty" in error for error in errors))
            self.assertTrue(any("evidence is empty" in error for error in errors))

    def test_pass_gate_evidence_must_reference_expected_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"].update(
                    {"status": "pass", "owner": "owner", "evidence": "looks good"}
                )

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("should reference one of" in error for error in errors))

    def test_release_gate_requires_prior_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["release"].update(
                    {"status": "pass", "owner": "owner", "evidence": "release-checklist.md"}
                )

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("release gate is pass but intake gate" in error for error in errors))

    def test_gate_report_handles_malformed_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["intake"] = "pass"

            update_manifest(task_dir, mutate)
            manifest = sdlc.load_manifest(task_dir)
            self.assertEqual(sdlc.gate_report(manifest)["intake"], "invalid")

    def test_unhashable_fields_are_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["risk_level"] = []
                data["stage"] = {}
                data["gates"]["intake"]["status"] = []

            update_manifest(task_dir, mutate)
            errors, _, manifest = sdlc.validate_task(task_dir)
            self.assertTrue(any("risk_level" in error for error in errors))
            self.assertTrue(any("unknown stage" in error for error in errors))
            self.assertTrue(any("invalid status" in error for error in errors))
            self.assertEqual(sdlc.gate_report(manifest)["intake"], "invalid")

    def test_malformed_release_status_is_reported_as_validation_error(self):
        for status in ([], {}):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                task_dir = make_task(Path(directory))
                update_manifest(task_dir, lambda data, status=status: data["gates"]["release"].update(status=status))

                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 1)
                payload = json.loads(output.getvalue())
                self.assertFalse(payload["ready"])
                self.assertEqual(payload["gates"]["release"], "invalid")
                self.assertTrue(any("gate release has invalid status" in error for error in payload["errors"]))

    def test_malformed_prior_status_is_reported_when_release_passes(self):
        for status in ([], {}):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                task_dir = make_task(Path(directory))
                close_all_gates(task_dir)
                update_manifest(task_dir, lambda data, status=status: data["gates"]["intake"].update(status=status))

                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(sdlc.main(["check", str(task_dir), "--json"]), 1)
                payload, = json.loads(output.getvalue())
                self.assertFalse(payload["ready"])
                self.assertIn("intake", payload["open_gates"])
                self.assertTrue(any("gate intake has invalid status" in error for error in payload["errors"]))
                self.assertTrue(any("release gate is pass but intake gate" in error for error in payload["errors"]))

    def test_evidence_hint_rejects_negated_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"]["review"].update(
                    {"status": "pass", "owner": "owner", "evidence": "no review performed"}
                )

            update_manifest(task_dir, mutate)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("should reference one of" in error for error in errors))

    def test_status_returns_3_for_open_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["status", str(task_dir)])
            self.assertEqual(code, 3)

    def test_learn_creates_learning_record(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(task_dir)])
            self.assertEqual(code, 0)
            record = task_dir / "learning-record.md"
            self.assertTrue(record.is_file())
            text = record.read_text(encoding="utf-8")
            self.assertIn("## Trigger", text)
            self.assertIn("## Evidence", text)

    def test_learn_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 0)
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 1)

    def test_learn_force_replaces_existing_record(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 0)
            record = task_dir / "learning-record.md"
            record.write_text(record.read_text(encoding="utf-8") + "\nOLD\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir), "--force"]), 0)
            self.assertNotIn("OLD", record.read_text(encoding="utf-8"))

    def test_learn_rejects_invalid_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def mutate(data):
                data["gates"] = {}

            update_manifest(task_dir, mutate)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(task_dir)])
            self.assertEqual(code, 1)
            self.assertFalse((task_dir / "learning-record.md").exists())

    def test_learn_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = make_task(root, "source")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(source)]), 0)
            target = source / "learning-record.md"
            before = target.read_text(encoding="utf-8")
            task_dir = make_task(root, "target")
            (task_dir / "learning-record.md").symlink_to(target)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(task_dir), "--force"])
            self.assertEqual(code, 1)
            self.assertEqual(target.read_text(encoding="utf-8"), before)

    def test_learn_missing_path_returns_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["learn", str(Path(directory) / "missing")])
            self.assertEqual(code, 1)

    def test_generated_learning_record_is_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(sdlc.main(["learn", str(task_dir)]), 0)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertEqual(errors, [])

    def test_unreplaced_placeholders_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "task-brief.md").write_text(
                sdlc.render_template("task-brief.md", {}),
                encoding="utf-8",
            )
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("unreplaced placeholder" in error for error in errors))

    def test_optional_task_brief_headings_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            text = sdlc.render_template(
                "task-brief.md",
                {
                    "id": "demo",
                    "title": "Demo",
                    "owner": "owner",
                    "risk": "low",
                    "date": "2026-11-30",
                },
            ).replace("## Context", "## Background")
            (task_dir / "task-brief.md").write_text(text, encoding="utf-8")
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("missing heading ## Context" in error for error in errors))

    def test_optional_learning_record_headings_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                sdlc.main(["learn", str(task_dir)])
            record = task_dir / "learning-record.md"
            record.write_text(
                record.read_text(encoding="utf-8").replace("## Evidence", "## Proof"),
                encoding="utf-8",
            )
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("missing heading ## Evidence" in error for error in errors))

    def test_json_with_missing_root_is_empty_list(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", "--all", "--root", str(missing), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout.getvalue()), [])

    def test_heading_inside_fence_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            design = task_dir / "design.md"
            text = design.read_text(encoding="utf-8").replace("## Rollback", "## Undo")
            design.write_text(text + "\n```text\n## Rollback\n```\n", encoding="utf-8")
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("missing heading ## Rollback" in error for error in errors))

    def test_check_cli_fails_with_open_gates_and_json_is_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", str(task_dir), "--json"])
            self.assertEqual(code, 1)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload[0]["open_gates"][0], "intake")
            self.assertFalse(payload[0]["ready"])

    def test_check_cli_passes_when_all_gates_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            close_all_gates(task_dir)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", str(task_dir)])
            self.assertEqual(code, 0)
            self.assertIn("SDLC check passed", stdout.getvalue())

    def test_check_all_fails_on_empty_root(self):
        with tempfile.TemporaryDirectory() as directory:
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", "--all", "--root", directory])
            self.assertEqual(code, 1)
            self.assertIn("No task workspaces", stdout.getvalue())

    def test_template_placeholder_is_not_resubstituted(self):
        text = sdlc.render_template(
            "task-contract.md",
            {
                "id": "demo",
                "title": "{{date}}",
                "owner": "owner",
                "risk": "low",
                "date": "2026-11-30",
            },
        )
        self.assertIn("# Task contract: {{date}}", text)

    def test_create_refuses_non_empty_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "demo"
            output.mkdir()
            (output / "existing.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                sdlc.create_task(output, "demo", "Demo", "owner")
            self.assertEqual((output / "existing.txt").read_text(encoding="utf-8"), "x")
            self.assertEqual(list(output.iterdir()), [output / "existing.txt"])

    def test_create_refuses_symlink_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = root / "real"
            real.mkdir()
            link = root / "link"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaises(ValueError):
                sdlc.create_task(link, "demo", "Demo", "owner")

    def test_symlink_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            target = task_dir / "task-contract.md"
            design = task_dir / "design.md"
            design.unlink()
            design.symlink_to(target)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("symlink not allowed" in error for error in errors))

    def test_symlink_task_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = make_task(root, "real")
            link = root / "link"
            link.symlink_to(real, target_is_directory=True)
            errors, _, _ = sdlc.validate_task(link)
            self.assertTrue(any("symlink not allowed" in error for error in errors))

    def test_symlink_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            manifest = task_dir / "task.json"
            real = task_dir / "task.json.real"
            manifest.rename(real)
            manifest.symlink_to(real)
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("symlink not allowed" in error for error in errors))

    def test_invalid_task_id_is_rejected(self):
        with self.assertRaises(ValueError):
            sdlc.create_task(Path("/tmp/does-not-matter"), "Bad ID", "Demo", "owner")

    def test_installed_detection(self):
        self.assertIsInstance(sdlc.INSTALLED, bool)
        self.assertEqual(sdlc.CHECK_COMMAND, "sdlc check" if sdlc.INSTALLED else "python3 -m sdlc check")
        if not sdlc.INSTALLED:
            self.assertIsNotNone(sdlc.ROOT)  # a checkout has the pyproject marker
            self.assertTrue((sdlc.ROOT / "pyproject.toml").is_file())  # pyright: ignore

    def test_version_and_help_exit_zero(self):
        for argv in (["--version"], ["--help"]):
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    sdlc.main(argv)
            self.assertEqual(caught.exception.code, 0)
            self.assertTrue(stdout.getvalue().strip())
        version_stdout = io.StringIO()
        with contextlib.redirect_stdout(version_stdout), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                sdlc.main(["--version"])
        self.assertIn(sdlc.__version__, version_stdout.getvalue())
        help_stdout = io.StringIO()
        with contextlib.redirect_stdout(help_stdout), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                sdlc.main(["--help"])
        self.assertIn("init", help_stdout.getvalue())

    def test_init_json_creates_workspace_and_reports_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "init-task"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(
                    [
                        "init",
                        "init-task",
                        "--title",
                        "Init task",
                        "--owner",
                        "owner",
                        "--output",
                        str(output),
                        "--json",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["path"], str(output))
            self.assertEqual(payload["schema_version"], sdlc.SCHEMA_VERSION)
            self.assertTrue(payload["files"])
            self.assertTrue((output / "task.json").is_file())
            for item in payload["files"]:
                self.assertTrue(Path(item).exists(), item)

    def test_init_check_hint_preserves_posix_path_argument(self):
        if sys.platform == "win32":
            self.skipTest("POSIX command hint")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            for mode in ("text", "json"):
                with self.subTest(mode=mode):
                    relative_output = Path("team's backlog") / mode
                    output = root / relative_output
                    args = ["init", mode, "--title", "Test", "--owner", "owner", "--output", str(output)]
                    if mode == "json":
                        args.append("--json")
                    stdout = io.StringIO()
                    with unittest.mock.patch.object(sdlc, "ROOT", root), unittest.mock.patch.object(Path, "cwd", return_value=root), contextlib.redirect_stdout(stdout):
                        self.assertEqual(sdlc.main(args), 0)
                    if mode == "json":
                        command = json.loads(stdout.getvalue())["next"][1]
                        expected_path = str(output)
                    else:
                        command = stdout.getvalue().split("Check: ", 1)[1].strip()
                        expected_path = str(relative_output)
                    try:
                        arguments = shlex.split(command)
                    except ValueError as error:
                        self.fail(f"Invalid shell command hint: {error}")
                    prefix = [f"PYTHONPATH={root / 'src'}"] if mode == "json" and not sdlc.INSTALLED else []
                    self.assertEqual(arguments, [*prefix, *shlex.split(sdlc.CHECK_COMMAND), expected_path])

    def test_source_init_hint_from_other_directory(self):
        if sys.platform == "win32" or sdlc.INSTALLED or sdlc.ROOT is None:
            self.skipTest("source POSIX command hint")
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(sdlc.ROOT / "src")
            env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
            base = [sys.executable, "-m", "sdlc", "init", "demo", "--title", "Demo", "--owner", "owner"]
            created = subprocess.run(base + ["--output=-task", "--json"], cwd=directory, env=env,
                                     text=True, capture_output=True, check=True)
            payload = json.loads(created.stdout)
            self.assertEqual(payload["path"], "-task")
            run_env = env.copy()
            run_env.pop("PYTHONPATH", None)
            result = subprocess.run(payload["next"][1], cwd=directory, env=run_env, shell=True,
                                    text=True, capture_output=True, check=False)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("pending", result.stdout)
            text_result = subprocess.run(base + ["--output=another task"], cwd=directory, env=env,
                                         text=True, capture_output=True, check=True)
            self.assertNotIn(directory, text_result.stdout)
            self.assertIn("manually", text_result.stdout)

    def test_source_json_hint_from_root_without_installed_package(self):
        if sys.platform == "win32" or sdlc.INSTALLED or sdlc.ROOT is None:
            self.skipTest("source POSIX command hint")
        with tempfile.TemporaryDirectory() as directory:
            venv = Path(directory) / "venv"
            subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
            env = os.environ.copy()
            env["PATH"] = str(venv / "bin") + os.pathsep + env.get("PATH", "")
            env["PYTHONPATH"] = str(sdlc.ROOT / "src")
            workspace = Path(directory) / "probe"
            result = subprocess.run(["python3", "-m", "sdlc", "init", "probe", "--title", "Probe",
                                     "--owner", "owner", "--output", str(workspace), "--json"],
                                    cwd=sdlc.ROOT, env=env, text=True, capture_output=True, check=True)
            hint = json.loads(result.stdout)["next"][1]
            env.pop("PYTHONPATH")
            checked = subprocess.run(hint, cwd=sdlc.ROOT, env=env, shell=True,
                                     text=True, capture_output=True, check=False)
            self.assertEqual(checked.returncode, 1, checked.stderr)
            self.assertIn("pending", checked.stdout)
            self.assertNotIn("No module named", checked.stderr)

            from sdlc.mcp.tools import call_tool

            with tempfile.TemporaryDirectory(dir=sdlc.ROOT) as project_dir:
                with unittest.mock.patch.object(Path, "cwd", return_value=sdlc.ROOT):
                    created = call_tool("sdlc_task_create", {"work_dir": project_dir, "id": "mcp-probe",
                                                            "title": "Probe", "owner": "owner", "risk": "low"})
                checked = subprocess.run(created["data"]["next"][1], cwd=sdlc.ROOT, env=env, shell=True,
                                         text=True, capture_output=True, check=False)
                self.assertEqual(checked.returncode, 1, checked.stderr)
                self.assertIn("pending", checked.stdout)

    def test_check_hint_windows_keeps_unquoted_path(self):
        with unittest.mock.patch("sdlc.core.check.os.name", "nt"):
            self.assertTrue(sdlc.check_command_hint("-task with spaces").endswith(" -- -task with spaces"))

    def test_source_hint_quotes_checkout_and_workspace_metacharacters(self):
        if sys.platform == "win32" or sdlc.INSTALLED or sdlc.ROOT is None:
            self.skipTest("source POSIX command hint")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkout = root / "source's copy $(touch source-marker)"
            checkout.mkdir()
            shutil.copytree(sdlc.ROOT / "src" / "sdlc", checkout / "src" / "sdlc")
            shutil.copytree(sdlc.ROOT / "docs" / "sdlc", checkout / "docs" / "sdlc")
            shutil.copyfile(sdlc.ROOT / "pyproject.toml", checkout / "pyproject.toml")
            caller = root / "caller"
            caller.mkdir()
            env = os.environ.copy()
            env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
            env["PYTHONPATH"] = str(checkout / "src")
            workspace = "-team's $(touch task-marker) task"
            command = [sys.executable, "-m", "sdlc", "init", "demo", "--title", "Demo", "--owner", "owner"]
            result = subprocess.run(command + ["--output=" + workspace, "--json"], cwd=caller, env=env,
                                    text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            env.pop("PYTHONPATH")
            checked = subprocess.run(payload["next"][1], cwd=caller, env=env, shell=True,
                                     text=True, capture_output=True, check=False)
            self.assertEqual(checked.returncode, 1, checked.stderr)
            self.assertIn("pending", checked.stdout)
            self.assertEqual(payload["path"], workspace)
            self.assertFalse((caller / "source-marker").exists())
            self.assertFalse((caller / "task-marker").exists())

    def test_new_alias_still_creates_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "alias-task"
            with contextlib.redirect_stdout(io.StringIO()):
                code = sdlc.main(
                    [
                        "new",
                        "alias-task",
                        "--title",
                        "Alias task",
                        "--owner",
                        "owner",
                        "--output",
                        str(output),
                    ]
                )
            self.assertEqual(code, 0)
            self.assertTrue((output / "task.json").is_file())

    def test_init_without_output_writes_to_current_project(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            previous = Path.cwd()
            os.chdir(project)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code = sdlc.main(["init", "cwd-task", "--title", "Cwd", "--owner", "owner"])
            finally:
                os.chdir(previous)
            self.assertEqual(code, 0)
            self.assertTrue((project / "work" / "cwd-task" / "task.json").is_file())
            self.assertFalse((sdlc.ROOT / "work" / "cwd-task").exists())  # pyright: ignore

    def test_status_json_matches_check_json_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            check_stdout = io.StringIO()
            with contextlib.redirect_stdout(check_stdout):
                check_code = sdlc.main(["check", str(task_dir), "--json"])
            status_stdout = io.StringIO()
            with contextlib.redirect_stdout(status_stdout):
                status_code = sdlc.main(["status", str(task_dir), "--json"])
            self.assertEqual(check_code, 1)
            self.assertEqual(status_code, 3)
            check_payload = json.loads(check_stdout.getvalue())[0]
            status_payload = json.loads(status_stdout.getvalue())
            self.assertEqual(set(status_payload), set(check_payload))
            self.assertEqual(status_payload["path"], check_payload["path"])

    def test_text_reports_point_to_the_next_gate_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            close_all_gates(task_dir)

            def reopen_gates(data):
                for gate in ("verification", "review", "release"):
                    data["gates"][gate]["status"] = "pending"

            update_manifest(task_dir, reopen_gates)
            for command, expected_code in (("status", 3), ("check", 1)):
                with self.subTest(command=command):
                    stdout = io.StringIO()
                    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                        self.assertEqual(sdlc.main([command, str(task_dir)]), expected_code)
                    self.assertIn(
                        f"Next gate: verification\nSee: {sdlc.display(task_dir / 'eval-plan.md')}\n",
                        stdout.getvalue(),
                    )

    def test_status_exit_codes_are_stable(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 3)
            close_all_gates(task_dir)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 0)

            def break_manifest(data):
                data["id"] = "different"

            update_manifest(task_dir, break_manifest)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sdlc.main(["status", str(task_dir), "--json"]), 1)

    def test_learn_json_reports_created_record(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(["learn", str(task_dir), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertTrue(payload["created"])
            self.assertTrue(Path(payload["path"]).is_file())

    def test_migrate_json_reports_schema_version(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "autonomy-plan.md").unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(["migrate", str(task_dir), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertTrue(payload["migrated"])
            self.assertEqual(payload["schema_version"], sdlc.SCHEMA_VERSION)

    def test_demo_example_is_valid_and_complete(self):
        example = Path(__file__).resolve().parents[1] / "examples" / "sdlc-demo"
        if not example.exists():
            self.skipTest("demo example is not created yet")
        errors, _warnings, manifest = sdlc.validate_task(example)
        self.assertEqual(errors, [])
        self.assertIsNotNone(manifest)
        self.assertEqual(sdlc.next_gate(sdlc.gate_report(manifest)), None)
        self.assertTrue(all(status in {"pass", "waived"} for status in sdlc.gate_report(manifest).values()))


class SchemaEngineTests(unittest.TestCase):
    def test_keyword_constraints_cover_all_value_kinds(self):
        schema = {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "tags": {"type": "array", "uniqueItems": True, "items": {"type": "string"}},
                "nested": {"type": "array", "uniqueItems": True, "items": {}},
                "code": {"type": "string", "maxLength": 3},
                "count": {"type": "number", "maximum": 5},
                "flag": {"type": "boolean"},
                "nothing": {"type": "null"},
                "choice": {"enum": ["a", True]},
                "flexible": {"type": ["string", "null"]},
            },
        }
        manifest = {
            "tags": ["a", "a", True, 1],
            "nested": [{"ok": True}, {"ok": 1}],
            "code": "abcd",
            "count": 6,
            "flag": "yes",
            "nothing": 0,
            "choice": False,
            "flexible": 3,
            "extra": 1,
        }
        errors = sdlc.validate_manifest_schema(manifest, Path("task.json"), schema)
        expected = [
            "$.tags[1] must be unique",
            "$.code must have at most 3 character(s)",
            "$.count must be <= 5",
            "$.flag must be boolean",
            "$.nothing must be null",
            "$.choice must be one of",
            "$.flexible must be",
            "$.extra is not an allowed property",
        ]
        for message in expected:
            self.assertTrue(any(message in error for error in errors), message)
        self.assertFalse(any("$.tags[3] must be unique" in error for error in errors))
        self.assertFalse(any("$.nested[1] must be unique" in error for error in errors))

    def test_references_resolve_escaped_pointer_segments(self):
        schema = {
            "$defs": {
                "value": {"type": "string", "minLength": 2},
                "a/b": {"type": "integer"},
            },
            "type": "object",
            "properties": {
                "name": {"$ref": "#/$defs/value"},
                "nested": {"$ref": "#/$defs/a~1b"},
            },
        }
        path = Path("task.json")
        self.assertEqual(
            sdlc.validate_manifest_schema({"name": "ok", "nested": 2}, path, schema), []
        )
        errors = sdlc.validate_manifest_schema({"name": "x", "nested": "no"}, path, schema)
        self.assertTrue(any("$.name must have at least 2 character(s)" in error for error in errors))
        self.assertTrue(any("$.nested must be integer" in error for error in errors))

    def test_invalid_references_are_reported_not_raised(self):
        path = Path("task.json")
        cases = [
            ({"$ref": "other.schema.json#/value"}, "unsupported schema reference"),
            ({"$ref": "#/$defs/missing"}, "unresolved schema reference"),
            ({"$defs": {"scalar": "text"}, "$ref": "#/$defs/scalar"}, "is not an object"),
        ]
        for schema, message in cases:
            with self.subTest(message=message):
                errors = sdlc.validate_manifest_schema({}, path, schema)
                self.assertTrue(any(message in error for error in errors), errors)

    def test_additional_property_schemas_apply_to_unknown_keys(self):
        schema = {"type": "object", "properties": [], "additionalProperties": {"type": "string"}}
        errors = sdlc.validate_manifest_schema(
            {"ok": "text", "extra": 1}, Path("task.json"), schema
        )
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("$.extra must be string", errors[0])

    def test_task_schema_rejects_symlinks_and_non_objects(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valid = root / "task.schema.json"
            valid.write_text('{"type": "object"}', encoding="utf-8")
            link = root / "linked.schema.json"
            link.symlink_to(valid)
            with self.assertRaises(ValueError):
                sdlc.load_task_schema(link)
            non_object = root / "array.schema.json"
            non_object.write_text("[]", encoding="utf-8")
            with self.assertRaises(TypeError):
                sdlc.load_task_schema(non_object)
            self.assertEqual(sdlc.load_task_schema(valid), {"type": "object"})

    def test_validate_task_reports_symlinked_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task_dir = make_task(root)
            valid = root / "task.schema.json"
            valid.write_text('{"type": "object"}', encoding="utf-8")
            link = root / "linked.schema.json"
            link.symlink_to(valid)
            with unittest.mock.patch.object(sdlc, "TASK_SCHEMA", link):
                errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("task schema must not be a symlink" in error for error in errors))

    def test_validate_task_reports_non_object_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "task.json").write_text("[]", encoding="utf-8")
            errors, _, manifest = sdlc.validate_task(task_dir)
            self.assertIsNone(manifest)
            self.assertTrue(any("invalid task.json: task.json must contain an object" in error for error in errors))

    def test_task_validation_reports_semantic_rule_failures(self):
        def set_autonomy(**changes):
            def mutate(data):
                data["autonomy"].update(changes)
            return mutate

        def set_gates(value):
            def mutate(data):
                data["gates"] = value
            return mutate

        cases = {
            "schema version": (lambda data: data.__setitem__("schema_version", 3), "unsupported schema_version"),
            "title": (lambda data: data.__setitem__("title", ""), "title must be a non-empty string"),
            "id pattern": (
                lambda data: data.__setitem__("id", "Bad_ID"),
                "does not match ^[a-z0-9][a-z0-9-]{0,63}$",
            ),
            "autonomy object": (
                lambda data: data.__setitem__("autonomy", "approve"),
                "autonomy must be an object",
            ),
            "autonomy owner": (set_autonomy(owner=""), "autonomy.owner must be a non-empty string"),
            "max steps": (set_autonomy(max_steps=0), "autonomy.max_steps must be a positive integer"),
            "max retries": (
                set_autonomy(max_retries=-1),
                "autonomy.max_retries must be a non-negative integer",
            ),
            "quorum": (set_autonomy(quorum=0), "autonomy.quorum must be a positive integer"),
            "network access": (
                set_autonomy(network_access="enabled"),
                "autonomy.network_access must be disabled, allowlisted, or required",
            ),
            "filesystem scope": (
                set_autonomy(filesystem_scope="docs"),
                "autonomy.filesystem_scope must be a non-empty string list",
            ),
            "approval points": (
                set_autonomy(approval_points=[]),
                "autonomy.approval_points must be a non-empty string list",
            ),
            "kill switch": (set_autonomy(kill_switch=""), "autonomy.kill_switch must be documented"),
            "network allowlist": (
                set_autonomy(network_allowlist="example.invalid"),
                "autonomy.network_allowlist must be a string list",
            ),
            "gates object": (set_gates([]), "gates must be an object"),
            "waived reason": (
                lambda data: data["gates"].__setitem__(
                    "intake",
                    {
                        "status": "waived",
                        "owner": "owner",
                        "evidence": "task-contract.md: criteria",
                        "reason": "",
                    },
                ),
                "gate intake is waived but reason is empty",
            ),
        }
        for label, (mutate, expected) in cases.items():
            with self.subTest(label):
                with tempfile.TemporaryDirectory() as directory:
                    task_dir = make_task(Path(directory))
                    update_manifest(task_dir, mutate)
                    errors, _, _ = sdlc.validate_task(task_dir)
                    self.assertTrue(any(expected in error for error in errors), errors)

    def test_task_validation_reports_artifact_problems(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            (task_dir / "design.md").unlink()
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("missing design.md" in error for error in errors))

            (task_dir / "design.md").write_bytes(b"\xff\xfe\x00")
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("design.md: unreadable:" in error for error in errors))

            (task_dir / "design.md").write_text("## Decision\n\n{{title}}\n", encoding="utf-8")
            (task_dir / "learning-record.md").write_bytes(b"\xff\xfe\x00")
            errors, _, _ = sdlc.validate_task(task_dir)
            self.assertTrue(any("design.md: unreplaced placeholder" in error for error in errors))
            self.assertTrue(any("learning-record.md: unreadable:" in error for error in errors))

    def test_create_task_rejects_invalid_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cases = [
                (("demo", "Demo", "owner", "critical"), ValueError),
                (("demo", "   ", "owner"), ValueError),
                (("demo", "Demo", " "), ValueError),
            ]
            for args, expected in cases:
                with self.subTest(args=args):
                    with self.assertRaises(expected):
                        sdlc.create_task(root / "unused", *args)
            self.assertFalse((root / "unused").exists())

    def test_render_template_rejects_symlinked_template(self):
        with tempfile.TemporaryDirectory() as directory:
            templates = Path(directory) / "templates"
            templates.mkdir()
            target = templates / "real.md"
            target.write_text("# Real\n", encoding="utf-8")
            (templates / "linked.md").symlink_to(target)
            with unittest.mock.patch.object(sdlc, "TEMPLATE_DIR", templates):
                with self.assertRaises(ValueError):
                    sdlc.render_template("linked.md", {})


class CliErrorPathTests(unittest.TestCase):
    def test_check_without_path_is_a_usage_error(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = sdlc.main(["check"])
        self.assertEqual(code, 2)
        self.assertIn("Provide a task directory or use --all.", stderr.getvalue())

    def test_check_prints_errors_open_gates_and_failure_without_json(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            update_manifest(task_dir, lambda data: data.__setitem__("gates", {}))
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = sdlc.main(["check", str(task_dir)])
            self.assertEqual(code, 1)
            self.assertIn("Task: demo", stdout.getvalue())
            self.assertIn("missing gate intake", stderr.getvalue())
            self.assertIn("Open gates: intake", stderr.getvalue())
            self.assertIn("SDLC check failed: close errors and open gates.", stderr.getvalue())

    def test_check_all_separates_multiple_task_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_task(root, "one")
            make_task(root, "two")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", "--all", "--root", str(root)])
            text = stdout.getvalue()
            self.assertEqual(code, 1)
            self.assertEqual(text.count("Task: "), 2)
            self.assertIn("\n\nTask: two", text)

    def test_init_reports_creation_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = sdlc.main(
                    [
                        "init", "demo", "--title", "Demo", "--owner", "owner",
                        "--output", str(task_dir),
                    ]
                )
            self.assertEqual(code, 1)
            self.assertIn("Cannot create task:", stderr.getvalue())

    def test_migrate_reports_validation_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            update_manifest(task_dir, lambda data: data.__setitem__("gates", {}))
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 1)
            self.assertIn("Cannot migrate task: fix validation errors first.", stderr.getvalue())
            self.assertIn("Error: ", stderr.getvalue())

    def test_migrate_reports_current_schema_without_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            before = (task_dir / "task.json").read_text(encoding="utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 0)
            self.assertIn(f"already uses schema v{sdlc.SCHEMA_VERSION}", stdout.getvalue())
            self.assertEqual((task_dir / "task.json").read_text(encoding="utf-8"), before)

    def test_migrate_reports_release_blocked_for_high_risk_legacy_task(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def legacy(data):
                data["schema_version"] = 1
                data["risk_level"] = "high"
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            close_all_gates(task_dir)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 0)
            self.assertIn("Release remains blocked", stdout.getvalue())

    def test_check_all_json_reports_empty_list_for_root_without_tasks(self):
        with tempfile.TemporaryDirectory() as directory:
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                code = sdlc.main(["check", "--all", "--root", directory, "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout.getvalue()), [])

    def test_migrate_json_reports_already_current_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = sdlc.main(["migrate", str(task_dir), "--json"])
            payload = json.loads(stdout.getvalue())
            self.assertEqual(code, 0)
            self.assertFalse(payload["migrated"])
            self.assertEqual(payload["schema_version"], sdlc.SCHEMA_VERSION)

    def test_learn_write_failure_returns_error(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            stderr = io.StringIO()
            with unittest.mock.patch.object(
                sdlc.tempfile, "NamedTemporaryFile", side_effect=OSError("disk full")
            ):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                    code = sdlc.main(["learn", str(task_dir), "--force"])
            self.assertEqual(code, 1)
            self.assertIn("Cannot write learning record: disk full", stderr.getvalue())
            self.assertFalse((task_dir / "learning-record.md").exists())

    def test_migrate_times_out_without_mutating_manifest_under_foreign_gate_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))
            autonomy = task_dir / "autonomy-plan.md"
            autonomy.unlink()

            def legacy(data):
                data["schema_version"] = 1
                data.pop("autonomy")

            update_manifest(task_dir, legacy)
            manifest = task_dir / "task.json"
            original = manifest.read_bytes()
            lock = task_dir / sdlc.GATE_LOCK
            lock.mkdir()

            stderr = io.StringIO()
            with (
                unittest.mock.patch.object(sdlc.time, "monotonic", side_effect=[0, 10]),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(stderr),
            ):
                code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 1)
            self.assertIn("locked by another process", stderr.getvalue())
            self.assertEqual(manifest.read_bytes(), original)
            self.assertFalse(autonomy.exists())
            self.assertTrue(lock.is_dir())

    def test_migrate_write_failure_preserves_legacy_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task_dir = make_task(Path(directory))

            def legacy(data):
                data["schema_version"] = 1

            update_manifest(task_dir, legacy)
            before = (task_dir / "task.json").read_text(encoding="utf-8")
            stderr = io.StringIO()
            with unittest.mock.patch.object(
                sdlc.tempfile, "NamedTemporaryFile", side_effect=OSError("disk full")
            ):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                    code = sdlc.main(["migrate", str(task_dir)])
            self.assertEqual(code, 1)
            self.assertIn("Cannot migrate task: disk full", stderr.getvalue())
            self.assertEqual((task_dir / "task.json").read_text(encoding="utf-8"), before)
            self.assertFalse((task_dir / sdlc.GATE_LOCK).exists())

    def test_gate_report_handles_invalid_manifest(self):
        self.assertEqual(sdlc.gate_report(None), {})
        self.assertEqual(sdlc.gate_report({"gates": []}), {})


if __name__ == "__main__":
    unittest.main()
