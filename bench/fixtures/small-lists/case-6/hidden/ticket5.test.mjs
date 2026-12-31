import test from 'node:test';
import assert from 'node:assert/strict';
import * as queue from './queue.mjs';

test("next episode", () => {
  const [a, b, c] = ['a', 'b', 'c'].map(id => ({id}));
  const original = [a, b];
  assert.deepEqual(queue.insertAfter(original, 'a', c), [a, c, b]);
  assert.deepEqual(queue.insertAfter(original, 'missing', c), [a, b, c]);
  const copy = queue.insertAfter(original, 'b', {id: 'a'});
  assert.deepEqual(copy, [a, b]);
  assert.notEqual(copy, original);
  assert.deepEqual(original, [a, b]);
});
