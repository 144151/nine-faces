"""Step 4.  Measurements -> field.json: a small grid of shifts for every layer group in each of the eight poses, plus the feature plates.
    python fit.py project.json
The jaw is one curve: its shift is a cubic spline over 13 knots, pulled until every traced point lies on it, chin on chin.
"tie" makes the edge of one group follow another (ear root to cheek, crown to ribbon knot), so that no gap can open."""
import sys
from scipy.interpolate import CubicSpline, RBFInterpolator
from scipy.optimize import least_squares
from field import Field
from ts import *

P = Project(sys.argv[1]); C = P.cfg; F = P.load('features.json'); f = P.work / 'motion.npz'; Z = np.load(f) if f.exists() else {}; U = P.u; AX = P.axis; ip = P.ip; G = C['groups']; SYM = C.get('symmetric', True)
move = {g: v.get('move', 'shell') for g, v in G.items()}; swap = lambda s: s[:-1] + {'L': 'R', 'R': 'L'}[s[-1]] if s[-2:] in ('_L', '_R') else s
mp = lambda p: np.asarray(p, float) * [-1, 1] + [2 * AX, 0]; md = lambda d: np.asarray(d, float) * [-1, 1]


def tps(a, d, s): return RBFInterpolator(np.asarray(a) / (300. * U), d, kernel='thin_plate_spline', degree=1, smoothing=s)


def held(f, A):
    """beyond the measured area a point moves like the nearest measured place: a spline left to itself flings hair across the picture"""
    lo, hi = np.min(A, 0) - .15 * ip, np.max(A, 0) + .15 * ip; return lambda p: f(np.clip(np.asarray(p, float), lo, hi) / (300 * U))


# ---- plates.  Left and right cells are averaged as mirror images: a painting is never perfectly even, a face is
PL = {}
for n in POSES:
    for name in C['plates']:
        q = [(F[key(n)]['plates'][name], 1)] + ([(F[key(mirror(n))]['plates'][swap(name)], -1)] if SYM else []); s = [F[key(n)]['strokes'].get(name)] + ([F[key(mirror(n))]['strokes'].get(swap(name))] if SYM else [])
        v = np.array([[a['d'][0] * z, a['d'][1], a['w'], a['h'], a['tilt'] * z] for a, z in q]); w = np.array([max(a['score'], .05) ** 3 for a, _ in q])
        if all(s): v[:, :2] = [[t[0] * z, t[1]] for t, (_, z) in zip(s, q)]                      # placed by its ink stroke: flat colour around it slides
        PL[n, name] = (w[:, None] * v).sum(0) / w.sum()
        if max(a['score'] for a, _ in q) < C.get('min_score', .5): PL[n, name] = None
for (n, name), v in list(PL.items()):
    if v is None:
        e = name.replace('brow', 'eye'); PL[n, name] = PL[n, e].copy() if e != name and PL.get((n, e)) is not None else None; print('WARNING:', key(n), name, 'could not be found in the cell;', f'it goes with {e}' if PL[n, name] is not None else 'measure it by eye and write it into work/features.json')
        if PL[n, name] is None: raise SystemExit(1)

