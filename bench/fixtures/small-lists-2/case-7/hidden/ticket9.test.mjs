import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as placement from "./placement.mjs";
import * as census from "./census.mjs";

test("overflow", () => {
  const pets = [];
  const [a, b] = ["A", "B", "C"].map(id => intake.admit(pets, id, id, "dog", 2));
  placement.hold(a, "Cy");
  placement.adopt(b, "Mo");
  assert.equal(census.bedsNeeded(pets, 1), 1);
  assert.ok(census.bedsNeeded(pets, 4) === 0);
});
