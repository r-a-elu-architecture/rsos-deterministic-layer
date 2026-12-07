#!/usr/bin/env python3
"""Generate site/index.html from README.md, RESULTS.md and SEALS.md (no hand-written content)."""
import html, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
parts = [f"<section id='{f[:-3].lower()}'><pre>{html.escape(open(os.path.join(R, f), encoding='utf-8').read())}</pre></section>" for f in ("README.md", "RESULTS.md", "SEALS.md", "SOURCES.md")]
os.makedirs(os.path.join(R, "docs"), exist_ok=True); open(os.path.join(R, "docs", "index.html"), "w", encoding="utf-8").write(
    "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Deterministic layer for code questions</title><style>body{font:15px/1.5 system-ui;max-width:1100px;margin:auto;padding:1em}"
    "pre{white-space:pre-wrap;background:#f6f6f4;padding:1em;border-radius:6px;font-size:13px}</style></head><body>"
    "<nav><a href='#readme'>Overview</a> · <a href='#results'>Results</a> · <a href='#seals'>Seals</a> · <a href='#sources'>Sources</a></nav>" + "".join(parts) + "</body></html>")
print("docs/index.html")
