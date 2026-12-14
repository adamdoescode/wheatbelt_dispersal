#!/usr/bin/env python3
"""Download an open-access PDF/HTML article into literature/pdf after checking robots.txt; extract text to literature/text.
Usage: fetch_lit.py <key> <url>   (key e.g. huggett2004)"""
import sys, subprocess, urllib.request, urllib.robotparser as rp
from urllib.parse import urlparse
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
UA = "Mozilla/5.0 (research; hermes-agent)"
key, url = sys.argv[1:3]
u = urlparse(url)
r = rp.RobotFileParser(f"{u.scheme}://{u.netloc}/robots.txt")
try:
    r.read()
    ok = r.can_fetch(UA, url) if r.default_entry or r.entries else True
except Exception as e:
    ok = True; print("robots.txt unreadable, treating as no restrictions:", e)
if not ok:
    sys.exit(f"BLOCKED by robots.txt: {url}")
out = ROOT / "literature" / "pdf" / f"{key}.pdf"
req = urllib.request.Request(url, headers={"User-Agent": UA})
data = urllib.request.urlopen(req, timeout=60).read()
txt = ROOT / "literature" / "text" / f"{key}.txt"
if data.startswith(b"%PDF"):
    out.write_bytes(data)
    subprocess.run(["pdftotext", "-layout", str(out), str(txt)], check=True)
elif b"<html" in data[:2000].lower() or b"<!doctype html" in data[:200].lower():
    # open-access HTML article: keep the HTML and a plain-text rendering
    hd = ROOT / "literature" / "html"; hd.mkdir(exist_ok=True)
    (hd / f"{key}.html").write_bytes(data)
    subprocess.run(["pandoc", "-f", "html", "-t", "plain", "--wrap=none", str(hd / f"{key}.html"), "-o", str(txt)], check=True)
else:
    sys.exit(f"unrecognised content ({data[:40]!r})")
print(f"{key}: {len(data)//1024} KB")
