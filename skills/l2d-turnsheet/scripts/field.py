"""Reads field.json (the result of fit.py) and answers: where does this point go at this angle.  Same maths as runtime/turnfield.mjs."""
import json
from pathlib import Path
import numpy as np

POSES = [(-1, 1), (0, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (0, -1), (1, -1)]


def weights(t, n):
    """bilinear mix of the eight measured poses, exactly what Live2D does between keys"""
    t, n = max(-1., min(1., t)), max(-1., min(1., n)); a, b = abs(t), abs(n); w = np.zeros(8); sx, sy = (-1 if t < 0 else 1), (-1 if n < 0 else 1)
    w[POSES.index((sx, 0))] += a * (1 - b); w[POSES.index((0, sy))] += (1 - a) * b; w[POSES.index((sx, sy))] += a * b; return w


class Field:
    def __init__(self, src):
        self.F = json.loads(Path(src).read_text(encoding='utf-8')) if not isinstance(src, dict) else src
        self.G = {g: np.array(v['d'], float).reshape(8, v['n'], v['n'], 2) for g, v in self.F['groups'].items()}

    def grid(self, g, p, t, n):
        v = self.F['groups'][g]; N = v['n']; x0, y0, x1, y1 = v['box']; d = np.tensordot(weights(t, n), self.G[g], 1); p = np.asarray(p, float)
        u = np.clip((p[:, 0] - x0) / (x1 - x0), 0, 1) * (N - 1); w = np.clip((p[:, 1] - y0) / (y1 - y0), 0, 1) * (N - 1)
        i, j = np.minimum(u.astype(int), N - 2), np.minimum(w.astype(int), N - 2); f, h = (u - i)[:, None], (w - j)[:, None]
        return (d[j, i] * (1 - f) + d[j, i + 1] * f) * (1 - h) + (d[j + 1, i] * (1 - f) + d[j + 1, i + 1] * f) * h

    def plate(self, name, t, n):
        """dx, dy, width, height, tilt (degrees)"""
        return np.array([0, 0, 1, 1, 0.]) + weights(t, n) @ (np.array(self.F['plates'][name]['k'], float) - [0, 0, 1, 1, 0])

    def shift(self, group, p, t, n):
        """displacement of canvas points p (N,2) that belong to a layer group"""
        p = np.asarray(p, float); m = self.F['move'].get(group, 'fixed')
        while m.startswith('with:'): group = m[5:]; m = self.F['move'].get(group, 'fixed')
        if m == 'fixed' or (t == 0 and n == 0): return np.zeros_like(p)
        if m.startswith('plate:'):
            c = np.array(self.F['plates'][m[6:]]['at']); dx, dy, w, h, a = self.plate(m[6:], t, n); a = np.radians(a); q = (p - c) * [w, h]
            return c + [dx, dy] + np.c_[q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a), q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)] - p
        return self.grid(group, p, t, n)
