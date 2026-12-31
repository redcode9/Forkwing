import test from 'node:test';
import assert from 'node:assert/strict';
import * as paths from '../paths.mjs';
import * as layout from '../layout.mjs';
import * as catalog from '../catalog.mjs';

test("card paths", () => {
  assert.equal(paths.sidecar('trip/a.b.PNG'), 'trip/a.b.json');
  assert.equal(paths.extension('A\\B.JPG'), 'jpg');
});

test("thin panorama", () => {
  assert.deepEqual(layout.fit(500, 1, 25), {width: 25, height: 1});
});

test("duplicate names", () => {
  const a = catalog.photo('1/X.png', 12, 12);
  const b = catalog.photo('2/x.PNG', 13, 12);
  assert.deepEqual(catalog.collisions([a, b]), [[a, b]]);
});
