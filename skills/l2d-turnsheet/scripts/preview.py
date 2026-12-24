"""Step 5.  Draw the model from its layers and field.json, no rig needed.
    python preview.py project.json                    nine poses -> work/renders/<turn>,<nod>.png (window "head", for error.py)
    python preview.py project.json --ladder 1,1       0 to 30 degrees in 7 steps -> work/ladder_1,1.jpg, plus the slip at every tie
Any other renderer will do for error.py: write the same nine files, showing the canvas window "head" at any scale."""
import sys
from concurrent.futures import ThreadPoolExecutor
from field import Field
from ts import *


def runs(P, k):
    """neighbouring layers of one group are merged: they get the same warp.  Each run: group, blend, x0, y0, premultiplied picture"""
    x, y, w, h = P.head; W, H = round(w * k), round(h * k); out = []; clips = {q['clip'] for q in P.layers() if q.get('clip')}; A = {}
    for l in P.layers():
        if l.get('hidden'): continue
        a = imread(l['path']); a = a if a.shape[2] == 4 else np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]); ox, oy = (l.get('x', 0) - x) * k, (l.get('y', 0) - y) * k
        x0, y0, x1, y1 = max(int(ox) - 2, 0), max(int(oy) - 2, 0), min(int(ox + a.shape[1] * k) + 3, W), min(int(oy + a.shape[0] * k) + 3, H)
        if x1 <= x0 or y1 <= y0: continue
        a = a.astype(F32) / 255; a[..., 3] *= l.get('opacity', 1); a[..., :3] *= a[..., 3:]; a = cv2.GaussianBlur(a, (0, 0), .35 / k) if k < .8 else a
        im = cv2.warpAffine(a, F32([[k, 0, ox - x0], [0, k, oy - y0]]), (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
        if l.get('clip'): im = im * A[l['clip']][y0:y1, x0:x1, None]
        if l['id'] in clips: A[l['id']] = np.zeros((H, W), F32); A[l['id']][y0:y1, x0:x1] = im[..., 3]
        g, b = P.group_of(l['id']), l.get('blend', 'normal')
        if out and b == 'normal' and out[-1][0] == g and out[-1][1] == 'normal':
            _, _, u0, v0, q = out[-1]; u1, v1 = max(u0 + q.shape[1], x1), max(v0 + q.shape[0], y1); m0, n0 = min(u0, x0), min(v0, y0); c = np.zeros((v1 - n0, u1 - m0, 4), F32); c[v0 - n0:v0 - n0 + q.shape[0], u0 - m0:u0 - m0 + q.shape[1]] = q; s = c[y0 - n0:y1 - n0, x0 - m0:x1 - m0]; s[:] = im + s * (1 - im[..., 3:]); out[-1] = [g, b, m0, n0, c]
        else: out.append([g, b, x0, y0, im])
    return out


def draw(P, F, R, k, t, n):
    x, y, w, h = P.head; W, H = round(w * k), round(h * k); step = 8; gx, gy = np.meshgrid(np.arange(0, W + step, step), np.arange(0, H + step, step)); q = np.stack([gx.ravel() / k + x, gy.ravel() / k + y], 1); out = np.empty((H, W, 3), F32); out[:] = P.bg / 255; maps = {}
    for g, b, x0, y0, im in R:
        X0, Y0, X1, Y1 = x0, y0, x0 + im.shape[1], y0 + im.shape[0]
        if g is not None and (t or n) and P.cfg['groups'][g].get('move', 'shell') != 'fixed':
            if g not in maps:                        # inverse map: which rest point ends up here
                p = q.copy()
                for _ in range(12): p = q - F.shift(g, p, t, n)
                s = ((p - [x, y]) * k).reshape(*gx.shape, 2).astype(F32); M = F32([[step, 0, 0], [0, step, 0]]); maps[g] = [cv2.warpAffine(s[..., c], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for c in (0, 1)]
            mx, my = maps[g]; hit = (mx > x0 - 1) & (mx < X1) & (my > y0 - 1) & (my < Y1); r, c = hit.any(1), hit.any(0)
            if not r.any(): continue
            Y0, Y1 = int(r.argmax()), int(H - r[::-1].argmax()); X0, X1 = int(c.argmax()), int(W - c[::-1].argmax()); im = cv2.remap(im, mx[Y0:Y1, X0:X1] - x0, my[Y0:Y1, X0:X1] - y0, cv2.INTER_LINEAR)
        a = im[..., 3:]; o = out[Y0:Y1, X0:X1]; o[:] = o * (1 - a) + (im[..., :3] * o if b == 'multiply' else im[..., :3])
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)


def slip(P, F):
    """how far a tied edge opens, in canvas px, over 0..30 degrees in every direction"""
    for g, ties in F.F.get('ties', {}).items():
        for tie in ties:
            x, y, w, h = tie['box']; q = np.stack(np.meshgrid(np.linspace(x, x + w, 5), np.linspace(y, y + h, 9)), -1).reshape(-1, 2); e = max(np.linalg.norm(F.shift(g, q, t * a / 6, n * a / 6) - F.shift(tie['to'], q, t * a / 6, n * a / 6), axis=1).max() for t, n in POSES for a in range(1, 7)); print(f'tie {g} -> {tie["to"]}: opens {e:.1f} px at most', '' if e < .02 * P.ip else '  LOOK')


if __name__ == '__main__':
    P = Project(sys.argv[1]); F = Field(P.work / 'field.json')
    if '--ladder' in sys.argv:
        t, n = map(int, sys.argv[sys.argv.index('--ladder') + 1].split(',')); k = min(1, 520 / P.head[2]); R = runs(P, k)
        with ThreadPoolExecutor(4) as X: ims = list(X.map(lambda a: draw(P, F, R, k, t * a / 6, n * a / 6), range(7)))
        for a, im in enumerate(ims): cv2.putText(im, f'{a * 5}', (12, 34), 0, 1, (0, 0, 220), 2, 16)
        imwrite(P.work / f'ladder_{t},{n}.jpg', np.hstack(ims)); slip(P, F); print('wrote', P.work / f'ladder_{t},{n}.jpg')
    else:
        k = min(1, 1.1 / P.u); R = runs(P, k)
        with ThreadPoolExecutor(4) as X: list(X.map(lambda c: imwrite(P.work / 'renders' / (key(c) + '.png'), draw(P, F, R, k, *c)), CELLS))
        slip(P, F); print('wrote nine poses to', P.work / 'renders')
