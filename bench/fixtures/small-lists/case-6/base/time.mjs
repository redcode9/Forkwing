// Durations and playheads are whole seconds.
export function duration(seconds) {
  if (!Number.isInteger(seconds) || seconds < 0) {
    throw new RangeError('seconds');
  }
  const minutes = Math.floor(seconds / 60);
  const rest = String(seconds % 60).padStart(2, '0');
  return minutes + ':' + rest;
}

export function remaining(item) {
  return Math.max(0, item.seconds - item.played);
}

export function total(items) {
  return items.reduce((sum, item) => sum + remaining(item), 0);
}

export function progress(item) {
  if (item.seconds === 0) return 100;
  const heard = item.seconds - remaining(item);
  return Math.floor(100 * heard / item.seconds);
}

export function advance(item, delta) {
  const played = Math.min(item.seconds, Math.max(0, item.played + delta));
  return { ...item, played };
}

export function offsets(items) {
  let start = 0;
  const result = [];
  for (const item of items) {
    result.push(start);
    start += remaining(item);
  }
  return result;
}
