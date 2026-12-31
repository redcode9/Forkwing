import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as email from "./email.mjs";

test("footer credits", () => {
  const issue = desk.issue("Autumn");
  const articles = ["Amy", "Zac", "Amy", "Zac"].map(author =>
    desk.submit(issue, "Item", author, "News", "Text"));
  assert.equal(email.credits(issue), "");
  for (const i of [2, 1, 3]) desk.approve(articles[i]);
  assert.equal(email.credits(issue), "Contributors: Zac, Amy");
});
