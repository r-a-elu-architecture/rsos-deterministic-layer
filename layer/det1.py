#!/usr/bin/env python3
"""DET1: a deterministic layer answers questions about real repositories: prompt in, answer out, no model.
Questions: QUESTIONS_DET1.md (sealed before this code). Workloads: LAW1's pinned repositories (same fetch rule).
LAYER     a router matches the question text against exactly the six Set A templates (else it ABSTAINS); each template runs
          one program that reads git's raw objects itself (commit and tree bytes parsed here; git only hands over bytes by id).
REFERENCE git's own commands (rev-list, rev-parse, diff-tree, ls-tree, cat-file -s): a second, independent implementation.
          Correct = the layer's answer equals the reference's answer.
WORK      exact bytes of objects the layer read (deterministic, signed); CPU seconds (measured, machine-dependent, not signed).
          Field information (formula, not a measurement): a 70e9-parameter model reading the same bytes as context spends
          2 * N * (bytes / 4) FLOPs per question; the layer's work is bounded above by CPU seconds * 1e10 operations.
SIGNED    one SRC-X.5 log (keys derived from the code, fixed clock): one record per repository with its answers digest."""
import hashlib, json, os, re, subprocess, sys, tempfile, time
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, "platform", "core"))
W = 25
ENV = {**os.environ, "GIT_NO_LAZY_FETCH": "1"}
N_FIELD = 70_000_000_000
EMPTY_IN_LAW3 = {"Panniantong_Agent-Reach", "Shubhamsaboo_awesome-llm-apps", "browser-use_browser-use", "public-apis_public-apis"}  # LAW3's 4 empty

def git(d, *a): return subprocess.run(["git", "-C", d, *a], capture_output=True, check=True, env=ENV).stdout.decode()

