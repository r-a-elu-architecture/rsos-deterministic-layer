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

## Use it on your repository
Needs Python 3.9+ and git. No model, no network, no account.
```
git clone https://github.com/r-a-elu-architecture/rsos-deterministic-layer
cd rsos-deterministic-layer

python layer.py locate issue.txt PATH/TO/YOUR/REPO        # the 5 files most likely to need the fix, and what to read first
python layer.py ask "Where is Session defined?" PATH/TO/YOUR/REPO
python layer.py ask "Which commit last changed src/app.py?" PATH/TO/YOUR/REPO
```
`locate` takes an issue's text (a file, or the text itself) and returns five files plus the three definitions to read first; add
`--commit C` for a past state and `--json` for tools and agents. `ask` answers the question kinds it has a program for (files changed
in the last 25 commits, the most-changed file, the last commit to change a path, a file's size, the licence file's blob id, where a
name is defined) and otherwise says it has no program for the question; it never guesses. Same input, same output, on every machine.

Example (psf/requests at 76dfda3d, issue: "Session object breaks when mounting a new adapter on https prefix"):
```
  1. src/requests/sessions.py        read first: sessions.py:888 mount · sessions.py:870 get_adapter · sessions.py:442 __init__
  2. tests/test_requests.py          evidence 3,547 bytes of 407,127 (114x less)
  3. src/requests/adapters.py
```
`layer.py` calls the published programs unchanged: on 20 SWE-bench Lite issues it returns exactly the answers recorded in record/det6.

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
