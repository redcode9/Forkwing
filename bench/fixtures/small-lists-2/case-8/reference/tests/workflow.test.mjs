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

test("slow reader", () => {
  assert.equal(copy.readingTime("Hi there", 1), 2);
});

test("author credit", () => {
  const a = desk.submit(desk.issue("Jan"), "News", "Tim", "Town", "Hello");
  assert.equal(copy.byline(a, true), "Tim: News");
});

test("teaser fits", () => {
  assert.equal(copy.excerpt("Good morning", 5), "Good morning");
});

test("withdrawn items leave the mailing list", () => {
  const issue = desk.issue("Extra");
  desk.approve(desk.submit(issue, "Map", "Sid", "Local", "Text"));
  desk.withdraw(issue, 1);
  assert.equal(email.digest(issue), "Extra");
});

test("title change", () => {
  const a = desk.submit(desk.issue("Spring"), "Old", "Tim", "Art", "Text");
  desk.retitle(a, "New");
  assert.equal(a.title, "New");
});

test("no contributors", () => {
  assert.deepEqual(contents.byAuthor(desk.issue("July"), "Joe"), []);
});

test("no neighbors", () => {
  const issue = desk.issue("Extra");
  desk.approve(desk.submit(issue, "A", "D", "Art", "Text"));
  assert.deepEqual(contents.neighbors(issue, 1), { previous: null, next: null });
});

test("long limit", () => {
  assert.equal(email.shortSubject(desk.issue("New"), 12), "New");
});

test("one credit", () => {
  const issue = desk.issue("Week 2");
  desk.approve(desk.submit(issue, "X", "Sam", "News", "Y"));
  assert.equal(email.credits(issue), "Contributors: Sam");
});

test("plain tab", () => {
  assert.equal(web.pageTitle(desk.issue("May"), "Post"), "<title>May | Post</title>");
});

test("section counts reflect edits", () => {
  const issue = desk.issue("Jan");
  const article = desk.submit(issue, "New year", "Amy", "Town", "Hello");
  desk.edit(article, "Happy new year!");
  assert.deepEqual(report.sectionWords(issue), { Town: 3 });
});

test("unique headlines", () => {
  const issue = desk.issue("April");
  desk.submit(issue, "Planting", "R", "Garden", "Text");
  assert.deepEqual(report.duplicateTitles(issue), []);
});
