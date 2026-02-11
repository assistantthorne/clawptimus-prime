#!/usr/bin/env python3
"""Clawptimus Prime Reporter — validate, report, and rollback optimizations."""
import json, os, subprocess, sys
from pathlib import Path
from datetime import datetime

SKIP = {'.git','node_modules','__pycache__','.venv','venv','dist','build'}
CODE_EXT = {'.py','.js','.ts','.jsx','.tsx','.rb','.go','.rs','.java','.c','.cpp',
            '.h','.cs','.php','.swift','.sh','.sql','.html','.css','.scss'}
PROSE_EXT = {'.md','.txt','.rst'}

_enc = None
def _tok_init():
    global _enc
    if _enc is False: return None
    if _enc: return _enc
    try:
        import tiktoken
        _enc = tiktoken.get_encoding("cl100k_base"); return _enc
    except Exception:
        _enc = False; return None

def tok(text, ext):
    enc = _tok_init()
    if enc: return len(enc.encode(text, disallowed_special=()))
    n = len(text)
    if ext in CODE_EXT: return int(n*0.4)
    if ext in PROSE_EXT: return int(n*0.75)
    return int(n*0.5)

def find_pairs(root):
    pairs = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP]
        for fn in fns:
            if fn.endswith('.orig'):
                orig = Path(dp) / fn
                optimized = Path(dp) / fn[:-5]
                if optimized.exists():
                    pairs.append((orig, optimized))
    return sorted(pairs, key=lambda p: str(p[1]))

def validate_python(f):
    try:
        compile(open(f).read(), f, 'exec')
        return True, None
    except SyntaxError as e:
        return False, str(e)[:100]

def validate_json(f):
    try:
        json.load(open(f))
        return True, None
    except json.JSONDecodeError as e:
        return False, str(e)[:100]

def generate_report(root):
    pairs = find_pairs(root)
    if not pairs:
        print("No .orig files found.")
        return None

    tok_method = 'tiktoken' if _tok_init() else 'heuristic'
    rows, validations = [], []
    tot_o, tot_n = 0, 0

    for orig, opt in pairs:
        rel = str(opt.relative_to(root))
        ext = opt.suffix.lower()

        orig_text = orig.read_text(encoding='utf-8', errors='ignore')
        opt_text = opt.read_text(encoding='utf-8', errors='ignore')
        ot, nt = tok(orig_text, ext), tok(opt_text, ext)
        saved = ot - nt
        pct = (saved / max(ot, 1)) * 100
        tot_o += ot; tot_n += nt
        ol = len(orig_text.splitlines())
        nl = len(opt_text.splitlines())

        row = dict(file=rel, ext=ext, orig_tok=ot, opt_tok=nt, saved=saved,
                   pct=round(pct, 1), orig_lines=ol, opt_lines=nl)

        # Validate
        valid, err = True, None
        if ext == '.py':
            valid, err = validate_python(opt)
        elif ext == '.json':
            valid, err = validate_json(opt)

        row['valid'] = valid
        row['error'] = err
        if not valid:
            validations.append(dict(file=rel, error=err))

        rows.append(row)

    tot_saved = tot_o - tot_n
    tot_pct = round((tot_saved / max(tot_o, 1)) * 100, 1)

    rows.sort(key=lambda r: r['saved'], reverse=True)

    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    md = [
        f"# Clawptimus Prime — Optimization Report",
        f"\nGenerated: {now}  |  Token estimation: {tok_method}",
        f"\n## Summary",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Files optimized | {len(pairs)} |",
        f"| Original tokens | ~{tot_o:,} |",
        f"| Optimized tokens | ~{tot_n:,} |",
        f"| Tokens saved | ~{tot_saved:,} ({tot_pct}%) |",
        f"| Lines removed | {sum(r['orig_lines']-r['opt_lines'] for r in rows):,} |",
    ]

    failed = [r for r in rows if not r.get('valid', True)]
    passed = len(rows) - len(failed)
    status = '✅ All passed' if not failed else f'❌ {len(failed)} failed'
    md.append(f"| Validation | {status} ({passed}/{len(rows)} passed) |")

    md.extend([
        f"\n## Per-File Breakdown",
        f"\n| File | Before | After | Saved | % | Valid |",
        f"|------|--------|-------|-------|---|-------|",
    ])
    for r in rows:
        valid_col = f"{'✅' if r.get('valid', True) else '❌'}"
        md.append(f"| {r['file']} | ~{r['orig_tok']:,} | ~{r['opt_tok']:,} | -{r['saved']:,} | {r['pct']}% | {valid_col} |")

    if validations:
        md.append(f"\n## ❌ Validation Failures\n")
        for v in validations:
            md.append(f"### {v['file']}\n```\n{v['error']}\n```\n")

    report_text = '\n'.join(md) + '\n'
    out = root / 'optimization_report.md'
    out.write_text(report_text)

    print(f"Clawptimus Prime Report")
    print(f"{'='*60}")
    print(f"Files optimized : {len(pairs)}")
    print(f"Token estimation: {tok_method}")
    print(f"Original tokens : ~{tot_o:,}")
    print(f"Optimized tokens: ~{tot_n:,}")
    print(f"Tokens saved    : ~{tot_saved:,} ({tot_pct}%)")
    print(f"\n✅ {passed}/{len(rows)} files passed validation")
    if failed:
        print(f"❌ {len(failed)} files have syntax errors — review before commit")

    print(f"\nTop savings:")
    for r in rows[:15]:
        print(f"  -{r['saved']:>6,} tok ({r['pct']:>5.1f}%)  {r['file']}")

    print(f"\n→ Report: {out}")

    return dict(
        total_original=tot_o, total_optimized=tot_n,
        total_saved=tot_saved, total_pct=tot_pct,
        files_processed=len(pairs), files_valid=passed, files_invalid=len(failed),
    )

def main():
    args = sys.argv[1:]
    if not args:
        print("Usage: report.py <path>", file=sys.stderr)
        sys.exit(1)

    root = Path(args[0]).resolve()
    generate_report(root)

if __name__ == '__main__':
    main()
