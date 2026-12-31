import test from 'node:test';
import assert from 'node:assert/strict';
import * as catalog from './catalog.mjs';

test("histograms", () => {
  const items = [5, 0, 3, 5].map(rating => ({rating}));
  assert.deepEqual(catalog.ratingCounts(items), [1, 0, 0, 1, 0, 2]);
  assert.deepEqual(catalog.ratingCounts([]), [0, 0, 0, 0, 0, 0]);
});
