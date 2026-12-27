"""Run the same local task through supported integration surfaces."""

import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def conformance_project():
    """Retain the workspace if an active detached worker cannot be confirmed stopped."""
    directory = tempfile.mkdtemp(prefix="sdlc-conformance-")
    try:
        yield directory
    except TimeoutError as error:
        raise TimeoutError(f"{error}; workspace retained at {directory} for inspection") from error
    except BaseException:
        shutil.rmtree(directory)
        raise
    else:
        shutil.rmtree(directory)


def compare_results(expected: dict, actual: dict) -> list[str]:
    return [key for key in ("contract", "gates", "check", "evidence")
            if key not in expected or key not in actual or expected[key] != actual[key]]


def run_fake_assignment(root: Path, task: Path, run, config: dict, via_mcp: bool = False) -> dict:
    from sdlc import cli

    git = shutil.which("git")
    if not git or os.name != "posix":
        raise FileNotFoundError("fake-app requires Git and POSIX")
    runner = sys.executable if config["runner"] == "@python" else config["runner"]
    if not shutil.which(runner):
        raise FileNotFoundError(f"application executable not found: {runner}")
    def execute(*args):
        git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        return subprocess.run([git, "-C", str(root), "-c", "core.hooksPath=/dev/null", *args],
                              capture_output=True, text=True, check=True, env=git_env).stdout.strip()

    manifest_path = task / "task.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["autonomy"]["max_runtime_minutes"] = 1
    manifest_path.write_text(json.dumps(manifest))
    execute("init", "--quiet")
    (root / ".gitignore").write_text("/work/\n/.sdlc-runtime/\n")
    args = [str(cli.RESOURCE_DIR / "conformance" / "fake_app.py") if arg == "@fixture" else arg
            for arg in config["args"]]
    route = {"version": 1, "roles": {"planner": {"adapter": "command", "model": "fixture",
             "runner": runner, "args": args}}}
    config_path = root / "routes.json"
    config_path.write_text(json.dumps(route))
    execute("add", ".gitignore", "routes.json")
    execute("-c", "user.name=SDLC", "-c", "user.email=sdlc@example.invalid", "commit", "--quiet", "-m", "fixture")
    revision = execute("rev-parse", "HEAD")
    if via_mcp:
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "sdlc_cycle_schedule", "arguments": {"revision": revision}}}
        process = subprocess.run([sys.executable, "-m", "sdlc.mcp.server", "--routes", str(config_path)],
                                 cwd=root, input=json.dumps(message) + "\n", text=True, capture_output=True, check=True,
                                 env={**os.environ, "PYTHONPATH": str(cli.PACKAGE_DIR.parent)})
        response = json.loads(process.stdout)["result"]
        if response.get("isError"):
            raise ValueError(f"MCP scheduling failed: {response}")
        scheduled = response["structuredContent"]["data"]
    else:
        scheduled = run("cycle", "schedule", "--root", root / "work", "--config", config_path, "--revision", revision)
    if scheduled.get("action") != "dispatched" or scheduled.get("adapter") != "command":
        raise ValueError(f"command adapter was not dispatched: {scheduled}")
    deadline = time.monotonic() + 75
    while time.monotonic() < deadline:
        receipts = list((task / ".sdlc-cycle").glob("receipt-*.json"))
        if receipts:
            receipt = json.loads(receipts[0].read_text())
            if receipt.get("exit_code") != 0 or receipt.get("report") != "planner":
                raise ValueError(f"unexpected command adapter receipt: {receipt}")
            return receipt
        time.sleep(0.02)
    raise TimeoutError("command adapter did not produce a receipt")


