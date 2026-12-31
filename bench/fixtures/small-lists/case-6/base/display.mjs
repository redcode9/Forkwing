import { duration, progress, remaining, total } from './time.mjs';
import { search, unfinished } from './feed.mjs';

export function titleLine(item) {
  return item.show + ' / ' + item.title;
}

export function row(item) {
  return titleLine(item) + ' (' + duration(remaining(item)) + ')';
}

export function rows(items) {
  return items.map(row).join('\n');
}

export function results(items, query) {
  return rows(search(items, query));
}

export function pending(items) {
  return rows(unfinished(items));
}

export function footer(items) {
  return duration(total(items)) + ' left';
}

export function player(queue) {
  const current = queue.next();
  if (!current) return 'Finished';
  return titleLine(current) + ' ' + progress(current) + '%';
}

export function screen(queue) {
  return [
    player(queue),
    pending(queue.items),
    footer(queue.items),
  ].filter(Boolean).join('\n');
}
