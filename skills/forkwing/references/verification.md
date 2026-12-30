# Changes that are hard to undo, or about security and money

1. Before you edit, write down what must never happen: who must be refused, which data
   must stay the same, what must not be charged twice. Ask if the request leaves this open.
2. Test the refusal directly, for example by calling the address as a regular user. A
   hidden button protects nothing.
3. Run a new test against the old code too. It must fail there for the expected reason. A
   timeout or a missing package is not that reason.
4. For stored data, try the change and the way back on a copy with real-looking old rows.
   Count and compare the data before and after. Never try it first on the real data.
5. Give one fresh reader only the requests, whole diff and test output. Use the words below.
   Run each example on a safe copy. Keep a finding only if it fails for the stated
   reason and the request requires that result. Check this before changing code.
6. Report how to undo the change, and what you could not check.

> For each request, find a choice the change makes. Which input would tell two
> readings apart? Give one command, test or input that exposes a wrong result and
> say what the request requires instead. If both readings fit or you have no
> failing example, skip that request.
