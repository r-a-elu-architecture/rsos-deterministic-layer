# Results

Every test was sealed before it ran (SEALS.md), ran once per machine, and is reported as measured. Crashes before any result were
re-run once and are noted. Per-machine data: `record/<test>/RESULT_<machine>.json`. Machines: this project's workspace (Linux) and
GitHub-hosted runners (ubuntu-latest, macos-latest, windows-latest). In every test below, every answer was byte-identical on every machine.

## Locating the code a fix changed (SWE-bench Lite, issue text only, no model)
| Test | Issues | Layer: first file correct | Layer: correct file in top 5 | Whole-file BM25: first / top 5 |
|---|---|---|---|---|
| DET5 (first 6 per repository, blind) | 66 | 37.9 % | 71.2 % | 31.8 % / 60.6 % |
| DET6 (all, same frozen code) | 300 | **42.3 %** | **71.7 %** | 31.7 % / 60.7 % |
| DET6, the 234 issues never run before | 234 | 43.6 % | 71.8 % | 31.6 % / 60.7 % |

Paired over the 300 issues (exact two-sided sign test): first file, layer right and BM25 wrong 64, the reverse 32 (p = 0.0014); top 5,
44 vs 11 (p = 8.7e-6). The evidence handed on (3 definitions of the first file) is a median 3,775x smaller than the repository's Python
code. Median CPU per issue on a hosted runner, including indexing the repository at that commit: ~2 s. Truth: the .py files the
reference patch modifies. Not compared: model-based localisation (it needs model calls).

How it works: four views of one repository, fused by integer reciprocal-rank fusion: whole-file BM25; the best-matching definition per
file (BM25 over class and function segments); files of definitions the issue names that resolve to one place; files whose path or
module the issue names. All arithmetic is integer, so ranks are identical on every machine.

## Answering and locating questions about repositories
| Test | Set | Result |
|---|---|---|
| DET1 | 6 question kinds x 26 repositories (counts, most-changed file, last commit, size, licence blob) | 156 / 156 correct (checked against git's own commands); 0 answers to 312 questions of 12 kinds it has no program for |
| DET2 | SWE-QA, 720 questions, exact-name lookup | answered 59 (8.2 %); 55 of them name a file the reference answer names |
| DET3 | SWE-QA, locate for all 720 (questions seen before; development) | first file 54.8 %, top 5 72.6 %; whole-file BM25 47.4 % / 71.7 % |
| DET4 | SWE-QA-Pro, 260 questions, 26 repositories (blind) | first file 48.8 %, top 5 74.8 %; **whole-file BM25 ahead: 52.8 % / 87.0 %**; a link-following step lowered the layer by 5.5 points |

Correction (DET3): the sealed rule let the layer score by a definition name while BM25 could score only by file; the figures above score
both by file. As sealed: 82.9 % vs 63.2 %.

## Content distribution over git history (LAW1–LAW4)
Measured on the 30 most-starred Python repositories at pinned commits; code depends on components not in this release (data only).
- LAW1: a cost formula predicted the bytes of sending each needed object once against per-receiver packs within its band on 24 of 26
  repositories; one signed log, identical on four machines and three operating systems.
- LAW2: against multicast, equal bytes on the medium (1.017x); receivers keep 3.32x fewer bytes; 6.09x less on the last hop than a
  shared cache. Correction: the arm labelled "git packs" did not model git's hash check on receipt; real git, IPFS and NDN also refuse
  the 780 corrupted objects. The 0-of-780 result holds only against plain multicast and plain caches.
- LAW3: the receiver's held version predicts a median 98.75 % of new bytes; sending each change once (the coded-caching bound) is
  ahead of this design by 1.24x on the medium.
- LAW4: files produced by generators carry a median 0 % of the unpredicted bytes (max 18.7 %).
