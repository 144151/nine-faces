"""Step 6.  The same ruler on the model's own pictures: how far is it from the painting?      python error.py project.json [renders folder]
Writes work/error.json, work/side.jpg (painting | model) and work/over.jpg (both at 50 %, green: the painted jaw line)."""
import sys
from scipy.spatial import cKDTree
from features import Ruler
from ts import *

LIMIT = dict(eye_L=.02, eye_R=.02, nose=.03, mouth=.03, chin=.04, jaw=.015, jaw90=.04)      # in eye distances, mean over the eight poses
P = Project(sys.argv[1]); d = P.dir / sys.argv[2] if len(sys.argv) > 2 else P.work / 'renders'; R = Ruler(P); F = P.load('features.json'); ip = P.ip; x, y, w, h = P.head; E = {}; side, over = [], []; k2 = 560 / w
for n in CELLS:
    im = imread(d / (key(n) + '.png'))[..., :3]; s = im.shape[1] / w; W = cv2.warpAffine(im, F32([[R.k / s, 0, (x - R.win[0]) * R.k], [0, R.k / s, (y - R.win[1]) * R.k]]), R.F.shape[1::-1], flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    a, b = F[key(n)], R.measure(W, F[key(n)]); e = {}
    for q in P.cfg['plates']:
        v = np.subtract(b['strokes'][q], a['strokes'][q]) if a['strokes'].get(q) and b['strokes'].get(q) else np.subtract(b['plates'][q]['d'], a['plates'][q]['d']); e[q] = [round(float(c), 1) for c in v]
    ja, jb = np.array(a['jaw']), np.array(b['jaw']); r = cKDTree(jb).query(ja)[0]; r = r[r < .18 * ip]; e['jaw'], e['jaw90'] = (round(float(np.percentile(r, z)), 1) for z in (50, 90)); lo = lambda p: p[p[:, 1].argmax()]; e['chin'] = round(float(abs(lo(jb) - lo(ja))[1]), 1); E[key(n)] = e
    A, B = P.window(n, P.head, k2), cv2.resize(im, (round(w * k2), round(h * k2)), interpolation=cv2.INTER_AREA); m = cv2.addWeighted(A, .5, B[:A.shape[0], :A.shape[1]], .5, 0)
    for p in ja: cv2.circle(m, tuple(int(c) for c in (p - P.head[:2]) * k2), 1, (0, 190, 0), -1)
    side.append(np.hstack([A, B[:A.shape[0]]])); over.append(m)
P.save('error.json', E); imwrite(P.work / 'side.jpg', board(side)); imwrite(P.work / 'over.jpg', board(over)); size = lambda v: float(np.hypot(*v)) if isinstance(v, list) else v; bad = 0
print(f'canvas px, eye distance {ip:.0f}'); print('pose'.ljust(8), ' '.join(q.rjust(7) for q in LIMIT))
for n in POSES: print(key(n).ljust(8), ' '.join(f'{size(E[key(n)][q]):7.1f}' for q in LIMIT))
for q, l in LIMIT.items(): v = np.mean([size(E[key(n)][q]) for n in POSES]); bad += v > l * ip; print(f'{"ok  " if v <= l * ip else "HIGH"} {q}: mean {v:.1f} px = {v / ip:.3f} eye distances, limit {l}')
print('look at', P.work / 'side.jpg', 'and', P.work / 'over.jpg', '- numbers cannot see a torn edge or a smear'); sys.exit(bool(bad))
