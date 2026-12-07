#!/usr/bin/env python3
"""Replay one test and compare every answer with the published record, byte for byte (signing excluded, see shim/signed.py).
  python replay/replay.py det1 DATA_DIR            (DATA_DIR: LAW1's pinned repositories, fetched by replay/fetch.sh det1)
  python replay/replay.py det2|det3 QUESTIONS_DIR REPOS_DIR
  python replay/replay.py det4 QUESTIONS_FILE REPOS_DIR
  python replay/replay.py det5|det6 PARQUET_FILE REPOS_DIR
Prints MATCH or the first difference; exit code 0 only on MATCH."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(HERE, "shim"), os.path.join(ROOT, "layer")]
AT = {"det1": "2026-12-07T07:20:00Z", "det2": "2026-12-07T07:40:00Z", "det3": "2026-12-07T07:50:00Z", "det4": "2026-12-07T08:00:00Z",
      "det5": "2026-12-07T08:10:00Z", "det6": "2026-12-07T08:30:00Z"}

def main():
    t = sys.argv[1]; args = sys.argv[2:]
    import importlib
    if t not in AT: sys.exit(f"unknown test {t}")
    root = tempfile.mkdtemp(); os.makedirs(os.path.join(root, "platform", "core"))        # the layout the code fingerprints itself in
    import shutil
    for d in AT:
        os.makedirs(os.path.join(root, d)); shutil.copy(os.path.join(ROOT, "layer", f"{d}.py"), os.path.join(root, d))
        for f in os.listdir(os.path.join(ROOT, "record", d)):
            if not f.startswith(("RESULT", "SEAL", "ADDENDUM")): shutil.copy(os.path.join(ROOT, "record", d, f), os.path.join(root, d))
    mods = {}
    for d in AT:
        m = importlib.import_module(d); mods[d] = m
        if hasattr(m, "ROOT"): m.ROOT = root
    for d in AT:
        if hasattr(mods[d], "HERE"): mods[d].HERE = os.path.join(root, d)
    if t == "det6": mods["det5"].HERE = os.path.join(root, "det6")
    out = (mods["det5"] if t == "det6" else mods[t]).run(*args, AT[t])
    out = out[0] if isinstance(out, tuple) else out
    rec = os.path.join(ROOT, "record", t); pub = None
    for f in sorted(os.listdir(rec)):
        if f.startswith("RESULT_") and f.endswith(".json"): pub = json.load(open(os.path.join(rec, f))); break
    a, b = json.dumps(out["rows"], sort_keys=True), json.dumps(pub["rows"], sort_keys=True)
    if a == b: print(f"{t}: MATCH ({len(out['rows'])} rows, byte-identical with record/{t}/{f})"); return 0
    i = next(k for k in range(min(len(a), len(b))) if a[k] != b[k]); print(f"{t}: DIFFERENT at byte {i}: {a[i-60:i+60]!r} vs {b[i-60:i+60]!r}"); return 1

if __name__ == "__main__": sys.exit(main())
