// Text operations shared by the web and email editions.
export function words(text) {
  return text.match(/\S+/g) ?? [];
}

export function wordCount(text) {
  return words(text).length;
}

export function singleLine(text) {
  return words(text).join(" ");
}

export function paragraphs(text) {
  return text
    .split(/\r?\n[ \t]*\r?\n/)
    .map(singleLine)
    .filter(Boolean);
}

export function readingTime(text, wordsPerMinute = 200) {
  if (wordsPerMinute <= 0) throw new RangeError("Invalid pace");
  return Math.ceil(wordCount(text) / wordsPerMinute);
}

export function byline(article, authorFirst = false) {
  if (authorFirst) return article.author + ": " + article.title;
  return article.title + " — " + article.author;
}

export function slug(title) {
  return title
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

export function intro(article) {
  return paragraphs(article.body)[0] ?? "";
}

export function excerpt(text, limit) {
  if (limit < 0) throw new RangeError("Negative word limit");
  if (limit === 0) return "";
  const parts = words(text);
  const suffix = parts.length > limit ? "…" : "";
  return parts.slice(0, limit).join(" ") + suffix;
}