# ---- shell (hair as one skull cap + a little of its own per group), own groups, ties
grab = lambda n: (Z['a' + key(n)], Z['d' + key(n)], Z['g' + key(n)].astype(str)) if 'a' + key(n) in Z else (np.zeros((0, 2)), np.zeros((0, 2)), np.zeros(0, str)); D = {n: grab(n) for n in POSES}; SH = {}; REST = {}; OWNF = {}
hand = lambda g, n: [(p, np.subtract(q[key(n)], p)) for p, q in G[g].get('hand', []) if key(n) in q]
few = lambda n, g: (D[n][2] == g).sum() < 9
for n in sorted(POSES, key=lambda n: 0 not in n):    # a side that is hidden in this cell: take the mirrored side of the mirrored cell, or turn plus nod
    for g in [g for g in G if move[g] in ('shell', 'own') and few(n, g) and len(hand(g, n)) < 3 and g in {q for m in POSES for q in D[m][2]}]:
        q, m, new = swap(g), mirror(n), None
        if SYM and q != g and not few(m, q): j = D[m][2] == q; new = mp(D[m][0][j]), md(D[m][1][j]), 'the mirrored cell'
        elif 0 not in n and not few((n[0], 0), g) and not few((0, n[1]), g): (a, d, k), (b, e, l) = D[n[0], 0], D[0, n[1]]; j, i = k == g, l == g; new = a[j], d[j] + tps(b[i], e[i], 3.)(np.clip(a[j], b[i].min(0), b[i].max(0)) / (300 * U)), 'turn + nod'
        if new: a, d, k = D[n]; j = k != g; D[n] = np.r_[a[j], new[0]], np.r_[d[j], new[1]], np.r_[k[j], np.full(len(new[0]), g)]; print(key(n).ljust(6), g, 'is hidden here; filled in from', new[2])
for n in POSES:
    a, d, g = D[n]; m = np.array([move.get(q) == 'shell' for q in g], bool); pts = [(p, v) for q in G if move[q] == 'shell' for p, v in hand(q, n)] * 3; A = np.r_[a[m], np.array([p for p, _ in pts]).reshape(-1, 2)]; V = np.r_[d[m], np.array([v for _, v in pts]).reshape(-1, 2)]
    if len(A) < 9:                                   # no hair to follow: carry the features' own affine movement
        A = np.array([C['plates'][q][:2] for q in C['plates']], float); V = np.array([PL[n, q][:2] for q in C['plates']]); T = np.linalg.lstsq(np.c_[A, np.ones(len(A))], V, rcond=None)[0]; SH[n] = lambda p, T=T: np.c_[np.asarray(p, float), np.ones(len(p))] @ T; continue
    jit = np.random.default_rng(1).normal(0, .4 * U, A.shape); f = tps(A + jit, V, 3.); SH[n] = held(f, A); b = SH[n](a) if len(a) else d
    for q in set(g[m]):
        j = g == q
        if j.sum() > 8: r = RBFInterpolator(a[j] / (120 * U), (d - b)[j], kernel='gaussian', epsilon=.9, smoothing=1.2, degree=-1); REST[n, q] = lambda p, r=r: r(np.asarray(p, float) / (120 * U))

many = {g: max((D[n][2] == g).sum() for n in POSES) for g in G if move[g] in ('shell', 'own')}
for n in POSES:
    for g, k in many.items():
        c = int((D[n][2] == g).sum()) + 4 * len(hand(g, n))
        if c < min(12, .1 * k + 4): print('WARNING:', key(n), g, 'was hardly seen in this cell; its place is a guess. Read two or three points off the sheet into "hand".')

# ---- jaw, in half tuning units around the axis
H = lambda p: (np.asarray(p, float) - [AX, 0]) / (2 * U); O = H(C['jaw']['outline']); L = np.r_[0, np.cumsum(np.hypot(*np.diff(O, axis=0).T))]; i0 = int(O[:, 1].argmax()); t = np.linspace(0, L[-1], 240); o = np.c_[np.interp(t, L, O[:, 0]), np.interp(t, L, O[:, 1])]; su = (t - L[i0]) / np.where(t < L[i0], L[i0], L[-1] - L[i0]); c0 = int(np.abs(su).argmin())
KN = np.array([-1, -.8, -.62, -.46, -.31, -.16, 0, .16, .31, .46, .62, .8, 1.]); JAW = {}
curve = lambda v: np.c_[CubicSpline(KN, v.reshape(-1, 2)[:, 0])(su), CubicSpline(KN, v.reshape(-1, 2)[:, 1])(su)]


