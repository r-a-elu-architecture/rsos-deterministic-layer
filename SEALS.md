# Seals

Every test was sealed before it ran: its code and data were fingerprinted in a seal document, and the seal was timestamped
with OpenTimestamps (Bitcoin-anchored) before any machine ran it. The documents are kept private; their SHA-256 hashes and timestamp
proofs are published here, so anyone can check that a document existed at the time its proof says, and later compare it if it is
released. Timestamp proofs: `seals/<test>/<file>.ots` (verify with the `ots` client: `ots verify -d <hash> <file>.ots`).

| Test | Document | SHA-256 | Timestamp proof |
|---|---|---|---|
| det1 | QUESTIONS_DET1.md | `145efdfa85a89f76f04d82752dd8654c78f2a11a0c09c3c403122b401d174572` | seals/det1/QUESTIONS_DET1.md.ots |
| det1 | RESULTS_DET1.md | `f024cd172a098435d10b50fc2d793c827f268d6906d0cfc9a2abcee867768c21` | — |
| det1 | SEAL_DET1.md | `d3f5a613ff7ea5b080420c31d3a4b91d038306d33b2fb44db05b6cd1bb82f207` | seals/det1/SEAL_DET1.md.ots |
| det2 | RESULTS_DET2.md | `aff9e908c6992723bc8e9194726165ba438dba8bc784cd329a67480f2b0e674e` | — |
| det2 | SEAL_DET2.md | `4f42d56b8c8fc4d757ac5d8bcc8c3512dcb07d164ab4d7a3abde6b0ab1305503` | seals/det2/SEAL_DET2.md.ots |
| det3 | RESULTS_DET3.md | `920080fca665a13df2579bb448e2d905e1074cd1a89985c293b91c21a6d1b7a1` | — |
| det3 | SEAL_DET3.md | `e5c0cc7ec988f9c8cf0e1c0bb2f15d1e725fc3d1f68f75d7bfdd274690e1c6dc` | seals/det3/SEAL_DET3.md.ots |
| det4 | RESULTS_DET4.md | `7e0e173563ed0a190c3759778d96c7b866f1645b54606511d8b1ed0793810fa5` | — |
| det4 | SEAL_DET4.md | `6e6b21d79f39b22aefffa894b989e9bb4511de4667f92639fcd78d41956dad1c` | seals/det4/SEAL_DET4.md.ots |
| det5 | ADDENDUM2_DET5_YAML.md | `87a39ea9ed8870b1966912ee9cd5cbde04879ed642e6ba19b25a261bc21cc4f3` | seals/det5/ADDENDUM2_DET5_YAML.md.ots |
| det5 | ADDENDUM_DET5_FETCH.md | `f24db39efb6eb6045d885bf5c60e31c79ec4404d5803a91d9221462566ef1609` | seals/det5/ADDENDUM_DET5_FETCH.md.ots |
| det5 | RESULTS_DET5.md | `f0e7e6674f8c6048b4930d7c127cb3bf0ee45c75c38dc797cf847e45e6825b7b` | — |
| det5 | SEAL_DET5.md | `fa7e8300421e29c9c7d30f575e646812ac82166a3dd9c5657acd6aa3fe1a89cf` | seals/det5/SEAL_DET5.md.ots |
| det6 | RESULTS_DET6.md | `a5466169d6e8b94b7c84ee6c7fc05f062b8dfc58c48326d064de8bcee7b21030` | — |
| det6 | SEAL_DET6.md | `b54205ccb70a5cab37ef05e15826f5e6054fff663af01980bc7262c57307b1a0` | seals/det6/SEAL_DET6.md.ots |
| law1 | RESULTS_LAW1.md | `4ac6c5d605514ad4c05e5fd8a0d5752d457ba4782243c7a8604c523f64eda61e` | — |
| law1 | SEAL_LAW1.md | `d42c9bf92b86826f9995ecdcb0baf9a7737224a941231de882f3841251e88622` | seals/law1/SEAL_LAW1.md.ots |
| law2 | CORRECTION_LAW2_GIT.md | `93ea2b40ac864d5903b0b47b7e94f0201b7c7e5de7f40f6a51836029c3504cb0` | — |
| law2 | RESULTS_LAW2.md | `ca1310591e60d56ea0249235941032cd0e819584f202e4dd12b5a40488dda6c4` | — |
| law2 | SEAL_LAW2.md | `aa4663ebe972c5f7de25156dac5f7a2571d4ea7f8b48515087b5f47cdca656a4` | seals/law2/SEAL_LAW2.md.ots |
| law3 | ADDENDUM_LAW3_CRASH.md | `ee9b0566204f099bdd010a8b2a4a9fb515a85f3a5f4e40d96cf9695f071a9ef4` | seals/law3/ADDENDUM_LAW3_CRASH.md.ots |
| law3 | RESULTS_LAW3.md | `ef7aa1fb90e77c4bff93948d24152934fabfc34cbde2519aa258669670863512` | — |
| law3 | SEAL_LAW3.md | `24e38470cde58b3997b1114db25ab7b80931dae6954ed756c4181a3bc960316e` | seals/law3/SEAL_LAW3.md.ots |
| law4 | RESULTS_LAW4.md | `c3aed7feccfb05a3c1957d0d54cc9d1eb4c8762b379c02da7ee04e1ae08e6c6e` | — |
| law4 | SEAL_LAW4.md | `82cb6d4c7f31f56de2471fcd99a560ca2a7aa12ac98e1d18360b97e9dd5fd4ad` | seals/law4/SEAL_LAW4.md.ots |
