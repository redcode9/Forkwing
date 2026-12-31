import test from 'node:test';
import assert from 'node:assert/strict';
import { bookmarks, restore } from '../history.mjs';
import { episode } from '../feed.mjs';
import { row } from '../display.mjs';

test("resume a show", () => {
  const item = episode('a', 'Hills', 'Snow', 90);
  const marks = [{id: 'a', position: 25}];
  const restored = restore([item], marks);
  assert.deepEqual(bookmarks(restored), marks);
  assert.equal(row(restored[0]), 'Hills / Snow (1:05)');
  assert.equal(item.played, 0);
});
