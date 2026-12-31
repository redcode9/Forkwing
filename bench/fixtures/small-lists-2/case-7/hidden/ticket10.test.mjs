import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as placement from "./placement.mjs";
import * as census from "./census.mjs";

test("adoption figures", () => {
  const pets = [];
  const [a, b, c] = ["cat", "dog", "cat", "bird"].map((kind, i) =>
    intake.admit(pets, String(i), "P", kind, 12));
  for (const pet of [a, b, c]) placement.adopt(pet, "Eli");
  assert.deepEqual({ ...census.adoptions(pets) }, { cat: 2, dog: 1 });
});
