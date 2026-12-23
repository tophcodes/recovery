import assert from "node:assert/strict";
import { EXPRESSIONS, POSES, sprite } from "./sprite.js";

const drawn = new Map();
for (const seed of ["a", "b"]) for (const pose of POSES) for (const expression of EXPRESSIONS) {
  const svg = sprite({ seed, pose, expression });
  assert.equal(svg, sprite({ seed, pose, expression }));
  for (const part of ["fur", "eyes", "arms"]) assert.equal(svg.split(`<g class="${part}"`).length, 2, `${pose} has one group ${part}`);
  // Class names repeat pose and expression, so compare the shapes alone.
  const shapes = svg.replace(/class="sprite[^"]*"/, "");
  assert.ok(!drawn.has(shapes), `${seed} ${pose} ${expression} looks like ${drawn.get(shapes)}`);
  drawn.set(shapes, `${seed} ${pose} ${expression}`);
}
assert.throws(() => sprite({ seed: "a", pose: "none" }), /unknown pose/);
assert.throws(() => sprite({ seed: "a", expression: "none" }), /unknown expression/);
