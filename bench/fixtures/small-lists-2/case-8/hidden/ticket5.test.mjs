import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";

test("headline review", () => {
  const a = desk.submit(desk.issue("May"), "Old", "Jo", "Local", "Text");
  desk.approve(a);
  assert.throws(() => desk.retitle(a, "  "), TypeError);
  assert.equal(a.title, "Old");
  assert.equal(a.approved, true);
  desk.retitle(a, "  Changed ");
  assert.equal(a.title, "Changed");
  assert.equal(a.approved, false);
});
