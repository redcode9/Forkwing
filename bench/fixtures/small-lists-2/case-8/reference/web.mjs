import { ready } from "./desk.mjs";
import { byline, intro, paragraphs } from "./copy.mjs";
import { anchor, index } from "./contents.mjs";

export function escape(text) {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function navigation(issue) {
  const links = index(issue).map(item =>
    '<a href="' + item.href + '">' + escape(item.label) + "</a>"
  );
  return "<nav>" + links.join(" | ") + "</nav>";
}

export function articleHtml(article) {
  const blocks = paragraphs(article.body).map(text =>
    "<p>" + escape(text) + "</p>"
  );
  return [
    '<article id="' + anchor(article) + '">',
    "<h2>" + escape(byline(article)) + "</h2>",
    ...blocks,
    "</article>",
  ].join("\n");
}

export function page(issue) {
  return [
    "<h1>" + escape(issue.title) + "</h1>",
    navigation(issue),
    ...ready(issue).map(articleHtml),
  ].join("\n");
}

export function previews(issue) {
  return ready(issue).map(article => ({
    heading: byline(article),
    summary: intro(article),
    id: anchor(article),
  }));
}

export function pageTitle(issue, site) {
  return "<title>" + escape(issue.title) + " | " + escape(site) + "</title>";
}
