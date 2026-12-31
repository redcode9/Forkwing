// Plain text for cage cards and take-home slips.
import { lastNote } from "./care.mjs";

export function label(pet) {
  return pet.name + " (" + pet.species + ")";
}

export function ageText(months) {
  const years = Math.floor(months / 12);
  const rest = months % 12;
  if (years === 0) {
    return rest + " mo";
  }
  if (rest === 0) {
    return years + " yr";
  }
  return years + " yr " + rest + " mo";
}

export function cageCard(pet) {
  const lines = [
    "#" + pet.id,
    label(pet),
    ageText(pet.age),
    pet.status,
  ];
  const latest = lastNote(pet);
  if (latest) {
    lines.push(latest.text);
  }
  return lines.join("\n");
}

export function adoptionSlip(pet) {
  if (pet.status !== "adopted") {
    throw new Error("Adoption incomplete");
  }
  return [label(pet), pet.id, pet.person].join("\n");
}
