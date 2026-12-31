import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as placement from "./placement.mjs";

test("active holds", () => {
  const pets = [];
  const [a, b, c, d] = ["z", "a", "m", "n"].map(id => intake.admit(pets, id, id, "dog", 2));
  placement.hold(b, "Jo");
  placement.hold(a, "Jo");
  placement.hold(c, "Bo");
  placement.adopt(d, "Jo");
  assert.deepEqual(placement.holdsFor(pets, "Jo"), ["z", "a"]);
});
