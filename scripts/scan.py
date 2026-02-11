#!/usr/bin/env python3
"""Clawptimus Prime Scanner — workspace intelligence + optimization scoring."""
import ast, json, os, re, sys
from pathlib import Path
from collections import defaultdict

SKIP_DIRS = {'.git','node_modules','__pycache__','.venv','venv','.mypy_cache',
             '.pytest_cache','dist','build','.next','.nuxt','.output','egg-info','.eggs'}
SKIP_FILES = {'.DS_Store','Thumbs.db','package-lock.json','yarn.lock',
              'pnpm-lock.yaml','poetry.lock','Pipfile.lock','composer.lock'}
BINARY_EXT = {'.png','.jpg','.jpeg','.gif','.webp','.bmp','.ico','.svg',
    '.mp3','.mp4','.wav','.ogg','.avi','.mov','.zip','.tar','.gz','.bz2',
    '.7z','.rar','.pdf','.doc','.docx','.xls','.xlsx','.pptx','.exe',
    '.dll','.so','.dylib','.wasm','.pyc','.pyo','.class','.o','.obj',
    '.db','.sqlite','.sqlite3','.ttf','.otf','.woff','.woff2','.eot'}
CODE_EXT = {'.py','.js','.ts','.jsx','.tsx','.rb','.go','.rs','.java','.c',
    '.cpp','.h','.cs','.php','.swift','.kt','.lua','.sh','.bash','.sql',
    '.html','.css','.scss','.less','.r','.R','.pl','.zsh'}
PROSE_EXT = {'.md','.txt','.rst','.adoc'}
CONFIG_EXT = {'.json','.yaml','.yml','.toml','.ini','.cfg','.env','.xml'}

FILLER_PATTERNS = [
    r'\bin order to\b', r'\bit is important to note that\b',
    r'\bplease be aware that\b', r'\byou should always\b',
    r'\bmake sure to\b', r'\bin the event that\b',
    r'\bdue to the fact that\b', r'\bhas the ability to\b',
    r'\bat this point in time\b', r'\bwith regard to\b',
    r'\bregardless of the fact that\b', r'\bprior to\b',
    r'\bsubsequent to\b', r'\ba large number of\b',
    r'\bin a situation where\b', r'\bin terms of\b',
    r'\bnote that\b', r'\bthe reason is\b',
]
FILLER_RE = re.compile('|'.join(FILLER_PATTERNS), re.IGNORECASE)

_tiktoken_enc = None
def _get_tiktoken():
    global _tiktoken_enc
    if _tiktoken_enc is False: return None
    if _tiktoken_enc: return _tiktoken_enc
    try:
        import tiktoken
        _tiktoken_enc = tiktoken.get_encoding("cl100k_base")
        return _tiktoken_enc
    except (ImportError, Exception):
        _tiktoken_enc = False
        return None

def count_tokens(text, ext='.txt'):
    enc = _get_tiktoken()
    if enc:
        return len(enc.encode(text, disallowed_special=()))
    n = len(text)
    if ext in CODE_EXT: return int(n * 0.4)
    if ext in PROSE_EXT: return int(n * 0.75)
    return int(n * 0.5)

def file_type(ext):
    if ext in CODE_EXT: return 'code'
    if ext in PROSE_EXT: return 'docs'
    if ext in CONFIG_EXT: return 'config'
    if ext in {'.csv','.tsv'}: return 'data'
    return 'other'

def filler_density(text):
    words = text.split()
    if len(words) < 20: return 0.0
    matches = len(FILLER_RE.findall(text))
    return round(matches / (len(words) / 10), 3)

def compute_score(f, max_tokens, max_dup_sim):
    import math
    tok_score = min(100, (math.log(f['tokens'] + 1) / math.log(max_tokens + 1)) * 100) if max_tokens > 0 else 0
    comment_score = min(100, f['comment_pct'] * 3)
    blank_score = min(100, f['blank_pct'] * 4)
    dup_score = min(100, (f.get('max_dup_sim', 0) / max(max_dup_sim, 0.01)) * 100)
    verb_score = min(100, f.get('filler_density', 0) * 100)
    score = (tok_score * 0.30 + comment_score * 0.25 + blank_score * 0.10 +
             dup_score * 0.20 + verb_score * 0.15)
    return round(score, 1)

def normalized_lines(text):
    lines = set()
    for line in text.splitlines():
        stripped = line.strip().lower()
        if stripped and len(stripped) > 3 and not stripped.startswith(('#', '//', '/*', '*', '<!--')):
            lines.add(stripped)
    return lines

def jaccard_similarity(set_a, set_b):
    if not set_a or not set_b: return 0.0
    intersection = set_a & set_b
    union = set_a | set_b
    return len(intersection) / len(union) if union else 0.0

