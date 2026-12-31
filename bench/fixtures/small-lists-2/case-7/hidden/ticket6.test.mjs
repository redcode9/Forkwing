import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as care from "./care.mjs";
import * as placement from "./placement.mjs";

test("activity counts", () => {
  const pets = [];
  const [a, b, c] = ["A", "B", "C"].map(id => intake.admit(pets, id, id, "cat", 3));
  placement.hold(a, "Ted");
  placement.adopt(c, "Luz");
  care.note(a, "Mon", "water");
  care.note(a, "Mon", "brush");
  care.note(b, "Tue", "nap");
  assert.deepEqual({ ...care.noteCounts(pets, "Mon") }, { A: 2, B: 0 });
});
