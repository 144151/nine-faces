"""Is the reference sheet good enough?  Run after align.py and features.py, before any fitting.      python check_sheet.py project.json
A FAIL has two possible causes.  Open work/features.png first: if a box sits on the wrong thing, correct the plate in project.json
or the number in work/features.json.  If the boxes are right, the drawing is wrong: ask for a new sheet (references/sheet.md)."""
import sys
from ts import *

P = Project(sys.argv[1]); A = P.al; F = P.load('features.json'); ip = P.ip; bad = []; soft = []


def say(ok, what, hard=True):
    print('ok   ' if ok else 'FAIL ' if hard else 'look ', what)
    if not ok: (bad if hard else soft).append(what)


m = lambda n: F[key(n)]['plates']; X = lambda n, q: np.array(m(n)[q]['d']) / ip; eyes = lambda n: (P.cfg['plates']['eye_R'][0] + m(n)['eye_R']['d'][0] - P.cfg['plates']['eye_L'][0] - m(n)['eye_L']['d'][0]) / ip
h = [c.shape[:2] for c in P.cells.values()]; say(abs(h[0][0] - h[0][1]) < 9, f'cells are {h[0][1]}x{h[0][0]} px, square'); say(ip * A['K'] >= 110, f'eyes are {ip * A["K"]:.0f} px apart in a cell (110 is the least, 250 is good)')
say(A['inliers'] >= 60 and abs(A['rotation']) < .6, f'the centre cell is the front view again: {A["inliers"]} matching points, turned {A["rotation"]:.2f} deg'); c = max(np.linalg.norm(X((0, 0), q)) for q in ('eye_L', 'eye_R', 'nose', 'mouth')); say(c < .03, f'features of the centre cell sit where the front view has them: worst {c:.3f} eye distances')
s = [v['score'] for v in A['cells'].values()]; say(min(s) > .55, f'the collar is the same in all cells: worst match {min(s):.2f}', False)
for n in POSES:
    k = min(m(n)[q]['score'] for q in ('eye_L', 'eye_R', 'mouth')); e = eyes(n); d = (X(n, 'eye_L') + X(n, 'eye_R')) / 2; roll = np.degrees(np.arctan2(m(n)['eye_R']['d'][1] - m(n)['eye_L']['d'][1], ip * e)); p = key(n)
    say(k > .5, f'{p}: eyes and mouth found, worst match {k:.2f}')
    if n[0]: say(d[0] * n[0] > .08, f'{p}: turned the right way, eyes moved {d[0]:+.2f}'); say(.72 < e < .985, f'{p}: eyes {e:.2f} as far apart as in front view (about .87 at 30 deg)', False)
    if n[1]: say(d[1] * n[1] < -.03, f'{p}: {"up" if n[1] > 0 else "down"} the right way, eyes moved {d[1]:+.2f}')
    say(abs(roll) < (2 if 0 in n else 7), f'{p}: head not tilted, eye line {roll:+.1f} deg' + ('' if 0 in n else ' (up to 5 is natural in a corner)'), 0 in n)
    say(len(F[p]['jaw']) >= 25, f'{p}: jaw line readable, {len(F[p]["jaw"])} points', False)
for y in (1, 0, -1):
    q = max(np.linalg.norm(X((-1, y), a) - X((1, y), b) * [-1, 1]) for a, b in (('eye_L', 'eye_R'), ('eye_R', 'eye_L'), ('nose', 'nose'), ('mouth', 'mouth'))); say(q < .09, f'row {y:+d}: left and right are mirror images within {q:.3f} eye distances (they are averaged)', q > .16)
for x in (-1, 1):
    q = max(np.linalg.norm(X((x, y), a) - X((x, 0), a) - X((0, y), a)) for y in (1, -1) for a in ('eye_L', 'eye_R', 'mouth')); say(q < .2, f'column {x:+d}: corners are about turn plus nod, off by {q:.3f}', False)
print('\nresult:', 'NOT usable' if bad else 'usable' + (f', look at {len(soft)} points by eye' if soft else '')); sys.exit(bool(bad))
