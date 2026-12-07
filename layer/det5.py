#!/usr/bin/env python3
"""DET5 (BLIND): locate the files a real fix changed, from the issue text alone; no model. SWE-bench Lite test split (SWE-bench, MIT),
fingerprinted in SWEBL_SHA256SUMS; sample fixed by rule before any text was read: the first 6 instances per repository by instance_id
(PINS_DET5.txt, 66 instances, each at its own base commit). Truth: the .py files the gold patch modifies that exist at the base commit.
FIELD        BM25 over whole files (the standard lexical baseline for this task), integer arithmetic, 5 files.
DET4 LAYER   DET4's layer without links (its best arm), as information.
DET5 LAYER   integer rank fusion over the whole state of the repository, four views of one structure:
               (a) whole-file BM25 rank (the field's view, prior art as foundation)            weight 1
               (b) best structure-table member per file (DET3 table, BM25 over members)        weight 1
               (c) files of definitions the text names that resolve to one place (DET2)         weight 2
               (d) files whose path, path tail or module name the text names                   weight 3
             score(file) = sum of weight x 1,000,000 // (60 + rank in that view); ties by path. Then, inside the first file, the 3 best
             members by (b) are the evidence handed on.
ONE RULE     LOCATED@k for every arm: one of the first k files is a truth file. Evidence ratio: all .py bytes / evidence bytes.
SIGNED       one SRC-X.5 log, keys derived from the code, fixed clock; one record per instance."""
import hashlib, json, os, re, sys, tempfile, time
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in ("platform/core", "det1", "det2", "det3", "det4"): sys.path.insert(0, os.path.join(ROOT, p))
from det1 import Store
import det2, det3, det4

def ranks(order): return {f: r for r, f in enumerate(order, 1)}

def named_paths(text, files):
    hits = []
    for p in files:
        mod = p[:-3].replace("/", "."); tail = p.split("/", 1)[-1] if "/" in p else None
        keys = [p] + ([tail] if tail else []) + ([mod] if "." in mod else [])
        pos = [m.start() for x in keys for m in [re.search(r"(?<![A-Za-z0-9_./])" + re.escape(x) + r"(?![A-Za-z0-9_/])", text)] if m]
        if pos: hits.append((min(pos), p))
    return [p for _, p in sorted(hits)]

def named_defs(text, defs):
    out = []
    for c in det2.candidates(text):
        r = det2.resolve(defs, c)
        if r and r[0] not in out: out.append(r[0])
    return out

def run(pq_file, rdir, at):
    import pyarrow.parquet as pq
    import signed, records as REC
    h = hashlib.sha256()
    for p in sorted(["det5/det5.py", "det4/det4.py", "det3/det3.py", "det2/det2.py", "det1/det1.py", "det5/PINS_DET5.txt", "det5/SWEBL_SHA256SUMS"] + [f"platform/core/{f}" for f in os.listdir(os.path.join(ROOT, "platform", "core")) if f.endswith(".py") and not f.startswith("test_")]):
        h.update(p.encode()); h.update(open(os.path.join(ROOT, p), "rb").read())
    signed.DERIVE = h.hexdigest(); REC.CLOCK = datetime.fromisoformat(at.replace("Z", "+00:00"))
    from signed import SignedLog, X
    from agents import lab_host, Role
    assert hashlib.sha256(open(pq_file, "rb").read()).hexdigest() == open(os.path.join(HERE, "SWEBL_SHA256SUMS")).read().split()[0], "data differs from the seal"
    data = {r["instance_id"]: r for r in pq.read_table(pq_file).to_pylist()}
    L = SignedLog(tempfile.mkdtemp()); node = Role("node", L, lab_host()); rows, cpu = [], {}
    for line in open(os.path.join(HERE, "PINS_DET5.txt")):
        iid, repo, commit = line.split(); r = data[iid]; assert r["base_commit"] == commit
        t0 = time.process_time(); S = Store(os.path.join(rdir, repo.replace("/", "_"))); root = S.get(commit)[1].split(b"\n")[0][5:].decode()
        defs = det2.index(S, root); members, files, sizes = det4.build(S, root); S.close()
        allf = [f[0] for f in files]; exist = set(allf)
        gold = sorted({b for a, b in re.findall(r"^diff --git a/(\S+) b/(\S+)$", r["patch"], re.M) if b.endswith(".py") and b in exist})
        text = r["problem_statement"]; qw = det3.words(text)
        FB = det4.BM25S([f[1] for f in files]); fsc = FB.scores(qw); field_order = sorted(fsc, key=lambda i: (-fsc[i], i))
        field = [files[i][0] for i in field_order[:5]]
        RS = det4.BM25S([m[3] for m in members]); msc = RS.scores(qw); morder = sorted(msc, key=lambda i: (-msc[i], i))
        best_file = []
        for i in morder:
            if members[i][0] not in best_file: best_file.append(members[i][0])
            if len(best_file) >= 100: break
        det4_arm = [members[i][0] for i in morder[:5]]
        views = [(ranks([files[i][0] for i in field_order[:100]]), 1), (ranks(best_file), 1), (ranks(named_defs(text, defs)), 2), (ranks(named_paths(text, allf)), 3)]
        fused = {}
        for rk, w in views:
            for f, rnk in rk.items(): fused[f] = fused.get(f, 0) + w * (1_000_000 // (60 + rnk))
        det5 = sorted(fused, key=lambda f: (-fused[f], f))[:5]
        evid = [i for i in morder if det5 and members[i][0] == det5[0]][:3]; ev_bytes = sum(members[i][4] for i in evid)
        cpu[iid] = time.process_time() - t0
        row = {"instance": iid, "repo": repo, "gold": gold, "locatable": bool(gold), "det5": det5, "field": field, "det4_layer": det4_arm,
               "repo_py_bytes": sum(sizes.values()), "evidence_bytes": ev_bytes,
               "evidence": [f"{members[i][0]}:{members[i][1]}:{members[i][2]}" for i in evid]}
        for arm in ("det5", "field", "det4_layer"):
            row[f"{arm}_at1"] = bool(gold) and bool(row[arm]) and row[arm][0] in gold
            row[f"{arm}_at5"] = bool(gold) and any(x in gold for x in row[arm][:5])
        rows.append(row)
        node.put(REC.landed(node.a, None, f"det5 {iid}", {"det5": ",".join(det5)[:400], **{k: str(row[k]) for k in ("det5_at1", "det5_at5", "field_at1", "field_at5")}}))
    out = {"head": L.head(), "records": len(L.recs), "rows": rows,
           "chain_intact": X.main(["check-log", "--log", L.d]) in (None, 0), "srcx5_all_pass": all(X.check(r) == [] for r in L.recs.values())}
    signed.DERIVE = None; REC.CLOCK = None
    return out, cpu

if __name__ == "__main__":
    out, cpu = run(sys.argv[1], sys.argv[2], sys.argv[3]); name = sys.argv[4] if len(sys.argv) > 4 else "local"
    json.dump(out, open(os.path.join(HERE, f"RESULT_{name}.json"), "w"), indent=1)
    json.dump(cpu, open(os.path.join(HERE, f"CPU_{name}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
