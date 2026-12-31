import test from 'node:test';
import assert from 'node:assert/strict';
import { supported } from './paths.mjs';

test("phone photos", () => {
  assert.equal(supported('IMG/shot.WeBp'), true);
  assert.equal(supported('shot.webp'), true);
  assert.equal(supported('shot.webp.txt'), false);
  assert.equal(supported('shot.webp.jpg'), true);
});
