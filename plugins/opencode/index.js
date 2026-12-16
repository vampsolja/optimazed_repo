import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { lstat, mkdir, readdir, readFile } from "node:fs/promises";
import { resolve, sep } from "node:path";
import { Plugin } from "@opencode/plugin";

const taskID = { type: "string", pattern: "^[a-z0-9][a-z0-9-]{0,63}$" };
const validTaskID = new RegExp(taskID.pattern);
const text = { type: "string", minLength: 1 };
const risk = { type: "string", enum: ["low", "medium", "high"] };
const legacyToolCallLimit = 40;

async function readToolCallLimit(task, manifestPath) {
  if (!(await lstat(task)).isDirectory() || !(await lstat(manifestPath)).isFile()) {
    throw new Error("Task directory and task.json must not be symlinks.");
  }
  const manifest = JSON.parse(await readFile(manifestPath, "utf8"));
  if (manifest.schema_version === 1 && manifest.autonomy === undefined) return legacyToolCallLimit;
  const limit = manifest.autonomy?.max_tool_calls;
  if (!Number.isSafeInteger(limit) || limit < 1) {
    throw new Error("autonomy.max_tool_calls must be a positive safe integer.");
  }
  return limit;
}

async function ensureBudgetDirectory(path) {
  try {
    await mkdir(path, { mode: 0o700 });
  } catch (error) {
    if (error.code !== "EEXIST") throw error;
    if (!(await lstat(path)).isDirectory()) throw new Error("Budget state must be a directory without symlinks.");
  }
}

async function reserveToolCall(directory, sessionID, taskID, limit) {
  const root = resolve(directory, ".sdlc-runtime");
  await ensureBudgetDirectory(root);
  const key = createHash("sha256").update(JSON.stringify([sessionID, taskID])).digest("hex");
  const state = resolve(root, key);
  await ensureBudgetDirectory(state);
  await ensureBudgetDirectory(resolve(state, `limit-${limit}`));
  const entries = new Set(await readdir(state));
  for (const entry of entries) {
    if (/^limit-[1-9][0-9]*$/.test(entry)) limit = Math.min(limit, Number(entry.slice(6)));
  }
  // mkdir is exclusive across processes. A slot remains spent if the worker exits before launching the CLI.
  for (let slot = 1; slot <= limit; slot += 1) {
    const name = `call-${slot}`;
    if (entries.has(name)) continue;
    try {
      await mkdir(resolve(state, name), { mode: 0o700 });
      return null;
    } catch (error) {
      if (error.code !== "EEXIST") throw error;
    }
  }
  const used = Math.max(limit, [...entries].filter((entry) => /^call-[1-9][0-9]*$/.test(entry)).length);
  return `SDLC tool-call budget exhausted (${used}/${limit}). CLI was not started.`;
}

