#!/usr/bin/env python3
"""DET3 (development step, questions already seen): the deterministic layer LOCATES the code for every SWE-QA question, no model.
Same 720 questions, 15 pinned repositories, fingerprints and object reader as DET2.
STRUCTURE TABLE  every class / def in every .py file at the pinned commit (DET2's index) is a member; its properties: name words (from
                 snake_case / CamelCase), path words, docstring and comment words, identifier words of its own segment (to the next
                 definition at any indent; nested definitions are members of their own).
RSOS ARM         rank 1: DET2's exact-name answer if it resolves; then the members ranked by BM25 over their properties (name words
                 counted 3x, path words 2x) -> the top 5 locations "path:line name".
FIELD ARM        the field's standard lexical retrieval, as information: BM25 over whole files -> the top 5 files.
Both arms use integer arithmetic only (fixed-point log2, integer BM25: k1 = 1.2, b = 0.75), so ranks are identical on every machine.
METER  a question is LOCATABLE if its human-checked answer names a file of the repository (path, path tail or module) or a definition
       name of it (>= 6 characters, or containing "_" or an inner capital). LOCATED@k if one of the top-k locations' files or names is
       among the ones the answer names. Evidence bytes = bytes of the top-5 definitions' bodies (RSOS) vs bytes of all .py files."""
import hashlib, json, os, re, sys, tempfile
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in ("platform/core", "det1", "det2"): sys.path.insert(0, os.path.join(ROOT, p))
from det1 import Store, tree, is_tree
import det2

STOP = set("""a an the and or of to in on at by for from with without into onto over under as is are was were be been being this that these
those it its which what where when why how who whom does do did done can could should would will may might must not no yes than then there
their they them we our you your i me my he she his her if else elif while during between across through via about after before also only
such each any all both other some more most less least very same different whether versus vs per using use used uses rather instead
within upon so because therefore thus""".split())
DEFL = re.compile(rb"^([ \t]*)(?:async[ \t]+def|def|class)[ \t]+([A-Za-z_][A-Za-z0-9_]*)", re.M)
WORD = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z][a-z0-9]*|[A-Z]+|[0-9]+")

def words(text):
    out = []
    for chunk in re.split(r"[^A-Za-z0-9]+", text):
        for w in WORD.findall(chunk):
            w = w.lower()
            if len(w) < 2 or w in STOP: continue
            for suf in ("ing", "ed", "es", "s"):
                if len(w) > len(suf) + 3 and w.endswith(suf): w = w[: -len(suf)]; break
            out.append(w)
    return out

def ilog2(n, d, bits=16):
    """floor(2^bits * log2(n/d)) for n > d > 0, integers only."""
    if n <= d: return 0
    r = 0
    while n >= 2 * d: d *= 2; r += 1
    x = (n << 32) // d; frac = 0
    for _ in range(bits):
        x = (x * x) >> 32; frac <<= 1
        if x >= (2 << 32): x >>= 1; frac |= 1
    return (r << bits) | frac

