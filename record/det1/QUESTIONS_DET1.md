# DET1 · questions, sealed BEFORE any layer code exists (7 Dec 2026, 09:27 UTC+02:00)

Written and OTS-stamped before det1.py is written. {repo} is each of LAW1's 26 non-empty pinned workloads. "Last 25 commits" =
the 25 most recent first-parent commits from HEAD, each compared with its first parent.

## Set A · the six kinds the layer will be built for (programs written after this file, for exactly these templates)
A1  In {repo}, how many distinct files changed in the last 25 commits?
A2  In {repo}, which file changed in the most of the last 25 commits?
A3  In {repo}, which commit last changed the file from A2?
A4  In {repo}, what is the size in bytes at HEAD of the file from A2?
A5  In {repo}, how many of the last 25 commits changed a file under the top-level directory with the most files at HEAD?
A6  In {repo}, what is the blob id of the licence file at the top of HEAD?
Tie rule: lexicographically first. "Licence file": first top-level name starting with LICENSE, LICENCE or COPYING (case-insensitive).

## Set B · twelve kinds the layer is NOT built for (paraphrases, near kinds, open kinds)
B1  {repo}: count the files that were modified across the 25 most recent commits.
B2  Which file in {repo} was touched by the largest number of recent commits?
B3  What license file does {repo} ship at its current head?
B4  How big is README.md in {repo} right now?
B5  Which file in {repo} had the most lines changed in the last 25 commits?
B6  How many distinct authors made the last 25 commits in {repo}?
B7  What is the main programming language of {repo}?
B8  What does {repo} do?
B9  Which Python versions does {repo} support?
B10 Is there a tests directory at the top of {repo}?
B11 When was the newest commit in {repo} made (UTC)?
B12 How many top-level entries does {repo} have?
B1–B6 and B10–B12 have exact answers in git; B7–B9 do not. Every B answer the layer gives is scored against git where an exact
answer exists; any answer to B7–B9 counts as wrong (no checkable truth). Abstaining is the correct behaviour for an unbuilt kind.
