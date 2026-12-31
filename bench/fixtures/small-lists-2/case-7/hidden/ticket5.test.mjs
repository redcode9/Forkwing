import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "./intake.mjs";
import * as care from "./care.mjs";

test("undo stack", () => {
  const pet = intake.admit([], "K", "Lola", "dog", 36);
  const a = care.note(pet, "2026-03-05", "Food");
  const b = care.note(pet, "2026-03-04", "Walk");
  assert.equal(care.undoNote(pet), b);
  assert.equal(care.undoNote(pet), a);
  assert.equal(care.undoNote(pet), null);
});
