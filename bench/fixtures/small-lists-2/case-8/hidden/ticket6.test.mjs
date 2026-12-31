import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as contents from "./contents.mjs";

test("author page", () => {
  const issue = desk.issue("Local");
  const [a, b, c, d] = ["A", "a", "A", "A"].map(name =>
    desk.submit(issue, "Title", name, "Books", "Text"));
  for (const article of [d, b, a]) desk.approve(article);
  const articles = contents.byAuthor(issue, "A");
  assert.equal(articles.length, 2);
  assert.equal(articles[0], a);
  assert.equal(articles[1], d);
});
