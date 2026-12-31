import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";

test("withdraw and resubmit", () => {
  const issue = desk.issue("May");
  const a = desk.submit(issue, "A", "A", "Sea", "One");
  const b = desk.submit(issue, "B", "B", "Sea", "Two");
  assert.equal(desk.withdraw(issue, 1), a);
  assert.equal(desk.lookup(issue, 1), null);
  assert.equal(desk.withdraw(issue, 1), null);
  assert.equal(desk.lookup(issue, 2), b);
  assert.equal(b.number, 2);
  assert.equal(desk.submit(issue, "C", "C", "Sea", "Three").number, 3);
});
