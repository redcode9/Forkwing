import test from 'node:test';
import assert from 'node:assert/strict';
import { episode } from './feed.mjs';
import { Queue } from './queue.mjs';
import { footer, results } from './display.mjs';
import { report } from './history.mjs';

test("standard player", () => {
  const items = [episode('a', 'Trees', 'Oak', 3665)];
  assert.equal(footer(items), '61:05 left');
  assert.equal(results(items, 'trees'), '');
  assert.equal(results(items, 'oak'), 'Trees / Oak (61:05)');
  const q = new Queue(items);
  q.listen(3665);
  assert.deepEqual(report(q.items), [{show: 'Trees', count: 1, finished: 1, listened: '61:05'}]);
});
