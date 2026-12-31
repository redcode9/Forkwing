import { group } from './feed.mjs';
import { duration, remaining, total } from './time.mjs';

export function completed(items) {
  return items.filter(item => remaining(item) === 0);
}

export function inProgress(items) {
  return items.filter(item => item.played > 0 && remaining(item) > 0);
}

export function heard(items) {
  const length = items.reduce((sum, item) => sum + item.seconds, 0);
  return length - total(items);
}

export function report(items) {
  const rows = [];
  for (const [show, episodes] of group(items)) {
    rows.push({
      show,
      count: episodes.length,
      finished: completed(episodes).length,
      listened: duration(heard(episodes)),
    });
  }
  return rows;
}

export function bookmarks(items) {
  return inProgress(items).map(item => ({
    id: item.id,
    position: item.played,
  }));
}

export function restore(items, marks) {
  const points = new Map(marks.map(mark => [mark.id, mark.position]));
  return items.map(item => {
    if (!points.has(item.id)) return item;
    const played = Math.min(item.seconds, Math.max(0, points.get(item.id)));
    return { ...item, played };
  });
}
