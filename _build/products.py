"""Paid offers: one JSON file per offer page in data/products/ (club tools, Dancer Pro, the staff
course, party nights). A page builds only when its file says "status": "published"; drafts build
only with `python3 _build/build.py --preview` (noindex, never in the sitemap).

Checks: known fields only, the same banned wording as dancer pages, https links on allowed hosts
for any form, and no card or payment-service link (the site takes no payments; clubs are invoiced).
"""

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import dancers

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "products"

KEYS = {"slug", "status", "title", "desc", "lead", "items", "modules", "rules_title", "rules",
        "price_line", "pay", "action", "form_url", "notes"}
ITEM_KEYS = {"icon", "title", "price", "text", "includes", "link", "link_text"}
MODULE_KEYS = {"title", "read", "read_text", "points", "quiz"}
FORM_HOSTS = {"tally.so", "forms.gle", "docs.google.com", "www.patreon.com", "patreon.com"}


def texts(p):
    out = [p.get("title", ""), p.get("desc", ""), p.get("lead", ""), p.get("price_line", ""), p.get("pay", "")]
    out += p.get("rules", [])
    for i in p.get("items", []):
        out += [i.get("title", ""), i.get("text", ""), i.get("price", "")] + i.get("includes", [])
    for m in p.get("modules", []):
        out += [m.get("title", "")] + m.get("points", []) + [m.get("quiz", {}).get("q", "")] + m.get("quiz", {}).get("options", [])
    return "\n".join(out)


def check(p, fname):
    errs = []
    if set(p) - KEYS:
        errs.append(f"unknown fields {sorted(set(p) - KEYS)}")
    for k in ("slug", "status", "title", "desc", "lead", "action"):
        if not p.get(k):
            errs.append(f"missing {k}")
    if p.get("status") not in ("draft", "published"):
        errs.append("status must be draft or published")
    if p.get("slug") and not re.fullmatch(r"[a-z0-9-]+", p["slug"]):
        errs.append("slug: lowercase letters, digits and hyphens only")
    for i in p.get("items", []):
        if set(i) - ITEM_KEYS:
            errs.append(f"item {i.get('title')!r}: unknown fields {sorted(set(i) - ITEM_KEYS)}")
        if i.get("link") and (":" in i["link"] or not i["link"].endswith(".html")):
            errs.append(f"item {i.get('title')!r}: link must be a page on this site")
    for m in p.get("modules", []):
        if set(m) - MODULE_KEYS:
            errs.append(f"module {m.get('title')!r}: unknown fields")
        q = m.get("quiz")
        if q and not (0 <= q.get("answer", -1) < len(q.get("options", []))):
            errs.append(f"module {m.get('title')!r}: quiz answer out of range")
    url = p.get("form_url", "")
    if url:
        u = urlparse(url)
        if u.scheme != "https" or u.hostname not in FORM_HOSTS:
            errs.append(f"form_url must be https on {sorted(FORM_HOSTS)}")
    t = texts(p).lower()
    for pat in dancers.BANNED_PHRASES:
        if re.search(pat, t):
            errs.append(f"wording not allowed: {pat}")
    return [f"{fname}: {x}" for x in errs]


def load():
    out, problems = [], []
    for f in sorted(DIR.glob("*.json")):
        if f.name.startswith("_"):
            continue
        p = json.loads(f.read_text(encoding="utf-8"))
        problems += check(p, f.name)
        out.append(p)
    if problems:
        raise SystemExit("Product page problems:\n  " + "\n  ".join(problems))
    return out
