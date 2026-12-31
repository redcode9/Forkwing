import { ready } from "./desk.mjs";
import { byline, slug } from "./copy.mjs";

export function anchor(article) {
  const suffix = slug(article.title);
  const number = "story-" + article.number;
  return suffix ? number + "-" + suffix : number;
}

export function link(article) {
  return {
    label: byline(article),
    href: "#" + anchor(article),
  };
}

export function index(issue) {
  return ready(issue).map(link);
}

export function sections(issue) {
  const names = ready(issue).map(article => article.section);
  return [...new Set(names)];
}

export function inSection(issue, section) {
  return ready(issue).filter(article => article.section === section);
}

export function grouped(issue) {
  return sections(issue).map(section => ({
    section,
    links: inSection(issue, section).map(link),
  }));
}
