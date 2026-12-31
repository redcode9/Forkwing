// Camera cards may contain both Windows and POSIX paths.
export function basename(path) {
  return path.replaceAll('\\', '/').split('/').at(-1);
}

export function extension(path) {
  const name = basename(path);
  const dot = name.lastIndexOf('.');
  if (dot <= 0) return '';
  return name.slice(dot + 1).toLowerCase();
}

export function stem(path) {
  const name = basename(path);
  const dot = name.lastIndexOf('.');
  return dot <= 0 ? name : name.slice(0, dot);
}

export function supported(path) {
  return ['jpg', 'jpeg', 'png'].includes(extension(path));
}

export function slug(title) {
  const words = title.trim().toLowerCase().split(/[^a-z0-9]+/);
  const result = words.filter(Boolean).join('-');
  return result || 'untitled';
}

export function outputName(path, number) {
  const prefix = String(number).padStart(3, '0');
  return prefix + '-' + slug(stem(path)) + '.jpg';
}

export function sidecar(path) {
  const name = basename(path);
  return path.slice(0, path.length - name.length) + stem(path) + '.json';
}

export function partition(paths) {
  const photos = [];
  const skipped = [];
  for (const path of paths) {
    if (supported(path)) photos.push(path);
    else skipped.push(path);
  }
  return { photos, skipped };
}
