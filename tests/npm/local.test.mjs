// The helper for local models, with small servers that act like the engines.
import assert from "node:assert/strict"
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs"
import { createServer } from "node:http"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"
import test from "node:test"
import { Forkwing } from "../../skills/forkwing/local/opencode.js"

const { isLocal, syntax, project, repeats, steady } = Forkwing.helpers

async function engine(t, answer) {
  const server = createServer(async (request, response) => {
    let body = ""
    for await (const part of request) body += part
    const said = await answer(request.url, body && JSON.parse(body), response)
    if (response.writableEnded || response.headersSent) return
    response.writeHead(said ? 200 : 404).end(JSON.stringify(said ?? {}))
  })
  await new Promise((ready) => server.listen(0, "127.0.0.1", ready))
  t.after(() => { server.closeAllConnections(); server.close() })
  return `http://127.0.0.1:${server.address().port}/v1`
}

function folder(t, files) {
  const at = mkdtempSync(join(tmpdir(), "forkwing-local-"))
  t.after(() => rmSync(at, { recursive: true, force: true }))
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(dirname(join(at, name)), { recursive: true })
    writeFileSync(join(at, name), text)
  }
  return at
}

test("only an engine that holds the model itself is local", async (t) => {
  const llama = await engine(t, (url) => url === "/props" && { model_path: "/models/small.gguf" })
  const ollama = await engine(t, (url, body) => url === "/api/show" && { details: {}, ...(body.model.endsWith("cloud") && { remote_host: "https://ollama.com" }) })
  const studio = await engine(t, (url) => url === "/api/v1/models" && { models: [{ key: "small" }] })
  const passes = await engine(t, (url) => url === "/v1/models" && { data: [{ id: "big" }] })
  assert.equal(await isLocal(llama, "small"), "llama.cpp")
  assert.equal(await isLocal(ollama, "small"), "ollama")
  assert.equal(await isLocal(ollama, "big:cloud"), false)
  assert.equal(await isLocal(studio, "small"), "lm studio")
  assert.equal(await isLocal(studio, "other"), false)
  assert.equal(await isLocal(passes, "big"), false)
  assert.equal(await isLocal("https://api.example.com/v1", "big"), false)
  assert.equal(await isLocal(undefined, "big"), false)
})

test("nothing changes for a model in a cloud", async (t) => {
  const plugin = await Forkwing({ client: {}, directory: folder(t, { "a.py": "" }) })
  const config = { model: "far/big", provider: { far: { options: { baseURL: "https://api.example.com/v1" } } } }, before = structuredClone(config)
  await plugin.config(config)
  assert.deepEqual(config, before)
  const system = { system: ["You are opencode, x. You are powered by the model big"] }, tool = { description: "long" }, after = { output: "x".repeat(9000) }
  await plugin["experimental.chat.system.transform"]({ model: { providerID: "far", id: "big" } }, system)
  await plugin["tool.definition"]({ toolID: "bash" }, tool)
  await plugin["tool.execute.after"]({ tool: "bash", sessionID: "s", args: { command: "ls" } }, after)
  assert.deepEqual([system.system[0], tool.description, after.output.length], ["You are opencode, x. You are powered by the model big", "long", 9000])
})

test("a local model gets the short guide, the files and the test command", async (t) => {
  const base = await engine(t, (url) => url === "/props" && { model_path: "x" })
  const at = folder(t, { "shop.py": "", "tests/__init__.py": "", "tests/test_shop.py": "import unittest\n", "node_modules/x.js": "" })
  const plugin = await Forkwing({ client: {}, directory: at })
  const config = { model: "here/small", provider: { here: { options: { baseURL: base } } } }
  await plugin.config(config)
  assert.equal(config.permission.task, "deny")
  const system = { system: ["You are opencode, long text. You are powered by the model small. Folder: x"] }
  await plugin["experimental.chat.system.transform"]({ model: { providerID: "here", id: "small" } }, system)
  assert.match(system.system[0], /^You are a careful programmer/)
  assert.match(system.system[0], /Then run them with bash: python3 -m (pytest -q|unittest)\n/)
  assert.match(system.system[0], /Files of the project: .*shop\.py/)
  assert.doesNotMatch(system.system[0], /node_modules|long text/)
  assert.match(system.system[0], /You are powered by the model small\. Folder: x$/)
  const own = { system: ["My own prompt. You are powered by the model small"] }
  await plugin["experimental.chat.system.transform"]({ model: { providerID: "here", id: "small" } }, own)
  assert.equal(own.system[0], "My own prompt. You are powered by the model small")
})

test("the test command of common projects", (t) => {
  const command = (files) => project(folder(t, files)).test
  assert.equal(command({ "package.json": '{"scripts":{"test":"vitest"}}', "pnpm-lock.yaml": "" }), "pnpm test")
  assert.equal(command({ "package.json": '{"scripts":{"test":"echo no test specified"}}', "index.js": "" }), undefined)
  assert.equal(command({ Makefile: "all:\n\ntest:\n\tgo test\n", "go.mod": "" }), "make test")
  assert.equal(command({ "go.mod": "" }), "go test ./...")
  assert.equal(command({ "a.test.mjs": "" }), "node --test")
  assert.equal(command({ "notes.md": "" }), undefined)
})

