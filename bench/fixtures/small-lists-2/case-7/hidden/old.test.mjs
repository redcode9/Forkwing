import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as placement from "./placement.mjs";
import * as cards from "./cards.mjs";
import * as directory from "./directory.mjs";
import * as census from "./census.mjs";

test("public and internal lists", () => {
  const pets = [];
  const a = intake.admit(pets, "A", "Fay", "cat", 24);
  const b = intake.admit(pets, "B", "Max", "dog", 7);
  assert.equal(directory.printList(pets), "Fay (cat)\nMax (dog)");
  placement.hold(a, "Drew");
  assert.deepEqual(directory.website(pets), [{ id: "B", title: "Max (dog)", age: "7 mo" }]);
  assert.ok(cards.cageCard(b).includes("Max (dog)"));
  assert.equal(census.capacityLeft(pets, 3), 1);
  placement.adopt(a, "Drew");
  assert.deepEqual(census.totals(pets), { available: 1, adopted: 1, held: 0 });
});
