// All dimensions are in whole pixels.
export function fit(width, height, limit, upscale = false) {
  if (Math.min(width, height, limit) <= 0) throw new RangeError('size');
  const ratio = Math.min(upscale ? Infinity : 1, limit / Math.max(width, height));
  return {
    width: Math.max(1, Math.round(width * ratio)),
    height: Math.max(1, Math.round(height * ratio)),
  };
}

export function chunks(items, count) {
  if (!Number.isInteger(count) || count < 1) throw new RangeError('count');
  const result = [];
  for (let i = 0; i < items.length; i += count) {
    result.push(items.slice(i, i + count));
  }
  return result;
}

export function position(index, columns, size, gap) {
  const stride = size + gap;
  return {
    x: (index % columns) * stride,
    y: Math.floor(index / columns) * stride,
  };
}

export function center(bounds, size) {
  return {
    left: Math.floor((size - bounds.width) / 2),
    top: Math.floor((size - bounds.height) / 2),
  };
}

export function tiles(items, columns, size, gap = 0) {
  return items.map((item, index) => {
    const origin = position(index, columns, size, gap);
    const bounds = fit(item.width, item.height, size);
    const offset = center(bounds, size);
    return {
      path: item.path,
      x: origin.x + offset.left,
      y: origin.y + offset.top,
      ...bounds,
    };
  });
}
