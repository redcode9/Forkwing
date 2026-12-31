import test from 'node:test';
import assert from 'node:assert/strict';
import * as time from './time.mjs';

test("fast playback", () => {
  const items = [{seconds: 6, played: 3}, {seconds: 4, played: 3}, {seconds: 1, played: 3}];
  assert.equal(time.wallTime(items, 2), 2);
  assert.equal(time.wallTime(items, 1.5), 3);
  assert.equal(time.wallTime([], 1), 0);
  for (const speed of [0, -1, Infinity, NaN]) assert.throws(() => time.wallTime(items, speed), RangeError);
});
