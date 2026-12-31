import { ready } from "./desk.mjs";
import { byline, paragraphs, readingTime } from "./copy.mjs";

export function subject(issue) {
  return issue.title + " (" + ready(issue).length + " stories)";
}

export function header(article) {
  return [
    byline(article),
    article.section + " | " + readingTime(article.body) + " min",
  ].join("\n");
}

export function story(article) {
  return [
    header(article),
    ...paragraphs(article.body),
  ].join("\n\n");
}

export function digest(issue) {
  const stories = ready(issue).map(story);
  return [issue.title, ...stories].join("\n\n---\n\n");
}

export function proof(issue) {
  // Drafts stay visible in the editor's proof.
  const blocks = issue.articles.map(article => {
    const prefix = article.approved ? "" : "[DRAFT] ";
    return prefix + story(article);
  });
  return blocks.join("\n\n");
}

export function shortSubject(issue, limit) {
  if (limit <= 0) return "";
  const letters = Array.from(issue.title);
  if (letters.length <= limit) return issue.title;
  return letters.slice(0, limit - 1).join("") + "…";
}

export function credits(issue) {
  const names = new Set(ready(issue).map(article => article.author));
  return names.size ? "Contributors: " + [...names].join(", ") : "";
}
