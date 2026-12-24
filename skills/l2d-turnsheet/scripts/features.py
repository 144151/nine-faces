"""Step 2.  Eyes, brows, nose, mouth and the jaw line of every cell.      python features.py project.json
Each feature is a flat plate: shift, width, height, tilt.  The eyes are found as a pair first; nose, mouth and brows are looked for
where the eyes say they must be, because a small dark line looks like many other small dark lines.  error.py uses the same ruler.
Wrong all the same?  Read the place off the sheet and write it into project.json: "read": {"1,1": {"nose": [x, y]}} (canvas px)."""
import sys
from ts import *


def lab(im): return cv2.cvtColor(im.astype(F32) / 255, cv2.COLOR_BGR2LAB)
def at(im, p): return cv2.getRectSubPix(im, (5, 5), (float(p[0]), float(p[1]))).reshape(-1, im.shape[2]).mean(0)


class Ruler:
    def __init__(self, P):
        self.P, u = P, P.u; x, y = np.array(P.cfg['plates']['mouth'][:2]); self.win = (x - 1.75 * P.ip, y - 1.65 * P.ip, 3.5 * P.ip, 2.45 * P.ip)
        self.o = np.array(self.win[:2]); self.k = 1. if u > .55 else .55 / u; F = self.F = P.window(None, self.win, self.k); J = P.cfg['jaw']; L = lab(cv2.GaussianBlur(F, (0, 0), .8 * self.s))
        px = lambda p: (np.array(p) - self.o) * self.k
        self.skin = np.array([at(L, px(p)) for p in J['skin']]); self.neck = np.array([at(L, px(p)) for p in J.get('neck', [])])
        o = P.owner(); hair = [i for i, g in enumerate(P.names) if P.cfg['groups'][g].get('move', 'shell') in ('shell', 'own')]      # hair hangs over brows and eyes and moves differently: it must not vote
        self.bare = cv2.warpAffine((~np.isin(o, hair)).astype(np.uint8), F32([[self.k, 0, (P.org[0] - self.o[0]) * self.k], [0, self.k, (P.org[1] - self.o[1]) * self.k]]), F.shape[1::-1], flags=cv2.INTER_NEAREST, borderValue=1)
        out = np.array(J['outline'], float); ch = px(out[out[:, 1].argmax()]).astype(int); r = max(3, int(7 * self.s)); w = L[ch[1] - r:ch[1] + r, ch[0] - r:ch[0] + r].reshape(-1, 3); self.ink = w[w[:, 0].argsort()[:6]].mean(0)

    @property
    def s(self): return self.P.u * self.k                    # output px per tuning unit

    def eyes(self, im, turn, nod):
        """rough places of both eyes together: the best pair that is level, the right way round and on the right side"""
        ip, k = self.P.ip, self.k; z = min(1., 60 / (ip * k)) * 1.6; G = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), None, fx=z, fy=z, interpolation=cv2.INTER_AREA); found = {}; pad = int(.5 * ip * k * z); G = cv2.copyMakeBorder(G, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
        for name in ('eye_L', 'eye_R'):
            cx, cy, w, h = self.P.cfg['plates'][name]; c = (np.array([cx, cy]) - self.o) * k; T = cv2.resize(cv2.cvtColor(cv2.getRectSubPix(self.F, (int(w * k), int(h * k)), (float(c[0]), float(c[1]))), cv2.COLOR_BGR2GRAY), None, fx=z, fy=z, interpolation=cv2.INTER_AREA); L = []
            for sx in (.72, .82, .92, 1., 1.06):
                for sy in (.86, .94, 1., 1.08):
                    q = cv2.resize(T, None, fx=sx, fy=sy, interpolation=cv2.INTER_AREA); m = cv2.matchTemplate(G, q, cv2.TM_CCOEFF_NORMED)
                    for _ in range(3): _, v, _, g = cv2.minMaxLoc(m); L.append((v, sx, sy, *(((np.array(g) + np.array(q.shape[1::-1]) / 2 - pad) / z - c) / k / ip))); cv2.circle(m, g, int(.2 * ip * k * z), -1, -1)
            found[name] = [e for e in L if abs(e[3]) < .75 and abs(e[4]) < .6 and (not turn or e[3] * turn > -.05) and (not nod or e[4] * nod < .08)]
        best = max(((a[0] + b[0] - 1.5 * abs(a[4] - b[4]), a, b) for a in found['eye_L'] for b in found['eye_R'] if .66 < 1 + b[3] - a[3] < 1.06 and abs(a[4] - b[4]) < .16), key=lambda e: e[0], default=None)
        if best is None: raise SystemExit(f'no pair of eyes found in cell {turn},{nod}')
        return {n: (np.array(e[3:]) * ip, e[1], e[2]) for n, e in zip(('eye_L', 'eye_R'), best[1:])}

    def plate(self, im, name, start=None, guess=None, reach=(16, 16)):
        """best affine fit of the front-view patch in im.  start = (dx, dy, w, h) from an earlier measurement, or guess = where to look, +- reach"""
        cx, cy, w, h = self.P.cfg['plates'][name]; s, k, ip = self.s, self.k, self.P.ip; c = (np.array([cx, cy]) - self.o) * k; W, H = int(w * k), int(h * k)
        T = cv2.cvtColor(cv2.getRectSubPix(self.F, (W, H), (float(c[0]), float(c[1]))), cv2.COLOR_BGR2GRAY); G = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        x0, y0 = int(round(c[0] - W / 2)), int(round(c[1] - H / 2)); B0 = np.pad(self.bare, H + W, constant_values=1)[y0 + H + W:y0 + 2 * H + W, x0 + H + W:x0 + H + 2 * W]; share = B0.mean(); use = .25 < share < .97

        def look(b, rx, ry, xs, ys, z=1.):
            t0, g0 = (T, G) if z == 1 else (cv2.resize(v, None, fx=z, fy=z, interpolation=cv2.INTER_AREA) for v in (T, G)); best = (-1.,)
            for sx in xs:
                for sy in ys:
                    t = cv2.resize(t0, None, fx=sx, fy=sy, interpolation=cv2.INTER_AREA); a, d = int(rx * z), int(ry * z); q = (c + b) * z
                    m = cv2.matchTemplate(cv2.getRectSubPix(g0, (t.shape[1] + 2 * a, t.shape[0] + 2 * d), (float(q[0]), float(q[1]))), t, cv2.TM_CCOEFF_NORMED, None, cv2.resize(B0, t.shape[1::-1], interpolation=cv2.INTER_NEAREST).astype(F32) if use else None); m = np.where(np.isfinite(m) & (np.abs(m) < 1.001), m, -1).astype(F32); _, v, _, p = cv2.minMaxLoc(m)
                    if v > best[0]: best = (v, sx, sy, b[0] + (p[0] - a) / z, b[1] + (p[1] - d) / z)
            return best
        if start is None: v, sx, sy, dx, dy = look(np.array(guess) * k, reach[0] * ip * k, reach[1] * ip * k, (.78, .87, .95, 1.03), (.9, 1., 1.1))
        else: (dx, dy), sx, sy = np.array(start[:2]) * k, start[2], start[3]
        v, sx, sy, dx, dy = look(np.array([dx, dy]), 16 * s, 16 * s, sx * np.array([.88, .94, 1., 1.06]), sy * np.array([.92, .97, 1., 1.04, 1.09]))
        A = F32([[sx, 0, c[0] + dx - sx * W / 2], [0, sy, c[1] + dy - sy * H / 2]])
        try:
            cc, B = cv2.findTransformECC(cv2.GaussianBlur(T, (0, 0), 1.2 * s), G, A.copy(), cv2.MOTION_AFFINE, (3, 80, 1e-5), None, 5)
            if cc > (.3 if use else v - .02) and abs(B[0, 0] - sx) < .16 and abs(B[1, 1] - sy) < .16 and np.hypot(*(B @ [W / 2, H / 2, 1.] - A @ [W / 2, H / 2, 1.])) < (3 if use else 14) * s: A, v = B, max(cc, v)
        except cv2.error: pass
        d = (A @ np.array([W / 2, H / 2, 1.]) - c) / k
        return dict(d=[round(float(x), 2) for x in d], w=round(float(np.hypot(A[0, 0], A[1, 0])), 3), h=round(float(A[1, 1]), 3), tilt=round(float(np.degrees(np.arctan2(A[1, 0], A[0, 0]))), 2), score=round(float(v), 3))

    def stroke(self, im, p):
        """centre of the small dark stroke next to canvas point p (the tip of the nose)"""
        r = int(30 * self.s); x, y = ((np.array(p) - self.o) * self.k).astype(int); L = lab(im[y - r:y + r, x - r:x + r])[..., 0]; d = cv2.GaussianBlur(cv2.GaussianBlur(L, (0, 0), 9 * self.s) - L, (0, 0), self.s)
        n, m, st, c = cv2.connectedComponentsWithStats((d > max(4, d.max() * .45)).astype(np.uint8))
        if n < 2: return None
        b = max(range(1, n), key=lambda i: st[i, 4] * d[m == i].mean()); return ((c[b] + [x - r, y - r]) / self.k + self.o)

    def jaw(self, im, start, mouth):
        """the painted jaw, ray by ray from the mouth: ink after skin, or light cheek against shaded neck where there is no ink"""
        s = self.s; L = lab(cv2.GaussianBlur(im, (0, 0), .8 * s)); c = (np.array(start) - self.o) * self.k; t = np.arange(20 * s, 330 * s, .5); pts = []; J = self.P.cfg['jaw']; tol = J.get('tolerance', 15)
        near = lambda q, S: np.linalg.norm((q[:, None] - S[None]) * [.6, 1, 1], axis=2).min(1) < tol
        for a in np.arange(-22, 203, 1.5):
            p = c + t[:, None] * [np.cos(np.radians(a)), np.sin(np.radians(a))]; q = cv2.remap(L, F32(p[:, 0])[None], F32(p[:, 1])[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]
            skin = near(q, self.skin); in_mouth = (np.abs(p - (np.array(mouth[:2]) - self.o) * self.k) < np.array(mouth[2:]) * self.k * .62).all(1); skin |= in_mouth; ink = (q[:, 0] < self.ink[0] + 22) & (np.linalg.norm(q[:, 1:] - self.ink[1:], axis=1) < J.get('ink_tolerance', 16)) & ~in_mouth; nk = near(q, self.neck) & ~skin if len(self.neck) else np.zeros(len(q), bool)
            n = int(30 * s); lost = 0
            for i in range(int(8 * s), len(t) - int(30 * s)):
                was = skin[max(0, i - n):max(1, i - 4)].mean() > .75
                if ink[i] and was: j = i + int(np.argmin(q[i:i + int(14 * s) + 2, 0])); pts.append(p[j]); break
                if 12 < a < 168 and nk[i:i + int(12 * s)].mean() > .8 and was and not ink[i:i + int(26 * s)].any(): pts.append(p[i]); break
                lost = 0 if skin[i] or ink[i] or nk[i] else lost + 1
                if lost > 9 * s + 3: break                   # a strand of hair is in the way
        pts = np.array(pts).reshape(-1, 2); m = np.hypot(*(pts - c).T) if len(pts) else np.zeros(0)
        keep = np.array([abs(m[i] - np.median(m[max(0, i - 4):i + 5])) < 9 * s for i in range(len(m))], bool); return (pts[keep] / self.k + self.o) if len(pts) else pts

    def measure(self, im, start=None, turn=0, nod=0, hint=None):
        P, o = self.P, dict(plates={}, strokes={}); J = P.cfg['jaw']
        if start:
            for n, q in start['plates'].items(): o['plates'][n] = self.plate(im, n, (*q['d'], q['w'], q['h']))
        else:
            E = self.eyes(im, turn, nod)
            for n, (d, w, h) in E.items(): o['plates'][n] = self.plate(im, n, (*d, w, h))
            e = {n: np.array(o['plates'][n]['d']) for n in E}; m = (e['eye_L'] + e['eye_R']) / 2
            for n in P.cfg['plates']:
                if n not in E and n not in (hint or {}): o['plates'][n] = self.plate(im, n, guess=e.get(n.replace('brow', 'eye'), m * (1.25 if n == 'nose' else 1.05)), reach=(.15, .15))     # the nose stands out, so it travels further than the eyes
        for n, d in (hint or {}).items(): o['plates'][n] = self.plate(im, n, guess=np.array(d, float), reach=(.03, .03))
        for n, p in P.cfg.get('strokes', {}).items():
            q = list(hint[n]) if n in (hint or {}) else (start['strokes'].get(n) if start else None) or (o['plates'][n]['d'] if n in o['plates'] else [0, 0]); a, b = self.stroke(self.F, p), self.stroke(im, np.array(p) + q); o['strokes'][n] = None if a is None or b is None else [round(float(v), 2) for v in b - a]
        m = o['plates']['mouth']; j = self.jaw(im, np.array(J.get('start') or [P.cfg['plates']['mouth'][0], P.cfg['plates']['mouth'][1] - .09 * P.ip]) + m['d'], (P.cfg['plates']['mouth'][0] + m['d'][0], P.cfg['plates']['mouth'][1] + m['d'][1], *P.cfg['plates']['mouth'][2:]))
        mx, my, mw, mh = P.cfg['plates']['mouth']; e = np.abs(j - [mx + m['d'][0], my + m['d'][1]]) if len(j) else np.zeros((0, 2)); o['jaw'] = np.round(j[~((e[:, 0] < mw * .55) & (e[:, 1] < mh * .6))], 1).tolist(); return o


if __name__ == '__main__':
    P = Project(sys.argv[1]); R = Ruler(P); out = {'front': R.measure(R.F, dict(plates={n: dict(d=[0, 0], w=1, h=1) for n in P.cfg['plates']}, strokes={}))}; vis = []; swap = lambda s: s[:-1] + {'L': 'R', 'R': 'L'}[s[-1]] if s[-2:] in ('_L', '_R') else s
    read = lambda c: {n: np.subtract(p, P.cfg.get('strokes', {}).get(n) or P.cfg['plates'][n][:2]) for n, p in P.cfg.get('read', {}).get(key(c), {}).items()}
    for c in CELLS: out[key(c)] = R.measure(P.window(c, R.win, R.k), None, *c, read(c))
    for c in CELLS if P.cfg.get('symmetric', True) else []:      # weak match: look again where the mirrored cell has it
        q, o = out[key(c)]['plates'], out[key(mirror(c))]['plates']; H = {n: np.array(o[swap(n)]['d']) * [-1, 1] for n in q if n[:3] != 'eye' and n not in read(c) and q[n]['score'] < .75 and o[swap(n)]['score'] > q[n]['score'] + .05}
        if H:
            m = R.measure(P.window(c, R.win, R.k), out[key(c)] | {}, *c, {**H, **read(c)}); new, old = m['strokes'], out[key(c)]['strokes']; better = [n for n in H if m['plates'][n]['score'] > q[n]['score'] or new.get(n) and not old.get(n)]
            for n in better: q[n] = m['plates'][n]; out[key(c)]['strokes'][n] = m['strokes'].get(n) if n in P.cfg.get('strokes', {}) else None
            print(key(c), 'looked again at', ', '.join(H), '- taken:', ', '.join(better) or 'none')
    for c in CELLS:
        im = P.window(c, R.win, R.k); m = out[key(c)]; v = im.copy(); px = lambda p: tuple(int(q) for q in (np.array(p) - R.o) * R.k)
        for n, q in m['plates'].items():
            cx, cy, w, h = P.cfg['plates'][n]; a = np.radians(q['tilt']); B = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [w / 2 * q['w'], h / 2 * q['h']]; B = B @ [[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]] + [cx, cy] + q['d']; cv2.polylines(v, [np.array([px(p) for p in B])], True, (255, 140, 0), 2)
        for n, q in m['strokes'].items():
            if q: cv2.circle(v, px(np.array(P.cfg['strokes'][n]) + q), 7, (255, 0, 255), 2)
        for p in m['jaw']: cv2.circle(v, px(p), 2, (0, 200, 0), -1)
        vis.append(cv2.resize(v, (620, round(620 * v.shape[0] / v.shape[1])), interpolation=cv2.INTER_AREA))
        print(key(c).ljust(6), 'jaw points', str(len(m['jaw'])).rjust(3), ' '.join(f"{n} {q['d'][0] / P.ip:+.2f},{q['d'][1] / P.ip:+.2f} w{q['w']:.2f} ({q['score']:.2f})" for n, q in m['plates'].items()))
    P.save('features.json', out); imwrite(P.work / 'features.png', board(vis)); print('numbers are in eye distances; look at', P.work / 'features.png')
