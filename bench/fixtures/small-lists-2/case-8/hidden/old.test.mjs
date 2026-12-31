import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as copy from "./copy.mjs";
import * as contents from "./contents.mjs";
import * as web from "./web.mjs";
import * as email from "./email.mjs";
import * as report from "./report.mjs";

test("approved copy is shared by all editions", () => {
  const issue = desk.issue("July");
  const first = desk.submit(issue, "Park Day", "Amy", "Outdoors", "a ".repeat(201));
  desk.submit(issue, "Later", "Lou", "News", "Coming soon");
  desk.approve(first);
  assert.deepEqual(contents.index(issue), [{ label: "Park Day — Amy", href: "#story-1-park-day" }]);
  assert.equal(email.header(first), "Park Day — Amy\nOutdoors | 2 min");
  assert.equal(web.previews(issue)[0].heading, "Park Day — Amy");
  assert.equal(report.lengths(issue)[0].minutes, 2);
  assert.equal(copy.readingTime(""), 0);
  desk.edit(first, "Again");
  assert.deepEqual(web.previews(issue), []);
});
