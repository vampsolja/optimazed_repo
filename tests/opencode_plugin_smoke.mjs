import assert from "node:assert/strict";
import { access, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import * as module from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";

// Stub only the host registration API. The tools execute the installed CLI.
function resolvePlugin(specifier, context, next) {
  if (specifier === "@opencode/plugin") {
    return { shortCircuit: true, url: "data:text/javascript,export const Plugin = { define: (plugin) => plugin }" };
  }
  return next(specifier, context);
}
if (module.registerHooks) {
  module.registerHooks({ resolve: resolvePlugin });
} else {
  const loader = `export { resolvePlugin as resolve }; ${resolvePlugin}`;
  module.register(`data:text/javascript,${encodeURIComponent(loader)}`);
}
const { default: plugin } = await import("../plugins/opencode/index.js");

const directory = await mkdtemp(join(tmpdir(), "opencode-sdlc-"));
try {
  const tools = new Map();
  const host = {
    location: { directory },
    options: {},
    tool: { transform: (callback) => callback({ add: (tool) => tools.set(tool.name, tool) }) },
    permission: {
      async assert({ action, resources }) {
        if (action === "edit" && resources.includes(join(directory, "work", "denied"))) {
          throw new Error("Permission denied: edit");
        }
      },
    },
  };
  await plugin.setup(host);
  const call = (name, input, sessionID = "smoke") => tools.get(name).execute(input, { sessionID });
  const task = { id: "smoke", title: "Plugin smoke", owner: "ci" };

  const missing = await call("sdlc_status", { id: task.id });
  assert.match(missing.content, /^Task smoke has no task\.json\./);
  const init = await call("sdlc_init", task);
  assert.match(init.content, /^Exit code: 0\nCreated work[/\\]smoke/m);
  const manifest = async (id) => JSON.parse(await readFile(join(directory, "work", id, "task.json"), "utf8"));
  assert.equal((await manifest(task.id)).risk_level, "medium");

  const high = await call("sdlc_init", { ...task, id: "high-risk", risk: "high" });
  assert.match(high.content, /^Exit code: 0\n/);
  const highRiskTask = await manifest("high-risk");
  assert.equal(highRiskTask.risk_level, "high");
  assert.equal(highRiskTask.autonomy.level, "suggest");

  const status = await call("sdlc_status", { id: task.id });
  assert.match(status.content, /^Exit code: 3\n/);
  assert.match(status.content, /^Next gate: intake\nSee: work[/\\]smoke[/\\]task-contract\.md$/m);

  const check = await call("sdlc_check", { id: task.id });
  assert.match(check.content, /^Exit code: 1\n/);
  assert.match(check.content, /^Open gates: intake, design, plan, implementation, verification, review, release$/m);

  const budgetTask = { id: "high-risk" };
  highRiskTask.autonomy.max_tool_calls = 1;
  await writeFile(join(directory, "work", budgetTask.id, "task.json"), JSON.stringify(highRiskTask));
  const budgetStatus = await call("sdlc_status", budgetTask, "budget-sequential");
  assert.match(budgetStatus.content, /^Exit code: 3\n/);
  highRiskTask.autonomy.max_tool_calls = 2;
  await writeFile(join(directory, "work", budgetTask.id, "task.json"), JSON.stringify(highRiskTask));
  await plugin.setup(host);
  const exhausted = await call("sdlc_check", budgetTask, "budget-sequential");
  assert.match(exhausted.content, /^SDLC tool-call budget exhausted \(1\/1\)\./);

  highRiskTask.autonomy.max_tool_calls = 1;
  await writeFile(join(directory, "work", budgetTask.id, "task.json"), JSON.stringify(highRiskTask));
  const secondHost = new Map();
  await plugin.setup({
    ...host,
    tool: { transform: (callback) => callback({ add: (tool) => secondHost.set(tool.name, tool) }) },
  });
  const concurrent = await Promise.all([
    call("sdlc_status", budgetTask, "budget-parallel"),
    secondHost.get("sdlc_status").execute(budgetTask, { sessionID: "budget-parallel" }),
  ]);
  assert.equal(concurrent.filter(({ content }) => content.startsWith("Exit code: 3\n")).length, 1);
  assert.equal(concurrent.filter(({ content }) => content.startsWith("SDLC tool-call budget exhausted")).length, 1);

  await assert.rejects(call("sdlc_init", { ...task, id: "denied" }), /Permission denied: edit/);
  await assert.rejects(access(join(directory, "work", "denied")), { code: "ENOENT" });
  await plugin.setup({ ...host, options: { task: task.id } });
  const outsideTask = await call("sdlc_check", budgetTask, "managed");
  assert.match(outsideTask.content, /only inspect its assigned task/);
  const managedStatus = await call("sdlc_status", { id: task.id }, "managed");
  assert.match(managedStatus.content, /^Exit code: 3\n/);
  console.log("OpenCode plugin smoke passed: init=0, status=3, check=1, scope denied, sequential and concurrent budget enforced.");
} finally {
  await rm(directory, { recursive: true, force: true });
}
