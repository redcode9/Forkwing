import test from "node:test";
import assert from "node:assert/strict";
import * as copy from "./copy.mjs";

test("teaser length", () => {
  assert.equal(copy.excerpt(" A   quiet\nstreet ", 2), "A quiet…");
  assert.equal(copy.excerpt("A  quiet", 2), "A quiet");
  assert.equal(copy.excerpt("City", 0), "");
  assert.equal(copy.excerpt("   ", 1), "");
  assert.throws(() => copy.excerpt("x", -1), RangeError);
});
