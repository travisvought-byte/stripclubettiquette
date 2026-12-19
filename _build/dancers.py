"""Dancer pages: one JSON file per dancer in data/dancers/, one page per dancer on the site.

A new dancer is one new file. Copy data/dancers/_template.json, fill it in, and set "status" to
"published" only once the dancer has seen her page and said yes. Drafts build only with
`python3 _build/build.py --preview` and are never published, listed or put in the sitemap.

The checks below keep every page inside the site's rules and the law:
- Only the fields in ALLOWED_KEYS. There is no field for a legal name, city, address, phone,
  schedule or age, so none can be published by accident.
- Only the kinds of offer in OFFER_KINDS: performances at clubs and events, teaching, coaching,
  merch, wishlists, tips and the dancer's own channels. Nothing that sells time with a person.
- Links only to https addresses on hosts in ALLOWED_HOSTS. Payment services whose own policies ban
  exotic dancing, strip clubs or adult services (see BLOCKED_HOSTS) are refused, because an account
  there can be frozen with the money in it.
- No words that point to meeting customers in private (see BANNED_PHRASES).
"""

import json
import re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "dancers"

ALLOWED_KEYS = {"slug", "name", "status", "team", "headline", "pun", "about", "team_role", "photo",
                "photo_alt", "socials", "offers", "for_clubs", "reviewed", "notes", "featured"}
OFFER_KEYS = {"kind", "title", "text", "price", "url", "button", "platform", "includes"}
SOCIAL_KEYS = {"label", "handle", "url"}

# kind: (icon, default button text)
OFFER_KINDS = {
    "booking": ("building", "Ask about a booking"),
    "coaching": ("person", "Join"),
    "classes": ("list", "See classes"),
    "merch": ("checkbox", "Shop"),
    "wishlist": ("heart", "See the wishlist"),
    "tips": ("dollar", "Send a tip"),
    "course": ("file", "Get the guide"),
    "channel": ("speaker", "Watch or listen"),
}

ALLOWED_HOSTS = {
    "instagram.com", "www.instagram.com", "tiktok.com", "www.tiktok.com", "x.com", "twitter.com",
    "youtube.com", "www.youtube.com", "threads.net", "www.threads.net", "bsky.app",
    "patreon.com", "www.patreon.com", "throne.com", "www.throne.com", "linktr.ee",
    "buymeacoffee.com", "www.buymeacoffee.com", "venmo.com", "account.venmo.com",
    "tally.so", "docs.google.com", "forms.gle",
}
ALLOWED_HOST_SUFFIXES = (".creator-spring.com", ".myspreadshop.com", ".etsy.com")

# Hosts refused, with the reason from the service's own policy (checked 2026-12-18).
BLOCKED_HOSTS = {
    "ko-fi.com": "Ko-fi's terms name striptease and stripping as a banned service",
    "buy.stripe.com": "Stripe's restricted list bans strip clubs and adult services",
    "checkout.stripe.com": "Stripe's restricted list bans strip clubs and adult services",
    "cash.app": "Cash App's terms ban adult services",
    "onlyfans.com": "explicit platforms aren't linked from this non-explicit site",
    "fansly.com": "explicit platforms aren't linked from this non-explicit site",
    "beacons.ai": "Beacons requires pages suitable for all ages and bans sexually oriented services",
    "fourthwall.com": "Fourthwall bans anything related to adult services",
}

# Phrases that would turn a dancer page into an offer of private contact. A page is about
# performances, teaching and the dancer's own channels, never about meeting customers.
BANNED_PHRASES = [
    r"\boutcall", r"\bincall", r"\bescort", r"\bgfe\b", r"private (session|show|party|dance|meet)",
    r"\bmeet[- ]?ups?\b", r"\bmeet me\b", r"\bhotel\b", r"\bin[- ]room\b", r"\bdate night\b",
    r"\bhourly rate\b", r"per hour with me", r"\bavailable tonight\b", r"\bdm (me )?for (rates|prices)\b",
    r"\bsugar\b", r"\bdiscreet\b", r"\bfull[- ]service\b", r"\bbachelor party at your\b",
]


def host_ok(url):
    """Return None if the link is allowed, or the reason it isn't."""
    p = urlparse(url)
    if p.scheme != "https" or not p.hostname:
        return "links must be full https addresses"
    h = p.hostname.lower()
    for bad, why in BLOCKED_HOSTS.items():
        if h == bad or h.endswith("." + bad):
            return why
    if h in ALLOWED_HOSTS or h.endswith(ALLOWED_HOST_SUFFIXES):
        return None
    return f"{h} isn't on the list of allowed hosts in _build/dancers.py"


def all_text(d):
    parts = [d.get("headline", ""), d.get("pun", ""), d.get("team_role", ""), d.get("for_clubs", "")]
    parts += d.get("about", [])
    for o in d.get("offers", []):
        parts += [o.get("title", ""), o.get("text", ""), o.get("price", ""), o.get("button", "")] + list(o.get("includes", []))
    return "\n".join(parts)


def check(d, fname):
    errs = []
    extra = set(d) - ALLOWED_KEYS
    if extra:
        errs.append(f"unknown fields {sorted(extra)} (there is no place for personal details)")
    for k in ("slug", "name", "status", "headline", "about"):
        if not d.get(k):
            errs.append(f"missing {k}")
    if d.get("slug") and (not re.fullmatch(r"[a-z0-9-]+", d["slug"]) or f'{d["slug"]}.json' != fname):
        errs.append("slug must be lower-case letters, numbers and dashes, and match the file name")
    if d.get("status") not in ("draft", "published"):
        errs.append('status must be "draft" or "published"')
    if d.get("photo") and not d.get("photo_alt"):
        errs.append("a photo needs photo_alt")
    for s in d.get("socials", []):
        if set(s) - SOCIAL_KEYS or not s.get("label") or not s.get("url"):
            errs.append(f"social link {s} needs label and url only (handle optional)")
        elif host_ok(s["url"]):
            errs.append(f"social link {s['url']}: {host_ok(s['url'])}")
    for o in d.get("offers", []):
        if set(o) - OFFER_KEYS:
            errs.append(f"offer {o.get('title')!r} has unknown fields {sorted(set(o) - OFFER_KEYS)}")
        if o.get("kind") not in OFFER_KINDS:
            errs.append(f"offer {o.get('title')!r}: kind must be one of {sorted(OFFER_KINDS)}")
        inc = o.get("includes", [])
        if not isinstance(inc, list) or not all(isinstance(x, str) and x.strip() for x in inc):
            errs.append(f"offer {o.get('title')!r}: includes must be a list of short lines")
        if not o.get("title") or not o.get("text"):
            errs.append("every offer needs a title and text")
        if o.get("url") and host_ok(o["url"]):
            errs.append(f"offer {o.get('title')!r} link {o['url']}: {host_ok(o['url'])}")
    text = all_text(d).lower()
    for pat in BANNED_PHRASES:
        if re.search(pat, text):
            errs.append(f"text matches {pat!r}: a dancer page offers performances, teaching and channels, "
                        "never private contact")
    return errs


def load():
    dancers, errs = [], []
    if not DIR.is_dir():
        return dancers
    for f in sorted(DIR.glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        problems = check(d, f.name)
        errs += [f"data/dancers/{f.name}: {p}" for p in problems]
        dancers.append(d)
    if errs:
        raise SystemExit("Dancer page problems:\n  " + "\n  ".join(errs))
    return dancers
