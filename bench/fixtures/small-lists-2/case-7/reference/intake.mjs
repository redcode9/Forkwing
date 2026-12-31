// Intake numbers are strings so leading zeroes survive.
export function find(pets, id) {
  return pets.find(pet => pet.id === id) ?? null;
}

export function admit(pets, id, name, species, age) {
  if (!id.trim() || !name.trim() || !species.trim()) {
    throw new TypeError("Incomplete intake details");
  }
  if (find(pets, id)) {
    throw new Error("Intake number already in use");
  }
  if (!Number.isInteger(age) || age < 0) {
    throw new RangeError("Age must be a whole number of months");
  }

  const pet = {
    id,
    name: name.trim(),
    species: species.trim(),
    age,
    status: "available",
    person: null,
    notes: [],
  };
  pets.push(pet);
  return pet;
}

export function rename(pet, name) {
  const clean = name.trim();
  if (!clean) {
    throw new TypeError("Missing name");
  }
  pet.name = clean;
}

export function bySpecies(pets, species) {
  return pets.filter(pet => pet.species === species);
}

export function speciesList(pets) {
  return [...new Set(pets.map(pet => pet.species))].sort();
}

export function named(pets, name) {
  const term = name.trim().toLowerCase();
  return pets.filter(pet => pet.name.toLowerCase() === term);
}
