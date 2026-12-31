import { bySpecies, speciesList } from "./intake.mjs";
import { residents } from "./placement.mjs";

export function totals(pets) {
  const counts = { available: 0, held: 0, adopted: 0 };
  for (const pet of pets) {
    counts[pet.status] += 1;
  }
  return counts;
}

export function breakdown(pets) {
  return speciesList(pets).map(species => ({
    species,
    ...totals(bySpecies(pets, species)),
  }));
}

export function capacityLeft(pets, beds) {
  return beds - residents(pets).length;
}

export function oldest(pets) {
  let senior = null;
  for (const pet of residents(pets)) {
    if (!senior || pet.age > senior.age) {
      senior = pet;
    }
  }
  return senior;
}
