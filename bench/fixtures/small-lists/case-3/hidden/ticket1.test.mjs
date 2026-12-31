import test from 'node:test';
import assert from 'node:assert/strict';
import { outputName } from './paths.mjs';

test("album numbers", () => {
  assert.equal(outputName('x/Blue Hill.PNG', 4, 5), '00004-blue-hill.jpg');
  assert.equal(outputName('x.jpg', 102, 2), '102-x.jpg');
  for (const n of [0, -1, 1.5]) assert.throws(() => outputName('a.jpg', 1, n), RangeError);
});
