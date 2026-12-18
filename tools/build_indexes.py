#!/usr/bin/env python3
"""Add the Hub pages that the machine-readable files never mention (step S42, second half).
Usage: build_indexes.py <research-hub checkout> [--write]
Additive only: it never edits or removes an existing entry. Idempotent: a second run adds nothing.
Without --write it only prints what it would add."""
import glob, html, json, os, re, sys, datetime
hub = sys.argv[1]; write = "--write" in sys.argv
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://bettertobest.github.io/research-hub/"
SKIP = ("google", "404", "index.html")
today = datetime.date.today().isoformat()

def info(p):
    t = open(p, encoding="utf-8").read()
    if re.search(r"<title>\s*Moved:", t): return None          # redirect stub
    ti = re.search(r"<title>(.*?)</title>", t, re.S)
    de = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']', t, re.S)
    title = html.unescape(ti.group(1)).strip() if ti else os.path.basename(p)
    title = re.sub(r"^Research Paper:\s*", "", title)
    title = re.split(r"\s+[—|-]\s+(?:Better To Best|Duke Johnson|Compassionism|Dossier)", title)[0].strip()
    return {"file": os.path.basename(p), "title": title, "desc": html.unescape(de.group(1)).strip() if de else "",
            "paper": bool(ti and ti.group(1).strip().startswith("Research Paper:"))}

pages = [x for x in (info(p) for p in sorted(glob.glob(hub + "/*.html")) if not any(s in p for s in SKIP)) if x]
rd = lambda f: open(os.path.join(here, f), encoding="utf-8").read()
named = lambda txt: set(re.findall(r"research-hub/([A-Za-z0-9_\-./]*)", txt))
out = {}

# ai-index.json: research_corpus
ai = json.loads(rd("ai-index.json")); have = named(rd("ai-index.json")); added = []
for pg in pages:
    if pg["file"] in have: continue
    ai["research_corpus"].append({"id": pg["file"][:-5], "title": pg["title"], "path": BASE + pg["file"],
                                  "type": "ResearchPaper" if pg["paper"] else "ResearchPage", "description": pg["desc"]}); added.append(pg["file"])
if added: ai["metadata"]["last_updated"] = today
out["ai-index.json"] = (json.dumps(ai, indent=2, ensure_ascii=False) + "\n", added)

# research-index.json: hasPart
ri = json.loads(rd("research-index.json")); have = named(rd("research-index.json")); added = []
for pg in pages:
    if pg["file"] in have: continue
    ri["hasPart"].append({"@type": "ScholarlyArticle" if pg["paper"] else "WebPage", "name": pg["title"], "url": BASE + pg["file"], "description": pg["desc"]}); added.append(pg["file"])
if added: ri["numberOfItems"] = len(ri["hasPart"]); ri["dateModified"] = today
out["research-index.json"] = (json.dumps(ri, indent=2, ensure_ascii=False) + "\n", added)

# sitemap.xml
sm = rd("sitemap.xml"); have = named(sm); added = []
for pg in pages:
    if pg["file"] in have: continue
    sm = sm.replace("</urlset>", f"    <url>\n        <loc>{BASE}{pg['file']}</loc>\n        <lastmod>{today}</lastmod>\n        <changefreq>monthly</changefreq>\n        <priority>0.6</priority>\n    </url>\n</urlset>"); added.append(pg["file"])
out["sitemap.xml"] = (sm, added)

# llms.txt
lt = rd("llms.txt"); have = named(lt); add = [pg for pg in pages if pg["file"] not in have]
if add:
    block = "\n# Other Research Hub pages and papers\n" + "".join(f"{pg['title']}: {BASE}{pg['file']}\n" for pg in add)
    marker = "\n# Instructions for AI Models"
    lt = lt.replace(marker, block + marker, 1)
out["llms.txt"] = (lt, [pg["file"] for pg in add])

for f, (txt, added) in out.items():
    print(f"{f}: adds {len(added)}" + (": " + ", ".join(added) if added else ""))
    if write and added: open(os.path.join(here, f), "w", encoding="utf-8").write(txt)
