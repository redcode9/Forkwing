import test from 'node:test';
import assert from 'node:assert/strict';
import * as time from '../time.mjs';
import * as feed from '../feed.mjs';
import * as queue from '../queue.mjs';

test("progress survives refresh", () => {
  const entry = feed.episode('a', 'Science', 'Rain', 90);
  const heard = time.advance(entry, 20);
  assert.deepEqual(feed.merge([heard], [entry]), [heard]);
  assert.equal(time.progress(heard), 22);
});

test("listening across a break", () => {
  const q = new queue.Queue([feed.episode('a', 'Q', 'A', 50), feed.episode('b', 'Q', 'B', 70)]);
  assert.equal(q.listen(90), 0);
  assert.equal(q.next().played, 40);
  assert.equal(q.listen(50), 20);
  assert.equal(q.next(), null);
});
