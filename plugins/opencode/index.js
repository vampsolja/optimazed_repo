import { execFile } from "node:child_process";
import { lstat } from "node:fs/promises";
import { resolve, sep } from "node:path";
import { Plugin } from "@opencode/plugin";

const taskID = { type: "string", pattern: "^[a-z0-9][a-z0-9-]{0,63}$" };
const validTaskID = new RegExp(taskID.pattern);
const text = { type: "string", minLength: 1 };
const risk = { type: "string", enum: ["low", "medium", "high"] };

export default Plugin.define({
  id: "ai-sdlc-control-plane",
  async setup(ctx) {
    const directory = ctx.location.directory;
    const configured = ctx.options.executable;
    if (configured !== undefined && (typeof configured !== "string" || !configured.trim())) {
      throw new Error("AI SDLC Control Plane: executable must be a non-empty path.");
    }
    const executable = configured === undefined ? "sdlc" : resolve(directory, configured);

    await ctx.tool.transform((editor) => {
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
            const task = resolve(directory, "work", input.id);
            await ctx.permission.assert({
              sessionID: context.sessionID,
              agent: context.agent,
              source: { type: "tool", messageID: context.messageID, id: context.id },
              action: creating ? "edit" : "read",
              resources: [task, `${task}${sep}**`],
              save: [task],
            });
            const work = await lstat(resolve(directory, "work")).catch((error) => {
              if (error.code !== "ENOENT") throw error;
            });
            if (work?.isSymbolicLink()) return { content: "The project work directory must not be a symlink." };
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
