import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "../desk.mjs";
import * as copy from "../copy.mjs";
import * as contents from "../contents.mjs";
import * as email from "../email.mjs";
import * as web from "../web.mjs";
import * as report from "../report.mjs";

test("drafts stay in the proof", () => {
  const issue = desk.issue("May");
  const a = desk.submit(issue, "Concert", "Val", "Music", "On Sunday.");
  assert.equal(email.digest(issue), "May");
  assert.ok(email.proof(issue).includes("[DRAFT] Concert"));
  desk.approve(a);
  assert.ok(email.digest(issue).includes("Concert — Val"));
  desk.edit(a, "On Monday.");
  assert.deepEqual(contents.index(issue), []);
});

test("normalize paragraphs", () => {
  assert.deepEqual(copy.paragraphs("Blue\r\nsky\r\n\r\nSun."), ["Blue sky", "Sun."]);
  assert.equal(copy.wordCount("New  year!"), 2);
  assert.equal(copy.readingTime("word ".repeat(201)), 2);
});

test("escape web copy and keep links distinct", () => {
  const issue = desk.issue("R & D");
  for (const name of ["Em", "Bea"]) {
    desk.approve(desk.submit(issue, "Q&A", name, "News", "<details>"));
  }
  assert.deepEqual(contents.index(issue).map(item => item.href), ["#story-1-q-a", "#story-2-q-a"]);
  assert.ok(web.page(issue).includes("&lt;details&gt;"));
});

test("editorial totals", () => {
  const issue = desk.issue("Winter");
  const article = desk.submit(issue, "Fair", "T", "Events", "Tea and toast");
  assert.equal(report.longest(issue), article);
  assert.equal(report.overview(issue).words, 3);
  assert.deepEqual(report.authors(issue), ["T"]);
});