def run_case(case: str, *, schedule_via_mcp: bool = False, test_command: list[str] | None = None) -> dict:
    from sdlc import cli

    case_path = Path(case) if case.endswith(".json") else cli.RESOURCE_DIR / "conformance" / "cases" / f"{case}.json"
    if not case_path.is_file():
        raise FileNotFoundError(f"no configured conformance case for {case}")
    config = json.loads(case_path.read_text())
    if (not isinstance(config, dict) or config.get("mode") not in {"cli", "mcp", "command"}
            or any(config.get(key) != expected for key, expected in (
                ("create", "shared-task"), ("execute", "shared-check"), ("verify", "gates-and-evidence")))):
        raise ValueError("invalid conformance case")
    mode = config["mode"]
    if mode == "command" and (not isinstance(config.get("runner"), str) or not config["runner"]
                              or not isinstance(config.get("args"), list)
                              or not all(isinstance(arg, str) for arg in config["args"])):
        raise ValueError("invalid command case runner or args")
    if mode == "command" and config["runner"] != "@python" and not shutil.which(config["runner"]):
        raise FileNotFoundError(f"application executable not found: {config['runner']}")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, (str(cli.PACKAGE_DIR.parent),
                                                                       os.environ.get("PYTHONPATH", ""))))}
    with conformance_project() as directory:
        root = Path(directory)
        task = root / "work" / "conformance"
        command = test_command if test_command is not None else [sys.executable, "-c", "assert 2 + 2 == 4"]
        if not command or not all(isinstance(part, str) and part for part in command):
            raise ValueError("invalid test command")
        if mode == "command" and test_command is not None:
            raise ValueError("custom test command is unavailable for application cases")
        receipt = None
        if mode in {"cli", "command"}:
            def run(*args, accepted=(0,), match_exit_field=False):
                result = subprocess.run([sys.executable, "-m", "sdlc", *map(str, args)], cwd=root, env=env,
                                        capture_output=True, text=True, check=False)
                if result.returncode not in accepted:
                    raise ValueError(f"CLI failed: {result.stderr}")
                payload = json.loads(result.stdout)
                if match_exit_field and payload.get("exit_code") != result.returncode:
                    raise ValueError("CLI exit code does not match recorded evidence")
                return payload

            run("init", "conformance", "--title", "Conformance", "--owner", "owner", "--risk", "low",
                "--output", task, "--json")
            if mode == "command":
                receipt = run_fake_assignment(root, task, run, config, via_mcp=schedule_via_mcp)
                task = root / "work" / "app" / "conformance"
                records = list(task.glob("test-evidence-*.json"))
                if not (task / "task.json").is_file() or len(records) != 1:
                    raise ValueError("application did not create the task and one evidence record")
                evidence = {"path": str(records[0])}
            else:
                evidence = run("evidence", "test", "--json", "--label", "smoke", "--revision", "rev", task,
                               "--", *command, accepted=tuple(range(256)), match_exit_field=True)
            checked = run("check", task, "--json", accepted=(1,))[0]
            source = "app-reported" if mode == "command" else "executed"
        else:
            from sdlc.core.evidence import normalize_exit_code

            executed = subprocess.run(command, cwd=root, capture_output=True, check=False)
            exit_code = normalize_exit_code(executed.returncode)
            calls = [
                ("sdlc_task_create", {"work_dir": "work", "id": "conformance", "title": "Conformance",
                                      "owner": "owner", "risk": "low"}),
                ("sdlc_evidence_record", {"task_dir": "work/conformance", "label": "smoke", "revision": "rev",
                                          "command": shlex.join(command), "exit_code": exit_code}),
                ("sdlc_check", {"task_dir": "work/conformance"}),
            ]
            messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize",
                         "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                                    "clientInfo": {"name": "sdlc-conformance", "version": "1"}}},
                        {"jsonrpc": "2.0", "method": "notifications/initialized"}]
            messages += [{"jsonrpc": "2.0", "id": index, "method": "tools/call",
                         "params": {"name": name, "arguments": arguments}}
                        for index, (name, arguments) in enumerate(calls, 1)]
            process = subprocess.run([sys.executable, "-m", "sdlc.mcp.server"], cwd=root, env=env,
                                     input="".join(json.dumps(message) + "\n" for message in messages),
                                     capture_output=True, text=True, check=True)
            responses = [json.loads(line) for line in process.stdout.splitlines()]
            if len(responses) != len(calls) + 1 or any(item.get("result", {}).get("isError") for item in responses):
                raise ValueError(f"MCP case failed: {responses}")
            evidence = responses[2]["result"]["structuredContent"]["data"]
            checked = responses[3]["result"]["structuredContent"]["data"][0]
            source = "caller-reported"
        manifest = json.loads((task / "task.json").read_text())
        record = json.loads(Path(evidence["path"]).read_text())
        if source == "caller-reported":
            recorded_command = shlex.split(record["command"])
        else:
            recorded_command = record.get("command_argv")
        if not isinstance(recorded_command, list) or not all(isinstance(part, str) for part in recorded_command):
            raise ValueError("evidence does not contain a valid test command")
        result = {"contract": manifest, "gates": checked["gates"],
                  "check": {key: checked[key] for key in ("ready", "open_gates", "errors")},
                  "evidence": {key: record[key] for key in ("kind", "label", "revision", "exit_code")}
                  | {"command_argv": recorded_command},
                  "evidence_source": source}
        if receipt is not None:
            result["receipt"] = receipt
        return result


