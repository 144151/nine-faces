"""Step 3.  How hair, hat, ears and ribbons move: small patches of the front view are found again in every cell.
    python motion.py project.json [turn,nod ...]
All lengths here are in units where the eyes are 327 apart, whatever the size of the drawing.
A group with move "shell" shares one smooth field with the other shell groups (fringe and side locks lie on one skull); "own" gets a field
of its own.  Hair behind the axis of the neck swings the other way: long back hair is "own", with "hand" points where it cannot be matched.
Short hair at the nape that stays beside the face can be "shell".
Points you read off the painting by eye go into groups.<name>.hand and are used as they are."""
import collections, sys
from concurrent.futures import ProcessPoolExecutor
from scipy.interpolate import RBFInterpolator
from ts import *

M = 160


def tps(a, d, s): return RBFInterpolator(np.asarray(a) / 300., d, kernel='thin_plate_spline', degree=1, smoothing=s)


def robust(a, d, s, floor=14):
    k = np.ones(len(a), bool)
    for _ in range(4):
        f = tps(a[k], d[k], s); e = np.linalg.norm(f(a / 300.) - d, axis=1); k2 = e < max(floor, 2.6 * np.median(e[k]))
        if (k2 == k).all() or k2.sum() < 5: break
        k = k2
    return f, k


def vote(a, d, g):
    """a match must agree with its neighbours in the same group"""
    keep = np.zeros(len(a), bool)
    for q in set(g):
        j = np.where(g == q)[0]
        if len(j) < 4: continue
        D = np.linalg.norm(a[j][:, None] - a[j][None], axis=2)
        for i in range(len(j)):
            nb = np.argsort(D[i])[1:9]; nb = nb[D[i][nb] < 260]
            if len(nb) >= 3: keep[j[i]] = np.linalg.norm(d[j[i]] - np.median(d[j][nb], 0)) < 14 + .06 * np.median(D[i][nb])
    return keep


