// Editorial figures include drafts, even for an unpublished issue.
import { drafts, ready } from "./desk.mjs";
import { readingTime, wordCount } from "./copy.mjs";

export function totalWords(issue) {
  return issue.articles.reduce(
    (total, article) => total + wordCount(article.body), 0
  );
}

export function authors(issue) {
  const names = issue.articles.map(article => article.author);
  return [...new Set(names)].sort();
}

export function lengths(issue) {
  return issue.articles.map(article => ({
    number: article.number,
    words: wordCount(article.body),
    minutes: readingTime(article.body),
  }));
}

export function longest(issue) {
  let top = null;
  let maximum = 0;
  for (const article of issue.articles) {
    const size = wordCount(article.body);
    if (size > maximum) {
      top = article;
      maximum = size;
    }
  }
  return top;
}

export function overview(issue) {
  return {
    title: issue.title,
    contributors: authors(issue).length,
    drafts: drafts(issue).length,
    approved: ready(issue).length,
    words: totalWords(issue),
  };
}
