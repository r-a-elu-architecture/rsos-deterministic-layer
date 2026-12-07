# A deterministic layer for questions about code

A small, model-free layer that answers questions about software repositories by reading git's objects directly: a question goes in, an
answer (or a located place in the code) comes out. The same input gives the same bytes on Linux, macOS and Windows. It never guesses: a
question it has no program for gets no answer. No model is called; the cost per answer is CPU seconds.

Every result here was **sealed before it ran** (code and data fingerprinted, the seal timestamped with OpenTimestamps), run once per
machine, and reported as it came out, including the misses, the crashes and the corrections.

## Results
Blind, on all 300 SWE-bench Lite issues, from the issue text alone: the first file the layer names is one the fix changed for 42.3 %
of issues (whole-file BM25: 31.7 %), and one is in its top 5 for 71.7 % (BM25: 60.7 %), with evidence 3,775x smaller than the
repository and no model. Identical on Linux, macOS and Windows. Full results, including the tests where other methods were ahead, in
RESULTS.md; seals (hash and timestamp) in SEALS.md.

## Replay

```
python -m pip install pyarrow              # only for det5/det6
bash replay/fetch.sh det5 /tmp/det5        # fetch the public inputs at the pinned commits
python replay/replay.py det5 /tmp/det5/test.parquet /tmp/det5/repos
```
`replay.py` reruns the layer and compares every answer with the published record byte for byte (prints MATCH). The published runs also
signed each record into an append-only log; that signing runs through a core not included here, so replay uses a stub (`replay/shim/`)
and compares the answers, which do not depend on signing.

## Layout
`layer/` the programs (det1.py–det6.py) · `record/` inputs (questions, pins, fingerprints) and results per machine · `seals/` timestamp proofs · `RESULTS.md` · `SEALS.md` · `replay/` fetch and
replay · `SOURCES.md` inputs, addresses, licences.

Licence: Apache 2.0 (LICENSE).
