import test from 'node:test';
import assert from 'node:assert/strict';
import { search } from './feed.mjs';

test("title or show", () => {
  const a = {show: 'Salt', title: 'Water'};
  const b = {show: 'Air', title: 'SALTY'};
  const c = {show: 'Sea salt', title: 'Salt'};
  assert.deepEqual(search([a, b, c], ' ALt ', true), [a, b, c]);
  assert.deepEqual(search([a, b, c], 'alt', false), [b, c]);
  assert.deepEqual(search([a], 'sea', true), []);
});
