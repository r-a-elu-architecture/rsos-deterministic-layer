#!/usr/bin/env python3
"""Use the deterministic layer on your own git repository. No model, no network, no account: it reads git's objects directly.
Same input, same output, on every machine. It calls the published programs in layer/ unchanged.

  python layer.py locate ISSUE.txt PATH/TO/REPO [--commit C] [--json]
      From an issue's text, the 5 files most likely to need the fix (DET5's fusion: whole-file BM25, best-matching definition per
      file, definitions the text names, paths the text names), plus the 3 definitions of the first file to read first.
      Measured blind on 300 SWE-bench Lite issues: first file right 42.3 %, a right file in the top 5 71.7 % (record/det6).

  python layer.py ask "QUESTION" PATH/TO/REPO [--commit C] [--json]
      An exact answer for the question kinds it has a program for, or "no program for this question" (it never guesses):
        how many distinct files changed in the last 25 commits?
        which file changed in the most of the last 25 commits?
        which commit last changed <path>?            what is the size in bytes of <path>?
        what is the blob id of the licence file?      where is <Name> defined?
      The first kinds were 156/156 correct against git's own commands (record/det1).

Requirements: Python 3.9+ and git on the PATH. Nothing else."""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "layer"))
import det1, det2, det3, det4, det5

def head(repo, commit):
    return subprocess.run(["git", "-C", repo, "rev-parse", commit or "HEAD"], capture_output=True, text=True, check=True).stdout.strip()

def locate(text, repo, commit=None):
    c = head(repo, commit); S = det1.Store(repo); root = S.get(c)[1].split(b"\n")[0][5:].decode()
    defs = det2.index(S, root); members, files, sizes = det4.build(S, root); S.close()
    allf = [f[0] for f in files]; qw = det3.words(text)
    FB = det4.BM25S([f[1] for f in files]); fsc = FB.scores(qw); field_order = sorted(fsc, key=lambda i: (-fsc[i], i))
    RS = det4.BM25S([m[3] for m in members]); msc = RS.scores(qw); morder = sorted(msc, key=lambda i: (-msc[i], i))
    best_file = []
    for i in morder:
        if members[i][0] not in best_file: best_file.append(members[i][0])
        if len(best_file) >= 100: break
    views = [(det5.ranks([files[i][0] for i in field_order[:100]]), 1), (det5.ranks(best_file), 1),
             (det5.ranks(det5.named_defs(text, defs)), 2), (det5.ranks(det5.named_paths(text, allf)), 3)]
    fused = {}
    for rk, w in views:
        for f, rnk in rk.items(): fused[f] = fused.get(f, 0) + w * (1_000_000 // (60 + rnk))
    top = sorted(fused, key=lambda f: (-fused[f], f))[:5]
    evid = [i for i in morder if top and members[i][0] == top[0]][:3]
    return {"commit": c, "files": top, "read_first": [f"{members[i][0]}:{members[i][1]} {members[i][2]}" for i in evid],
            "python_files": len(files), "evidence_bytes": sum(members[i][4] for i in evid), "repository_python_bytes": sum(sizes.values())}

ASK = [(r"how many distinct files changed in the last 25 commits", "a1"),
       (r"which file changed in the most of the last 25 commits", "a2"),
       (r"which commit last changed (?P<p>\S+?)\??$", "commit_of"),
       (r"(?:what is the )?size in bytes of (?P<p>\S+?)(?: at head)?\??$", "size_of"),
       (r"blob id of the licen[cs]e file", "a6"),
       (r"where is `?(?P<n>[A-Za-z_][A-Za-z0-9_.]*)`? defined", "where")]

def ask(q, repo, commit=None):
    c = head(repo, commit); L = det1.Layer(repo, c); ql = q.strip().lower(); m = None
    try:
        for rx, kind in ASK:
            m = re.search(rx, q.strip(), re.I)
            if not m: continue
            if kind in ("a1", "a2", "a6"): return {"commit": c, "answer": getattr(L, kind)(), "program": kind}
            if kind == "commit_of":
                p = m.group("p").strip("`'\""); return {"commit": c, "answer": next((x for x, ch in L.window() if p in ch), f"not changed in the last 25 commits: {p}"), "program": kind}
            if kind == "size_of":
                p = m.group("p").strip("`'\""); e = det1.lookup(L.S, L.top(), p)
                if not e or e[0] == "160000": return {"commit": c, "answer": f"no file {p} at this commit", "program": kind}
                typ, body = L.S.get(e[1]); return {"commit": c, "answer": str(len(body)) if typ else "not present in this clone", "program": kind}
            if kind == "where":
                defs = det2.index(L.S, L.top()); r = det2.resolve(defs, m.group("n"))
                return {"commit": c, "answer": f"{r[0]}:{r[1]}" if r else f"no single definition of {m.group('n')} (none, or several)", "program": kind}
        return {"commit": c, "answer": None, "program": None, "note": "no program for this question (the layer does not guess)"}
    finally: L.S.close()

def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ("locate", "ask"): print(__doc__); sys.exit(2)
    commit = a[a.index("--commit") + 1] if "--commit" in a else None; js = "--json" in a
    if a[0] == "locate":
        text = open(a[1], encoding="utf-8", errors="replace").read() if os.path.exists(a[1]) else a[1]
        r = locate(text, a[2], commit)
        if js: print(json.dumps(r, indent=1)); return
        print(f"commit {r['commit'][:12]} · {r['python_files']} Python files")
        for i, f in enumerate(r["files"], 1): print(f"  {i}. {f}")
        print("read first:"); [print(f"  {x}") for x in r["read_first"]]
        print(f"evidence {r['evidence_bytes']} bytes of {r['repository_python_bytes']} ({r['repository_python_bytes'] // max(1, r['evidence_bytes'])}x less)")
    else:
        r = ask(a[1], a[2], commit)
        if js: print(json.dumps(r, indent=1)); return
        print(r["answer"] if r["answer"] is not None else r["note"])

if __name__ == "__main__": main()
