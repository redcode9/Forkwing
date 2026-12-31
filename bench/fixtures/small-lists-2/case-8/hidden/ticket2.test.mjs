import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as copy from "./copy.mjs";

test("signed column", () => {
  const issue = desk.issue("June");
  const a = desk.submit(issue, "Field notes", "Mia", "Walks", "Sun");
  assert.equal(copy.byline(a, true), "Mia: Field notes");
  assert.equal(copy.byline(a, false), "Field notes — Mia");
});
