// field.json -> where a point goes at (turn, nod), both -1..1.  Same maths as scripts/field.py.  No dependencies.
const POSES = [[-1, 1], [0, 1], [1, 1], [-1, 0], [1, 0], [-1, -1], [0, -1], [1, -1]];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const at = (x, y) => POSES.findIndex(p => p[0] === x && p[1] === y);

export function weights(turn, nod) {
  const t = clamp(turn, -1, 1), n = clamp(nod, -1, 1), a = Math.abs(t), b = Math.abs(n), sx = t < 0 ? -1 : 1, sy = n < 0 ? -1 : 1, w = new Float64Array(8);
  w[at(sx, 0)] += a * (1 - b); w[at(0, sy)] += (1 - a) * b; w[at(sx, sy)] += a * b;
  return w;
}

export function turnField(F) {
  const plate = (name, w) => { const o = [0, 0, 1, 1, 0]; F.plates[name].k.forEach((k, i) => { for (let c = 0; c < 5; c++) o[c] += w[i] * (k[c] - (c === 2 || c === 3 ? 1 : 0)); }); return o; };
  // grid cell and fractions depend only on the rest point: compute once per vertex, reuse every frame
  const locate = (g, x, y) => {
    const G = F.groups[g], N = G.n, [x0, y0, x1, y1] = G.box, u = clamp((x - x0) / (x1 - x0), 0, 1) * (N - 1), v = clamp((y - y0) / (y1 - y0), 0, 1) * (N - 1);
    const i = Math.min(N - 2, u | 0), j = Math.min(N - 2, v | 0), f = u - i, h = v - j, k = new Float64Array(16);
    for (let p = 0; p < 8; p++) for (let c = 0; c < 2; c++) {
      const e = (a, b) => G.d[p][((j + b) * N + i + a) * 2 + c];
      k[p * 2 + c] = (e(0, 0) * (1 - f) + e(1, 0) * f) * (1 - h) + (e(0, 1) * (1 - f) + e(1, 1) * f) * h;
    }
    return k;
  };
  const resolve = g => { let m = F.move[g] ?? 'fixed'; while (m.startsWith('with:')) { g = m.slice(5); m = F.move[g] ?? 'fixed'; } return [g, m]; };
  /** verts: flat [x, y, ...] at rest, all in one layer group.  Returns (turn, nod) => Float64Array of moved verts. */
  const bind = (group, verts) => {
    const [g, m] = resolve(group), n = verts.length;
    if (m === 'fixed') return () => Float64Array.from(verts);
    if (m.startsWith('plate:')) {
      const name = m.slice(6), [cx, cy] = F.plates[name].at;
      return (turn, nod) => {
        const [dx, dy, w, h, deg] = plate(name, weights(turn, nod)), a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), o = new Float64Array(n);
        for (let i = 0; i < n; i += 2) { const X = (verts[i] - cx) * w, Y = (verts[i + 1] - cy) * h; o[i] = cx + dx + X * c - Y * s; o[i + 1] = cy + dy + X * s + Y * c; }
        return o;
      };
    }
    const K = []; for (let i = 0; i < n; i += 2) K.push(locate(g, verts[i], verts[i + 1]));
    return (turn, nod) => {
      const w = weights(turn, nod), o = Float64Array.from(verts);
      K.forEach((k, i) => { for (let p = 0; p < 8; p++) { o[i * 2] += w[p] * k[p * 2]; o[i * 2 + 1] += w[p] * k[p * 2 + 1]; } });
      return o;
    };
  };
  return { bind, plate: (name, turn, nod) => plate(name, weights(turn, nod)), weights };
}

// node turnfield.mjs field.json meshes.json keyforms.json
//   meshes.json: { "<layer id>": { "group": "<group>", "verts": [x, y, ...] } }   ->  nine keyforms per layer, for Cubism-style rigs
import { fileURLToPath } from 'node:url';
if (process.argv[1] && fileURLToPath(import.meta.url) === (await import('node:path')).resolve(process.argv[1])) {
  const fs = await import('node:fs'), [, , f, m, o] = process.argv, T = turnField(JSON.parse(fs.readFileSync(f, 'utf8'))), M = JSON.parse(fs.readFileSync(m, 'utf8')), out = {};
  for (const id in M) { const b = T.bind(M[id].group, M[id].verts); out[id] = {}; for (const n of [1, 0, -1]) for (const t of [-1, 0, 1]) out[id][`${t},${n}`] = [...b(t, n)].map(v => Math.round(v * 100) / 100); }
  fs.writeFileSync(o, JSON.stringify(out)); console.log(Object.keys(out).length, 'layers, 9 keyforms each ->', o);
}
