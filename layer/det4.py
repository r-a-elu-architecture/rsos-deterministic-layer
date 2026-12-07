#!/usr/bin/env python3
"""DET4 (BLIND): the layer, frozen, on SWE-QA-Pro (Apache 2.0; 260 questions over 26 long-tail repositories pinned by the dataset
itself; question file fingerprinted in SWEQAPRO_SHA256SUMS). No question or answer text was read before the seal.
LAYER (RSOS)   DET3's structure table and integer BM25, plus LINKS: the 50 best-ranked members are re-scored by the members they are
               linked to among those 50 (a member's name used in the other's segment, either direction): score + sum(neighbour // 4).
               Rank 1: DET2's exact-name answer when it resolves. Output: 5 locations.
ABLATION       the same without links (DET3 as it was), as information.
FIELD          the field's standard lexical retrieval: BM25 over whole files (integer arithmetic), 5 files.
ONE RULE FOR ALL ARMS (fixed before the run): a question is LOCATABLE if its human-checked answer names a .py file of the repository
               (path, path without first directory, or module name); an arm LOCATES@k if the file of one of its first k locations is
               one of those files. Evidence = bytes of the layer's 5 located definitions vs all .py bytes of the repository."""
import hashlib, json, os, re, sys, tempfile
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in ("platform/core", "det1", "det2", "det3"): sys.path.insert(0, os.path.join(ROOT, p))
from det1 import Store, tree, is_tree
import det2, det3

IDENT = re.compile(rb"[A-Za-z_][A-Za-z0-9_]*")

def build(S, root):
    members, files, sizes = [], [], {}
    stack = [(root, "")]
    while stack:
        t, pre = stack.pop()
        for name, (mode, sha) in sorted(tree(S, t).items()):
            if is_tree(mode): stack.append((sha, pre + name + "/")); continue
            if not (name.endswith(".py") and mode in ("100644", "100755")): continue
            typ, body = S.get(sha)
            if typ is None: continue
            path = pre + name; text = body.decode("utf-8", "replace"); sizes[path] = len(body)
            pw = det3.words(path[:-3]); fdoc = {}
            for w in det3.words(text) + pw * 2: fdoc[w] = fdoc.get(w, 0) + 1
            files.append((path, fdoc))
            ms = list(det3.DEFL.finditer(body))
            for k, m in enumerate(ms):
                end = ms[k + 1].start() if k + 1 < len(ms) else len(body)
                seg = body[m.start():end]; nm = m.group(2).decode(); d = {}
                for w in det3.words(seg.decode("utf-8", "replace")) + det3.words(nm) * 3 + pw * 2: d[w] = d.get(w, 0) + 1
                members.append((path, body.count(b"\n", 0, m.start()) + 1, nm, d, end - m.start(), {x.decode() for x in IDENT.findall(seg)}))
    return members, files, sizes

class BM25S(det3.BM25):
    def scores(self, q):
        sc = {}
        for t in set(q):
            if t not in self.post: continue
            idf = self.idf[t] * q.count(t)
            for i, f in self.post[t]:
                tfp = (f * 22 * 100 * self.A * 1000) // (f * 10 * 100 * self.A + 12 * ((100 - 75) * self.A + 75 * self.dl[i]))
                sc[i] = sc.get(i, 0) + idf * tfp
        return sc

def linked(members, sc):
    cand = sorted(sc, key=lambda i: (-sc[i], i))[:50]; new = {}
    for i in cand:
        add = 0
        for j in cand:
            if j != i and (members[j][2] in members[i][5] or members[i][2] in members[j][5]): add += sc[j] // 4
        new[i] = sc[i] + add
    return sorted(new, key=lambda i: (-new[i], i))[:5], cand[:5]

