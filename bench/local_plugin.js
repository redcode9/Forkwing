// A trial, not part of Forkwing: it lost its test, see docs/tests/local-hardware.md.
// A plugin for local models in OpenCode. Does nothing when the model runs in a cloud.
//
// A small model reads slowly and loses the thread in long instructions. So it gets a
// short guide instead of the general one, short tool texts, a syntax check after every
// edit, no endless repetition and one reminder if it stops without running the tests.
// What a program can find out, the model does not have to: the files and the test command.
import { existsSync, readFileSync, readdirSync } from "node:fs"
import { exec, spawnSync } from "node:child_process"
import { basename, dirname, extname, join } from "node:path"

const guide = ({ test, files }) => `You are a careful programmer. You work in the user's folder with the tools below until the task is done.

1. Read the task, then the files it is about, all in one go. Use grep to find who calls a function before you change it.
2. Change existing files with edit: copy oldString exactly from the file, only the few lines that change. Use write only for new files.
3. Do everything the task or its document says, also the small sentences. Keep everything else as it is.
4. ${test ? `Add a test for the new behaviour to the tests of the project. Then run them with bash: ${test}\n   If they fail, read the error, repair, run them again.` : "This project has no tests. Try the new behaviour once with one short command, odd cases too. Add no test files."}
5. At the end compare each sentence of the task with your code. Then say in two or three short sentences what you did.

Do not ask questions if the files can answer them. Do not repeat a call that failed: change something first. Never commit.

${files}`

const TOOLS = {
  bash: "Run a shell command in the project folder, for example the tests. Use workdir instead of cd.",
  read: "Read a file with line numbers, or list a folder. The number and colon in front of a line are not part of the file.",
  edit: "Replace oldString by newString in a file you have read. oldString must be an exact copy and occur only once, else add a line around it.",
  write: "Create a file with this content, or replace all of it.",
  glob: "Find files by name, for example **/*.py.",
  grep: "Find a regular expression in the project's files.",
  todowrite: "Keep a list of steps. Only useful for tasks with more than five steps.",
  webfetch: "Read a web page.",
  skill: "Load one of the skills listed above, by name.",
}

const SKIP = /(^|\/)(\.[^/]+|node_modules|venv|dist|build|target|vendor|__pycache__)(\/|$)/

function listed(folder) {
  const git = spawnSync("git", ["ls-files", "-co", "--exclude-standard"], { cwd: folder, encoding: "utf8", timeout: 5000, maxBuffer: 1e7 })
  if (git.status === 0) return git.stdout.split("\n").filter((f) => f && !SKIP.test(f))
  const found = [], open = [""]
  while (open.length && found.length < 2000) {
    const at = open.shift()
    let entries = []
    try { entries = readdirSync(join(folder, at), { withFileTypes: true }) } catch {}
    for (const e of entries) {
      const path = join(at, e.name)
      if (!SKIP.test(path)) (e.isDirectory() ? open : found).push(path)
    }
  }
  return found
}

// The usual command for the tests of this project, or nothing if it has no tests.
function testCommand(folder, files) {
  const has = (name) => files.includes(name), text = (name) => { try { return readFileSync(join(folder, name), "utf8") } catch { return "" } }
  if (has("package.json")) {
    let script
    try { script = JSON.parse(text("package.json")).scripts?.test } catch {}
    if (script && !script.includes("no test specified")) return (has("pnpm-lock.yaml") ? "pnpm" : has("yarn.lock") ? "yarn" : "npm") + " test"
  }
  if (/^test:/m.test(text("Makefile"))) return "make test"
  const python = files.filter((f) => /^(test_.*|.*_test)\.py$/.test(basename(f)))
  if (python.length) {
    const own = [".venv/bin/python", "venv/bin/python"].find((f) => existsSync(join(folder, f))) ?? "python3"
    if (spawnSync(own, ["-c", "import pytest"], { cwd: folder, timeout: 10000 }).status === 0) return own + " -m pytest -q"
    const at = dirname(python[0])
    return `${own} -m unittest${at === "." || has(join(at, "__init__.py")) ? "" : " discover -s " + at}`
  }
  if (has("go.mod")) return "go test ./..."
  if (has("Cargo.toml")) return "cargo test"
  if (has("Package.swift")) return "swift test"
  if (has("gradlew")) return "./gradlew test"
  if (has("pom.xml")) return "mvn -q test"
  if (files.some((f) => /\.test\.[cm]?js$/.test(f))) return "node --test"
}

function project(folder) {
  const files = listed(folder)
  let text = "Files of the project: " + files.join(", ")
  if (files.length > 80) {
    const count = {}
    for (const f of files) count[dirname(f)] = (count[dirname(f)] ?? 0) + 1
    text = "Folders of the project, with the number of files: " + Object.entries(count).slice(0, 60).map(([f, n]) => `${f} (${n})`).join(", ")
  }
  return { test: testCommand(folder, files), files: text.slice(0, 4000) }
}

