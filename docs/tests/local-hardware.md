# A small model on a normal laptop

Does Forkwing help a model that runs on your own computer? We measure it on a MacBook Pro with an M2 Pro chip and 16 GB of memory, without any cloud.

## Rules, fixed before the first counted run

1. **Computer and model.** Ling 3.0 tiny in the 4-bit form Q4_K_M (4.8 GB) runs in llama.cpp build b13747 with a context of 32,768 tokens. The coding agent is OpenCode 1.19.6. The model has no way to the internet.
2. **Eight tasks** that [other tests](result-quality.md) of ours use too, with hidden checks: a double dash in a URL, prices with two decimals, who may delete a note, an import that survives a crash, a wrong monthly statement, partial refunds, work that somebody left half done, and workspaces for several teams. Together they have 49 checks. We wrote these tasks ourselves.
3. **Three ways:** OpenCode alone, OpenCode with [Superpowers](https://github.com/obra/superpowers) 7.1.0, and OpenCode with the plugin that `npx forkwing add-local` installs. Every way does every task twice, 48 runs in total. Prompt, tools, limits and the random seed of a round are the same, and the prompt cache is empty at the start.
4. **Limits:** five minutes and 50 model calls for each run.
5. **We count** solved tasks (every check passes and the run ended by itself), passed checks, minutes, and the tokens that the model had to read new.
6. **Better** than another way means at least as many solved tasks and passed checks, less time and fewer new tokens. All four must hold.
7. A run counts only if the model server lived until its end. The server stops when the computer gets short of memory, and the run is then repeated.
8. We publish all three ways, whatever comes out. If the plugin is not better than OpenCode alone, it stays out of the release.

**Known before.** We built the plugin while we watched this model on the first four tasks, so it fits them better than new ones. In those trials every way failed the import task. We have never run the last four tasks with this model to the end.