def pyfiles_named(ref, files):
    fs = set()
    for p in files:
        mod = p[:-3].replace("/", "."); tail = p.split("/", 1)[-1]
        if p in ref or ("/" in p and tail in ref) or mod in ref or ("." in mod and mod.split(".", 1)[-1] in ref): fs.add(p)
    return fs

def run(qfile, rdir, at):
    import signed, records as REC
    h = hashlib.sha256()
    for p in sorted(["det4/det4.py", "det3/det3.py", "det2/det2.py", "det1/det1.py", "det4/PINS_DET4.txt", "det4/SWEQAPRO_SHA256SUMS"] + [f"platform/core/{f}" for f in os.listdir(os.path.join(ROOT, "platform", "core")) if f.endswith(".py") and not f.startswith("test_")]):
        h.update(p.encode()); h.update(open(os.path.join(ROOT, p), "rb").read())
    signed.DERIVE = h.hexdigest(); REC.CLOCK = datetime.fromisoformat(at.replace("Z", "+00:00"))
    from signed import SignedLog, X
    from agents import lab_host, Role
    L = SignedLog(tempfile.mkdtemp()); node = Role("node", L, lab_host()); rows = []
    raw = open(qfile, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == open(os.path.join(HERE, "SWEQAPRO_SHA256SUMS")).read().split()[0], "question file differs from the seal"
    Q = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    for line in open(os.path.join(HERE, "PINS_DET4.txt")):
        repo, commit = line.split(); name = repo.replace("/", "_"); qs = [q for q in Q if q["repo"] == repo and q["commit_id"] == commit]
        S = Store(os.path.join(rdir, name)); root = S.get(commit)[1].split(b"\n")[0][5:].decode()
        defs = det2.index(S, root); members, files, sizes = build(S, root); S.close()
        RS = BM25S([m[3] for m in members]); FB = det3.BM25([f[1] for f in files]); allf = [f[0] for f in files]
        c = {k: 0 for k in ("questions", "locatable", "rsos_at1", "rsos_at5", "ablation_at1", "ablation_at5", "field_at1", "field_at5")}
        ev, out = [], []
        for q in qs:
            c["questions"] += 1; qw = det3.words(q["question"]); exact = det2.ask(defs, q["question"])
            top, abl = linked(members, RS.scores(qw))
            first = [exact.rsplit(":", 1)[0]] if exact else []
            rs = (first + [members[i][0] for i in top])[:5]; ab = (first + [members[i][0] for i in abl])[:5]
            fl = [files[i][0] for i in FB.top(qw, 5)]
            fs = pyfiles_named(q["answer"], allf)
            if fs:
                c["locatable"] += 1
                for arm, lst in (("rsos", rs), ("ablation", ab), ("field", fl)):
                    c[f"{arm}_at1"] += bool(lst) and lst[0] in fs; c[f"{arm}_at5"] += any(x in fs for x in lst)
            ev.append(sum(members[i][4] for i in top)); out.append(rs)
        ev.sort(); row = {"repo": repo, **c, "members": len(members), "repo_py_bytes": sum(sizes.values()),
                          "evidence_bytes_median": ev[len(ev) // 2] if ev else 0, "top5": out}
        rows.append(row)
        node.put(REC.landed(node.a, None, f"det4 {name[:40]}", {"top5_digest": hashlib.sha256(json.dumps(out).encode()).hexdigest()[:32],
                                                               **{k: str(v) for k, v in c.items()}}))
    out = {"head": L.head(), "records": len(L.recs), "rows": rows,
           "chain_intact": X.main(["check-log", "--log", L.d]) in (None, 0), "srcx5_all_pass": all(X.check(r) == [] for r in L.recs.values())}
    signed.DERIVE = None; REC.CLOCK = None
    return out

if __name__ == "__main__":
    out = run(sys.argv[1], sys.argv[2], sys.argv[3]); name = sys.argv[4] if len(sys.argv) > 4 else "local"
    json.dump(out, open(os.path.join(HERE, f"RESULT_{name}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
