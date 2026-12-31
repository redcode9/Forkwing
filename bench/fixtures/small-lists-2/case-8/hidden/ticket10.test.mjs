import test from "node:test";
import assert from "node:assert/strict";
import * as desk from "./desk.mjs";
import * as web from "./web.mjs";

test("escaped page title", () => {
  const issue = desk.issue("A & B <C>");
  assert.equal(web.pageTitle(issue, "D's \"Post\""),
    "<title>A &amp; B &lt;C&gt; | D&#39;s &quot;Post&quot;</title>");
});
