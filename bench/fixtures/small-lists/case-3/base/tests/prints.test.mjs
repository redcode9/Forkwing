import test from 'node:test';
import assert from 'node:assert/strict';
import { photo } from '../catalog.mjs';
import { sheets } from '../proofs.mjs';
import { webSet } from '../delivery.mjs';

test("second row", () => {
  const a = photo('sun.jpg', 10, 20, 2);
  const pages = sheets([a, a, a], 2, 2, 20);
  assert.equal(pages.length, 1);
  assert.deepEqual(pages[0].images[2], {path: a.path, x: 5, y: 20, width: 10, height: 20});
  assert.deepEqual(webSet([a], 3, 10), []);
});