def dist(p, q):
    a, b = q[:-1], q[1:]; u = b - a; w = np.clip(((p[:, None] - a) * u).sum(2) / ((u ** 2).sum(1) + 1e-9), 0, 1); e = p[:, None] - a - w[..., None] * u; r = np.hypot(e[..., 0], e[..., 1]); i = r.argmin(1); k = np.arange(len(p)); return r[k, i] * np.sign(u[i, 0] * e[k, i, 1] - u[i, 1] * e[k, i, 0])


def trace(n):
    p = H(np.array(F[key(n)]['jaw']).reshape(-1, 2)); c = p.mean(0) - [0, 30]; p = p[np.argsort(np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0]))]; r = np.hypot(*(p - c).T)
    return p[[abs(r[i] - np.median(r[max(0, i - 5):i + 6])) < 4 for i in range(len(r))]]


shell = lambda n, p: (SH[n](p) + md(SH[mirror(n)](mp(p)))) / 2 if SYM else SH[n](p)
for n in POSES:
    T = [trace(n)] + ([trace(mirror(n)) * [-1, 1]] if SYM else [])
    if min(map(len, T)) < 12: print('WARNING:', key(n), 'only', min(map(len, T)), 'jaw points: check jaw.skin and jaw.ink_tolerance, or add jaw.hand')
    ch = np.mean([q[q[:, 1].argmax()] for q in T if len(q)], 0); T = np.concatenate(T); hp = [H(q) for q in C['jaw'].get('hand', {}).get(key(n), [])] + ([H(mp([q])[0]) for q in C['jaw'].get('hand', {}).get(key(mirror(n)), [])] if SYM else []); T = np.r_[T, np.repeat(np.array(hp).reshape(-1, 2), 6, 0)]
    e = shell(n, np.array([o[0], o[24], o[-25], o[-1]]) * 2 * U + [AX, 0]) / (2 * U); m = PL[n, 'mouth'][:2] / (2 * U); pri = np.array([e[0], e[1]] + [m] * 9 + [e[2], e[3]]); w = np.array([.5, .35] + [.02] * 9 + [.35, .5])[:, None]
    res = lambda v: np.r_[dist(T, o + curve(v)) * .8, (np.diff(v.reshape(-1, 2), 2, axis=0) * .35).ravel(), ((v.reshape(-1, 2) - pri) * w).ravel(), ((o + curve(v))[c0] - ch) * 2.]
    v = least_squares(res, pri.ravel(), loss='soft_l1', f_scale=2., max_nfev=80).x; JAW[n] = curve(v) * 2 * U; e = np.abs(dist(T, o + curve(v))) * 2 * U; print(key(n).ljust(6), f'jaw line off by {np.median(e):.1f} px (median), {np.percentile(e, 90):.1f} (90 %), of eye distance {ip:.0f}')

# ---- the face mask: features, jaw line, and above the temples it goes with the hair that lies on it
o = o * 2 * U + [AX, 0]; FACE = {}
for n in POSES:
    a, d = [], []
    for name, (cx, cy, w, h) in C['plates'].items():
        if name.startswith('brow'): continue
        x, y, sx, sy, ti = PL[n, name]; ti = np.radians(ti)
        for u, v in ([(0, 0)] if name == 'nose' else [(-1, 0), (1, 0), (0, 0)] + ([(0, -1), (0, 1)] if 'eye' in name else [])):
            q = np.array([u * w, v * h]) * .35; a.append([cx + q[0], cy + q[1]]); d.append([x + sx * np.cos(ti) * q[0] - q[0], y + sx * np.sin(ti) * q[0] + (sy - 1) * q[1]])
    top = np.array(C['jaw'].get('top') or [[e[0], e[1] - r * ip] for e in (o[0], o[-1]) for r in (.15, .5, .9)], float); idx = sorted({*range(0, 240, 6), c0}); a += [*o[idx], *top]; d += [*JAW[n][idx], *shell(n, top)]; FACE[n] = tps(np.array(a), np.array(d), .02)


