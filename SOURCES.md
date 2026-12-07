# Sources

Every external input is used by address: fetched from its holder, checked against the fingerprint in the record, never redistributed here.

| Input | Holder / address | Licence | Fingerprint |
|---|---|---|---|
| SWE-QA questions (15 files) | https://huggingface.co/datasets/swe-qa/SWE-QA-Benchmark | Apache 2.0 | record/det2/SWEQA_SHA256SUMS |
| SWE-QA repository pins | https://github.com/peng-weihan/SWE-QA-Bench (repo_commit.txt, at c13deac7a0d99b0ca2e593e004c4739475785b08) | Apache 2.0 | record/det2/PINS_DET2.txt |
| SWE-QA-Pro questions | https://huggingface.co/datasets/TIGER-Lab/SWE-QA-Pro-Bench (data/test.jsonl) | Apache 2.0 | record/det4/SWEQAPRO_SHA256SUMS |
| SWE-bench Lite test split | https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite | MIT (SWE-bench project, https://github.com/SWE-bench/SWE-bench); the dataset card declares no licence | record/det5/SWEBL_SHA256SUMS |
| Source repositories | https://github.com/<owner>/<repo> at the commits in record/*/PINS_* | each under its own licence; read, not redistributed | commit ids in the pin files |

Licence re-check required before any public release: SWE-bench Lite's dataset card declares no licence (the SWE-bench project is MIT).