class BM25:
    def __init__(self, docs):                                           # docs: list of {token: tf}
        self.N = len(docs); self.dl = [sum(d.values()) for d in docs]; self.A = max(1, sum(self.dl) // max(1, self.N)); self.post = {}
        for i, d in enumerate(docs):
            for t, f in d.items(): self.post.setdefault(t, []).append((i, f))
        self.idf = {t: ilog2(2 * self.N + 2, 2 * len(p) + 1) for t, p in self.post.items()}
    def top(self, q, k):
        sc = {}
        for t in set(q):
            if t not in self.post: continue
            idf = self.idf[t] * q.count(t)
            for i, f in self.post[t]:
                tfp = (f * 22 * 100 * self.A * 1000) // (f * 10 * 100 * self.A + 12 * ((100 - 75) * self.A + 75 * self.dl[i]))
                sc[i] = sc.get(i, 0) + idf * tfp
        return sorted(sc, key=lambda i: (-sc[i], i))[:k]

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
            pw = words(path[:-3]); fdoc = {}
            for w in words(text) + pw * 2: fdoc[w] = fdoc.get(w, 0) + 1
            files.append((path, fdoc))
            ms = list(DEFL.finditer(body))
            for k, m in enumerate(ms):
                end = ms[k + 1].start() if k + 1 < len(ms) else len(body)   # own segment, to the next definition of any indent
                seg = body[m.start():end].decode("utf-8", "replace"); nm = m.group(2).decode()
                d = {}
                for w in words(seg) + words(nm) * 3 + pw * 2: d[w] = d.get(w, 0) + 1
                members.append((path, body.count(b"\n", 0, m.start()) + 1, nm, d, end - m.start()))
    return members, files, sizes

def anchors(ref, files, names):
    """Files and definition names the human-checked answer names."""
    fs = set()
    for p in files:
        mod = p[:-3].replace("/", "."); tail = p.split("/", 1)[-1]
        if p in ref or tail in ref or mod in ref or mod.split(".", 1)[-1] in ref: fs.add(p)
    toks = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", ref))
    ns = {t for t in toks if t in names and (len(t) >= 6 or "_" in t or re.search(r"[a-z][A-Z]", t))}
    return fs, ns

def run(qdir, rdir, at):
    import signed, records as REC
    h = hashlib.sha256()
    for p in sorted(["det3/det3.py", "det2/det2.py", "det1/det1.py", "det2/PINS_DET2.txt", "det2/SWEQA_SHA256SUMS"] + [f"platform/core/{f}" for f in os.listdir(os.path.join(ROOT, "platform", "core")) if f.endswith(".py") and not f.startswith("test_")]):
        h.update(p.encode()); h.update(open(os.path.join(ROOT, p), "rb").read())
    signed.DERIVE = h.hexdigest(); REC.CLOCK = datetime.fromisoformat(at.replace("Z", "+00:00"))
    from signed import SignedLog, X
    from agents import lab_host, Role
    L = SignedLog(tempfile.mkdtemp()); node = Role("node", L, lab_host()); rows = []
    sums = dict(reversed(l.split()) for l in open(os.path.join(ROOT, "det2", "SWEQA_SHA256SUMS")))
    for line in open(os.path.join(ROOT, "det2", "PINS_DET2.txt")):
        name, commit = line.split()
        raw = open(os.path.join(qdir, f"{name}.jsonl"), "rb").read()
        assert hashlib.sha256(raw).hexdigest() == sums[f"{name}.jsonl"], f"{name}: question file differs from the seal"
        Q = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
        S = Store(os.path.join(rdir, name)); root = S.get(commit)[1].split(b"\n")[0][5:].decode()
        defs = det2.index(S, root); members, files, sizes = build(S, root); S.close()
        RS = BM25([m[3] for m in members]); FB = BM25([f[1] for f in files])
        allfiles = [f[0] for f in files]; names = set(defs); repo_bytes = sum(sizes.values())
        cnt = {"questions": len(Q), "locatable": 0, "rsos_at1": 0, "rsos_at5": 0, "field_at1": 0, "field_at5": 0}; ev = []; out = []
        for q in Q:
            qw = words(q["question"]); exact = det2.ask(defs, q["question"])
            top = [members[i] for i in RS.top(qw, 5)]
            locs = ([(exact.rsplit(":", 1)[0], None)] if exact else []) + [(m[0], m[2]) for m in top]
            locs = locs[:5]; ftop = [files[i][0] for i in FB.top(qw, 5)]
            fs, ns = anchors(q["answer"], allfiles, names)
            hit = lambda loc: loc[0] in fs or (loc[1] is not None and loc[1] in ns)
            if fs or ns:
                cnt["locatable"] += 1
                cnt["rsos_at1"] += bool(locs) and hit(locs[0]); cnt["rsos_at5"] += any(hit(l) for l in locs)
                cnt["field_at1"] += bool(ftop) and ftop[0] in fs; cnt["field_at5"] += any(f in fs for f in ftop)
            ev.append(sum(m[4] for m in top))
            out.append([f"{p}:{n}" if n else p for p, n in locs])
        ev.sort(); row = {"repo": name, **cnt, "members": len(members), "files": len(files), "repo_py_bytes": repo_bytes,
                          "evidence_bytes_median": ev[len(ev) // 2], "top5": out}
        rows.append(row)
        node.put(REC.landed(node.a, None, f"det3 {name}", {"top5_digest": hashlib.sha256(json.dumps(out).encode()).hexdigest()[:32],
                                                          **{k: str(v) for k, v in cnt.items()}}))
    out = {"head": L.head(), "records": len(L.recs), "rows": rows,
           "chain_intact": X.main(["check-log", "--log", L.d]) in (None, 0), "srcx5_all_pass": all(X.check(r) == [] for r in L.recs.values())}
    signed.DERIVE = None; REC.CLOCK = None
    return out

if __name__ == "__main__":
    out = run(sys.argv[1], sys.argv[2], sys.argv[3]); name = sys.argv[4] if len(sys.argv) > 4 else "local"
    json.dump(out, open(os.path.join(HERE, f"RESULT_{name}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
