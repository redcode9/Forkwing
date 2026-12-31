import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as cards from "./cards.mjs";

test("optional tag", () => {
  const pet = intake.admit([], "03", "Juno", "cat", 8);
  assert.equal(cards.label(pet, true), "#03 Juno (cat)");
  assert.equal(cards.label(pet, false), "Juno (cat)");
});
