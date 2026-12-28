// Forkwing for local models in OpenCode. Does nothing when the model runs in a cloud.
//
// A small model reads slowly and loses the thread in long instructions. So it gets a
// short guide instead of the general one, short tool texts, a syntax check after every
// edit, no endless repetition and one reminder if it stops without running the tests.
import { existsSync, readFileSync } from "node:fs"
import { exec, spawnSync } from "node:child_process"
import { extname } from "node:path"

const GUIDE = `You are a careful programmer. You work in the user's folder with the tools below until the task is done.

1. Read the task, then every file it names. Use grep to find who calls a function before you change it.
2. Change existing files with edit: copy oldString exactly from the file, only the few lines that change. Use write only for new files.
3. Do everything the task or its document says, also the small sentences. Keep everything else as it is.
4. Add a test for the new behaviour. Then run the tests with bash. If they fail, read the error, repair, run them again.
5. At the end compare each sentence of the task with your code. Then say in two or three short sentences what you did.

Do not ask questions if the files can answer them. Do not repeat a call that failed: change something first. Never commit.`

const TOOLS = {
  bash: "Run a shell command in the project folder, for example the tests. Use workdir instead of cd.",
  read: "Read a file with line numbers, or list a folder. The number and colon in front of a line are not part of the file.",
  edit: "Replace oldString by newString in a file you have read. oldString must be an exact copy and occur only once, else add a line around it.",
  write: "Create a file with this content, or replace all of it.",
  glob: "Find files by name, for example **/*.py.",
  grep: "Find a regular expression in the project's files.",
  task: "Start a second agent. Not useful with a local model: do the work yourself.",
  todowrite: "Keep a list of steps. Only useful for tasks with more than five steps.",
  webfetch: "Read a web page.",
  skill: "Load one of the skills listed above, by name.",
}

const PRIVATE = /^(localhost|127\.|\[?::1\]?$|0\.0\.0\.0|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|.*\.local$)/

async function json(url, body) {
  try {
    const answer = await fetch(url, { method: body ? "POST" : "GET", body: body && JSON.stringify(body), signal: AbortSignal.timeout(1500) })
    return answer.ok ? await answer.json() : undefined
  } catch { return undefined }
}

// An address on this computer proves little: it may pass everything on to a cloud.
// So one of the known engines has to say that it holds the model itself.
async function isLocal(base, model) {
  if (process.env.FORKWING_LOCAL) return process.env.FORKWING_LOCAL !== "off"
  let url
  try { url = new URL(base) } catch { return false }
  if (!PRIVATE.test(url.hostname)) return false
  const [props, ollama, studio] = await Promise.all([
    json(url.origin + "/props"), json(url.origin + "/api/show", { model }), json(url.origin + "/api/v1/models")])
  if (props?.model_path) return true
  if (ollama?.details) return !(ollama.remote_host || ollama.remote_model)
  // LM Studio lists only models that are stored on a computer of the user.
  return !!studio?.models?.some((m) => m.key === model || m.loaded_instances?.some((i) => i.id === model))
}

function syntax(file) {
  if (!existsSync(file)) return
  const kind = extname(file), text = readFileSync(file, "utf8")
  try {
    if (kind === ".json") JSON.parse(text)
    if (/^\.[cm]?[jt]sx?$/.test(kind)) new Bun.Transpiler({ loader: kind.includes("ts") ? (kind.endsWith("x") ? "tsx" : "ts") : "jsx" }).transformSync(text)
    if (kind === ".html") for (const [, attributes, code] of text.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi))
      if (!/\bsrc=|json/i.test(attributes)) new Bun.Transpiler({ loader: "js" }).transformSync(code)
  } catch (error) { return String(error.errors?.[0]?.message ?? error.message).slice(0, 300) }
  if (kind === ".py") {
    const run = spawnSync("python3", ["-c", "import ast,sys\ntry: ast.parse(open(sys.argv[1]).read())\nexcept SyntaxError as e: print(f'line {e.lineno}: {e.msg} (Python {sys.version_info[0]}.{sys.version_info[1]})')", file], { encoding: "utf8", timeout: 5000 })
    return run.stdout?.trim() || undefined
  }
}

const TEST = /\b(pytest|unittest|(npm|pnpm|yarn|bun)( run)? test|node --test|vitest|jest|(go|cargo|swift|dotnet|deno|mix) test|gradlew? test|mvn .*test|rspec|phpunit|make (test|check))\b/
const MARK = "[Forkwing] "

