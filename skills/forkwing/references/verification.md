# Changes that are hard to undo, or about security and money

1. Before you edit, write down what must never happen: who must be refused, which data
   must stay the same, what must not be charged twice. Ask if the request leaves this open.
2. Test the refusal directly, for example by calling the address as a regular user. A
   hidden button protects nothing.
3. Run a new test against the old code too. It must fail there for the expected reason. A
   timeout or a missing package is not that reason.
4. For stored data, try the change and the way back on a copy with real-looking old rows.
   Count and compare the data before and after. Never try it first on the real data.
5. Give one independent reader the request, the diff and the test output, without your
   opinion. Ask for ways to break it, each with an input and a result. Try each claim
   before you change code.
6. Report how to undo the change, and what you could not check.
