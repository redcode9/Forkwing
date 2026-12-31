import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as placement from "./placement.mjs";

test("available cats", () => {
  const pets = [];
  const a = intake.admit(pets, "1", "Kit", "cat", 8);
  const b = intake.admit(pets, "2", "Bee", "dog", 7);
  const c = intake.admit(pets, "3", "Bud", "cat", 1);
  placement.hold(c, "Bea");
  const cats = placement.available(pets, "cat");
  assert.equal(cats.length, 1);
  assert.equal(cats[0], a);
  assert.equal(placement.available(pets, null)[1], b);
  assert.deepEqual(placement.available(pets, "Cat"), []);
});
