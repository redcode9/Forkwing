import test from "node:test";
import assert from "node:assert/strict";
import * as directory from "./directory.mjs";
import * as intake from "./intake.mjs";
import * as placement from "./placement.mjs";

test("youngest available", () => {
  const pets = [];
  const [a, b, c, d] = [8, 3, 3, 1].map((age, i) => intake.admit(pets, String(i), "P", "dog", age));
  placement.hold(d, "Al");
  assert.deepEqual(directory.youngest(pets, 2), ["1", "2"]);
  assert.deepEqual(directory.youngest(pets, 0), []);
  assert.equal(pets[0], a);
  assert.equal(pets[1], b);
  assert.equal(pets[2], c);
});
