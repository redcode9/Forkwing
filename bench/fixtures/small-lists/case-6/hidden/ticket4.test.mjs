import test from 'node:test';
import assert from 'node:assert/strict';
import { commute } from './queue.mjs';

test("short trip", () => {
  const items = [6, 12, 0, 4, 1].map(n => ({seconds: n + 2, played: 2}));
  const before = structuredClone(items);
  assert.deepEqual(commute(items, 10, true), [items[0], items[3]]);
  assert.deepEqual(commute(items, 10, false), [items[0]]);
  assert.deepEqual(items, before);
});
