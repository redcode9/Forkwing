import test from 'node:test';
import assert from 'node:assert/strict';
import { fit } from './layout.mjs';

test("booth", () => {
  assert.deepEqual(fit(3, 8, 20, true), {width: 8, height: 20});
  assert.deepEqual(fit(8, 3, 20, false), {width: 8, height: 3});
  assert.deepEqual(fit(500, 1, 10, true), {width: 10, height: 1});
});