// Keep the start and the end: the first error is often at the top, the count at the end.
function shorten(text, most = 6000) {
  if (text.length <= most) return text
  return `${text.slice(0, 2500)}\n[... ${text.length - 5500} characters left out ...]\n${text.slice(-3000)}`
}

const shell = (command, cwd) => new Promise((done) =>
  exec(command, { cwd, timeout: 60000, maxBuffer: 1e7 }, (error, out, err) => done({ failed: !!error, text: out + err })))

export const Forkwing = async ({ client, directory }) => {
  const urls = {}, known = {}, sessions = {}, kept = new Set()
  const session = (id) => sessions[id] ??= { last: "", same: 0, calls: 0, untested: false, command: undefined, reminders: 0, waiting: undefined }
  let local = false
  const check = async (provider, model) => {
    const key = provider + "/" + model
    return known[key] ??= await isLocal(urls[provider], model)
  }
  return {
    config: async (config) => {
      for (const [id, p] of Object.entries(config.provider ?? {})) urls[id] = p.options?.baseURL ?? p.api
      const [provider, ...model] = (config.model ?? "").split("/")
      local = await check(provider, model.join("/"))
    },
    "tool.definition": async ({ toolID }, output) => {
      if (local && TOOLS[toolID]) output.description = TOOLS[toolID]
    },
    "experimental.chat.system.transform": async ({ model }, output) => {
      local = await check(model.providerID, model.id)
      const text = output.system[0] ?? "", end = text.indexOf("You are powered by the model")
      // Other agents and own prompts of the user stay as they are.
      if (local && text.startsWith("You are opencode") && end > 0) output.system[0] = GUIDE + "\n\n" + text.slice(end)
    },
    "tool.execute.before": async ({ tool, sessionID }, { args }) => {
      const state = session(sessionID), call = tool + JSON.stringify(args)
      state.waiting = undefined // it goes on working, so no reminder is needed
      state.same = call === state.last ? state.same + 1 : 1
      state.last = call
      state.calls++
      if (local && state.same > 2) throw new Error("You made this exact call twice already and the answer stays the same. Do something else: read the file again, or change your code first.")
    },
    "tool.execute.after": async ({ tool, sessionID, args }, output) => {
      if (!local) return
      const state = session(sessionID)
      if (tool === "bash") {
        output.output = shorten(output.output ?? "")
        if (TEST.test(args.command ?? "")) Object.assign(state, { command: { text: args.command, cwd: args.workdir ?? directory }, untested: output.metadata?.exit !== 0 })
      }
      if (tool === "edit" || tool === "write") {
        state.untested = true
        const wrong = syntax(args.filePath)
        if (wrong) output.output += `\nSYNTAX ERROR in this file now: ${wrong}. Repair it first.`
      }
    },
    // The model has finished a text. If it stops here with untested changes, it gets one
    // more message. It repeats only a test command that the model was allowed to run before.
    "experimental.text.complete": async ({ sessionID }) => {
      const state = session(sessionID)
      if (!local || !state.untested || state.waiting || state.reminders > 1) return
      let text = "You changed files but ran no tests after that. Find the test command of this project, run it and repair what fails. Then finish."
      if (state.command) {
        const before = state.calls, run = await shell(state.command.text, state.command.cwd)
        if (state.calls !== before) return // it did not stop after all
        if (!run.failed) { state.untested = false; return }
        text = `The tests still fail. Repair the cause, then finish.\n$ ${state.command.text}\n${shorten(run.text)}`
      }
      state.waiting = MARK + text
      await client.session.promptAsync({ path: { id: sessionID }, body: { noReply: true, parts: [{ type: "text", text: state.waiting }] } }).catch(() => {})
    },
    // Text can also come just before a tool call. Then the reminder was not needed.
    "experimental.chat.messages.transform": async (_, output) => {
      output.messages = output.messages.filter(({ info, parts }) => {
        const text = info.role === "user" && parts.find((p) => p.type === "text" && p.text?.startsWith(MARK))?.text
        if (!text || kept.has(info.id)) return true
        const state = session(info.sessionID)
        if (state.waiting !== text) return false
        state.waiting = undefined
        state.reminders++
        return kept.add(info.id)
      })
    },
  }
}

// OpenCode takes every export for a plugin, so the helpers hang here for the tests.
Forkwing.helpers = { isLocal, syntax }
