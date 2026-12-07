#!/usr/bin/env python3
"""DET2: the deterministic layer meets questions it did not write: SWE-QA (Apache 2.0; 720 questions, 15 Python repositories, human-
checked answers; files fingerprinted in SWEQA_SHA256SUMS; repositories pinned in PINS_DET2.txt from the benchmark's own repo_commit.txt).
The layer's one program for this set, fixed before any question text was read (only file names and keys were read):
  ROUTE   a question is taken only if it begins with "Where" (case-insensitive); every other question: ABSTAIN.
  NAMES   candidate identifiers in order of appearance: text in backticks; dotted names; CamelCase; names with "_"; names before "(".
  INDEX   every class / def / async def in every .py file of the pinned commit, read from git's raw objects (no working tree).
  ANSWER  the first candidate with exactly one definition (outside test paths if that makes it one; else one whose path or class
          matches the dotted prefix) -> "path:line"; if no candidate resolves to one place: ABSTAIN.
SCORE     confirmed iff the reference answer contains the answered path, the path without its first directory, its dotted module
          name, or its file name (file name only is counted separately). Not confirmed is not "wrong": a reference may omit files.
SIGNED    one SRC-X.5 log (keys derived from the code, fixed clock); one record per repository with answer digests and counts."""
import hashlib, json, os, re, subprocess, sys, tempfile, time
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, "platform", "core"))
sys.path.insert(0, os.path.join(ROOT, "det1"))
from det1 import Store, tree, is_tree, ENV

DEF = re.compile(rb"^[ \t]*(?:async[ \t]+def|def|class)[ \t]+([A-Za-z_][A-Za-z0-9_]*)", re.M)
TOKEN = re.compile(r"`([^`]+)`|([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+)|([A-Za-z_][A-Za-z0-9_]*)(\()?")
STOP = {"Where", "where", "What", "How", "Why", "Which", "When", "the", "The", "is", "are", "does", "do", "in", "of", "and", "or", "to"}

def is_test(path): return any(p in ("test", "tests", "testing") or p.startswith("test_") for p in path.split("/"))

def index(S, root):
    defs, stack = {}, [(root, "")]
    while stack:
        t, pre = stack.pop()
        for name, (mode, sha) in sorted(tree(S, t).items()):
            if is_tree(mode): stack.append((sha, pre + name + "/"))
            elif name.endswith(".py") and mode in ("100644", "100755"):
                typ, body = S.get(sha)
                if typ is None: continue
                for m in DEF.finditer(body):
                    defs.setdefault(m.group(1).decode(), []).append((pre + name, body.count(b"\n", 0, m.start()) + 1))
    return defs

def candidates(q):
    out = []
    for m in TOKEN.finditer(q):
        bt, dotted, word, paren = m.groups()
        if bt:
            for part in re.findall(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*", bt): out.append(part)
        elif dotted: out.append(dotted)
        elif word and word not in STOP and ("_" in word or paren or re.search(r"[a-z][A-Z]|^[A-Z][a-z]+[A-Z]", word)): out.append(word)
    return out

def resolve(defs, cand):
    parts = cand.split("."); name = parts[-1]; hits = defs.get(name, [])
    if len(hits) == 1: return hits[0]
    non = [h for h in hits if not is_test(h[0])]
    if len(non) == 1: return non[0]
    if len(parts) > 1:
        pre = parts[:-1]
        m = [h for h in non if all(p in h[0].replace(".py", "").split("/") or any(h[0] == d[0] for d in defs.get(p, [])) for p in pre)]
        if len(m) == 1: return m[0]
    return None

def ask(defs, q):
    if not q.strip().lower().startswith("where"): return None
    for c in candidates(q):
        r = resolve(defs, c)
        if r: return f"{r[0]}:{r[1]}"
    return None

def score(ans, ref):
    path = ans.rsplit(":", 1)[0]; mod = path[:-3].replace("/", "."); tail = path.split("/", 1)[-1]
    if any(x in ref for x in (path, tail, mod, mod.split(".", 1)[-1])): return "confirmed"
    if path.rsplit("/", 1)[-1] in ref: return "confirmed_by_file_name"
    return "not_confirmed"

def run(qdir, rdir, at):
    import signed, records as REC
    h = hashlib.sha256()
    for p in sorted(["det2/det2.py", "det1/det1.py", "det2/PINS_DET2.txt", "det2/SWEQA_SHA256SUMS"] + [f"platform/core/{f}" for f in os.listdir(os.path.join(ROOT, "platform", "core")) if f.endswith(".py") and not f.startswith("test_")]):
        h.update(p.encode()); h.update(open(os.path.join(ROOT, p), "rb").read())
    signed.DERIVE = h.hexdigest(); REC.CLOCK = datetime.fromisoformat(at.replace("Z", "+00:00"))
    from signed import SignedLog, X
    from agents import lab_host, Role
    L = SignedLog(tempfile.mkdtemp()); node = Role("node", L, lab_host()); rows, cpu = [], {}
    sums = dict(reversed(l.split()) for l in open(os.path.join(HERE, "SWEQA_SHA256SUMS")))
    for line in open(os.path.join(HERE, "PINS_DET2.txt")):
        name, commit = line.split()
        qf = os.path.join(qdir, f"{name}.jsonl"); raw = open(qf, "rb").read()
        assert hashlib.sha256(raw).hexdigest() == sums[f"{name}.jsonl"], f"{name}: question file differs from the seal"
        Q = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
        c0 = time.process_time(); S = Store(os.path.join(rdir, name))
        root = S.get(commit)[1].split(b"\n")[0][5:].decode(); defs = index(S, root)
        ans = [ask(defs, q["question"]) for q in Q]; S.close(); cpu[name] = time.process_time() - c0
        sc = [score(a, q["answer"]) if a else "abstain" for a, q in zip(ans, Q)]
        row = {"repo": name, "questions": len(Q), "where": sum(q["question"].strip().lower().startswith("where") for q in Q),
               "answered": sum(a is not None for a in ans), "confirmed": sc.count("confirmed"),
               "confirmed_by_file_name": sc.count("confirmed_by_file_name"), "not_confirmed": sc.count("not_confirmed"),
               "definitions_indexed": sum(len(v) for v in defs.values()), "answers": ans}
        rows.append(row)
        node.put(REC.landed(node.a, None, f"det2 {name}", {"answers_digest": hashlib.sha256(json.dumps(ans).encode()).hexdigest()[:32],
                                                          **{k: str(row[k]) for k in ("questions", "where", "answered", "confirmed", "confirmed_by_file_name", "not_confirmed")}}))
    out = {"head": L.head(), "records": len(L.recs), "rows": rows,
           "chain_intact": X.main(["check-log", "--log", L.d]) in (None, 0), "srcx5_all_pass": all(X.check(r) == [] for r in L.recs.values())}
    signed.DERIVE = None; REC.CLOCK = None
    return out, cpu

if __name__ == "__main__":
    out, cpu = run(sys.argv[1], sys.argv[2], sys.argv[3]); name = sys.argv[4] if len(sys.argv) > 4 else "local"
    json.dump(out, open(os.path.join(HERE, f"RESULT_{name}.json"), "w"), indent=1)
    json.dump(cpu, open(os.path.join(HERE, f"CPU_{name}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
