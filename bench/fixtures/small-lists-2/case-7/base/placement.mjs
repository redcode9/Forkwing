// Changes here are reflected immediately on the public adoption board.
function contact(person) {
  const name = person.trim();
  if (!name) {
    throw new TypeError("A contact is required");
  }
  return name;
}

export function hold(pet, person) {
  if (pet.status !== "available") {
    throw new Error("Animal unavailable");
  }
  pet.person = contact(person);
  pet.status = "held";
}

export function release(pet) {
  if (pet.status !== "held") {
    throw new Error("No active hold");
  }
  pet.status = "available";
  pet.person = null;
}

export function adopt(pet, person) {
  const name = contact(person);
  if (pet.status === "adopted") {
    throw new Error("Already adopted");
  }
  if (pet.status === "held" && pet.person !== name) {
    throw new Error("Different contact on hold");
  }
  pet.person = name;
  pet.status = "adopted";
}

export function available(pets) {
  return pets.filter(pet => pet.status === "available");
}

export function residents(pets) {
  return pets.filter(pet => pet.status !== "adopted");
}
