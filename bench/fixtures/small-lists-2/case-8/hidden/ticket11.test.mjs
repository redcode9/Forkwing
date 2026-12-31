import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as report from "./report.mjs";

test("section budgets", () => {
  const issue = desk.issue("Local");
  desk.approve(desk.submit(issue, "A", "J", "Art", "One two"));
  desk.submit(issue, "B", "J", "Art", "Three\nfour five");
  desk.submit(issue, "C", "J", "art", "Text");
  assert.deepEqual({ ...report.sectionWords(issue) }, { Art: 5, art: 1 });
});
