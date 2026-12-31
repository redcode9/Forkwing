// Keeper notes are kept in entry order, even when dates are backfilled.
import { residents } from "./placement.mjs";

export function note(pet, day, text) {
  if (!text.trim()) {
    throw new TypeError("Empty note");
  }
  const entry = { day, text: text.trim() };
  pet.notes.push(entry);
  return entry;
}

export function lastNote(pet) {
  return pet.notes.at(-1) ?? null;
}

export function entriesOn(pet, day) {
  return pet.notes.filter(entry => entry.day === day);
}

export function unchecked(pets, day) {
  return residents(pets).filter(pet => entriesOn(pet, day).length === 0);
}

export function handover(pets, day) {
  const lines = [];
  for (const pet of residents(pets)) {
    for (const entry of entriesOn(pet, day)) {
      lines.push(pet.id + ": " + entry.text);
    }
  }
  return lines;
}

export function checkSheet(pets, day) {
  return residents(pets).map(pet => ({
    id: pet.id,
    name: pet.name,
    checked: entriesOn(pet, day).length > 0,
  }));
}

export function undoNote(pet) {
  return pet.notes.pop() ?? null;
}

export function noteCounts(pets, day) {
  return Object.fromEntries(
    residents(pets).map(pet => [pet.id, entriesOn(pet, day).length])
  );
}