const PRIVATE = /^(localhost|127\.|\[?::1\]?$|0\.0\.0\.0|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|.*\.local$)/

const host = (address) => { try { return new URL(address).hostname } catch { return "" } }

async function json(url, body) {
  try {
    const answer = await fetch(url, { method: body ? "POST" : "GET", body: body && JSON.stringify(body), signal: AbortSignal.timeout(1500) })
    return answer.ok ? await answer.json() : undefined
  } catch { return undefined }
}

// An address on this computer proves little: it may pass everything on to a cloud.
// So one of the known engines has to say that it holds the model itself. Returns its name.
async function isLocal(base, model) {
  if (process.env.FORKWING_LOCAL) return process.env.FORKWING_LOCAL !== "off" && "unknown"
  let url
  try { url = new URL(base) } catch { return false }
  if (!PRIVATE.test(url.hostname)) return false
  const [props, ollama, studio] = await Promise.all([
    json(url.origin + "/props"), json(url.origin + "/api/show", { model }), json(url.origin + "/api/v1/models")])
  if (props?.model_path) return "llama.cpp"
  if (ollama?.details) return !(ollama.remote_host || ollama.remote_model) && "ollama"
  // LM Studio lists only models that are stored on a computer of the user.
  return !!studio?.models?.some((m) => m.key === model || m.loaded_instances?.some((i) => i.id === model)) && "lm studio"
}

function syntax(file) {
  if (!existsSync(file)) return
  const kind = extname(file), text = readFileSync(file, "utf8")
  try {
    if (kind === ".json") JSON.parse(text)
    if (/^\.([cm]?[jt]sx?|html)$/.test(kind) && typeof Bun === "undefined") return // only Bun can check these
    if (/^\.[cm]?[jt]sx?$/.test(kind)) new Bun.Transpiler({ loader: kind.includes("ts") ? (kind.endsWith("x") ? "tsx" : "ts") : "jsx" }).transformSync(text)
    if (kind === ".html") for (const [, attributes, code] of text.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi))
      if (!/\bsrc=|json/i.test(attributes)) new Bun.Transpiler({ loader: "js" }).transformSync(code)
  } catch (error) { return String(error.errors?.[0]?.message ?? error.message).slice(0, 300) }
  if (kind === ".py") {
    const run = spawnSync("python3", ["-c", "import ast,sys\ntry: ast.parse(open(sys.argv[1]).read())\nexcept SyntaxError as e: print(f'line {e.lineno}: {e.msg} (Python {sys.version_info[0]}.{sys.version_info[1]})')", file], { encoding: "utf8", timeout: 5000 })
    return run.stdout?.trim() || undefined
  }
}

// Small models can go round in circles, in their thoughts or in the answer, until the space
// is used up. Found when twelve words come back four times, or most sentences are old ones.
function repeats(text) {
  const words = text.toLowerCase().match(/[\p{L}\p{N}_]+/gu)?.slice(-600) ?? [], groups = {}
  for (let i = 12; i <= words.length; i++) if ((groups["=" + words.slice(i - 12, i).join(" ")] = (groups["=" + words.slice(i - 12, i).join(" ")] ?? 0) + 1) >= 4) return true
  const seen = {}, old = []
  for (const part of text.split(/[\n.?!]+/)) {
    const key = "=" + part.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim()
    if (key.length > 25) old.push((seen[key] = (seen[key] ?? 0) + 1) > 2)
  }
  return old.length >= 30 && old.slice(-30).filter(Boolean).length >= 12
}

const LONGEST = 16000 // characters of thought, about 4000 tokens

