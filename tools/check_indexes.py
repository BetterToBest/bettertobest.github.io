#!/usr/bin/env python3
"""Drift check between the Research Hub's pages and the root site's machine-readable files (step S42).
Usage: check_indexes.py <path to a research-hub checkout> [--strict]
Reports, for ai-index.json, research-index.json, llms.txt and sitemap.xml, which Hub pages they never
mention and which Hub URLs they name that no longer exist. Exit 1 only with --strict."""
import glob, os, re, sys
hub = sys.argv[1]; strict = "--strict" in sys.argv
skip = ("google", "404", "index.html")
pages = sorted(os.path.basename(p) for p in glob.glob(hub + "/*.html") if not any(s in p for s in skip) and "<title>Moved:" not in open(p, encoding="utf-8").read())
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = 0
for f in ["ai-index.json", "research-index.json", "llms.txt", "sitemap.xml"]:
    t = open(os.path.join(here, f), encoding="utf-8").read()
    named = set(re.findall(r"https://bettertobest\.github\.io/research-hub/([A-Za-z0-9_\-./]*)", t))
    missing = [p for p in pages if p not in named]
    dangling = sorted(x for x in named if x.endswith(".html") and not x.startswith("v1/") and not os.path.exists(os.path.join(hub, x)))
    print(f"{f}: {len(pages) - len(missing)} of {len(pages)} pages named; missing {len(missing)}; dangling {len(dangling)}")
    if missing: print("  never mentioned:", ", ".join(missing))
    if dangling: print("  names pages that do not exist:", ", ".join(dangling))
    bad += len(missing) + len(dangling)
sys.exit(1 if strict and bad else 0)
