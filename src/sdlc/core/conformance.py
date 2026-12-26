"""Run the same local task through supported integration surfaces."""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def compare_results(expected: dict, actual: dict) -> list[str]:
    return [key for key in ("contract", "gates", "check", "evidence")
            if key not in expected or key not in actual or expected[key] != actual[key]]


def run_fake_assignment(root: Path, task: Path, run, config: dict) -> dict:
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

    execute("init", "--quiet")
    (root / ".gitignore").write_text("/work/\n/.sdlc-runtime/\n")
    route = {"version": 1, "roles": {"planner": {"adapter": "command", "model": "fixture",
             "runner": runner, "args": config["args"]}}}
    config_path = root / "routes.json"
    config_path.write_text(json.dumps(route))
    execute("add", ".gitignore", "routes.json")
    execute("-c", "user.name=SDLC", "-c", "user.email=sdlc@example.invalid", "commit", "--quiet", "-m", "fixture")
    revision = execute("rev-parse", "HEAD")
    scheduled = run("cycle", "schedule", "--root", root / "work", "--config", config_path, "--revision", revision)
    if scheduled.get("action") != "dispatched" or scheduled.get("adapter") != "command":
        raise ValueError(f"command adapter was not dispatched: {scheduled}")
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        receipts = list((task / ".sdlc-cycle").glob("receipt-*.json"))
        if receipts:
            receipt = json.loads(receipts[0].read_text())
            if receipt.get("exit_code") != 0 or receipt.get("report") != "planner":
                raise ValueError(f"unexpected command adapter receipt: {receipt}")
            return receipt
        time.sleep(0.02)
    raise TimeoutError("command adapter did not produce a receipt")


def run_case(case: str) -> dict:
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
    with tempfile.TemporaryDirectory(prefix="sdlc-conformance-") as directory:
        root = Path(directory)
        task = root / "work" / "conformance"
        command = [sys.executable, "-c", "assert 2 + 2 == 4"]
        receipt = None
        if mode in {"cli", "command"}:
            def run(*args, accepted=(0,)):
                result = subprocess.run([sys.executable, "-m", "sdlc", *map(str, args)], cwd=root, env=env,
                                        capture_output=True, text=True, check=False)
                if result.returncode not in accepted:
                    raise ValueError(f"CLI failed: {result.stderr}")
                return json.loads(result.stdout)

            run("init", "conformance", "--title", "Conformance", "--owner", "owner", "--risk", "low",
                "--output", task, "--json")
            if mode == "command":
                receipt = run_fake_assignment(root, task, run, config)
            evidence = run("evidence", "test", "--json", "--label", "smoke", "--revision", "rev", task,
                           "--", *command)
            checked = run("check", task, "--json", accepted=(1,))[0]
            source = "executed"
        else:
            executed = subprocess.run(command, cwd=root, capture_output=True, check=False)
            calls = [
                ("sdlc_task_create", {"work_dir": "work", "id": "conformance", "title": "Conformance",
                                      "owner": "owner", "risk": "low"}),
                ("sdlc_evidence_record", {"task_dir": "work/conformance", "label": "smoke", "revision": "rev",
                                          "command": shlex.join(command), "exit_code": executed.returncode}),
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
        result = {"contract": manifest, "gates": checked["gates"],
                  "check": {key: checked[key] for key in ("ready", "open_gates", "errors")},
                  "evidence": {key: record[key] for key in ("kind", "label", "revision", "exit_code")},
                  "evidence_source": source}
        if receipt is not None:
            result["receipt"] = receipt
        return result


def run_negative(case: str) -> dict:
    """Exercise failures without treating unavailable capabilities as parity."""
    from sdlc import cli

    definition = cli.RESOURCE_DIR / "conformance" / "cases" / f"negative-{case}.json"
    if not definition.is_file() or json.loads(definition.read_text()).get("case") != case:
        raise ValueError(f"unknown negative case: {case}")
    if case == "cost":
        result = run_case("fake-app")
        receipt = result["receipt"]
        if receipt.get("cost_estimate_source") != "not-reported":
            raise ValueError("unexpected cost source")
        return {"receipt": receipt, "mcp": "unsupported"}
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

        def mcp_call(name, arguments):
            messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}},
                        {"jsonrpc": "2.0", "method": "notifications/initialized"},
                        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                         "params": {"name": name, "arguments": arguments}}]
            process = subprocess.run([sys.executable, "-m", "sdlc.mcp.server"], cwd=root, env=env,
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
            if not status["open_gates"] or not denied.get("isError"):
                raise ValueError("unexpected outside-path behavior")
            return {"cli": {"allowed": True}, "mcp": {"denied": True}, "parity": False}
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
            decision = json.loads((task / "task.json").read_text())["gates"]["intake"]
            if status["gates"]["intake"] != "fail" or status["gates"] != other["gates"]:
                raise ValueError("owner denial differs")
            return {"cli": {"status": status["gates"]["intake"]}, "mcp": {"status": other["gates"]["intake"]},
                    "recorded_decision": decision, "parity": False}
        if os.name != "posix":
            raise FileNotFoundError("recovery scenario requires POSIX")
        item = cli_call("cycle", "next", task, "--revision", "rev")
        marker = root / ".sdlc-runtime" / f"cycle-{item['assignment']}.active"
        marker.parent.mkdir()
        processes = []
        try:
            for _ in range(2):
                processes.append(subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                                                  start_new_session=True))
            marker.write_text(json.dumps({"version": 1, "worker_pid": processes[0].pid,
                                          "runner_pgid": processes[1].pid}))
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=5)
        process = subprocess.run([sys.executable, "-m", "sdlc", "cycle", "recover", str(task),
                                  "--revision", "rev", "--assignment", item["assignment"],
                                  "--reason", "Interrupted fixture"], cwd=root, env=env,
                                 capture_output=True, text=True, check=False)
        if process.returncode != 0:
            raise ValueError(f"recovery failed: {process.stderr}")
        after = cli_call("cycle", "next", task, "--revision", "rev")
        receipt = json.loads((task / after["receipt"]).read_text())
        if after["action"] != "owner" or receipt["exit_code"] != 125:
            raise ValueError("interrupted attempt was replayed or not recorded")
        return {"receipt": receipt, "action_after_recovery": after["action"], "mcp": "unsupported",
                "scenario": "simulated interrupted worker marker"}
