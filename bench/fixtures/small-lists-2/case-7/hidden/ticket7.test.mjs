import test from "node:test";
import assert from "node:assert/strict";
import * as cards from "./cards.mjs";

test("age boundaries", () => {
  assert.deepEqual([0, 11, 12, 95, 96].map(n => cards.ageBand(n)),
    ["baby", "baby", "adult", "adult", "senior"]);
  assert.throws(() => cards.ageBand(-1), RangeError);
  assert.throws(() => cards.ageBand(3.5), RangeError);
});
