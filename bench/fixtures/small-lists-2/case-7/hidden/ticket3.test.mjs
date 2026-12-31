import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";

test("duplicate names", () => {
  const pets = [];
  const a = intake.admit(pets, "1", "Max", "dog", 4);
  intake.admit(pets, "2", "Maxine", "cat", 1);
  const b = intake.admit(pets, "3", "MAX", "cat", 6);
  const found = intake.named(pets, " max ");
  assert.equal(found.length, 2);
  assert.equal(found[0], a);
  assert.equal(found[1], b);
});