def run_negative(case: str, *, _recovery_via_mcp: bool = True, _compare: bool = True) -> dict:
    """Exercise failures without treating unavailable capabilities as parity."""
    from sdlc import cli

    definition = cli.RESOURCE_DIR / "conformance" / "cases" / f"negative-{case}.json"
    if not definition.is_file():
        raise FileNotFoundError(f"unknown negative case: {case}")
    if json.loads(definition.read_text()).get("case") != case:
        raise ValueError(f"invalid negative case: {case}")
    if case == "resume" and _compare:
        cli_result = run_negative(case, _recovery_via_mcp=False, _compare=False)
        mcp_result = run_negative(case, _recovery_via_mcp=True, _compare=False)
        fields = ("task_id", "gate", "role", "attempt", "harness", "model", "exit_code", "report",
                  "revision_proof", "cost_estimate_source")
        if any(cli_result["receipt"][key] != mcp_result["receipt"][key] for key in fields):
            raise ValueError("recovery receipts differ")
        return mcp_result | {"cli_receipt": cli_result["receipt"], "parity": True}
    if case == "cost":
        result = run_case("fake-app")
        receipt = result["receipt"]
        mcp_receipt = run_case("fake-app", schedule_via_mcp=True)["receipt"]
        if receipt.get("cost_estimate_source") != "not-reported" or mcp_receipt.get("cost_estimate_source") != "not-reported":
            raise ValueError("unexpected cost source")
        return {"receipt": receipt, "mcp_receipt": mcp_receipt, "parity": True}
    if case not in {"error", "permissions", "denial", "resume"}:
        raise ValueError(f"unknown negative case: {case}")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, (str(cli.PACKAGE_DIR.parent),
                                                                       os.environ.get("PYTHONPATH", ""))))}
    with tempfile.TemporaryDirectory(prefix="sdlc-negative-") as directory:
        outer = Path(directory)
        root = outer / "project"
        root.mkdir()
        task = root / "work" / "conformance"

        def cli_call(*args, accepted=(0,)):
            process = subprocess.run([sys.executable, "-m", "sdlc", *map(str, args)], cwd=root, env=env,
                                     capture_output=True, text=True, check=False)
            if process.returncode not in accepted:
                raise ValueError(f"CLI failed: {process.stderr}")
            if not process.stdout:
                raise ValueError("CLI returned no JSON")
            return json.loads(process.stdout)

        def mcp_call(name, arguments, routes_path=None):
            messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}},
                        {"jsonrpc": "2.0", "method": "notifications/initialized"},
                        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                         "params": {"name": name, "arguments": arguments}}]
            server = [sys.executable, "-m", "sdlc.mcp.server"]
            if routes_path is not None:
                server += ["--routes", str(routes_path)]
            process = subprocess.run(server, cwd=root, env=env,
                                     input="".join(json.dumps(message) + "\n" for message in messages),
                                     capture_output=True, text=True, check=True)
            return json.loads(process.stdout.splitlines()[-1])["result"]

        cli_call("init", "conformance", "--title", "Conformance", "--owner", "owner", "--risk", "low",
                 "--output", task, "--json")
        if case == "permissions":
            outside = outer / "outside" / "conformance"
            shutil.copytree(task, outside)
            status = cli_call("status", outside, "--json", accepted=(3,))
            denied = mcp_call("sdlc_status", {"task_dir": str(outside)})
            checks = {}
            for command, tool in (("status", "sdlc_status"), ("check", "sdlc_check")):
                restricted = subprocess.run([sys.executable, "-m", "sdlc", command, str(outside),
                                             "--project-only", "--json"], cwd=root, env=env,
                                            capture_output=True, text=True, check=False)
                mcp_denied = mcp_call(tool, {"task_dir": str(outside)})
                inside = cli_call(command, task, "--project-only", "--json", accepted=(1, 3))
                mcp_inside = mcp_call(tool, {"task_dir": str(task)})
                if (restricted.returncode != 1 or "outside the working directory" not in restricted.stderr
                        or not mcp_denied.get("isError") or mcp_inside.get("isError")):
                    raise ValueError(f"unexpected {command} permission behavior")
                actual = mcp_inside["structuredContent"]["data"]
                if inside != actual:
                    raise ValueError(f"{command} results differ for a permitted task")
                checks[command] = {"outside_denied": True, "inside_matches": True}
            if not status["open_gates"] or not denied.get("isError"):
                raise ValueError("unexpected default outside-path behavior")
            return {"cli": {"allowed": True}, "cli_project_only": {"denied": True},
                    "mcp": {"denied": True}, "restricted_checks": checks, "parity": False}
        if case == "error":
            (task / "task.json").write_text("not json")
            status = cli_call("check", task, "--json", accepted=(1,))[0]
            other = mcp_call("sdlc_check", {"task_dir": str(task)})["structuredContent"]["data"][0]
            if status["errors"] != other["errors"] or not status["errors"]:
                raise ValueError("malformed-task errors differ")
            return {"cli": {"errors": status["errors"]}, "mcp": {"errors": other["errors"]}}
        if case == "denial":
            cli_call("gate", task, "intake", "--status", "fail", "--owner", "owner",
                     "--reason", "criteria not met", "--json")
            status = cli_call("status", task, "--json", accepted=(3,))
            other = mcp_call("sdlc_status", {"task_dir": str(task)})["structuredContent"]["data"]
            decision = status["gate_decisions"]["intake"]
            other_decision = other["gate_decisions"]["intake"]
            if decision.get("status") != "fail" or decision != other_decision:
                raise ValueError("owner denial differs")
            return {"cli": decision, "mcp": other_decision, "recorded_decision": decision, "parity": True}
        if os.name != "posix":
            raise FileNotFoundError("recovery scenario requires POSIX")
        git = shutil.which("git")
        if not git:
            raise FileNotFoundError("recovery scenario requires Git")
        git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

        def git_call(*args):
            return subprocess.run([git, "-C", str(root), "-c", "core.hooksPath=/dev/null", *args],
                                  env=git_env, capture_output=True, text=True, check=True).stdout.strip()

        git_call("init", "--quiet")
        (root / ".gitignore").write_text("/work/\n/.sdlc-runtime/\n")
        routes_path = root / "trusted-routes.json"
        routes_path.write_text(json.dumps({"version": 1, "roles": {"planner": {
            "adapter": "command", "model": "fixture", "runner": sys.executable,
            "args": ["-c", "import json,sys,time; json.load(sys.stdin); time.sleep(30)"]}}}))
        git_call("add", ".gitignore", "trusted-routes.json")
        git_call("-c", "user.name=SDLC", "-c", "user.email=sdlc@example.invalid",
                 "commit", "--quiet", "-m", "fixture")
        revision = git_call("rev-parse", "HEAD")
        item = cli_call("cycle", "next", task, "--revision", revision)
        marker = root / ".sdlc-runtime" / f"cycle-{item['assignment']}.active"
        if _recovery_via_mcp:
            response = mcp_call("sdlc_cycle_schedule", {"revision": revision}, routes_path)
            if response.get("isError"):
                raise ValueError(f"MCP scheduling failed: {response}")
            dispatched = response["structuredContent"]["data"]
        else:
            dispatched = cli_call("cycle", "schedule", "--root", root / "work", "--config", routes_path,
                                  "--revision", revision)
        if dispatched.get("action") != "dispatched":
            raise ValueError(f"fixture was not dispatched: {dispatched}")
        worker_pid = None
        runner_pgid = None
        stopped = set()
        try:
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                state = json.loads(marker.read_text())
                worker_pid, runner_pgid = state["worker_pid"], state["runner_pgid"]
                if runner_pgid is not None:
                    break
                time.sleep(0.02)
            if type(worker_pid) is not int or worker_pid <= 1 or type(runner_pgid) is not int or runner_pgid <= 1:
                raise ValueError("detached worker reported invalid process identities")
            os.killpg(runner_pgid, signal.SIGKILL)
            stopped.add((runner_pgid, True))
            os.kill(worker_pid, signal.SIGKILL)
            stopped.add((worker_pid, False))
        finally:
            for pid, group in ((runner_pgid, True), (worker_pid, False)):
                if type(pid) is int and pid > 1 and (pid, group) not in stopped:
                    try:
                        (os.killpg if group else os.kill)(pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
        deadline = time.monotonic() + 5
        while True:
            if _recovery_via_mcp:
                recovered = mcp_call("sdlc_cycle_recover", {"task_dir": str(task), "revision": revision,
                                      "assignment": item["assignment"], "reason": "Interrupted fixture",
                                      "attempt": 1}, routes_path)
            else:
                process = subprocess.run([sys.executable, "-m", "sdlc", "cycle", "recover", str(task),
                                          "--revision", revision, "--assignment", item["assignment"],
                                          "--reason", "Interrupted fixture"], cwd=root, env=env,
                                         capture_output=True, text=True, check=False)
                recovered = {"isError": process.returncode != 0, "error": process.stderr}
            if not recovered.get("isError") or time.monotonic() >= deadline:
                break
            time.sleep(0.05)
        if recovered.get("isError"):
            raise ValueError(f"recovery failed: {recovered}")
        if _recovery_via_mcp:
            from sdlc.core.shapes import SHAPES

            data = recovered.get("structuredContent", {})
            if (data.get("shape") != "cycle_recover" or set(data.get("data", {})) != set(SHAPES["cycle_recover"])
                    or not isinstance(data["data"]["path"], str)):
                raise ValueError("invalid MCP recovery result shape")
        after = cli_call("cycle", "next", task, "--revision", revision)
        receipt = json.loads((task / after["receipt"]).read_text())
        if after["action"] != "owner" or receipt["exit_code"] != 125:
            raise ValueError("interrupted attempt was replayed or not recorded")
        if _recovery_via_mcp:
            response = mcp_call("sdlc_cycle_schedule", {"revision": revision}, routes_path)
            if response.get("isError"):
                raise ValueError(f"MCP rescheduling failed: {response}")
            redispatch = response["structuredContent"]["data"]
        else:
            redispatch = cli_call("cycle", "schedule", "--root", root / "work", "--config", routes_path,
                                  "--revision", revision)
        if (redispatch.get("action") != "idle" or marker.exists()
                or not any(entry.get("action") == "owner" for entry in redispatch.get("items", []))):
            raise ValueError("interrupted assignment was dispatched again or owner handoff was lost")

        return {"receipt": receipt, "action_after_recovery": after["action"], "mcp": "recovered",
                "redispatch_action": redispatch["action"], "scenario": "interrupted detached dispatch",
                "parity": False}