test("a third equal call is refused, and a broken file is named", async (t) => {
  const base = await engine(t, (url) => url === "/props" && { model_path: "x" }), at = folder(t, { "a.json": "{", "a.py": "def x(:\n", "good.py": "x = 1\n" })
  const plugin = await Forkwing({ client: {}, directory: at })
  await plugin.config({ model: "here/small", provider: { here: { options: { baseURL: base } } } })
  const call = (args) => plugin["tool.execute.before"]({ tool: "read", sessionID: "s" }, { args })
  await call({ filePath: "a" }); await call({ filePath: "a" })
  await assert.rejects(call({ filePath: "a" }), /exact call twice/)
  await call({ filePath: "b" })
  const result = { output: "ok" }
  await plugin["tool.execute.after"]({ tool: "write", sessionID: "s", args: { filePath: join(at, "a.json") } }, result)
  assert.match(result.output, /SYNTAX ERROR in this file now/)
  assert.match(syntax(join(at, "a.py")), /^line 1/)
  assert.equal(syntax(join(at, "good.py")), undefined)
})

test("a model that stops without testing gets one reminder, and only if it really stopped", async (t) => {
  const base = await engine(t, (url) => url === "/props" && { model_path: "x" }), at = folder(t, { "a.py": "x = 1\n", "test_a.py": "" }), sent = []
  const plugin = await Forkwing({ client: { session: { promptAsync: async (message) => sent.push(message) } }, directory: at })
  await plugin.config({ model: "here/small", provider: { here: { options: { baseURL: base } } } })
  await plugin["experimental.chat.system.transform"]({ model: { providerID: "here", id: "small" } }, { system: ["You are opencode. You are powered by the model x"] })
  const step = (tool, args, exit) => plugin["tool.execute.before"]({ tool, sessionID: "s" }, { args }).then(() => plugin["tool.execute.after"]({ tool, sessionID: "s", args }, { output: "", metadata: { exit } }))
  const stop = () => plugin["experimental.text.complete"]({ sessionID: "s" })
  await stop()
  assert.equal(sent.length, 0) // nothing was changed
  await step("edit", { filePath: join(at, "a.py") })
  await stop()
  assert.match(sent[0].body.parts[0].text, /ran no tests after that/)
  const note = (id) => ({ info: { id, role: "user", sessionID: "s" }, parts: [{ type: "text", text: sent[0].body.parts[0].text }] })
  await step("read", { filePath: "a.py" }) // it went on by itself, so the note is taken back
  const list = { messages: [note("one")] }
  await plugin["experimental.chat.messages.transform"]({}, list)
  assert.equal(list.messages.length, 0)
  await step("bash", { command: "python3 -m unittest" }, 0)
  await stop()
  assert.equal(sent.length, 1) // tested
})

test("going round in circles is noticed, normal work is not", () => {
  assert.equal(repeats("Actually, let me read the rules of the import once more to be really sure. ".repeat(20)), true)
  assert.equal(repeats(Array.from({ length: 200 }, (_, i) => `Step ${i} looks at part ${i * 7} of file ${i * 13} here.`).join("\n")), false)
  assert.equal(repeats(""), false)
})

const line = (delta, finish_reason = null) => "data: " + JSON.stringify({ choices: [{ index: 0, delta, finish_reason }] }) + "\n\n"

test("a circle is stopped and the step is asked again without thinking", async (t) => {
  const asked = [], sentence = "Actually, let me read the rules of the import once more to be really sure. "
  const base = await engine(t, async (url, body, response) => {
    asked.push(body)
    response.writeHead(200, { "content-type": "text/event-stream" })
    if (asked.length === 1) for (let i = 0; i < 3000 && !response.destroyed; i++) {
      response.write(line({ reasoning_content: sentence }))
      if (i % 20 === 0) await new Promise((next) => setTimeout(next, 1))
    } else response.write(line({ tool_calls: [{ index: 0, function: { name: "read", arguments: "{}" } }] }) + line({}, "tool_calls"))
    response.end("data: [DONE]\n\n")
  })
  const send = steady(fetch, async () => "llama.cpp"), body = { stream: true, tools: [{}], model: "small", messages: [{ role: "user", content: "x" }] }
  const text = await (await send(base + "/chat/completions", { method: "POST", body: JSON.stringify(body) })).text()
  assert.equal(asked.length, 2)
  assert.equal(asked[1].chat_template_kwargs.enable_thinking, false)
  assert.match(asked[1].messages.at(-1).content, /^\[Forkwing\] You began to repeat yourself/)
  assert.ok(text.split(sentence).length < 1500, "it was not stopped")
  assert.match(text, /"name":"read"/)
  assert.match(text, /data: \[DONE\]\n\n$/)
  assert.doesNotMatch(text.slice(0, text.indexOf('"name":"read"')), /\[DONE\]/) // the host would ignore the second answer
})

test("a normal answer passes unchanged", async (t) => {
  const answer = line({ reasoning_content: "Read the file first." }) + line({ content: "Grüße, done." }) + line({}, "stop") + "data: [DONE]\n\n"
  let asked = 0
  const base = await engine(t, (url, body, response) => { asked++; response.writeHead(200).end(answer) })
  const body = JSON.stringify({ stream: true, tools: [{}], model: "small", messages: [] })
  assert.equal(await (await steady(fetch, async () => "llama.cpp")(base, { method: "POST", body })).text(), answer)
  assert.equal(asked, 1)
})
