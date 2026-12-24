"""Compares work/field.json of the example with the true movement.      python check_example.py [folder]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from field import Field
from ts import *

P = Project(Path(sys.argv[1] if len(sys.argv) > 1 else 'example_project') / 'project.json'); F = Field(P.work / 'field.json'); Z = np.load(P.dir / 'truth.npz'); bad = 0
print('error against the true movement, in eye distances:  median   90 %   (movement itself)')
for q in Z.files:
    if q[0] != 'p': continue
    id_ = q[2:]; g = P.group_of(id_); p = Z[q]; d = Z['d_' + id_]; own = P.owner(); v = own[p[:, 1].astype(int), p[:, 0].astype(int)] == P.names.index(g)
    if v.sum() < 20: v[:] = True
    e = np.concatenate([np.linalg.norm(F.shift(g, p[v], *n) - d[i][v], axis=1) for i, n in enumerate(POSES)]) / P.ip; m = np.linalg.norm(d[:, v], axis=2).mean() / P.ip; lim = .06 if g == 'back' else .04; ok = np.median(e) < lim; bad += not ok; print('ok  ' if ok else 'HIGH', id_.ljust(10), f'{np.median(e):.3f}  {np.percentile(e, 90):.3f}  ({m:.3f})')
sys.exit(bool(bad))
