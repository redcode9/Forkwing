import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as email from "./email.mjs";

test("short subject", () => {
  const issue = desk.issue("A🌱 garden");
  assert.equal(email.shortSubject(issue, 3), "A🌱…");
  assert.equal(email.shortSubject(issue, 1), "…");
  assert.equal(email.shortSubject(issue, 0), "");
  assert.equal(email.shortSubject(issue, 9), "A🌱 garden");
});