# ---------------- the layer ----------------
class Store:
    """Raw objects by id; git only hands over bytes. Counts every byte read."""
    def __init__(self, d):
        self.p = subprocess.Popen(["git", "-C", d, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=ENV)
        self.read_bytes = 0; self.cache = {}
    def get(self, oid):
        if oid in self.cache: return self.cache[oid]
        self.p.stdin.write(oid.encode() + b"\n"); self.p.stdin.flush()
        hdr = self.p.stdout.readline().split()
        if len(hdr) < 3 or hdr[1] == b"missing": self.cache[oid] = (None, None); return self.cache[oid]
        n = int(hdr[2]); body = self.p.stdout.read(n); self.p.stdout.read(1)
        self.read_bytes += n; self.cache[oid] = (hdr[1].decode(), body); return self.cache[oid]
    def close(self): self.p.stdin.close(); self.p.wait()

def commit(S, oid):
    _, b = S.get(oid); tree, parents = None, []
    for line in b.split(b"\n"):
        if not line: break
        if line.startswith(b"tree "): tree = line[5:].decode()
        elif line.startswith(b"parent "): parents.append(line[7:].decode())
    return tree, parents

def tree(S, oid):
    _, b = S.get(oid); out, i = {}, 0
    while i < len(b):
        sp = b.index(b" ", i); nul = b.index(b"\0", sp); mode = b[i:sp].decode(); name = b[sp + 1:nul].decode("utf-8", "surrogateescape")
        out[name] = (mode, b[nul + 1:nul + 21].hex()); i = nul + 21
    return out

def is_tree(mode): return mode == "40000"

def leaves(S, oid, prefix):
    out = []
    for name, (mode, sha) in tree(S, oid).items():
        out += leaves(S, sha, prefix + name + "/") if is_tree(mode) else [prefix + name]
    return out

def changed(S, a, b, prefix=""):
    """Leaf paths that differ between trees a and b (either may be None)."""
    ta = tree(S, a) if a else {}; tb = tree(S, b) if b else {}; out = []
    for name in sorted(set(ta) | set(tb)):
        ea, eb = ta.get(name), tb.get(name)
        if ea == eb: continue
        da = ea[1] if ea and is_tree(ea[0]) else None; db = eb[1] if eb and is_tree(eb[0]) else None
        if da or db: out += changed(S, da, db, prefix + name + "/")
        if (ea and not is_tree(ea[0])) or (eb and not is_tree(eb[0])): out.append(prefix + name)
    return out

def lookup(S, root, path):
    t = root; parts = path.split("/")
    for k, p in enumerate(parts):
        e = tree(S, t).get(p)
        if not e: return None
        if k == len(parts) - 1: return e
        if not is_tree(e[0]): return None
        t = e[1]

class Layer:
    def __init__(self, d, head):
        self.S = Store(d); self.head = head; self._w = None
    def window(self):
        if self._w is None:
            c, w = self.head, []
            for _ in range(W):
                t, ps = commit(self.S, c); pt = commit(self.S, ps[0])[0] if ps else None
                w.append((c, changed(self.S, pt, t))); c = ps[0] if ps else None
                if c is None: break
            self._w = w
        return self._w
    def top(self): return commit(self.S, self.head)[0]
    def a1(self): return str(len({p for _, ch in self.window() for p in ch}))
    def a2(self):
        cnt = {}
        for _, ch in self.window():
            for p in set(ch): cnt[p] = cnt.get(p, 0) + 1
        return min(cnt, key=lambda p: (-cnt[p], p)) if cnt else "none"
    def a3(self):
        f = self.a2(); return next((c for c, ch in self.window() if f in ch), "none")
    def a4(self):
        e = lookup(self.S, self.top(), self.a2())
        if not e or e[0] == "160000": return "absent"
        typ, body = self.S.get(e[1]); return "not fetched" if typ is None else str(len(body))
    def a5(self):
        dirs = {n: len(leaves(self.S, sha, "")) for n, (m, sha) in tree(self.S, self.top()).items() if is_tree(m)}
        if not dirs: return "no directory"
        e = min(dirs, key=lambda n: (-dirs[n], n))
        return str(sum(1 for _, ch in self.window() if any(p.startswith(e + "/") for p in ch)))
    def a6(self):
        names = sorted(n for n, (m, _) in tree(self.S, self.top()).items() if not is_tree(m) and n.upper().startswith(("LICENSE", "LICENCE", "COPYING")))
        return tree(self.S, self.top())[names[0]][1] if names else "none"

ROUTES = [(re.compile(r"^In (?P<r>[^,]+), how many distinct files changed in the last 25 commits\?$"), "a1"),
          (re.compile(r"^In (?P<r>[^,]+), which file changed in the most of the last 25 commits\?$"), "a2"),
          (re.compile(r"^In (?P<r>[^,]+), which commit last changed the file from A2\?$"), "a3"),
          (re.compile(r"^In (?P<r>[^,]+), what is the size in bytes at HEAD of the file from A2\?$"), "a4"),
          (re.compile(r"^In (?P<r>[^,]+), how many of the last 25 commits changed a file under the top-level directory with the most files at HEAD\?$"), "a5"),
          (re.compile(r"^In (?P<r>[^,]+), what is the blob id of the licence file at the top of HEAD\?$"), "a6")]

def ask(layers, q):
    for rx, prog in ROUTES:
        m = rx.match(q)
        if m and m.group("r") in layers: return getattr(layers[m.group("r")], prog)()
    return None                                                            # abstain

# ---------------- the reference (git's own commands) ----------------
def reference(d, present):
    cs = git(d, "rev-list", "--first-parent", f"--max-count={W}", "HEAD").split(); w = []
    for c in cs:
        ps = git(d, "rev-list", "--parents", "-n", "1", c).split()[1:]
        args = ["diff-tree", "-r", "--no-renames", "--name-only", "-z"] + ([ps[0], c] if ps else ["--root", c])
        out = [p for p in git(d, *args).split("\0") if p]
        if not ps: out = [p for p in out if p != c]
        w.append((c, out))
    cnt = {}
    for _, ch in w:
        for p in set(ch): cnt[p] = cnt.get(p, 0) + 1
    f = min(cnt, key=lambda p: (-cnt[p], p)) if cnt else "none"
    ls = [l for l in git(d, "ls-tree", "-z", "HEAD", "--", f).split("\0") if l] if f != "none" else []
    if not ls or ls[0].split()[1] != "blob": a4 = "absent"
    else:
        oid = ls[0].split()[2]; a4 = git(d, "cat-file", "-s", oid).strip() if oid in present else "not fetched"
    files = [p for p in git(d, "ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0") if p]
    dirs = {}
    for p in files:
        if "/" in p: dirs[p.split("/")[0]] = dirs.get(p.split("/")[0], 0) + 1
    e = min(dirs, key=lambda n: (-dirs[n], n)) if dirs else None
    top = [l.split("\t") for l in git(d, "ls-tree", "-z", "HEAD").split("\0") if l]
    lic = sorted((n, m.split()[2]) for m, n in top if m.split()[1] != "tree" and n.upper().startswith(("LICENSE", "LICENCE", "COPYING")))
    return {"a1": str(len({p for _, ch in w for p in ch})), "a2": f, "a3": next((c for c, ch in w if f in ch), "none"), "a4": a4,
            "a5": str(sum(1 for _, ch in w if any(p.startswith(e + "/") for p in ch))) if e else "no directory",
            "a6": lic[0][1] if lic else "none"}

def _child():
    try:
        import resource; r = resource.getrusage(resource.RUSAGE_CHILDREN); return r.ru_utime + r.ru_stime
    except Exception: return 0.0                                          # not available on Windows: timing is local information only

def questions():
    txt = open(os.path.join(HERE, "QUESTIONS_DET1.md"), encoding="utf-8").read()
    return [(m.group(1), m.group(2)) for m in re.finditer(r"^(A\d|B\d+)\s+(.+)$", txt, re.M)]

def run(base, at):
    import signed, records as REC
    h = hashlib.sha256()
    for p in sorted(["det1/det1.py", "det1/QUESTIONS_DET1.md"] + [f"platform/core/{f}" for f in os.listdir(os.path.join(ROOT, "platform", "core")) if f.endswith(".py") and not f.startswith("test_")]):
        h.update(p.encode()); h.update(open(os.path.join(ROOT, p), "rb").read())
    signed.DERIVE = h.hexdigest(); REC.CLOCK = datetime.fromisoformat(at.replace("Z", "+00:00"))
    from signed import SignedLog, X
    from agents import lab_host, Role
    L = SignedLog(tempfile.mkdtemp()); node = Role("node", L, lab_host()); Q = questions(); rows, timing = [], {}
    for name in sorted(os.listdir(base)):
        d = os.path.join(base, name)
        if not os.path.isdir(os.path.join(d, ".git")) or name in EMPTY_IN_LAW3: continue   # LAW1's 26 non-empty workloads
        head = git(d, "rev-parse", "HEAD").strip(); lay = Layer(d, head)
        c0 = _child(); t0 = time.process_time(); ans = {k: ask({name: lay}, q.replace("{repo}", name)) for k, q in Q}
        read = lay.S.read_bytes; lay.S.close(); cpu = time.process_time() - t0 + _child() - c0   # layer + its object reader
        present = {l.split()[0] for l in git(d, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)").splitlines()}
        ref = reference(d, present)
        A = {k: ans[k] for k, _ in Q if k.startswith("A")}; B = {k: ans[k] for k, _ in Q if k.startswith("B")}
        row = {"repo": name, "answers_A": A, "reference_A": {k.upper(): v for k, v in ref.items()},
               "A_answered": sum(v is not None for v in A.values()), "A_correct": sum(A[k] == ref[k.lower()] for k in A),
               "B_answered": sum(v is not None for v in B.values()), "layer_bytes_read": read}
        rows.append(row); timing[name] = cpu
        dig = hashlib.sha256(json.dumps(A, sort_keys=True).encode()).hexdigest()
        node.put(REC.landed(node.a, None, f"det1 {name[:40]}", {"answers_digest": dig[:32], "A_correct": str(row["A_correct"]),
                                                                  "B_answered": str(row["B_answered"]), "bytes_read": str(read)}))
    out = {"head": L.head(), "records": len(L.recs), "rows": rows,
           "chain_intact": X.main(["check-log", "--log", L.d]) in (None, 0), "srcx5_all_pass": all(X.check(r) == [] for r in L.recs.values())}
    signed.DERIVE = None; REC.CLOCK = None
    return out, timing

if __name__ == "__main__":
    out, timing = run(sys.argv[1], sys.argv[2]); name = sys.argv[3] if len(sys.argv) > 3 else "local"
    json.dump(out, open(os.path.join(HERE, f"RESULT_{name}.json"), "w"), indent=1)
    json.dump(timing, open(os.path.join(HERE, f"CPU_{name}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
