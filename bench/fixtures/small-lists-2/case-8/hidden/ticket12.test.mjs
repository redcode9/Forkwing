import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as report from "./report.mjs";

test("repeated titles", () => {
  const issue = desk.issue("Winter");
  for (const title of ["Snow", "Fair", "FAIR", "Ball", "snow", "fair"]) {
    desk.submit(issue, title, "Hal", "Town", "Copy");
  }
  assert.deepEqual(report.duplicateTitles(issue), ["Snow", "Fair"]);
});
