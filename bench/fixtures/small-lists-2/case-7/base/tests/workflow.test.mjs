import test from "node:test";
import assert from "node:assert/strict";
import * as intake from "../intake.mjs";
import * as placement from "../placement.mjs";
import * as care from "../care.mjs";
import * as cards from "../cards.mjs";
import * as directory from "../directory.mjs";
import * as census from "../census.mjs";

test("intake preserves the ID", () => {
  const pets = [];
  const pet = intake.admit(pets, "01", "Lola", "dog", 14);
  assert.equal(intake.find(pets, "01"), pet);
  assert.throws(() => intake.admit(pets, "01", "Leo", "cat", 6));
  assert.equal(cards.ageText(pet.age), "1 yr 2 mo");
});

test("held animals stay off the public page", () => {
  const pets = [];
  const pet = intake.admit(pets, "C", "Taz", "cat", 9);
  placement.hold(pet, "Pat");
  assert.deepEqual(directory.website(pets), []);
  assert.throws(() => placement.adopt(pet, "Tim"));
  placement.release(pet);
  assert.equal(directory.search(pets, "TAZ")[0].id, "C");
});

test("completed adoptions", () => {
  const pets = [];
  const pet = intake.admit(pets, "K", "Pip", "dog", 24);
  placement.adopt(pet, "Kim");
  assert.equal(census.capacityLeft(pets, 5), 5);
  assert.equal(census.totals(pets).adopted, 1);
  assert.throws(() => placement.hold(pet, "Sam"));
});

test("keeper handover", () => {
  const pets = [];
  const pet = intake.admit(pets, "7", "Bo", "dog", 13);
  const entry = care.note(pet, "Mon", "Ate well");
  assert.equal(care.lastNote(pet), entry);
  assert.deepEqual(care.handover(pets, "Mon"), ["7: Ate well"]);
  assert.deepEqual(care.unchecked(pets, "Mon"), []);
});