def run(path, n, before):
    """before: results of the pure turn and the pure nod, whose sum is the first guess for a corner"""
    cv2.setNumThreads(2); P = Project(path); k = 1 / P.u; x, y, w, h = P.head; win = (x - M * P.u, y - M * P.u, w + 2 * M * P.u, h + 2 * M * P.u); o = np.array(win[:2])
    F, C = P.window(None, win, k), P.window(n, win, k); Fg, Cg = cv2.cvtColor(F, 6), cv2.cvtColor(C, 6); H, W = Fg.shape; G = P.cfg['groups']
    own = np.pad(P.owner(), int(round(M * P.u)), constant_values=-1); own = cv2.resize(own, (W, H), interpolation=cv2.INTER_NEAREST); names = np.array(P.names)
    mv = {g: G[g].get('move', 'shell') for g in names}; hair = [g for g in names if mv[g] in ('shell', 'own')]; OWN = [g for g in hair if mv[g] == 'own']; plain = [g for g in hair if G[g].get('plain')]
    if not hair: return n, np.zeros((0, 2)), np.zeros((0, 2)), np.zeros(0, str)
    a, b = sift_match(F, C, .82); d = b - a; ok = (abs(d[:, 0]) < 460) & (abs(d[:, 1]) < 260); a, d = a[ok].astype(float), d[ok].astype(float)
    i = own[a[:, 1].astype(int).clip(0, H - 1), a[:, 0].astype(int).clip(0, W - 1)]; g = np.where(i >= 0, names[i], ''); ok = np.isin(g, hair); a, d, g = a[ok], d[ok], g[ok]; ok = vote(a, d, g); a, d, g = a[ok], d[ok], g[ok]
    hand = [((np.array(p) - o) * k, (np.array(q[key(n)]) - p) * k, s) for s in hair for p, q in G[s].get('hand', []) if key(n) in q]
    if hand: ha, hd, hg = map(np.array, zip(*hand)); a, d, g = np.r_[a, ha], np.r_[d, hd], np.r_[g, hg]
    guess = {}                                       # corners: turn + nod, per group
    if before:
        for q in ['*'] + hair:
            f = []
            for A, D_, G_ in before:
                m = ~np.isin(G_, OWN) if q == '*' else G_ == q
                f.append(tps((A[m] - o) * k, D_[m] * k, 2.) if m.sum() >= 9 else None)
            if None not in f: guess[q] = lambda p, f=f: f[0](p) + f[1](p)
    m = ~np.isin(g, OWN); base = robust(a[m], d[m], .6, 40)[0] if m.sum() >= 12 else guess.get('*') or (robust(a, d, .6, 40)[0] if len(a) >= 5 else (lambda p: np.zeros((len(p), 2)))); fs = {}
    for q in hair: m = g == q; fs[q] = base if q not in OWN else robust(a[m], d[m], 2., 45)[0] if m.sum() >= 7 or sum(h[2] == q for h in hand) >= 4 else guess.get(q) or base
    tex = cv2.GaussianBlur(np.hypot(cv2.Sobel(Fg, 5, 1, 0), cv2.Sobel(Fg, 5, 0, 1)), (0, 0), 8); mask = {q: (own == list(names).index(q)).astype(np.uint8) for q in hair}
    gy, gx = np.mgrid[M:H - M:22, M:W - M:22]; pt = np.stack([gx.ravel(), gy.ravel()], 1); lab = own[pt[:, 1], pt[:, 0]]; gl = np.where(lab >= 0, names[lab], ''); ok = np.isin(gl, hair) & (tex[pt[:, 1], pt[:, 0]] > np.where(np.isin(gl, plain), 9, 26)); pt, gl = pt[ok], gl[ok]
    A = np.zeros((0, 2)); D_ = A; L = np.zeros(0, names.dtype)
    for rad, th in ((60, .58), (24, .66)):
        def ev(p):
            v = np.zeros((len(p), 2))
            for q in set(gl): j = gl == q; v[j] = fs[q](p[j] / 300.)
            return v
        d0 = ev(pt); jx = (ev(pt + [6., 0]) - ev(pt - [6., 0])) / 12; jy = (ev(pt + [0, 6.]) - ev(pt - [0, 6.])) / 12; na, nd, ng = [], [], []
        for p, q, dd, ux, uy in zip(pt, gl, d0, jx, jy):
            S = 88 if q in plain else 48; J = np.clip([[1 + ux[0], uy[0]], [ux[1], 1 + uy[1]]], [[.6, -.4], [-.4, .7]], [[1.3, .4], [.4, 1.3]]); Ji = np.linalg.inv(J); T = F32(np.c_[Ji, p - Ji @ [S / 2, S / 2]])
            t = cv2.warpAffine(Fg, T, (S, S), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            w = cv2.warpAffine(mask[q], T, (S, S), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP); share = w.mean()
            if share < .55 or t[w > 0].std() < (5 if q in plain else 9): continue
            c = p + dd; m = cv2.matchTemplate(cv2.getRectSubPix(Cg, (S + 2 * rad,) * 2, (float(c[0]), float(c[1]))), t, cv2.TM_CCOEFF_NORMED, None, w.astype(F32) if share < .97 else None)    # only its own layer counts: a patch on an edge would follow the layer in front
            m = np.where(np.isfinite(m) & (np.abs(m) < 1.001), m, -1).astype(F32); _, v, _, z = cv2.minMaxLoc(m)
            if v < th or not (1 < z[0] < 2 * rad - 1 and 1 < z[1] < 2 * rad - 1): continue
            cv2.circle(m, z, 9, -1, -1)
            if m.max() > v - .03: continue            # a second place looks just as good: strands repeat
            na.append(p); nd.append(dd + np.array(z) - rad); ng.append(q)
        if not na: break
        na, nd, ng = np.array(na, float), np.array(nd), np.array(ng); keep = np.zeros(len(na), bool)
        for q in ['*'] + OWN:
            j = np.where(~np.isin(ng, OWN) if q == '*' else ng == q)[0]
            if len(j) < 9: continue
            f, z = robust(na[j], nd[j], .12 if q == '*' else .5, 16); keep[j[z]] = True
            for s in ([q] if q != '*' else [s for s in hair if s not in OWN]): fs[s] = f
        A, D_, L = na[keep], nd[keep], ng[keep]
    few = [q for q in hair if 0 < (L == q).sum() < 9]; j = ~np.isin(L, few); A, D_, L = A[j], D_[j], L[j]           # a handful that agree with each other are usually all wrong together
    print(key(n).ljust(6), len(A), 'patches', {str(q): c for q, c in collections.Counter(L).items()}, 'dropped as too few: ' + ', '.join(few) if few else '', flush=True)
    return n, A / k + o, D_ / k, L


if __name__ == '__main__':
    path = sys.argv[1]; want = [tuple(map(int, a.split(','))) for a in sys.argv[2:]] or POSES; P = Project(path); P.al; f = P.work / 'motion.npz'; R = {}
    if f.exists(): z = np.load(f); R = {tuple(map(int, q[1:].split(','))): (z[q], z['d' + q[1:]], z['g' + q[1:]]) for q in z.files if q[0] == 'a'}
    with ProcessPoolExecutor(4) as X:
        for stage in ([n for n in want if 0 in n], [n for n in want if 0 not in n]):
            for r in [X.submit(run, path, n, [R[n[0], 0], R[0, n[1]]] if 0 not in n and (n[0], 0) in R and (0, n[1]) in R else None) for n in stage]: n, *v = r.result(); R[n] = v
    np.savez(f, **{p + key(n): v for n, r in R.items() for p, v in zip('adg', r)}); vis = []; k = 560 / P.head[2]; col = {g: tuple(int(c) for c in cv2.cvtColor(np.uint8([[[i * 37 % 180, 230, 220]]]), cv2.COLOR_HSV2BGR)[0, 0]) for i, g in enumerate(P.cfg['groups'])}
    for n in CELLS:
        im = P.window(n, P.head, k)
        if n in R:
            for a, d, g in zip(*R[n]): p, q = ((v - P.head[:2]) * k for v in (a, a + d)); cv2.line(im, tuple(p.astype(int)), tuple(q.astype(int)), col[str(g)], 1, 16); cv2.circle(im, tuple(q.astype(int)), 2, col[str(g)], -1)
        vis.append(im)
    imwrite(P.work / 'motion.png', board(vis)); print('look at', P.work / 'motion.png', '- a group with no or few points in a cell needs "hand" points')
