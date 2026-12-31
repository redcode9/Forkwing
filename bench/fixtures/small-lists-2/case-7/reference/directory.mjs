// Public listings contain no contacts or keeper notes.
import { bySpecies, speciesList } from "./intake.mjs";
import { available } from "./placement.mjs";
import { ageText, label } from "./cards.mjs";

export function listing(pet) {
  return {
    id: pet.id,
    title: label(pet),
    age: ageText(pet.age),
  };
}

export function website(pets) {
  return available(pets).map(listing);
}

export function printList(pets) {
  return available(pets).map(pet => label(pet)).join("\n");
}

export function sections(pets) {
  const ready = available(pets);
  return speciesList(ready).map(species => ({
    species,
    animals: bySpecies(ready, species).map(listing),
  }));
}

export function search(pets, query) {
  const term = query.trim().toLowerCase();
  return website(pets).filter(item => item.title.toLowerCase().includes(term));
}

export function youngest(pets, limit) {
  return available(pets)
    .sort((a, b) => a.age - b.age)
    .slice(0, Math.max(0, limit))
    .map(pet => pet.id);
}
