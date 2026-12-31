import test from 'node:test';
import assert from 'node:assert/strict';
import { photo } from './catalog.mjs';
import { manifest } from './delivery.mjs';
import { legend } from './proofs.mjs';

test("client exports", () => {
  const shot = photo('Red Fox.PNG', 20, 10);
  assert.equal(legend([shot]), '001-red-fox.jpg | Red Fox');
  assert.deepEqual(manifest([shot], 40), [
    {source: 'Red Fox.PNG', file: '001-red-fox.jpg', width: 20, height: 10},
  ]);
});
