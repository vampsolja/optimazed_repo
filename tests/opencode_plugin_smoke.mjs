import assert from "node:assert/strict";
import { access, mkdtemp, readFile, rm } from "node:fs/promises";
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
  await plugin.setup({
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
  });
  const call = (name, input) => tools.get(name).execute(input, {});
  const task = { id: "smoke", title: "Plugin smoke", owner: "ci" };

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

  await assert.rejects(call("sdlc_init", { ...task, id: "denied" }), /Permission denied: edit/);
  await assert.rejects(access(join(directory, "work", "denied")), { code: "ENOENT" });
  console.log("OpenCode plugin smoke passed: init=0 (medium and high), status=3, check=1, denied task absent.");
} finally {
  await rm(directory, { recursive: true, force: true });
}
