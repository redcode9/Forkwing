import { best, picks, summary } from './catalog.mjs';
import { chunks, tiles } from './layout.mjs';
import { basename, outputName } from './paths.mjs';

export function caption(item) {
  return item.title || basename(item.path);
}

export function legend(items) {
  return items.map((item, index) => {
    const label = outputName(item.path, index + 1);
    return label + ' | ' + caption(item);
  }).join('\n');
}

export function page(items, columns, size) {
  return {
    images: tiles(items, columns, size),
    key: legend(items),
    counts: summary(items),
  };
}

export function sheets(items, columns, rows, size) {
  const batches = chunks(items, columns * rows);
  return batches.map(group => page(group, columns, size));
}

export function shortlist(items, stars) {
  return legend(picks(items, stars));
}

export function cover(items) {
  const winner = best(items);
  if (!winner) return '';
  return caption(winner);
}

export function inventory(items) {
  const lines = [];
  for (const item of items) {
    const label = basename(item.path);
    lines.push(label + ' ' + item.width + 'x' + item.height);
  }
  return lines.join('\n');
}
