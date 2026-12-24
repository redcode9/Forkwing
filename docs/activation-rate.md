# Does Forkwing load when you do not name it?

Forkwing should load by itself for several tickets, split or interrupted work and risky changes. It should stay out of one clear change. So far we had one trial per case.

## Rules, fixed before any run

1. Claude Code runs in a small shop project with the current Forkwing installed. [`bench/activation_rate.py`](../bench/activation_rate.py) holds 16 requests as a user would type them. None names Forkwing. For eight of them the skill should load, for eight it should not.
2. Sonnet 5.6 and Opus 5.6 get every request three times: 96 sessions. A session ends when the skill loads, at the first edit or agent, or when the model stops. A skill that loads only after the first edit counts as not loaded.
3. A session that ends with an error of the host is repeated once and listed.
4. The goal for each model is at least 22 of 24 where it should load, and at most two of 24 where it should not.
5. If a model misses the goal, we change the description, never the requests. The new text then has to pass with new requests too.
6. We expect less than $10. The project is tiny and no other skills of a user are installed, so rates in real setups can be lower.