// Reads the answer while the model writes it. When it goes round in circles, this stops it
// and asks for the same step again, with its thoughts so far and without more thinking.
const steady = (send, local) => async (url, init) => {
  let body
  try { body = JSON.parse(init.body) } catch {}
  if (!body?.stream || !body.tools?.length || !(await local(body.model))) return send(url, init)
  const stop = new AbortController()
  init.signal?.addEventListener("abort", () => stop.abort(init.signal.reason), { once: true })
  let inner
  const first = await send(url, { ...init, signal: AbortSignal.any([stop.signal, (inner = new AbortController()).signal]) })
  if (!first.ok || !first.body) return first
  const encode = new TextEncoder()
  const start = async (out) => {
    let answer = first
    for (let round = 0; ; round++) {
      const decode = new TextDecoder(), reader = answer.body.getReader()
      let rest = "", thought = "", text = "", calls = false, checked = 0, stuck = false
      while (!stuck) {
        const { done, value } = await reader.read()
        rest += done ? decode.decode() : decode.decode(value, { stream: true })
        const lines = rest.split("\n")
        rest = done ? "" : lines.pop()
        for (const [i, line] of lines.entries()) {
          if (line.startsWith("data: {")) try {
            const delta = JSON.parse(line.slice(6)).choices?.[0]?.delta
            thought += delta?.reasoning_content ?? delta?.reasoning ?? ""
            text += delta?.content ?? ""
            calls ||= !!delta?.tool_calls
          } catch {}
          if (!calls && thought.length + text.length > checked + 1000) {
            checked = thought.length + text.length
            stuck = thought.length > LONGEST || (thought.length > 5000 && !text && repeats(thought)) || (text.length > 3000 && repeats(text))
          }
          // Checked before it is passed on: after the last line of an answer the host ignores a second one.
          if (stuck) break
          out.enqueue(encode.encode(done && i === lines.length - 1 ? line : line + "\n"))
        }
        if (done) break
      }
      if (!stuck) break
      inner.abort()
      if (round) { // it cannot do this step: end the answer, so that the user or a reminder can go on
        out.enqueue(encode.encode('\n\ndata: {"id":"stopped","object":"chat.completion.chunk","created":1,"model":"local","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n'))
        break
      }
      const said = text || thought, note = said.length > 5000 ? said.slice(0, 3000) + "\n[...]\n" + said.slice(5000, 6500) : said
      const again = { ...body, chat_template_kwargs: { ...body.chat_template_kwargs, enable_thinking: false },
        messages: [...body.messages, { role: "user", content: `${MARK}You began to repeat yourself and were stopped. Your notes so far:\n${note}\n\nStop thinking. Take the simplest way that covers every point and make the next tool call now.` }] }
      out.enqueue(encode.encode("\n\n"))
      answer = await send(url, { ...init, body: JSON.stringify(again), signal: AbortSignal.any([stop.signal, (inner = new AbortController()).signal]) })
      if (!answer.ok || !answer.body) throw new Error("The local model did not answer: " + answer.status)
    }
    out.close()
  }
  const headers = new Headers(first.headers)
  headers.delete("content-length")
  return new Response(new ReadableStream({ start: (out) => { start(out).catch((error) => { try { out.error(error) } catch {} }) }, cancel: () => stop.abort() }), { status: first.status, headers })
}

const TEST = /^(?!.*\b(install|add)\b).*\b(pytest|unittest|(npm|pnpm|yarn|bun)( run)? test|node --test|vitest|jest|(go|cargo|swift|dotnet|deno|mix) test|gradlew? test|mvn .*test|rspec|phpunit|make (test|check))\b/s
const RUNS = /(^|[\s;&|/])(python3?|node|bun|deno|go run|cargo run|ruby|php|java|swift|perl|curl|bash|sh)\s|(^|[\s;&|])\.\//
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
  let local = false, facts
  const check = async (provider, model) => {
    const key = provider + "/" + model
    return known[key] ??= await isLocal(urls[provider], model)
  }
  return {
    config: async (config) => {
      for (const [id, p] of Object.entries(config.provider ?? {})) {
        urls[id] = p.options?.baseURL ?? p.api
        if (PRIVATE.test(host(urls[id]))) p.options = { ...p.options, fetch: steady(p.options?.fetch ?? fetch, (model) => check(id, model)) }
      }
      const [provider, ...model] = (config.model ?? "").split("/")
      local = await check(provider, model.join("/"))
      // One engine answers one agent at a time, so a second agent only costs a second start.
      if (local && typeof config.permission !== "string" && !config.permission?.task) config.permission = { ...config.permission, task: "deny" }
    },
    "tool.definition": async ({ toolID }, output) => {
      if (local && TOOLS[toolID]) output.description = TOOLS[toolID]
    },
    "experimental.chat.system.transform": async ({ model }, output) => {
      local = await check(model.providerID, model.id)
      const text = output.system[0] ?? "", end = text.indexOf("You are powered by the model")
      // Other agents and own prompts of the user stay as they are.
      if (local && text.startsWith("You are opencode") && end > 0) output.system[0] = guide(facts ??= project(directory)) + "\n\n" + text.slice(end)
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
        else if (!facts?.test && !state.command && output.metadata?.exit === 0 && RUNS.test(args.command ?? "")) state.untested = false // it tried the change in its own way
      }
      if (tool === "edit" || tool === "write") {
        state.untested = true
        if (!facts?.test && !/\.([cm]?[jt]sx?|py|go|rs|rb|php|java|swift|kt|sh)$/.test(args.filePath)) state.untested = false
        const wrong = syntax(args.filePath)
        if (wrong) output.output += `\nSYNTAX ERROR in this file now: ${wrong}. Repair it first.`
      }
    },
    // The model has finished a text. If it stops here with untested changes, it gets one
    // more message. It repeats only a test command that the model was allowed to run before.
    "experimental.text.complete": async ({ sessionID }) => {
      const state = session(sessionID)
      if (!local || !state.untested || state.waiting || state.reminders > 1) return
      let text = facts?.test ? `You changed files but ran no tests after that. Run ${facts.test} and repair what fails. Then finish.`
        : "You changed code but did not try it. Try it once with one short command. Then finish."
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
Forkwing.helpers = { isLocal, syntax, project, repeats, steady }
