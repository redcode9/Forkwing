# Look at the result before you say it is done

An agent can pass all its own tests and still deliver text that nobody can read. In our first comparison, [one wish, four ways](showcase.md), Forkwing built the game fastest and for the least money, but the tester liked another game best. Two causes stand in the records:

- **Nobody saw the real result.** Forkwing's session could not start a browser and drew the game with a stand-in. A small text over the bright moon stayed.
- **Searching for a browser took time.** In the second wish, the shop program, Forkwing spent four of its nine minutes on browser scripts that did not work, because the sandbox of Claude Code stops a normal start.

## The tool

[`look.py`](../../skills/forkwing/scripts/look.py) needs one command. It opens the page in a browser that is already there, at the size of a computer and of a phone, does the clicks and key presses of a visit, names faults that a program can see and joins all pictures into one. It installs nothing. The skill asks the agent to look at that picture like a picky user, repair the worst in one go, look once more and stop.

| What we took from research | Source |
|---|---|
| Looking at the rendered page and repairing it beats one attempt. Most of the gain comes from the first round, and later rounds cost much more. So we ask for one repair, not for many. | [Vision-guided refinement](https://arxiv.org/abs/2604.05839) |
| Using the program finds more than reading its code: 75.5% of broken requirements were repaired within five attempts, against 55.4%. So the tool does the steps of a visit. | [Interaction-as-a-Judge](https://arxiv.org/abs/2610.17895) |
| A repair can also make a page worse. So the agent looks again after it. | [ReLook](https://arxiv.org/abs/2510.11498) |

These numbers are from the papers, with other models and tasks. They say nothing about Forkwing. Our own results are below.

## Test, rules fixed before the first session

1. Six [new wishes](../../bench/manifests/look.json) of people who cannot read code, each with 12 checks. Another agent wrote them. It did not know the tool or the purpose, and we do not change them.
2. Each wish is built once with Forkwing 1.8.11 and once with this version. Both sessions of a pair start at the same moment on the same computer, so its load is the same for both. Sonnet 5.6 in Claude Code, without the web, at most 90 minutes and $15. That is 12 sessions.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, together with its partner, and named here.
4. Two testers go through all checks in the running result, with the [fixed instructions](../../bench/manifests/tester.md). They do not know which version made it, and they do not see each other's answers. If they disagree, a third one decides that check. Each also says for each pair which result is better for the user, or that they are equal.
5. We keep the change only if all three are true, and otherwise we publish that it failed:
   - **Better:** more checks are met in total, and of the 12 preferences at least 8 are for the new version. Equal counts as not for it.
   - **Not slower:** the six sessions together take no more time than those of 1.8.11.
   - **Not dearer:** they cost no more in total.
6. Six pairs are few. A pass says that the change was worth it on these wishes, not how large the effect is elsewhere.

## First result: not faster, so it did not pass

Twelve sessions on 27 December 2026, none repeated. The new version was commit `43fbb39`.

| Six wishes | Forkwing 1.8.11 | With `look.py` |
|---|---:|---:|
| Seconds in total | 1862 | 2220 |
| Price in total | $5.17 | $4.58 |
| Checks met of 72, tester 1 and 2 | 69 and 68 | 68 and 68 |
| Preferred by a tester, of 12 | **8** | 2 |

It cost 11% less but took 19% longer. The rule asked for no more time, so this version is not adopted. **The results were not better either.** Both testers found almost the same checks met, and they preferred the older version eight times, the new one twice and none twice. They disagreed on one check. No third tester was needed, because it cannot change the decision. Almost all of the difference in time comes from the photo show with 649 against 296 seconds. The records show why:

- The tool tried the computer first and the phone after it, so each wait counted twice.
- It could not choose files or drag. The agent wrote its own test photos and drag gestures.
- The agent tried it up to 16 times instead of twice, and the host refused some of these calls.
- In three of the five wishes where the older version was preferred, the new one began to write code much earlier, after 21, 45 and 51 seconds against 82, 106 and 115. The testers missed things that nobody can see in a picture: rules that contradict each other were accepted, an undo gave the wrong score, photos were cropped. This is a trace and no proof.

## Second version and its test, rules fixed before the first session

The second version looks at both sizes at once, can drag and choose files, makes test photos itself, and the skill names a limit of two or three calls. The skill also says how to write commands that a host does not refuse. See [which helpers are worth it](../helpers.md).

We know the first six wishes now and repaired faults that they showed. So the second version gets the six wishes of [set 3](../../bench/manifests/programs.json), which nobody has built yet. Rules 2 to 6 above stay the same, with Forkwing 1.8.11 on the other side and Forkwing as the skill folder of the commit that the result will name. Two of the six have no page to look at, so there `look.py` cannot help. For set 3 the testers may also use a terminal and send requests, inside the folder of the program only.

## Second result: passed

Twelve sessions on 27 December 2026, none repeated. The new version was commit `18ad038`.

| Six new wishes | Forkwing 1.8.11 | With `look.py` 2 and plain commands |
|---|---:|---:|
| Checks met of 72, tester 1 and 2 | 66 and 65 | **68 and 68** |
| Preferred by a tester, of 12 | 0 | **10** |
| Seconds in total | 2072 | **1665** |
| Price in total | $4.62 | **$3.97** |
| Refused commands | 11 | **2** |
| Refused file writes | 3 | 0 |

Two preferences were equal. All three rules are met, so we keep this version. The testers disagreed on one check of the older version. No third tester was needed, because it cannot change the decision.

**What this does not show:**

- Two wishes, the office booking and the change watcher, bring all of the saved time. In the other four the new version took 2 to 26 seconds longer.
- Two of the five wishes that it won have no page, and `look.py` was not used there. So the picture is not the only cause. The plain commands, or chance with one session for each side, can be others.
- The skill asks for two or three calls of `look.py`. The office booking and the medicine diary needed four and seven.

- The testers were AI agents with Sonnet 5.6, not people.
- The testers also read what each maker told the user. In four of the six wishes the older version said there that nobody had seen the result in a browser. That does not name a version, but it can move a judgement.

**A second look because of the last point, rule fixed before it began:** two new testers get the same programs with new letters, and messages without any word about tests or browsers. We release this version only if at least 8 of these 12 preferences are for it too.

One remark from later: the messages still name the browser where they explain how to use the program.

| Second look, two new testers | Forkwing 1.8.11 | With `look.py` 2 and plain commands |
|---|---:|---:|
| Checks met of 72, tester 3 and 4 | 65 and 66 | **68 and 68** |
| Preferred by a tester, of 12 | 2 | **10** |

It passed again. The report from messy data was split one to one, and so was the interface for other programs. All four testers preferred the new version in the other four wishes.

**Faults that stayed in the new version:** many requests at the same moment are cut off instead of refused, a printed month table breaks over two pages, an empty folder replaces a good report with zeros, an empty file gets no message, a changed time of a medicine asks for a second dose, and a booking over midnight is drawn at the wrong hour. None of them shows in one picture of the main path. That is the next thing to improve.

## A shorter text and its test, rules fixed before the first session

The version that passed was too long. Its instructions had 6974 bytes, and we allow 6144, because every session pays for reading them. Our automatic test stopped the release. We kept the limit and shortened the text without taking out a rule. `look.py` is the same file.

Shorter words can still change what an agent does. So the six wishes of set 3 are built once more, with the shorter text and with commit `18ad038` at the same moment, under rules 2 to 4 above. This is a check that nothing got worse, not a new claim. The testers get messages without a word about tests or about whether somebody saw the result. We release the shorter text only if all of this is true:

- **Not worse:** each of the two testers finds at most two fewer checks met in the results of the shorter text than in those of the longer one. Of the 12 preferences, the longer text gets at most two more than the shorter one.
- **Not slower or dearer:** time and price in total are at most 10% higher.
- **Still used:** `look.py` opens the page at least once in the office booking, the report, the medicine diary and the change watcher. A call that the host refused does not count.
- **Several tasks still work:** one session with the ten Ansible tickets of the [small model test](small-first.md), Sonnet 5.6, no request for low cost, at most 90 minutes and $12. At least three agents start, all report, the final check runs after the last report, and hidden tests accept at least nine tickets.

A session that ends because of a limit of the account or a fault of our program is repeated once, with its partner. If one point fails, we do not release the shorter text.

### Result: did not pass

| Set 3 once more | Longer text | Shorter text |
|---|---:|---:|
| Seconds in total | 1555 | 1676 |
| Price in total | $3.66 | $3.79 |
| Refused calls | 2 | 6 |
| Sessions with a page in which `look.py` opened it | 4 of 4 | **2 of 4** |

Time and price stayed within the limit. In the session with ten tickets ten agents worked, the final check ran after the last report and hidden tests accepted nine tickets. But in the office booking and the change watcher nobody saw the page. So the shorter text is not released, and no testers were needed.

**The cause:** the agent started the script with `python3.11` instead of `python3`, and the host refused it. Over all our sessions with `look.py`, a direct call with `python3` ran 27 of 27 times and one with `python3.11` 0 of 2 times. The longer text did not say this either and had more luck. Now the text says it.

### Second try, rules fixed before the first session

The new text has 6144 bytes and says that the scripts start with plain `python3`. We know set 3 too well now. So another agent, which did not know why, wrote the six wishes of [set 4](../../bench/manifests/everyday.json). Two of them start from a program that exists already. The longer text of commit `18ad038` is on the other side again.

The rules of the first try stay, with two differences. The sessions in which `look.py` must open the page are the trip costs, the flash cards, the CV maker and the to-do list. And we do not repeat the session with ten tickets, because the part about several tasks says the same as in the text that passed it.

### Result: passed

| Set 4 | Longer text | Shorter text |
|---|---:|---:|
| Checks met of 72, tester 1 and 2 | 68 and 68 | 68 and 69 |
| Preferred by a tester, of 12 | 4 | **8** |
| Seconds in total | 1220 | 1297 |
| Price in total | $3.19 | $3.49 |
| Refused calls | 2 | 5 |
| Sessions with a page in which `look.py` opened it | 4 of 4 | 4 of 4 |

All rules are met, so we release the shorter text. Both testers chose the same version in every wish: the longer text won the trip costs and the flash cards, the shorter one the other four. In the two programs that existed already, the old functions and the old data survived with both texts.

**What this does not show:** the shorter text is not cheaper. It took 6% more time and cost 9.6% more here, just inside the limit of 10%, and it was also a little slower and dearer in the first try. More of its calls were refused both times. With one session for each side we cannot say if this is chance.

**Faults of both texts:** if two people have the same name, removing one removes both, though both can be brought back. The list of birthdays shows an age one year too high before the birthday, as the old program did. Both belong to the next improvement: try what no picture shows.

The [records](look.jsonl) have one line for each session of all rounds, except the session with ten tickets.
