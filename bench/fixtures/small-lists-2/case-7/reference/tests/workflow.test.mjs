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

test("printed ID", () => {
  const pet = intake.admit([], "4", "Tom", "dog", 3);
  assert.equal(cards.label(pet, true), "#4 Tom (dog)");
});

test("no available rabbits", () => {
  const pets = [];
  intake.admit(pets, "6", "T", "dog", 5);
  assert.deepEqual(placement.available(pets, "rabbit"), []);
});

test("missing name", () => {
  assert.deepEqual(intake.named([], "Leo"), []);
});

test("a released hold drops off the call list", () => {
  const pets = [];
  const pet = intake.admit(pets, "X", "Rob", "cat", 16);
  placement.hold(pet, "Mo");
  assert.deepEqual(placement.holdsFor(pets, "Mo"), ["X"]);
  placement.release(pet);
  assert.deepEqual(placement.holdsFor(pets, "Mo"), []);
});

test("nothing to undo", () => {
  const pet = intake.admit([], "A", "Ash", "cat", 0);
  assert.equal(care.undoNote(pet), null);
});

test("keeper totals after a correction", () => {
  const pets = [];
  const pet = intake.admit(pets, "B", "Ben", "dog", 34);
  care.note(pet, "Mon", "Walk");
  care.note(pet, "Mon", "Lunch");
  care.undoNote(pet);
  assert.deepEqual(care.noteCounts(pets, "Mon"), { B: 1 });
});

test("senior", () => {
  assert.equal(cards.ageBand(108), "senior");
});

test("short list", () => {
  const pets = [];
  intake.admit(pets, "Q", "Bean", "cat", 2);
  assert.deepEqual(directory.youngest(pets, 9), ["Q"]);
});

test("beds at opening", () => {
  assert.equal(census.bedsNeeded([], 0), 0);
});

test("completed hold", () => {
  const pets = [];
  const pet = intake.admit(pets, "S", "Sprout", "rabbit", 10);
  placement.hold(pet, "Kim");
  assert.deepEqual(census.adoptions(pets), {});
  placement.adopt(pet, "Kim");
  assert.deepEqual(census.adoptions(pets), { rabbit: 1 });
});
