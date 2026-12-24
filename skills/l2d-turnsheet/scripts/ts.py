"""Shared by every step: the project file, the nine cells, canvas <-> cell coordinates, which layer owns a pixel.
All coordinates in files are canvas pixels of the front view.  Lengths tuned by hand are scaled with the eye distance."""
import fnmatch, json
from pathlib import Path
import cv2
import numpy as np

CELLS = [(x, y) for y in (1, 0, -1) for x in (-1, 0, 1)]      # (turn, nod): turn -1 = to screen left, nod +1 = looking up
POSES = [c for c in CELLS if c != (0, 0)]
key = lambda c: '%d,%d' % tuple(c)
mirror = lambda c: (-c[0], c[1])
F32 = np.float32


def imread(p):
    im = cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit(f'cannot read {p}')
    return cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else im


def imwrite(p, im):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(p.suffix, im, [1, 92] if p.suffix == '.jpg' else [])[1].tofile(str(p))


class Project:
    def __init__(self, path):
        self.path = Path(path).resolve(); self.dir = self.path.parent
        self.cfg = c = json.loads(self.path.read_text(encoding='utf-8'))
        self.work = self.dir / c.get('work', 'work'); self.work.mkdir(parents=True, exist_ok=True)
        sheet = imread(self.dir / c['sheet'])[..., :3]; h, w = sheet.shape[:2]
        self.cells = {n: sheet[round(j * h / 3):round((j + 1) * h / 3), round(i * w / 3):round((i + 1) * w / 3)]
                      for n, (j, i) in zip(CELLS, [(j, i) for j in range(3) for i in range(3)])}
        self.bg = np.array(c.get('background') or np.median(self.cells[0, 0][:24, :24].reshape(-1, 3), 0), F32)
        f = imread(self.dir / c['front']); self.size = f.shape[1], f.shape[0]
        self.head = tuple(c.get('head') or (0, 0, *self.size))                  # x, y, w, h: head and collar, the part that is measured
        x, y, w, h = self.head; f = f[y:y + h, x:x + w]
        if f.shape[2] == 4:
            a = f[..., 3:].astype(F32) / 255; f = f[..., :3] * a + self.bg * (1 - a)
        self.front = np.ascontiguousarray(f[..., :3].astype(np.uint8)); self.org = np.array([x, y], F32)
        P = c['plates']; self.ip = float(abs(P['eye_R'][0] - P['eye_L'][0])); self.u = self.ip / 327.   # eye distance; 1 u = the scale the constants were tuned at
        self.axis = float(c.get('axis_x', (P['eye_R'][0] + P['eye_L'][0]) / 2))
        self._al = None; self._own = None; self._layers = None

    # ---- canvas <-> cell
    @property
    def al(self):
        if self._al is None:
            p = self.work / 'align.json'
            if not p.exists(): raise SystemExit('run align.py first')
            self._al = json.loads(p.read_text(encoding='utf-8'))
        return self._al

    def _t(self, c):                                  # cell px = canvas px * K + t
        K, a = self.al['K'], self.al['cells'][key(c)]
        return K, np.array(a['at'], float) + np.array([a['neck_offset'], 0]) * K - np.array(self.al['anchor'], float) * K

    def to_cell(self, c, p): K, t = self._t(c); return np.asarray(p, float) * K + t
    def to_canvas(self, c, p): K, t = self._t(c); return (np.asarray(p, float) - t) / K

    def window(self, c, win, k=1.):
        """cell c drawn in a canvas window (x, y, w, h) at k output px per canvas px; c=None gives the front view"""
        x, y, w, h = win
        if c is None: src, s, t = self.front, k, -(np.array([x, y]) - self.org) * k
        else: K, t0 = self._t(c); src, s, t = self.cells[c], k / K, -(np.array([x, y]) * K + t0) * k / K
        return cv2.warpAffine(src, F32([[s, 0, t[0]], [0, s, t[1]]]), (round(w * k), round(h * k)),
                              flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    # ---- layers and groups
    def layers(self):
        p = self.cfg.get('layers')
        if not p: return []
        if self._layers is not None: return self._layers
        L = json.loads((self.dir / p).read_text(encoding='utf-8')); L = L['layers'] if isinstance(L, dict) else L
        self._layers = [dict(l, path=(self.dir / p).parent / l['file']) for l in L]              # bottom to top: id, file, x, y
        return self._layers

    def group_of(self, id_):
        for g, v in self.cfg['groups'].items():
            if any(fnmatch.fnmatch(id_, q) for q in v['layers']): return g
        return None

    def owner(self):
        """for every pixel of the head window: index of the group whose layer is on top there, -1 for none"""
        if self._own is None:
            self.names = list(self.cfg['groups']); w, h = self.head[2:]; o = np.full((h, w), -1, np.int16)
            for l in self.layers():
                if l.get('hidden') or l.get('blend', 'normal') != 'normal': continue
                a = imread(l['path']); a = a[..., 3] if a.shape[2] == 4 else np.full(a.shape[:2], 255, np.uint8)
                x, y = int(l.get('x', 0) - self.org[0]), int(l.get('y', 0) - self.org[1])
                x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + a.shape[1], w), min(y + a.shape[0], h)
                if x1 <= x0 or y1 <= y0: continue
                g = self.group_of(l['id']); o[y0:y1, x0:x1][a[y0 - y:y1 - y, x0 - x:x1 - x] > 110] = -1 if g is None else self.names.index(g)
            self._own = o
        return self._own

    def load(self, name): return json.loads((self.work / name).read_text(encoding='utf-8'))
    def save(self, name, o, **k): (self.work / name).write_text(json.dumps(o, ensure_ascii=False, **(k or dict(indent=1))), encoding='utf-8')


def sift_match(a, b, ratio=.8):
    s = cv2.SIFT_create(contrastThreshold=.012, edgeThreshold=16); cl = cv2.createCLAHE(2., (12, 12))
    (ka, da), (kb, db) = (s.detectAndCompute(cl.apply(cv2.cvtColor(i, cv2.COLOR_BGR2GRAY)), None) for i in (a, b))
    m = [p for p, q in cv2.BFMatcher().knnMatch(da, db, k=2) if p.distance < ratio * q.distance]
    return F32([ka[p.queryIdx].pt for p in m]).reshape(-1, 2), F32([kb[p.trainIdx].pt for p in m]).reshape(-1, 2)


def grid(im, x0, y0, k, step):
    """draw a labelled canvas-coordinate grid, for reading points by eye"""
    im = im.copy()
    for x in range((int(x0) // step + 1) * step, int(x0 + im.shape[1] / k) + 1, step):
        X = int((x - x0) * k); cv2.line(im, (X, 0), (X, im.shape[0]), (0, 150, 0), 1); cv2.putText(im, str(x), (X + 2, 12), 0, .4, (0, 0, 210), 1, 16)
    for y in range((int(y0) // step + 1) * step, int(y0 + im.shape[0] / k) + 1, step):
        Y = int((y - y0) * k); cv2.line(im, (0, Y), (im.shape[1], Y), (0, 150, 0), 1); cv2.putText(im, str(y), (2, Y - 3), 0, .4, (0, 0, 210), 1, 16)
    return im


def board(ims, cols=3):
    return np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)])