def find_duplicates(files_data, threshold=0.40):
    line_sets = {}
    for f in files_data:
        if f['lines'] > 5:
            line_sets[f['rel']] = normalized_lines(f['_text'])
    dupes = []
    checked = set()
    paths = list(line_sets.keys())
    for i, pa in enumerate(paths):
        for pb in paths[i+1:]:
            key = (pa, pb)
            if key in checked: continue
            checked.add(key)
            sim = jaccard_similarity(line_sets[pa], line_sets[pb])
            if sim >= threshold:
                dupes.append({'file_a': pa, 'file_b': pb, 'similarity': round(sim, 3)})
    return sorted(dupes, key=lambda d: d['similarity'], reverse=True)

def scan_file(path, root):
    ext = path.suffix.lower()
    if ext in BINARY_EXT or path.name in SKIP_FILES: return None
    try:
        text = path.read_text(encoding='utf-8', errors='ignore')
    except (PermissionError, OSError):
        return None
    if not text.strip(): return None

    lines = text.splitlines()
    ft = file_type(ext)
    tokens = count_tokens(text, ext)
    comment_lines = 0
    blank_lines = sum(1 for l in lines if not l.strip())
    total = max(len(lines), 1)

    for line in lines:
        s = line.strip()
        if not s: continue
        if ext == '.py' and s.startswith('#') and not s.startswith('#!'):
            comment_lines += 1

    result = dict(
        rel=str(path.relative_to(root)), extension=ext, file_type=ft,
        lines=len(lines), chars=len(text), tokens=tokens,
        comment_lines=comment_lines, blank_lines=blank_lines,
        comment_pct=round(comment_lines/total*100, 1),
        blank_pct=round(blank_lines/total*100, 1),
        filler_density=filler_density(text) if ft == 'docs' else 0.0,
        max_dup_sim=0.0,
        _text=text,
    )
    return result

def scan(root):
    root = Path(root).resolve()
    files, skipped = [], []

    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
        for fn in sorted(fns):
            fp = Path(dp) / fn
            r = scan_file(fp, root)
            if not r: skipped.append(str(fp.relative_to(root))); continue
            files.append(r)

    dupes = find_duplicates(files)
    dup_map = defaultdict(float)
    for d in dupes:
        dup_map[d['file_a']] = max(dup_map[d['file_a']], d['similarity'])
        dup_map[d['file_b']] = max(dup_map[d['file_b']], d['similarity'])
    for f in files:
        f['max_dup_sim'] = round(dup_map.get(f['rel'], 0.0), 3)

    max_tok = max((f['tokens'] for f in files), default=1)
    max_dup = max((f['max_dup_sim'] for f in files), default=0.01)
    for f in files:
        f['score'] = compute_score(f, max_tok, max_dup)

    files.sort(key=lambda f: f['score'], reverse=True)

    total_tok = sum(f['tokens'] for f in files)
    total_lines = sum(f['lines'] for f in files)
    by_type = {}
    for f in files:
        t = f['file_type']
        by_type.setdefault(t, dict(count=0, tokens=0, lines=0))
        by_type[t]['count'] += 1; by_type[t]['tokens'] += f['tokens']; by_type[t]['lines'] += f['lines']

    tok_method = 'tiktoken (cl100k_base)' if _get_tiktoken() else 'heuristic'

    return dict(
        workspace=str(root), token_method=tok_method,
        total_files=len(files), total_lines=total_lines,
        total_tokens=total_tok, skipped=len(skipped),
        by_type=by_type, duplicates=dupes, files=files,
    )

def print_report(report, budget=None):
    s = report
    print(f"\n🔍 Clawptimus Prime Scan")
    print(f"{'='*60}")
    print(f"Workspace : {s['workspace']}")
    print(f"Token est : {s['token_method']}")
    print(f"Files     : {s['total_files']} scanned, {s['skipped']} skipped")
    print(f"Lines     : {s['total_lines']:,}")
    print(f"Tokens    : {s['total_tokens']:,}")

    print(f"\nBy type:")
    for ft, d in sorted(s['by_type'].items(), key=lambda x: x[1]['tokens'], reverse=True):
        print(f"  {ft:<8} {d['count']:>3} files  {d['tokens']:>8,} tok  {d['lines']:>7,} lines")

    if s['duplicates']:
        print(f"\n⚠️  Duplicate/overlap detected ({len(s['duplicates'])} pairs):")
        for d in s['duplicates'][:5]:
            print(f"  {d['similarity']*100:>5.1f}%  {d['file_a']}  ↔  {d['file_b']}")

    print(f"\nTop optimization targets (by score):")
    print(f"  {'Score':>5}  {'Tokens':>7}  {'Cmt%':>4}  {'File'}")
    print(f"  {'─'*5}  {'─'*7}  {'─'*4}  {'─'*40}")
    for f in s['files'][:20]:
        print(f"  {f['score']:>5.1f}  {f['tokens']:>7,}  {f['comment_pct']:>3.0f}%  {f['rel']}")

def main():
    args = sys.argv[1:]
    if not args:
        print("Usage: scan.py <path>", file=sys.stderr)
        sys.exit(1)

    path = args[0]
    report = scan(path)
    print_report(report)

if __name__ == '__main__':
    main()