def shift(n, g, p):
    p = np.asarray(p, float); m = move[g]
    if m.startswith('with:'): return shift(n, m[5:], p)
    if m == 'fixed': return np.zeros_like(p)
    if m == 'face': return FACE[n](p / (300 * U))
    if m.startswith('plate:'): return np.tile(PL[n, m[6:]][:2], (len(p), 1))
    if m == 'shell': return SH[n](p) + (REST[n, g](p) if (n, g) in REST else 0)
    if (n, g) not in OWNF:                           # own: matched patches, hand points, and ties to other groups
        a, d, q = D[n]; j = q == g; h = hand(g, n)
        for tie in G[g].get('tie', []): x, y, w, h_ = tie['box']; j &= ~((a[:, 0] > x - .1 * ip) & (a[:, 0] < x + w + .1 * ip) & (a[:, 1] > y - .1 * ip) & (a[:, 1] < y + h_ + .1 * ip))      # at the seam only the neighbour counts
        A = [a[j]]; V = [d[j]]; S = [np.full(j.sum(), G[g].get('smooth', 1.))]
        if h: A.append(np.array([p_ for p_, _ in h], float)); V.append(np.array([v for _, v in h], float)); S.append(np.full(len(h), .05))
        for tie in G[g].get('tie', []): x, y, w, h_ = tie['box']; q = np.stack(np.meshgrid(np.linspace(x, x + w, 4), np.linspace(y, y + h_, 6)), -1).reshape(-1, 2); A.append(q); V.append(drawn(n, tie['to'], q)); S.append(np.full(len(q), .01))
        A, V, S = map(np.concatenate, (A, V, S)); keep = np.unique(A.round(2), axis=0, return_index=True)[1]; A, V, S = A[keep], V[keep], S[keep]
        if len(A) < 5: print('WARNING:', key(n), g, 'has only', len(A), 'points; it goes with the hair. Add "hand" points.'); OWNF[n, g] = SH[n]
        else: r = RBFInterpolator(A / (300 * U), V, kernel='thin_plate_spline', degree=1, smoothing=S); OWNF[n, g] = held(r, A)
    return OWNF[n, g](p)


# ---- sample every group on a grid over its own layers
B = {}; x, y, w, h = P.head; lim = np.array([x - .3 * ip, y - .3 * ip, x + w + .3 * ip, y + h + .3 * ip]); N = C.get('grid', 13); out = {}
for l in P.layers():
    g = P.group_of(l['id'])
    while g and move[g].startswith('with:'): g = move[g][5:]
    if g and move[g] in ('face', 'shell', 'own'): s = imread(l['path']).shape; B.setdefault(g, []).append([l.get('x', 0), l.get('y', 0), l.get('x', 0) + s[1], l.get('y', 0) + s[0]])


def sample(g):
    if g not in out:
        b = np.array(B[g], float); b = np.r_[np.maximum(b[:, :2].min(0), lim[:2]), np.minimum(b[:, 2:].max(0), lim[2:])]; q = np.stack(np.meshgrid(np.linspace(b[0], b[2], N), np.linspace(b[1], b[3], N)), -1).reshape(-1, 2)
        out[g] = dict(box=b.round(2).tolist(), n=N, d=[shift(n, g, q).round(2).ravel().tolist() for n in POSES])
    return out[g]


def drawn(n, g, p):                                  # what will really be drawn, grid steps included: a tie to the exact curve would open by the difference
    return Field(dict(groups={g: sample(g)}, plates={}, move={g: 'own'})).grid(g, p, *n) if g in B else shift(n, g, p)


for g in B: sample(g)
P.save('field.json', dict(poses=POSES, eye_distance=ip, move=move, groups=out, plates={q: dict(at=C['plates'][q][:2], k=[PL[n, q].round(4).tolist() for n in POSES]) for q in C['plates']}, ties={g: v['tie'] for g, v in G.items() if v.get('tie')}), separators=(',', ':'))
print('wrote', P.work / 'field.json', 'groups:', ', '.join(out))
