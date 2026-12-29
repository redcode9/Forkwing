# Work with a local model

A model on the user's own computer costs nothing per token. It costs time, mostly for reading, and it loses the thread in long instructions. So give it little to read and let programs do what programs can do.

**In OpenCode** `npx forkwing@latest add-local` puts one plugin into `.opencode/plugins/`. It notices llama.cpp, Ollama and LM Studio by itself and does nothing for cloud models. It gives the model a short guide with the files and the test command of the project, short tool texts and a syntax check after every edit. It stops endless repetition and reminds the model, at most twice, if it wants to stop with untested changes. Without the plugin, and in other hosts, follow the rules below.

## If you are the local model

1. Do all tasks yourself, one after the other. One computer serves one agent well and two badly.
2. Read the task and only the files it names. Use a search to find who calls a function before you change it. Do not read a whole folder.
3. Change a few lines at a time. Look at each edit once and run the tests after each task.
4. If the same step fails twice, stop repeating it. Read the error again, then change something else.
5. At the end compare every sentence of the task with your code and run all tests once.

## If a cloud model leads

Give a local model only clear tasks with a test that decides, one at a time, and check its work like that of any agent. Count its results with `check.py --all --model [name]`; `check.py --pick` then uses them. If it fails often in this project, do not use it here.

If the user wants that nothing leaves the computer, never hand a task to a hosted model, also not after a failure. An address on this computer proves nothing, because it may pass everything on. Say so if you cannot be sure.

## Limits

A model that cannot call tools reliably will not get better with a guide. Tell the user what did not work and let them choose another model. We publish [what we measured on a computer with 16 GB](https://github.com/redcode9/Forkwing/blob/main/docs/tests/local-hardware.md).

Optional helpers that read the catalog of a local server are described in [toolkit.md](toolkit.md#local-catalogs).
