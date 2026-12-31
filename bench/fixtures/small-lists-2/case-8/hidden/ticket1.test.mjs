import test from "node:test";
import assert from "node:assert/strict";
import * as copy from "./copy.mjs";

test("custom pace", () => {
  assert.equal(copy.readingTime("one two\nthree", 2), 2);
  assert.equal(copy.readingTime("one two", 2), 1);
  assert.equal(copy.readingTime("", 10), 0);
  for (const n of [0, -1]) assert.throws(() => copy.readingTime("a", n), RangeError);
});
