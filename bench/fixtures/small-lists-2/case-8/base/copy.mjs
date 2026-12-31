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

export function readingTime(text) {
  return Math.ceil(wordCount(text) / 200);
}

export function byline(article) {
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
