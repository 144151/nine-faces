"""Self-test: draws the test character, runs every step on it and compares the result with the known movement.  About one minute.
    python run_all.py [folder]          exit code 0 = everything passed"""
import json, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; S = HERE.parent / 'scripts'; D = Path(sys.argv[1] if len(sys.argv) > 1 else 'example_project').resolve(); P = D / 'project.json'; bad = []


def run(name, *cmd):
    t = time.time(); r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace'); ok = r.returncode == 0; print('ok  ' if ok else 'FAIL', name.ljust(16), f'{time.time() - t:5.1f} s', flush=True)
    if not ok: bad.append(name); print(r.stdout[-2500:], r.stderr[-2500:])
    return r.stdout


py = (sys.executable, '-B', '-X', 'utf8'); run('make_example', *py, HERE / 'make_example.py', D)
for s in ('align', 'features', 'check_sheet', 'motion', 'fit', 'preview', 'error'): run(s, *py, S / f'{s}.py', P)
run('ladder', *py, S / 'preview.py', P, '--ladder', '1,1'); print(run('check_example', *py, HERE / 'check_example.py', D))
if shutil.which('node'):                              # the JavaScript sampler must agree with the Python one
    sys.path.insert(0, str(S)); sys.dont_write_bytecode = True; import numpy as np; from field import Field
    F = Field(D / 'work/field.json'); r = np.random.default_rng(3); M = {g: dict(group=g, verts=r.uniform([300, 150], [1200, 1250], (40, 2)).ravel().tolist()) for g in F.F['move']}; (D / 'work/meshes.json').write_text(json.dumps(M), encoding='utf-8')
    run('turnfield.mjs', 'node', HERE.parent / 'runtime/turnfield.mjs', D / 'work/field.json', D / 'work/meshes.json', D / 'work/keyforms.json'); K = json.loads((D / 'work/keyforms.json').read_text(encoding='utf-8')); w = 0
    for g in M:
        p = np.array(M[g]['verts']).reshape(-1, 2)
        for k, v in K[g].items(): w = max(w, float(np.abs(np.array(v).reshape(-1, 2) - p - F.shift(g, p, *map(int, k.split(',')))).max()))
    print('ok  ' if w < .02 else 'FAIL', f'JavaScript and Python differ by {w:.3f} px at most')
    if w >= .02: bad.append('parity')
else: print('look node not found, runtime/turnfield.mjs not tested')
print('\nresult:', 'FAILED: ' + ', '.join(bad) if bad else 'all passed'); sys.exit(bool(bad))
