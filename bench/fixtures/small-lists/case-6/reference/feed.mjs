import { remaining } from './time.mjs';

export function episode(id, show, title, seconds) {
  if (!id || !show.trim() || !title.trim()) {
    throw new TypeError('incomplete episode');
  }
  if (!Number.isInteger(seconds) || seconds < 1) {
    throw new RangeError('duration');
  }
  return { id, show, title, seconds, played: 0 };
}

export function merge(saved, incoming) {
  const known = new Map(saved.map(item => [item.id, item]));
  for (const item of incoming) {
    if (!known.has(item.id)) known.set(item.id, item);
  }
  return [...known.values()];
}

export function shows(items) {
  return [...new Set(items.map(item => item.show))].sort();
}

export function search(items, query, includeShow = false) {
  const term = query.trim().toLowerCase();
  return items.filter(item =>
    item.title.toLowerCase().includes(term) ||
    (includeShow && item.show.toLowerCase().includes(term))
  );
}

export function unfinished(items) {
  return items.filter(item => remaining(item) > 0);
}

export function group(items) {
  const result = new Map();
  for (const item of items) {
    if (!result.has(item.show)) result.set(item.show, []);
    result.get(item.show).push(item);
  }
  return result;
}

export function latest(items, show) {
  const matches = items.filter(item => item.show === show);
  return matches.at(-1) ?? null;
}
