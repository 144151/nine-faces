"""Draws a simple test character with code, turns it as a solid body, and writes a complete example project.
It only tests the algorithm.  It is NOT what a reference sheet should look like: for that see references/sheet_example.jpg.
    python make_example.py [folder]
The true movement is known here (truth.npz), so the whole pipeline can be checked without anybody's artwork."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from ts import *

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'example_project').resolve(); W, H, S = 1500, 1560, 2; CX, CY = 750, 700; R = np.random.default_rng(7)
SKIN, INK, HAIR, HLINE, HLIGHT = (214, 228, 255), (70, 52, 92), (196, 150, 118), (128, 84, 62), (226, 192, 166)
L = []; TRUE = {}


def layer(id_, depth): L.append((id_, np.zeros((H * S, W * S, 4), np.uint8), depth)); return L[-1][1]
def poly(a, p, c, edge=INK, w=5):
    p = np.round(np.array(p) * S).astype(np.int32); cv2.fillPoly(a, [p], (*c, 255), 16)
    if edge: cv2.polylines(a, [p], True, (*edge, 255), w * S, 16)
def line(a, p, c, w): cv2.polylines(a, [np.round(np.array(p) * S).astype(np.int32)], False, (*c, 255), round(w * S), 16)
def bez(*p, n=30):
    t = np.linspace(0, 1, n)[:, None]; p = [np.array(q, float) for q in p]
    while len(p) > 1: p = [a * (1 - t) + b * t for a, b in zip(p[:-1], p[1:])]
    return p[0]
def ell(cx, cy, a, b, t0=0, t1=360, n=60): t = np.radians(np.linspace(t0, t1, n)); return np.c_[cx + a * np.cos(t), cy + b * np.sin(t)]
def strands(a, tips, top, w):
    """locks of hair with painted lines: something for the matcher to hold on to"""
    for x0, x1, y1 in tips:
        l, r = bez((top[0] + (x0 - top[0]) * .3, top[1]), (x0 - w, (top[1] + y1) / 2), (x1, y1)), bez((x1, y1), (x0 + w, (top[1] + y1) / 2), (top[0] + (x0 - top[0]) * .3 + w * .8, top[1])); poly(a, np.r_[l, r], HAIR, HLINE, 4)
        for f in R.uniform(.15, .85, 5): m = l * (1 - f) + r[::-1] * f; k = int(R.integers(2, 14)); line(a, m[k:k + int(R.integers(9, 15))], HLIGHT if R.random() < .4 else HLINE, R.uniform(1.5, 4))


# depth = how far in front of the axis of the neck a point lies, px
ball = lambda r, z=0: lambda p: z + r * (1 - .72 * np.minimum(((p[:, 0] - CX) / r) ** 2, 1.4) - .3 * np.minimum(((p[:, 1] - CY + 40) / r) ** 2, 1.8))   # no steep edge, so the picture stays clean
# back of the skull: deepest in the middle
a = layer('back_hair', lambda p: -ball(300)(p) - 20); poly(a, np.r_[ell(CX, 560, 365, 370, 180, 360), bez((1115, 560), (1150, 900), (1060, 1130)), bez((1060, 1130), (750, 1190), (440, 1130)), bez((440, 1130), (350, 900), (385, 560))], (150, 108, 84), HLINE)
for x in np.linspace(420, 1080, 22): line(a, bez((x, 620), (x + R.uniform(-25, 25), 900), (x + R.uniform(-20, 20), 1120)), HLINE if R.random() < .6 else HAIR, R.uniform(2, 5))
a = layer('neck', None); poly(a, [(680, 960), (820, 960), (832, 1250), (668, 1250)], (188, 200, 236)); poly(a, np.r_[bez((668, 1200), (520, 1290), (330, 1330)), [(330, 1600), (1170, 1600)], bez((1170, 1330), (980, 1290), (832, 1200))], (236, 240, 248))
poly(a, bez((655, 1190), (750, 1235), (845, 1190)).tolist() + bez((845, 1235), (750, 1285), (655, 1235)).tolist(), (92, 62, 150)); poly(a, ell(750, 1238, 24, 24), (120, 205, 245), INK, 4); line(a, ell(744, 1232, 10, 10, 160, 280), (245, 250, 255), 4); line(a, [(735, 1246), (765, 1246)], INK, 3)
for s, n in ((-1, 'L'), (1, 'R')):
    a = layer('ear_' + n, lambda p, s=s: ball(300)(np.c_[np.clip(p[:, 0], CX - 272, CX + 272), p[:, 1]]) - .5 * np.maximum(np.abs(p[:, 0] - CX) - 272, 0)); X = lambda v, s=s: CX + s * v; poly(a, [*bez((X(262), 690), (X(330), 640), (X(420), 590)), *bez((X(420), 590), (X(380), 740), (X(255), 830)), (X(230), 760)], SKIN); line(a, bez((X(395), 612), (X(330), 680), (X(290), 760)), (150, 168, 226), 7); line(a, bez((X(340), 690), (X(318), 715), (X(300), 720)), INK, 3)
jaw = np.r_[bez((478, 560), (478, 790), (560, 900)), bez((560, 900), (640, 985), (750, 1010))[1:]]; jaw = np.r_[jaw, (jaw[::-1] * [-1, 1] + [2 * CX, 0])[1:]]
a = layer('face', ball(300)); poly(a, np.r_[jaw, ell(CX, 560, 272, 300, 0, -180)], SKIN)
for s, n in ((-1, 'L'), (1, 'R')):
    c = CX + s * 105; a = layer('eye_' + n, ball(300, 8)); poly(a, ell(c, 735, 62, 66), (250, 250, 252), None); poly(a, ell(c + 2, 740, 43, 58), (150, 90, 40), (90, 45, 30), 4); poly(a, ell(c + 2, 745, 17, 28), (50, 24, 20), None); poly(a, ell(c - 13, 712, 13, 16), (255, 255, 255), None); poly(a, ell(c + 18, 772, 7, 8), (255, 240, 225), None)
    line(a, bez((c - 70, 712), (c, 636), (c + 70, 712)), INK, 12); line(a, bez((c + s * 60, 700), (c + s * 80, 690), (c + s * 92, 668)), INK, 7); line(a, bez((c - 40, 800), (c, 812), (c + 40, 800)), INK, 4); a = layer('brow_' + n, ball(300, 10)); line(a, bez((c - 58, 616 + s * 6), (c, 588), (c + 58, 616 - s * 6)), (110, 74, 70), 9)
a = layer('nose', ball(300, 34)); line(a, [(747, 846), (753, 858)], (90, 80, 170), 5); a = layer('mouth', ball(300, 10)); line(a, bez((702, 903), (722, 930), (750, 912), (778, 930), (798, 903)), INK, 5)
a = layer('bangs', ball(300, 45)); strands(a, [(520, 545, 720), (585, 615, 690), (650, 672, 668), (720, 735, 655), (790, 778, 662), (850, 838, 676), (915, 890, 700), (980, 952, 730)], (750, 300), 46); poly(a, np.r_[ell(CX, 500, 300, 250, 180, 360), bez((1050, 500), (750, 400), (450, 500))], HAIR, HLINE)
for x in np.linspace(500, 1000, 16): line(a, bez((x, 455 - .0009 * (x - 750) ** 2), (CX + (x - CX) * .7, 360), (CX + (x - CX) * .25, 275)), HLIGHT if R.random() < .4 else HLINE, R.uniform(2, 5))
for s, n in ((-1, 'L'), (1, 'R')): a = layer('side_' + n, ball(300, 30)); strands(a, [(CX + s * 262, CX + s * 280, 1010), (CX + s * 296, CX + s * 325, 1080), (CX + s * 236, CX + s * 246, 900)], (CX + s * 230, 430), 34)
a = layer('bow', lambda p: np.full(len(p), 175.))
for s in (-1, 1):
    X = lambda v, s=s: 965 + s * v; poly(a, [*bez((X(0), 330), (X(70), 215), (X(165), 240)), *bez((X(165), 240), (X(140), 350), (X(160), 420)), *bez((X(160), 420), (X(60), 420), (X(0), 345))], (84, 70, 214))
    for u in (60, 100, 135): line(a, bez((X(22), 332), (X(u), 300 + u / 8), (X(u + 15), 330 + u / 4)), (48, 36, 150), 4)
    for u, v in ((75, 262), (115, 385), (140, 280), (60, 375)): poly(a, ell(X(u), v, 9, 9), (240, 240, 255), None)
poly(a, ell(965, 335, 30, 36), (60, 48, 180)); line(a, bez((950, 315), (965, 335), (955, 355)), (130, 120, 240), 5)

TILT = {}                                             # the true turn: rotate as a solid, then a little painter's freedom in the mouth
def truth(id_, p, t, n):
    d = next(q[2] for q in L if q[0] == id_)
    if d is None: return np.zeros_like(p)
    yaw, pit = np.radians(24 * t), np.radians(17 * n); x, y, z = p[:, 0] - CX, p[:, 1] - 830, d(p); X, Z = x * np.cos(yaw) + z * np.sin(yaw), z * np.cos(yaw) - x * np.sin(yaw); Y = y * np.cos(pit) - Z * np.sin(pit); v = np.c_[X - x, Y - y]
    if id_ == 'mouth': v = v + [3 * t, -4 * n]
    return v


def paint(t, n, size):
    k = size / H; w = round(W * k); o = np.empty((size, size, 3), F32); o[:] = (244, 236, 232); step = 6; gx, gy = np.meshgrid(np.arange(0, size + step, step), np.arange(0, size + step, step)); ox = (size - w) / 2; q = np.stack([(gx.ravel() - ox) / k, gy.ravel() / k], 1)
    for id_, a, d in L:
        p = q.copy()
        for _ in range(25): p = q - truth(id_, p, t, n)
        s = F32(p * S).reshape(*gx.shape, 2); M = F32([[step, 0, 0], [0, step, 0]]); mx, my = (cv2.warpAffine(s[..., c], M, (size, size), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for c in (0, 1)); im = cv2.remap(SOFT[id_], mx, my, cv2.INTER_LINEAR); o = o * (1 - im[..., 3:] / 255) + im[..., :3]
    return np.clip(o + np.random.default_rng(5 * t + n + 9).normal(0, 1.2, o.shape), 0, 255).astype(np.uint8)


C = 1100; SOFT = {}
for id_, a, _ in L: b = a.astype(F32); b[..., :3] *= b[..., 3:] / 255; SOFT[id_] = cv2.GaussianBlur(b, (0, 0), .315 * S * H / C)
with ThreadPoolExecutor(4) as X: imwrite(OUT / 'sheet.png', board(list(X.map(lambda c: paint(*c, C), CELLS))))
meta = []; front = np.zeros((H, W, 4), F32)
for id_, a, _ in L:
    b = a.astype(F32); b[..., :3] *= b[..., 3:] / 255; b = cv2.resize(b, (W, H), interpolation=cv2.INTER_AREA); front = b + front * (1 - b[..., 3:] / 255); al = b[..., 3:]; b[..., :3] = np.where(al > 0, b[..., :3] * 255 / np.maximum(al, 1), 0); ys, xs = np.where(al[..., 0] > 0); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    imwrite(OUT / 'layers' / f'{id_}.png', np.clip(b[y0:y1, x0:x1], 0, 255).astype(np.uint8)); meta.append(dict(id=id_, file=f'layers/{id_}.png', x=int(x0), y=int(y0)))
al = np.maximum(front[..., 3:], 1) / 255; imwrite(OUT / 'front.png', np.dstack([np.clip(front[..., :3] / al, 0, 255), front[..., 3]]).astype(np.uint8)); (OUT / 'layers.json').write_text(json.dumps(dict(layers=meta), indent=1), encoding='utf-8')
cfg = dict(front='front.png', layers='layers.json', sheet='sheet.png', background=[244, 236, 232], work='work', axis_x=CX, symmetric=True,
           anchor=dict(patch=[750, 1238, 90, 80], neck_offset={}), plates=dict(eye_L=[645, 728, 190, 170], eye_R=[855, 728, 190, 170], nose=[750, 852, 44, 44], mouth=[750, 914, 130, 50], brow_L=[645, 604, 140, 44], brow_R=[855, 604, 140, 44]), strokes=dict(nose=[750, 852]),
           jaw=dict(outline=jaw[::3].round(1).tolist(), skin=[[750, 960], [640, 880], [560, 800], [750, 820]], neck=[[750, 1080]]),
           groups=dict(face=dict(layers=['face'], move='face'), eye_L=dict(layers=['eye_L'], move='plate:eye_L'), eye_R=dict(layers=['eye_R'], move='plate:eye_R'), brow_L=dict(layers=['brow_L'], move='plate:brow_L'), brow_R=dict(layers=['brow_R'], move='plate:brow_R'), nose=dict(layers=['nose'], move='plate:nose'), mouth=dict(layers=['mouth'], move='plate:mouth'),
                       bangs=dict(layers=['bangs'], move='shell'), side_L=dict(layers=['side_L'], move='shell'), side_R=dict(layers=['side_R'], move='shell'), back=dict(layers=['back_hair'], move='own'), bow=dict(layers=['bow'], move='own'),
                       ear_L=dict(layers=['ear_L'], move='own', tie=[dict(to='face', box=[478, 690, 16, 110])]), ear_R=dict(layers=['ear_R'], move='own', tie=[dict(to='face', box=[1006, 690, 16, 110])]), neck=dict(layers=['neck'], move='fixed')))
tips = dict(ear_L=(-1, [(418, 592), (350, 720)]), ear_R=(1, [(418, 592), (350, 720)]), side_L=(-1, [(280, 1008), (325, 1078), (246, 898)]), side_R=(1, [(280, 1008), (325, 1078), (246, 898)]), back=(-1, [(310, 1130), (364, 600), (-310, 1130), (-364, 600), (0, 192), (170, 1110), (-170, 1110), (200, 215), (-200, 215)]))
for e, (s, q) in tips.items():                        # what a person would read off the sheet: ear tips, ends of the locks, corners and painted lines of the back hair, to 2 px
    cfg['groups'][e]['hand'] = [[[CX + s * (x - 0), y], {key(n): (np.round((np.array([CX + s * x, y]) + truth(dict(back='back_hair').get(e, e), np.array([[CX + s * x, y]], float), *n)[0]) / 2) * 2).tolist() for n in POSES}] for x, y in q]
(OUT / 'project.json').write_text(json.dumps(cfg, indent=1), encoding='utf-8'); q = {}
for id_, _, d in L:
    if d is None: continue
    m = next(v for v in meta if v['id'] == id_); a = imread(OUT / m['file'])[..., 3]; ys, xs = np.where(a > 200); i = R.choice(len(ys), min(400, len(ys)), False); p = np.c_[xs[i] + m['x'], ys[i] + m['y']].astype(float); q['p_' + id_] = p; q['d_' + id_] = np.stack([truth(id_, p, *n) for n in POSES])
np.savez(OUT / 'truth.npz', **q); print('wrote', OUT / 'project.json')
