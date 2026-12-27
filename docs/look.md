# Look at the result before you say it is done

An agent can pass all its own tests and still deliver text that nobody can read. In our first comparison, [one wish, four ways](showcase.md), Forkwing built the game fastest and for the least money, but the tester liked another game best. Two causes stand in the records:

- **Nobody saw the real result.** Forkwing's session could not start a browser and drew the game with a stand-in. A small text over the bright moon stayed.
- **Searching for a browser took time.** In the second wish, the shop program, Forkwing spent four of its nine minutes on browser scripts that did not work, because the sandbox of Claude Code stops a normal start.

## The tool

[`look.py`](../skills/forkwing/scripts/look.py) needs one command. It opens the page in a browser that is already there, at the size of a computer and of a phone, does the clicks and key presses of a visit, names faults that a program can see and joins all pictures into one. It installs nothing. The skill asks the agent to look at that picture like a picky user, repair the worst in one go, look once more and stop.

| What we took from research | Source |
|---|---|
| Looking at the rendered page and repairing it beats one attempt. Most of the gain comes from the first round, and later rounds cost much more. So we ask for one repair, not for many. | [Vision-guided refinement](https://arxiv.org/abs/2604.05839) |
| Using the program finds more than reading its code: 75.5% of broken requirements were repaired within five attempts, against 55.4%. So the tool does the steps of a visit. | [Interaction-as-a-Judge](https://arxiv.org/abs/2610.17895) |
| A repair can also make a page worse. So the agent looks again after it. | [ReLook](https://arxiv.org/abs/2510.11498) |

These numbers are from the papers, with other models and tasks. They say nothing about Forkwing yet.

## Test, rules fixed before the first session

1. Six [new wishes](../bench/manifests/look.json) of people who cannot read code, each with 12 checks. Another agent wrote them. It did not know the tool or the purpose, and we do not change them.
2. Each wish is built once with Forkwing 1.8.11 and once with this version. Both sessions of a pair start at the same moment on the same computer, so its load is the same for both. Sonnet 5.6 in Claude Code, without the web, at most 90 minutes and $15. That is 12 sessions.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, together with its partner, and named here.
4. Two testers go through all checks in the running result, with the [fixed instructions](../bench/manifests/tester.md). They do not know which version made it, and they do not see each other's answers. If they disagree, a third one decides that check. Each also says for each pair which result is better for the user, or that they are equal.
5. We keep the change only if all three are true, and otherwise we publish that it failed:
   - **Better:** more checks are met in total, and of the 12 preferences at least 8 are for the new version. Equal counts as not for it.
   - **Not slower:** the six sessions together take no more time than those of 1.8.11.
   - **Not dearer:** they cost no more in total.
6. Six pairs are few. A pass says that the change was worth it on these wishes, not how large the effect is elsewhere.
