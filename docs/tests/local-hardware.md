# A small model on a normal laptop

Does Forkwing help a model that runs on your own computer? We measure it on a Mac with an M2 Pro chip and 16 GB of memory, without any cloud.

## Result: no, our plugin does not help

| 16 runs for each way | Solved | Checks passed, of 100 | Minutes | New tokens read |
|---|---:|---:|---:|---:|
| OpenCode alone | **6** | **28** | **29.9** | **175,483** |
| Superpowers | **6** | 25 | 49.1 | 414,292 |
| Our plugin | 5 | 27 | 52.8 | 693,602 |

By rule 8 the plugin stays out of Forkwing. Its [code](../../bench/local_plugin.js) and [all rows](local-hardware.jsonl) are here, so that others can try it or do better.

**Small tasks work, larger ones do not.** The double dash, the two decimals and the rule for deleting a note were solved in 17 of 18 runs. The other five tasks were solved in none of 30 runs, whatever the way of working. A model of this size is good for one clear change with a test.

**Why the plugin lost.** On the small tasks it read about 3,700 new tokens instead of 9,400 and took 23 seconds instead of 38 on average. But this leaves out one run that went on until the five minutes were over, although its code was right, so it counts as not solved. With that run the plugin was worse here too: 15,900 tokens and 69 seconds. On the larger tasks OpenCode alone stopped too early with unfinished work. The plugin kept the model going, and in eight of ten runs it worked until the time was over without getting further. Pushing a model on does not give it what it cannot do.

**Limits:** one model, one computer, two runs of each task. The computer was used for other work too. In three calls the time ran out before the server could count the tokens. Three runs were interrupted because the computer needed the memory, and we repeated them by rule 7.

## Rules, fixed before the first counted run

1. **Computer and model.** Ling 3.0 tiny in the 4-bit form Q4_K_M (4.8 GB) runs in llama.cpp build b13747 with a context of 32,768 tokens. The coding agent is OpenCode 1.19.6. The model has no way to the internet.
2. **Eight tasks** that [other tests](result-quality.md) of ours use too, with hidden checks: a double dash in a URL, prices with two decimals, who may delete a note, an import that survives a crash, a wrong monthly statement, partial refunds, work that somebody left half done, and workspaces for several teams. Together they have 50 checks. We wrote these tasks ourselves.
3. **Three ways:** OpenCode alone, OpenCode with [Superpowers](https://github.com/obra/superpowers) 7.1.0, and OpenCode with our plugin. Every way does every task twice, 48 runs in total. Prompt, tools, limits and the random seed of a round are the same, and the prompt cache is empty at the start.
4. **Limits:** five minutes and 50 model calls for each run.
5. **We count** solved tasks (every check passes and the run ended by itself), passed checks, minutes, and the tokens that the model had to read new.
6. **Better** than another way means at least as many solved tasks and passed checks, less time and fewer new tokens. All four must hold.
7. A run counts only if the model server lived until its end. The server stops when the computer gets short of memory, and the run is then repeated.
8. We publish all three ways, whatever comes out. If the plugin is not better than OpenCode alone, it stays out of the release.

**Known before.** We built the plugin while we watched this model on the first four tasks, so it fits them better than new ones. In those trials every way failed the import task. We have never run the last four tasks with this model to the end.

## Second round: stronger models, rules fixed before the first counted run

Ling failed every larger task, so its test could not show if a guide helps a model that is nearly good enough. We now look for the strongest model for coding that runs on the same Mac.

1. **Three models,** each in a form that its makers offer for this size: Qwen4-35B-A3B in the form QUASAR IQ1_S (8.9 GB in graphics memory, a table of 11.5 GB stays on the disk), Ternary Bonsai 2.5 27B in the form Q2_0 (7.7 GB) and Ornith 1.5 9B in the form Q4_K_M (5.8 GB).
2. **Which model.** Each one does the same eight tasks once with OpenCode alone. A run may take 15 minutes instead of five, because these models are slower, and 50 calls as before. Sampling values are those that the makers recommend. The best model has the most solved tasks, then the most passed checks, then the least time. A model that the computer cannot hold drops out, and we say so.
3. **Which way of working.** The best model then does all eight tasks twice more in each of the three ways of the first round, with the same plugin, unchanged. The runs of rule 2 do not count here.
4. Rules 5 to 8 of the first round stay as they are: what better means, repeated runs, and that we publish everything. If the plugin is better than OpenCode alone with this model, it does not come back by itself: it has to win again with new tasks first.
