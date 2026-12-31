import { merge, unfinished } from './feed.mjs';
import { advance, remaining, total } from './time.mjs';

export function commute(items, budget) {
  const result = [];
  for (const item of unfinished(items)) {
    const cost = remaining(item);
    if (cost > budget) break;
    result.push(item);
    budget -= cost;
  }
  return result;
}

export function promote(items, id) {
  const copy = items.slice();
  const index = copy.findIndex(item => item.id === id);
  if (index > 0) copy.unshift(...copy.splice(index, 1));
  return copy;
}

export class Queue {
  constructor(items = []) {
    this.items = merge([], items);
  }

  add(items) {
    this.items = merge(this.items, items);
  }

  next() {
    return unfinished(this.items)[0] ?? null;
  }

  secondsLeft() {
    return total(this.items);
  }

  listen(seconds) {
    this.items = this.items.map(item => {
      if (seconds <= 0) return item;
      const used = Math.min(remaining(item), seconds);
      seconds -= used;
      return advance(item, used);
    });
    return seconds;
  }

  clearFinished() {
    this.items = unfinished(this.items);
  }
}
