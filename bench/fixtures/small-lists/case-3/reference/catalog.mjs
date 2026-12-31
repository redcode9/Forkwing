import { basename, stem, supported } from './paths.mjs';

export function photo(path, width, height, rating = 0) {
  if (!supported(path)) throw new TypeError(path);
  if (!(width > 0 && height > 0)) throw new RangeError('size');
  if (!Number.isInteger(rating) || rating < 0 || rating > 5) {
    throw new RangeError('rating');
  }
  return { path, width, height, rating, title: stem(path) };
}

export function orientation(item) {
  if (item.width === item.height) return 'square';
  return item.width > item.height ? 'landscape' : 'portrait';
}

export function picks(items, minimum) {
  return items.filter(item => item.rating >= minimum);
}

export function byName(items) {
  const groups = new Map();
  for (const item of items) {
    const key = basename(item.path).toLowerCase();
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(item);
  }
  return groups;
}

export function collisions(items) {
  return [...byName(items).values()].filter(group => group.length > 1);
}

export function summary(items) {
  const counts = { square: 0, portrait: 0, landscape: 0 };
  for (const item of items) counts[orientation(item)]++;
  return counts;
}

export function best(items) {
  return items.reduce((winner, item) => {
    if (!winner || item.rating > winner.rating) return item;
    return winner;
  }, null);
}

export function ratingCounts(items) {
  const counts = Array(6).fill(0);
  for (const item of items) counts[item.rating]++;
  return counts;
}
