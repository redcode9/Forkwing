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

test("hour display", () => {
  assert.equal(time.duration(75, true), '0:01:15');
});

test("slow playback", () => {
  assert.equal(time.wallTime([{seconds: 4, played: 1}], 0.5), 6);
});

test("show matches", () => {
  const item = {show: 'Town', title: 'Dogs'};
  assert.deepEqual(feed.search([item], 'town', true), [item]);
});

test("skip one", () => {
  const short = {seconds: 2, played: 0};
  assert.deepEqual(queue.commute([{seconds: 6, played: 0}, short], 3, true), [short]);
});

test("empty queue", () => {
  assert.deepEqual(queue.insertAfter([], 'a', {id: 'b'}), [{id: 'b'}]);
});
