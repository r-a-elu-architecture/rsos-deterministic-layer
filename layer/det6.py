#!/usr/bin/env python3
"""DET6: DET5 frozen (det5.py unchanged, imported) on ALL 300 SWE-bench Lite test instances (PINS_DET5.txt in this folder, every
instance by instance_id; 66 were DET5's blind sample, 234 have never been run). Only the pin list and the output folder differ."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "det5"))
import det5
det5.HERE = HERE                                                       # read this folder's 300 pins and fingerprints
if __name__ == "__main__":
    out, cpu = det5.run(sys.argv[1], sys.argv[2], sys.argv[3]); name = sys.argv[4] if len(sys.argv) > 4 else "local"
    json.dump(out, open(os.path.join(HERE, f"RESULT_{name}.json"), "w"), indent=1)
    json.dump(cpu, open(os.path.join(HERE, f"CPU_{name}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
