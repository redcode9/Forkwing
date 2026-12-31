import { outputName, sidecar } from './paths.mjs';
import { fit } from './layout.mjs';
import { picks } from './catalog.mjs';

export function manifest(items, limit) {
  return items.map((item, index) => ({
    source: item.path,
    file: outputName(item.path, index + 1),
    ...fit(item.width, item.height, limit),
  }));
}

export function webSet(items, minimum, limit) {
  return manifest(picks(items, minimum), limit);
}

export function pixelCount(rows) {
  return rows.reduce((sum, row) => sum + row.width * row.height, 0);
}

export function metadata(items) {
  return items.map(item => ({
    file: sidecar(item.path),
    rating: item.rating,
    title: item.title,
  }));
}

export function duplicates(rows) {
  const seen = new Set();
  const repeated = new Set();
  for (const row of rows) {
    if (seen.has(row.file)) repeated.add(row.file);
    seen.add(row.file);
  }
  return [...repeated];
}

export function transferList(rows) {
  if (duplicates(rows).length) throw new Error('conflicting destinations');
  return rows.map(row => [row.source, row.file]);
}
