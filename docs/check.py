"""Checks this repository before publishing:   python docs/check.py [folder]
1. every .py compiles (nothing is written)   2. every .sh passes `bash -n`, if bash is found
3. no machine paths, e-mail addresses or keys in text files   4. no Python caches"""
import re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).resolve()
TEXT = {'.py', '.sh', '.md', '.txt', '.json', '.yml', '.yaml', '.toml', '.cfg', '.mjs', ''}
PATTERNS = {
    'drive path': r'(?<![A-Za-z])[A-Za-z]:(?:\\|/(?!/))(?!Windows/Fonts/)[^\s\'"`]*',
    'Git Bash drive path': r'(?<![\w.$})\]*>/-])/[a-z]/[A-Za-z0-9._\u4e00-\u9fff-]{2,}',
    'home folder': r'(?<![\w.])/(?:home|Users)/[A-Za-z0-9._-]+',
    'e-mail': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?:com|org|net|edu|gov|cn|jp|io|dev|me|info)\b(?!\()',
    'key': r'\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,}|xox[abprs]-[\w-]{10,}|hf_[A-Za-z0-9]{20,})',
    'private key': r'-----BEGIN [A-Z ]*PRIVATE KEY',
    'secret in code': r'(?i)\b(?:api[_-]?key|secret|passwd|password|access[_-]?token)\b\s*[=:]\s*[\'"][^\'"\s]{8,}[\'"]',
}

files = sorted(p for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.relative_to(ROOT).parts)
bash = shutil.which('bash')
if bash and re.search('system32|windowsapps', bash.lower()):      # those start WSL, not Git Bash
    bash = None
bad, count = [], {'py': 0, 'sh': 0, 'text': 0}
for p in files:
    name = p.relative_to(ROOT).as_posix()
    if '__pycache__' in p.parts or p.suffix == '.pyc':
        bad.append(f'{name}: Python cache')
        continue
    if p.suffix not in TEXT:
        continue
    count['text'] += 1
    try:
        text = p.read_text(encoding='utf-8')
    except UnicodeDecodeError as e:
        bad.append(f'{name}: not UTF-8 ({e})')
        continue
    if p.suffix == '.py':
        count['py'] += 1
        try:
            compile(text, name, 'exec', dont_inherit=True)
        except SyntaxError as e:
            bad.append(f'{name}:{e.lineno}: {e.msg}')
    if p.suffix == '.sh':
        count['sh'] += 1
        if '\r' in p.read_bytes().decode('utf-8'):
            bad.append(f'{name}: CRLF line ends')
        if bash:
            r = subprocess.run([bash, '-n'], input=p.read_bytes(), capture_output=True)
            if r.returncode:
                bad.append(f'{name}: {r.stderr.decode("utf-8", "replace").strip()}')
    for i, line in enumerate(text.splitlines(), 1):
        for what, rx in PATTERNS.items():
            for m in re.finditer(rx, line):
                bad.append(f'{name}:{i}: {what}: {m.group(0)[:80]}')

print(f"{len(files)} files, {count['py']} .py, {count['sh']} .sh{'' if bash else ' (bash not found, not checked)'}, {count['text']} text files read")
print('\n'.join(bad) if bad else 'OK')
sys.exit(bool(bad))
