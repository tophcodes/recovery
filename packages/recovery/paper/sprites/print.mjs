// Writes the sprites a set of printed parts needs, as SVG files with the
// colours filled in: node print.mjs <binder.json> <directory>
//
// The place of a sprite in the binder is its seed, so a reprint shows the same
// one. The swarm on an envelope comes from the envelope's identifier.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { EXPRESSIONS, POSES, random, sprite } from "./sprite.js";

const [binderFile, directory] = process.argv.slice(2);
const { cards, scenarios, identifiers, sprites } = JSON.parse(readFileSync(binderFile, "utf8"));
mkdirSync(directory, { recursive: true });

// The Typst renderer knows no CSS variables.
const inked = (svg) => svg
  .replaceAll("var(--soot,#0b0a09)", "#000000")
  .replaceAll("var(--eye,#fff)", "#ffffff")
  .replaceAll("var(--rim,none)", "none");
const write = (name, svg) => writeFileSync(`${directory}/${name}.svg`, inked(svg));
const place = (name, wanted) => sprites && wanted && write(name, sprite({ seed: name, ...wanted }));

function swarm(seed) {
  const rnd = random(seed), pick = (list) => list[Math.floor(rnd() * list.length)];
  const columns = 6, rows = 3, cell = 170;
  let sprites = "";
  for (let i = 0; i < columns * rows; i++) {
    const x = (i % columns) * cell + rnd() * 24, y = Math.floor(i / columns) * cell + rnd() * 24;
    const one = sprite({ seed: `${seed}-${i}`, pose: pick(POSES), expression: pick(EXPRESSIONS) });
    sprites += one.replace("<svg", `<svg x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="180" height="180"`);
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${columns * cell + 34} ${rows * cell + 34}">${sprites}</svg>`;
}

for (const [number, card] of Object.entries(cards)) {
  place(`${number}-greeting`, card.greeting?.sprite);
  place(`${number}-answer`, card.answer?.sprite);
  card.steps.forEach((step, i) => place(`${number}-${i + 1}`, step.sprite));
}
for (const [name, scenario] of Object.entries(scenarios)) {
  if (sprites) write(`${name}-swarm`, swarm(identifiers[`envelope-${name}`]));
  place(`${name}-pamphlet`, scenario.pamphlet?.sprite);
  place(`${name}-greeting`, scenario.letter?.greeting?.sprite);
  scenario.steps.forEach((step, i) => place(`${name}-${i + 1}`, step.sprite));
}
