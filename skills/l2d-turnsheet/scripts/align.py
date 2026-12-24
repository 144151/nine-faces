"""Step 1.  Scale of the sheet, and one anchor per cell.      python align.py project.json
The neck does not move when a head turns, so the cells are lined up at the neck.  The anchor patch (a collar button, a pendant)
gives the height; it sits on the front of the throat and slides sideways when the painter turned the body too, so look at
work/align.png and write into "anchor.neck_offset" how far (canvas px) the middle of the neck lies to the right of the patch."""
import sys
from ts import *

P = Project(sys.argv[1]); A = P.cfg['anchor']; c = P.cells[0, 0]
r = c.shape[0] / P.front.shape[0]; f = cv2.resize(P.front, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)
a, b = sift_match(f, c); M, ok = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=4, maxIters=5000)
n = int(ok.sum()); s = float(np.hypot(M[0, 0], M[1, 0])); K = s * r; rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
x, y, w, h = A['patch']; t = cv2.resize(P.front, None, fx=K, fy=K, interpolation=cv2.INTER_AREA); q = (np.array([x, y]) - P.org) * K
t = cv2.getRectSubPix(t, (int(w * K), int(h * K)), (float(q[0]), float(q[1]))); off = A.get('neck_offset', {}); cells = {}
for n_, im in P.cells.items():
    m = cv2.matchTemplate(im, t, cv2.TM_CCOEFF_NORMED); _, v, _, p = cv2.minMaxLoc(m)
    o = off.get(key(n_), off.get(str(n_[0]), 0)) if isinstance(off, dict) else 0
    cells[key(n_)] = dict(at=[p[0] + t.shape[1] / 2, p[1] + t.shape[0] / 2], score=round(float(v), 3), neck_offset=o - (off.get('0', 0) if isinstance(off, dict) else 0))
P.save('align.json', dict(K=K, anchor=[x, y], inliers=n, rotation=rot, cells=cells)); P._al = None
print(f'centre cell: {n} matching points, {K:.4f} cell px per canvas px, rotation {rot:.2f} deg')
if n < 60: print('WARNING: the centre cell hardly matches the front view. It must be a redraw of the same picture.')
if abs(rot) > .6: print('WARNING: the centre cell is tilted.')
W = 3.2 * P.ip; k = 420 / W; out = []
for n_ in CELLS:
    win = (x - W / 2, y - .62 * W, W, .78 * W); g = grid(P.window(n_, win, k), win[0], win[1], k, 50)
    cv2.line(g, (210, 0), (210, g.shape[0]), (255, 0, 0), 1); cv2.putText(g, f'{key(n_)}  score {cells[key(n_)]["score"]}', (30, 30), 0, .55, (0, 0, 255), 2, 16); out.append(g)
imwrite(P.work / 'align.png', board(out)); print('anchor scores', {k: v['score'] for k, v in cells.items()}); print('look at', P.work / 'align.png', '- the blue line must run down the middle of the neck in every cell')
