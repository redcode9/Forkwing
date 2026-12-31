import test from 'node:test';
import assert from 'node:assert/strict';
import { duration } from './time.mjs';

test("long and short", () => {
  assert.equal(duration(0, true), '0:00:00');
  assert.equal(duration(3667, true), '1:01:07');
  assert.equal(duration(36000, true), '10:00:00');
  assert.equal(duration(3667, false), '61:07');
});
