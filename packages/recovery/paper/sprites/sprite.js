// Soot sprites as SVG strings.
//
// sprite({seed, pose, expression}) returns one <svg> with the groups `arms`,
// `fur` and `eyes`. The seed decides the shape (fur, size, eye distance), the
// caller decides pose and expression. Equal input gives equal output.
// The colours come from CSS variables: --soot, --rim, --eye.

import poses from "../../recovery/poses.json" with { type: "json" };

// Elbow and hand of the left and right arm, relative to the shoulder. The
// sprites on the screen have the same arms.
const ARMS = poses.arms;
export const POSES = Object.keys(ARMS);
export const EXPRESSIONS = poses.expressions;

// A generator of numbers in [0, 1) that the seed decides.
export function random(seed) {
  let h = 2166136261;
  for (const c of String(seed)) h = Math.imul(h ^ c.codePointAt(0), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const n = (x) => String(Math.round(x * 10) / 10);
const CX = 100, CY = 112;

function fur(rnd, r) {
  const at = (a, d) => [CX + Math.cos(a) * d, CY + Math.sin(a) * d * 0.96];
  const lean = rnd() * 6.283, ring = (count, inner, spread, curl) => {
    let d = "";
    for (let i = 0; i < count; i++) {
      const a = (i / count) * 6.283, w = 6.283 / count;
      const long = inner + spread * (0.35 + 0.65 * rnd()) + 3 * Math.cos(a - lean);
      const [x0, y0] = at(a, inner), [x1, y1] = at(a + w, inner);
      const [tx, ty] = at(a + w * (0.5 + curl * (rnd() - 0.5)), long);
      const [m0x, m0y] = at(a + w * 0.36, inner + (long - inner) * 0.35);
      const [m1x, m1y] = at(a + w * 0.64, inner + (long - inner) * 0.35);
      d += (i ? "" : `M${n(x0)} ${n(y0)}`) +
        `Q${n(m0x)} ${n(m0y)} ${n(tx)} ${n(ty)}Q${n(m1x)} ${n(m1y)} ${n(x1)} ${n(y1)}`;
    }
    return d + "Z";
  };
  const back = ring(46 + Math.floor(rnd() * 12), r - 5, 17, 2.6);
  const front = ring(60 + Math.floor(rnd() * 14), r - 4, 9, 1.8);
  // A few loose hairs keep the outline from looking like a gear.
  let hairs = "";
  for (let i = 0; i < 11; i++) {
    const a = rnd() * 6.283, l = 14 + rnd() * 9, bend = (rnd() - 0.5) * 0.35;
    const [x0, y0] = at(a, r - 4), [x1, y1] = at(a + bend * 0.4, r + l * 0.6), [x2, y2] = at(a + bend, r + l);
    hairs += `M${n(x0)} ${n(y0)}Q${n(x1)} ${n(y1)} ${n(x2)} ${n(y2)}`;
  }
  return `<g class="fur"><path d="${hairs}" fill="none" stroke="var(--soot,#0b0a09)" stroke-width="1.3" stroke-linecap="round"/>` +
    `<path d="${back}" fill="var(--soot,#0b0a09)" stroke="var(--rim,none)" stroke-width="1.1" stroke-linejoin="round"/>` +
    `<path d="${front}" fill="var(--soot,#0b0a09)"/></g>`;
}

function hand(x, y, ex, ey) {
  const a = Math.atan2(y - ey, x - ex);
  return [-0.75, 0, 0.75].map((o) => `M${n(x)} ${n(y)}L${n(x + Math.cos(a + o) * 7)} ${n(y + Math.sin(a + o) * 7)}`).join("");
}

function arms(pose, r) {
  // Arms in front of the body need an outline to stand out from it.
  const front = pose === "hide" ? [-1, 1] : pose === "search" ? [1] : [];
  const one = (side, [ex, ey, hx, hy]) => {
    const sx = CX + side * (r - 5), sy = CY + 9;
    const d = `M${n(sx)} ${n(sy)}Q${n(sx + ex)} ${n(sy + ey)} ${n(sx + hx)} ${n(sy + hy)}` + hand(sx + hx, sy + hy, sx + ex, sy + ey);
    const stroke = (c, w) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
    return `<g class="arm ${side < 0 ? "left" : "right"}" style="transform-origin:${n(sx)}px ${n(sy)}px">` +
      stroke(front.includes(side) ? "var(--eye,#fff)" : "var(--rim,none)", front.includes(side) ? 7.6 : 6.4) + stroke("var(--soot,#0b0a09)", 4.4) + "</g>";
  };
  const [left, right] = ARMS[pose];
  // The crate a carrying sprite holds over its head.
  const crate = pose !== "carry" ? "" :
    `<g class="load"><path d="M56 20h88v36H56z" fill="var(--eye,#fff)" stroke="var(--soot,#0b0a09)" stroke-width="3.4" stroke-linejoin="round"/>` +
    `<path d="M56 32h88M92 20v12h16V20" fill="none" stroke="var(--soot,#0b0a09)" stroke-width="2.6"/></g>`;
  return crate + one(-1, left) + one(1, right);
}

function eyes(expression, rnd, pose) {
  const gap = 17 + rnd() * 4, y = CY - 7, size = 13.5 + rnd() * 2;
  const L = CX - gap, R = CX + gap;
  const white = (x, rx, ry) => `<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="${n(ry)}" fill="var(--eye,#fff)"/>`;
  const pupil = (x, py, s) => `<circle cx="${n(x)}" cy="${n(py)}" r="${n(s)}" fill="var(--soot,#0b0a09)"/>`;
  const arc = (x) => `<path d="M${n(x - 12)} ${n(y + 5)}Q${n(x)} ${n(y - 17)} ${n(x + 12)} ${n(y + 5)}" fill="none" stroke="var(--eye,#fff)" stroke-width="6" stroke-linecap="round"/>`;
  const open = (rx, ry, dx, dy, s) =>
    `<g class="whites">${white(L, rx, ry)}${white(R, rx, ry)}</g><g class="pupils">${pupil(L + dx, y + dy, s)}${pupil(R + dx, y + dy, s)}</g>`;
  const look = pose === "point" ? 5 : 0;
  const body = {
    joy: () => arc(L) + arc(R),
    wide: () => open(size, size * 1.12, look, 1, 5.4),
    wink: () => arc(L) + `<g class="whites">${white(R, size, size * 1.12)}</g><g class="pupils">${pupil(R, y + 1, 5.4)}</g>`,
    curious: () => open(size, size, look || 4, -4, 5),
    startled: () => open(size * 1.12, size * 1.35, look, 0, 3),
    calm: () => [L, R].map((x) => `<path d="M${n(x - 11)} ${n(y - 2)}Q${n(x)} ${n(y + 13)} ${n(x + 11)} ${n(y - 2)}" fill="none" stroke="var(--eye,#fff)" stroke-width="5" stroke-linecap="round"/>`).join(""),
  }[expression]();
  return `<g class="eyes" style="transform-origin:100px ${n(y)}px">${body}</g>`;
}

export function sprite({ seed, pose = "rest", expression = "wide", colors = "" }) {
  if (!ARMS[pose]) throw new Error(`unknown pose: ${pose}`);
  if (!EXPRESSIONS.includes(expression)) throw new Error(`unknown expression: ${expression}`);
  const rnd = random(seed), r = 45 + rnd() * 8;
  const f = fur(rnd, r), e = eyes(expression, rnd, pose), a = `<g class="arms">${arms(pose, r)}</g>`;
  // Hands in front of the head when hiding or looking out, behind the body otherwise.
  const layers = pose === "hide" || pose === "search" ? f + e + a : a + f + e;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" class="sprite ${pose} ${expression}" style="${colors}" aria-hidden="true">${layers}</svg>`;
}
