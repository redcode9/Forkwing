import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as contents from "./contents.mjs";

test("published sequence", () => {
  const issue = desk.issue("Fall");
  const items = ["A", "B", "C", "D"].map(t => desk.submit(issue, t, "Joe", "Art", "Text"));
  for (const i of [3, 0, 2]) desk.approve(items[i]);
  assert.deepEqual(contents.neighbors(issue, 1), { previous: null, next: 3 });
  assert.deepEqual(contents.neighbors(issue, 3), { previous: 1, next: 4 });
  assert.deepEqual(contents.neighbors(issue, 4), { previous: 3, next: null });
  assert.equal(contents.neighbors(issue, 2), null);
  assert.equal(contents.neighbors(issue, 5), null);
});