export default Plugin.define({
  id: "ai-sdlc-control-plane",
  async setup(ctx) {
    const directory = resolve(ctx.location.directory, ctx.options.project ?? ".");
    const configured = ctx.options.executable;
    if (configured !== undefined && (typeof configured !== "string" || !configured.trim())) {
      throw new Error("AI SDLC Control Plane: executable must be a non-empty path.");
    }
    const executable = configured === undefined ? "sdlc" : resolve(directory, configured);
    const managedWorkspace = ctx.options.workspace_url;

    async function reserve(id, sessionID) {
      if (!sessionID) return "Cannot enforce the SDLC budget without a session ID.";
      const task = resolve(directory, "work", id);
      let limit;
      try {
        limit = await readToolCallLimit(task, resolve(task, "task.json"));
      } catch (error) {
        if (error.code === "ENOENT") return `Task ${id} has no task.json. Use sdlc_init to create a new task.`;
        return `Cannot enforce the SDLC budget: ${error.message}`;
      }
      try {
        return await reserveToolCall(directory, sessionID, id, limit);
      } catch (error) {
        return `Cannot persist the SDLC budget: ${error.message}`;
      }
    }

    await ctx.tool.transform((editor) => {
      if (managedWorkspace) {
        for (const [operation, properties, required, description] of [
          ["edit", { path: text, text: { type: "string" } }, ["path", "text"],
            "Write UTF-8 text to a project-relative file within the approved workspace."],
          ["shell", { command: text, cwd: text }, ["command"],
            "Run a sandboxed Bash command. Use project-relative cwd or omit it to use the first approved directory."],
        ]) {
          editor.add({
            name: `sdlc_${operation}`,
            description,
            input: { type: "object", properties, required, additionalProperties: false },
            async execute(input, context) {
              await ctx.permission.assert({
                sessionID: context.sessionID,
                agent: context.agent,
                source: { type: "tool", messageID: context.messageID, id: context.id },
                action: `sdlc_${operation}`,
                resources: [ctx.options.task],
              });
              const blocked = await reserve(ctx.options.task, context.sessionID);
              if (blocked) return { content: blocked };
              const response = await fetch(managedWorkspace, {
                method: "POST",
                headers: {
                  "Content-Type": "application/json",
                  Authorization: `Bearer ${ctx.options.workspace_token}`,
                },
                body: JSON.stringify({ ...input, operation }),
                signal: context.signal,
              });
              const result = await response.json();
              if (!response.ok) return { content: result.error.message };
              return { content: `Exit code: ${result.exit_code}\n${result.output}` };
            },
          });
        }
      }
      for (const [command, description] of [
        ["init", "Create a task workspace and templates. Risk defaults to medium. Use only when the user requests a new task."],
        ["status", "Show the next open gate and its evidence artifacts."],
        ["check", "Validate task artifacts and check whether all gates are closed."],
      ]) {
        const creating = command === "init";
        const required = creating ? ["id", "title", "owner"] : ["id"];
        const properties = creating ? { id: taskID, title: text, owner: text, risk } : { id: taskID };
        editor.add({
          name: `sdlc_${command}`,
          description,
          input: { type: "object", properties, required, additionalProperties: false },
          async execute(input, context) {
            if (typeof input.id !== "string" || input.id.match(validTaskID)?.[0] !== input.id) {
              return { content: "Invalid task ID. Use lowercase letters, digits and hyphens." };
            }
            if (ctx.options.task !== undefined && (creating || input.id !== ctx.options.task)) {
              return { content: "This managed launch can only inspect its assigned task." };
            }
            const task = resolve(directory, "work", input.id);
            const manifestPath = resolve(task, "task.json");
            await ctx.permission.assert({
              sessionID: context.sessionID,
              agent: context.agent,
              source: { type: "tool", messageID: context.messageID, id: context.id },
              action: managedWorkspace ? `sdlc_${command}` : creating ? "edit" : "read",
              resources: creating ? [task, `${task}${sep}**`] : [task, `${task}${sep}**`, manifestPath],
              save: [task],
            });
            const work = await lstat(resolve(directory, "work")).catch((error) => {
              if (error.code !== "ENOENT") throw error;
            });
            if (work?.isSymbolicLink()) return { content: "The project work directory must not be a symlink." };
            if (!creating) {
              const blocked = await reserve(input.id, context.sessionID);
              if (blocked) return { content: blocked };
            }
            const args = creating
              ? ["init", input.id, `--title=${input.title}`, `--owner=${input.owner}`, "--output", task]
              : [command, task];
            if (creating && input.risk !== undefined) args.push(`--risk=${input.risk}`);
            return new Promise((done, reject) => {
              execFile(executable, args, { cwd: directory, timeout: 15_000, signal: context.signal },
                (error, stdout, stderr) => {
                  if (error?.name === "AbortError") return reject(error);
                  if (error?.code === "ENOENT") {
                    return done({ content: "Cannot find sdlc. Install the wheel and set the plugin executable option to its path." });
                  }
                  const result = error && typeof error.code !== "number" ? error.message : `Exit code: ${error?.code ?? 0}`;
                  done({ content: [result, stdout.trimEnd(), stderr.trimEnd()].filter(Boolean).join("\n") });
                });
            });
          },
        });
      }
    });
  },
});
