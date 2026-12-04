#!/usr/bin/env python3
"""Makes the pocket booklet of the new dancer training, one per state.

The booklet is eight quarter-letter pages (4.25 x 5.5 in): a cover, one page
for each of modules 1 to 6 (module 7's red flags sit on the safety page), and
a back cover with a large QR code to the full training and the help lines.
Every module page has a QR code to that module online, where the reader can read
the full version or tap Listen.

For each state in training/states/ it writes, to _build/static/print/:

- dancer-training-<slug>-booklet.pdf: the print file. Two US Letter pages,
  front and back of one sheet, four booklet pages on each side. Print it
  double-sided (flip on long edge), cut across the middle, fold each half
  and put the half with pages 3 to 6 inside the other.
- dancer-training-<slug>-booklet-bleed.pdf: the same sheet on 8.75 x 11.25 in,
  with a 0.125 in white bleed and a trim box, for print shops that ask for bleed.
- dancer-training-<slug>-pages.pdf: the same eight pages in reading order at
  their real size, for reading on screen and for print shops that make
  booklets themselves.

With --preview it also writes dancer-training-<slug>-preview.png there, all
eight pages in one picture (needs pdftoppm and Pillow).

State text comes from training/states/<slug>.md, the same files the online
training is built from. print/states/<slug>.md, when it exists, holds
shorter wording for the booklet (taxes, law, law_note). Without it
the law page shows the state's law questions from the online quiz.

Usage: python3 print/pamphlet.py [--preview] [state-slug ...]
"""
import html
import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics import shapes
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable, Frame, Paragraph, Spacer
from svglib import svglib

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "print"
ART = ROOT / "_build/static/assets"
OUT = ROOT / "_build/static/print"
sys.path.insert(0, str(ROOT / "_build"))
import training  # noqa: E402  (the online training's own parser)

SITE = "https://stripclubguide.org"
SITE_SHORT = "stripclubguide.org"

# Page size and the area text may use. 72 points = 1 inch.
W, H = 4.25 * 72, 5.5 * 72
ML, MR, MT, MB = 20, 20, 20, 28
BACK_QR = 144  # back cover code, 2 inches
BLEED = 9      # 0.125 in, for the print shop copy
# Booklet page, column, row on each side of the sheet: 8|1 over 6|3 on the front, 2|7 over 4|5 on the back.
SIDES = ([(7, 0, 1), (0, 1, 1), (5, 0, 0), (2, 1, 0)], [(1, 0, 1), (6, 1, 1), (3, 0, 0), (4, 1, 0)])

# The site's own colors (light theme). All text pairs pass WCAG AA on white.
INK = HexColor("#1c1a24")
INK2 = HexColor("#4a4658")
PURPLE = HexColor("#4b2fb4")
HEAD = HexColor("#231b4d")
PANEL = HexColor("#f5f3fb")
TEAL = HexColor("#0b6b5c")
ORANGE = HexColor("#b4460b")
GREEN = HexColor("#1d6b33")
GREEN_BG = HexColor("#d8f0dd")
RED = HexColor("#8c1d18")
RED_BG = HexColor("#fde4e4")
RULE = HexColor("#cfcadf")

FONT, BOLD = "Atkinson", "Atkinson-Bold"
pdfmetrics.registerFont(TTFont(FONT, str(HERE / "fonts/AtkinsonHyperlegible-Regular.ttf")))
pdfmetrics.registerFont(TTFont(BOLD, str(HERE / "fonts/AtkinsonHyperlegible-Bold.ttf")))
svglib.register_font("Atkinson", weight="normal", rlgFontName=FONT)
svglib.register_font("Atkinson", weight="bold", rlgFontName=BOLD)


def family():
    pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=BOLD, italic=FONT, boldItalic=BOLD)


def svg_font(m):
    """CSS font shorthand to longhand svglib understands, in Atkinson, labels a bit larger for paper."""
    weight = "bold" if m.group(1) and int(m.group(1)) >= 600 else "normal"
    size = float(m.group(2))
    size = size * 1.35 if size < 15 else size * 1.1
    return f"font-family:Atkinson;font-weight:{weight};font-size:{size:g}px"


family()
shapes.STATE_DEFAULTS["fontName"] = FONT  # so drawings embed no unused standard fonts


# ---------------------------------------------------------------- content

def inline(text):
    """Markdown-ish text to reportlab markup: **bold**, links to their words, curly quotes."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r'(^|[\s(>])"', "\\1\u201c", text)
    text = text.replace('"', "\u201d").replace("'", "\u2019")
    return text


def bullets(block):
    return [ln[2:].strip() for ln in block.strip().splitlines() if ln.startswith("- ")]


def state_data(slug):
    d = training.parse(training.STATES / f"{slug}.md")
    over = HERE / "states" / f"{slug}.md"
    extra = {}
    if over.exists():
        text = over.read_text(encoding="utf-8")
        _head, *parts = re.split(r"^@@ (\w+)[ \t]*$", text, flags=re.M)
        extra = {k: v.strip("\n") for k, v in zip(parts[0::2], parts[1::2])}
    name = d["name"]
    out = {
        "name": name,
        "slug": d["slug"],
        "anchor": d["anchor"],
        "checked": d["checked"],
        "taxes": extra.get("taxes") or shorten(strip_md(d["taxes"]), 230),
        "law": bullets(extra["law"]) if extra.get("law") else None,
        "quiz": [d["quiz1"], d["quiz2"], d["quiz6"], d["quiz9"]],
        "law_note": (extra.get("law_note") or
                     "Checked against {{code_label}} on {{checked}}. Cities and counties can add rules. Not legal advice."),
        "help": [strip_html(li) for li in re.findall(r"<li>(.*?)</li>", d["help"], re.S)],
    }
    out["law_note"] = out["law_note"].replace("{{code_label}}", d["code_label"]).replace("{{checked}}", d["checked"])
    return out


def shorten(text, limit):
    """Whole sentences from the start, up to about limit characters."""
    out = ""
    for sent in re.split(r"(?<=[.!?])\s+", text.replace("{{name}}", "")):
        if out and len(out) + len(sent) > limit:
            break
        out = f"{out} {sent}".strip()
    return out


def strip_md(text):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text).strip()


def strip_html(text):
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).replace(": call ", ": ")
    return text.strip()


def url(path, anchor=""):
    return f"{SITE}/{path}" + (f"#{anchor}" if anchor else "")


# ---------------------------------------------------------------- flowables

def styles(size):
    """Paragraph styles at a base size. The fit loop shrinks size until a page fits."""
    lead = size * 1.25
    return {
        "body": ParagraphStyle("body", fontName=FONT, fontSize=size, leading=lead, textColor=INK),
        "bul": ParagraphStyle("bul", fontName=FONT, fontSize=size, leading=lead, textColor=INK,
                              leftIndent=size * 1.1, bulletIndent=0, spaceBefore=size * 0.25,
                              bulletFontName=BOLD, bulletColor=PURPLE),
        "key": ParagraphStyle("key", fontName=BOLD, fontSize=size, leading=lead, textColor=HEAD),
        "small": ParagraphStyle("small", fontName=FONT, fontSize=max(7.5, size - 1.5),
                                leading=max(7.5, size - 1.5) * 1.25, textColor=INK2),
        "smallc": ParagraphStyle("smallc", fontName=FONT, fontSize=max(7.5, size - 1.5),
                                 leading=max(7.5, size - 1.5) * 1.25, textColor=INK2, alignment=TA_CENTER),
        "h": ParagraphStyle("h", fontName=BOLD, fontSize=size + 5, leading=(size + 5) * 1.12, textColor=HEAD),
        "box_title": ParagraphStyle("bt", fontName=BOLD, fontSize=size, leading=lead, textColor=RED),
        "lab": ParagraphStyle("lab", fontName=BOLD, fontSize=size, leading=lead, textColor=HEAD),
    }


class Heading(Flowable):
    """A module number in a purple circle, then the module title."""

    def __init__(self, number, text, st):
        super().__init__()
        self.number, self.st = number, st
        self.para = Paragraph(inline(text), st["h"])
        self.badge = st["h"].fontSize * 1.45 if number else 0

    def wrap(self, aw, ah):
        gap = 7 if self.number else 0
        _w, self.ph = self.para.wrap(aw - self.badge - gap, ah)
        self.height = max(self.ph, self.badge)
        return aw, self.height

    def draw(self):
        c = self.canv
        if self.number:
            r = self.badge / 2
            cy = self.height - r
            c.setFillColor(PURPLE)
            c.circle(r, cy, r, stroke=0, fill=1)
            c.setFillColor(white)
            fs = self.st["h"].fontSize * 0.95
            c.setFont(BOLD, fs)
            c.drawCentredString(r, cy - fs * 0.35, str(self.number))
        x = self.badge + (7 if self.number else 0)
        self.para.drawOn(c, x, self.height - self.ph - max(0, (self.badge - self.ph) / 2) * (1 if self.ph < self.badge else 0))


class Box(Flowable):
    """A tinted panel with a colored bar on the left, holding flowables."""

    def __init__(self, items, fill=PANEL, bar=PURPLE, pad=6):
        super().__init__()
        self.items, self.fill, self.bar, self.pad = items, fill, bar, pad

    def wrap(self, aw, ah):
        self.aw = aw
        inner = aw - 2 * self.pad - 3
        self.sizes = [it.wrap(inner, ah) for it in self.items]
        self.height = sum(h for _w, h in self.sizes) + sum(self._gap(i) for i in range(len(self.items))) + 2 * self.pad
        return aw, self.height

    def _gap(self, i):
        return self.items[i].style.spaceBefore if i and hasattr(self.items[i], "style") else 0

    def draw(self):
        c = self.canv
        c.setFillColor(self.fill)
        c.roundRect(0, 0, self.aw, self.height, 5, stroke=0, fill=1)
        c.setFillColor(self.bar)
        c.rect(0, 0, 3.5, self.height, stroke=0, fill=1)
        y = self.height - self.pad
        for i, (it, (_w, h)) in enumerate(zip(self.items, self.sizes)):
            y -= self._gap(i) + h
            it.drawOn(c, self.pad + 3, y)


class Art(Flowable):
    """One of the site's stick-figure drawings, scaled to a width and centered."""

    def __init__(self, name, width, max_height=None):
        super().__init__()
        svg = (ART / name).read_text(encoding="utf-8")
        svg = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", svg)  # light theme only
        svg = re.sub(r"font:\s*(\d{3})?\s*([\d.]+)px\s*[^;}]*", svg_font, svg)
        self.d = svglib.svg2rlg(io.BytesIO(svg.encode("utf-8")))
        family()  # svglib remaps the family while it renders; put bold back
        self.want_w, self.max_h = width, max_height

    def wrap(self, aw, ah):
        w = min(self.want_w, aw)
        s = w / self.d.width
        if self.max_h and self.d.height * s > self.max_h:
            s = self.max_h / self.d.height
        self.s, self.aw = s, aw
        self.height = self.d.height * s
        return aw, self.height

    def draw(self):
        w = self.d.width * self.s
        self.canv.saveState()
        self.canv.translate((self.aw - w) / 2, 0)
        self.canv.scale(self.s, self.s)
        renderPDF.draw(self.d, self.canv, 0, 0)
        self.canv.restoreState()


def qr_drawing(data, size):
    w = QrCodeWidget(data, barLevel="M", barBorder=0)
    x0, y0, x1, y1 = w.getBounds()
    d = Drawing(size, size, transform=[size / (x1 - x0), 0, 0, size / (y1 - y0), 0, 0])
    d.add(w)
    return d


class QRRow(Flowable):
    """A QR code with words beside it. The white space around it is the quiet zone."""

    def __init__(self, data, text, st, size=54, small=None):
        super().__init__()
        self.data, self.size = data, size
        self.para = Paragraph(text, st["lab"])
        self.small = Paragraph(small, st["small"]) if small else None

    def wrap(self, aw, ah):
        self.aw = aw
        tw = aw - self.size - 10
        _w, self.ph = self.para.wrap(tw, ah)
        self.sh = self.small.wrap(tw, ah)[1] if self.small else 0
        self.height = max(self.size, self.ph + self.sh + 2)
        return aw, self.height

    def draw(self):
        c = self.canv
        renderPDF.draw(qr_drawing(self.data, self.size), c, 0, self.height - self.size)
        x = self.size + 10
        top = self.height - max(0, (self.size - self.ph - self.sh) / 2)
        self.para.drawOn(c, x, top - self.ph)
        if self.small:
            self.small.drawOn(c, x, top - self.ph - 2 - self.sh)


class BigQR(Flowable):
    """A large QR code, centred, with words under it. Big enough to scan from a couple of feet."""

    def __init__(self, data, text, st, size=144, small=None):
        super().__init__()
        self.data, self.size = data, size
        fs = st["lab"].fontSize + 2
        self.para = Paragraph(text, ParagraphStyle("bigqr", parent=st["lab"], fontSize=fs, leading=fs * 1.2,
                                                   alignment=TA_CENTER))
        self.small = Paragraph(small, st["smallc"]) if small else None
        # Keep a quiet zone of four modules between the code and the words.
        self.gap = round(size / 33 * 4)

    def wrap(self, aw, ah):
        self.aw = aw
        self.ph = self.para.wrap(aw, ah)[1]
        self.sh = self.small.wrap(aw, ah)[1] if self.small else 0
        self.height = self.size + self.gap + self.ph + (3 + self.sh if self.small else 0)
        return aw, self.height

    def draw(self):
        c = self.canv
        renderPDF.draw(qr_drawing(self.data, self.size), c, (self.aw - self.size) / 2, self.height - self.size)
        y = self.height - self.size - self.gap - self.ph
        self.para.drawOn(c, 0, y)
        if self.small:
            self.small.drawOn(c, 0, y - 3 - self.sh)


class BreakEven(Flowable):
    """The site's break-even bar: house fee, tip-outs and ride, then income."""
    PARTS = [(("House fee", "$40"), 40, PURPLE), (("Tip-outs", "$30"), 30, TEAL), (("Ride", "$20"), 22, ORANGE),
             (("Then it\u2019s", "income"), 44, GREEN)]

    def __init__(self, size):
        super().__init__()
        self.fs = max(7.5, size - 1.5)

    def wrap(self, aw, ah):
        self.aw = aw
        self.height = self.fs * 2.7
        return aw, self.height

    def draw(self):
        c = self.canv
        total = sum(p[1] for p in self.PARTS)
        x = 0
        for (top, bottom), n, col in self.PARTS:
            w = self.aw * n / total
            c.setFillColor(col)
            c.rect(x, 0, w - 1.5, self.height, stroke=0, fill=1)
            c.setFillColor(white)
            fs = self.fs
            while max(pdfmetrics.stringWidth(t, BOLD, fs) for t in (top, bottom)) > w - 5 and fs > 6:
                fs -= 0.25
            c.setFont(BOLD, fs)
            mid = self.height / 2
            c.drawCentredString(x + (w - 1.5) / 2, mid + fs * 0.2, top)
            c.drawCentredString(x + (w - 1.5) / 2, mid - fs * 0.95, bottom)
            x += w


def P(text, st, key="body"):
    return Paragraph(inline(text), st[key])


def B(text, st):
    return Paragraph(inline(text), st["bul"], bulletText="\u2022")


def sp(n):
    return Spacer(1, n)


def module_qr(d, anchor, st):
    return QRRow(url(f"dancer-training-{d['slug']}.html", anchor), "Read more or listen",
                 st, small="Scan to open this module online. Tap Listen to hear it read aloud.")


# ---------------------------------------------------------------- pages

def page_cover(d, st):
    full = url(f"dancer-training-{d['slug']}.html")
    return [
        P(f"**{d['name'].upper()} EDITION**", st, "small"),
        sp(2),
        Paragraph("New Dancer<br/>Training", ParagraphStyle(
            "title", parent=st["h"], fontSize=st["h"].fontSize * 1.75, leading=st["h"].fontSize * 1.8)),
        sp(10),
        P("The pocket version: the money, your customers, your line, the law and getting home safe.", st),
        sp(6),
        Art("art/welcome.svg", W - ML - MR, 105),
        sp(8),
        QRRow(full, "Scan for the full free training", st, size=72,
              small="Seven short modules, scenarios and a quiz. Tap Listen to hear any part read aloud."),
        sp(5),
        P(f"Or type: {SITE_SHORT}/dancer-training-{d['slug']}.html", st, "small"),
    ]


def page_time(d, st):
    return [
        Heading(1, "Your time is the product", st), sp(5),
        Art("training/time.svg", W - ML - MR, 92), sp(4),
        Box([P("You sell your time and attention, not yourself. You decide who gets it.", st, "key")]), sp(7),
        P("**Know your break-even before you walk in.** Example only:", st), sp(4),
        BreakEven(st["body"].fontSize), sp(3),
        P("$90 goes out before you earn a dollar. Your first four or five dances may just cover the night.",
          st, "small"),
        B("Decide what a good night is, and the least you'll take per hour.", st),
        B("Plan around your average night, not your best one.", st),
        sp(6), module_qr(d, "module-1-the-business-youre-in", st),
    ]


def page_money(d, st):
    return [
        Heading(2, "Where the money goes", st), sp(5),
        Art("training/money-flow.svg", W - ML - MR, 84), sp(4),
        P("**Get it in writing before your first shift:** the house fee, every fine, required tip-outs, "
          "the dance price and your share, VIP price and your share, and the fee to cash out club dollars.", st),
        B("Count money in the dressing room, never on the floor.", st),
        B("Log every shift: hours, take, fees, net.", st),
        B(f"**Taxes:** {d['taxes']} Set aside 25 to 30 percent of every night.", st),
        sp(6), module_qr(d, "module-2-how-the-money-works", st),
    ]


def page_customers(d, st):
    return [
        Heading(3, "What customers are really buying", st), sp(4),
        Art("training/what-they-buy.svg", W - ML - MR, 82), sp(3),
        Box([P("Attention, comfort, someone to relate to, and fun. Honest selling earns more than tricks.", st, "key")]),
        B("Ask open questions and remember names. That's how regulars start.", st),
        B('Say the price before the dance. Count songs out loud: "That\'s two. Keep going?"', st),
        B("Never promise what you won't do. Angry customers become safety problems.", st),
        B('End time kindly: "I need to make my rounds. One more song first?"', st),
        sp(5), module_qr(d, "module-3-what-customers-are-really-buying", st),
    ]


def page_line(d, st):
    return [
        Heading(4, "Your line", st), sp(4),
        Box([P("Decide your limits before the shift. Stop the slow push the first time.", st, "key")]), sp(4),
        P('**Say it the same way every time:** "That\'s not something I do. Want another song?" '
          'If they keep pushing: "Let me get the manager." Then do it.', st), sp(3),
        Art("training/slow-push.svg", W - ML - MR, 80),
        P("Each song the hand moves further. Stop it at song 2.", st, "smallc"), sp(2),
        B("Stage name and a separate number. Don't meet customers outside the club.", st),
        B("Nobody else holds your ID, phone, money or car keys.", st),
        sp(5), module_qr(d, "module-4-boundaries-that-protect-your-income", st),
    ]


def page_law(d, st):
    items = [Heading(5, f"{d['name']} law in plain words", st), sp(4),
             Box([P("The law doesn't change behind a curtain. If a rule is broken in VIP, you can be the one charged.",
                    st, "key")]), sp(2)]
    if d["law"]:
        items += [B(line, st) for line in d["law"]]
    else:
        items.append(P("**Quick check.** The answers are in bold.", st))
        for q in d["quiz"]:
            items.append(B(q, st))
    items += [sp(4), P(d["law_note"], st, "small"), sp(5),
              module_qr(d, f"module-5-{d['anchor']}-law-in-plain-words", st)]
    return items


def page_safety(d, st):
    return [
        Heading(6, "Getting home safe", st), sp(4),
        Art("training/walk-out.svg", W - ML - MR, 70), sp(2),
        B("Walk out with security or a coworker. Every shift.", st),
        B('**Buddy check:** one coworker, start and end of every shift, and a "come get me" signal.', st),
        B("Never leave your drink. Club soda with lime looks like a drink.", st),
        B("**Red flag:** anyone who pushes you to break the law \"just this once,\" or offers to "
          "\"manage\" you for a cut.", st),
        sp(5),
        Box([Paragraph("Signs someone is being controlled", st["box_title"]),
             P("Someone else holds their ID, phone or money. A debt that keeps growing. A quota. "
               "Scared or scripted answers. Don't confront anyone. Call the hotline on the back.", st)],
            fill=RED_BG, bar=RED),
        sp(5), module_qr(d, "module-6-staying-safe", st),
    ]


def page_back(d, st):
    help_lines = [
        "**Emergency:** 911",
        "**Trafficking hotline:** 1-888-373-7888, or text 233733. 24/7, and it isn't police or immigration.",
        *[re.sub(r"^([^:]+):", r"**\1:**", h) for h in d["help"]],
        "**Sexual assault (RAINN):** 1-800-656-4673",
        "**Crisis or overwhelmed:** call or text 988",
    ]
    return [
        BigQR(url(f"dancer-training-{d['slug']}.html"), "Scan for the full free training", st, size=BACK_QR,
              small=f"Tap Listen to hear any part read aloud. Another state? {SITE_SHORT}/dancer-training.html"),
        sp(10),
        Box([Paragraph("Get help: free and confidential", st["lab"])] +
            [Paragraph(inline(h), st["body"]) for h in help_lines]),
    ]


PAGES = [page_cover, page_time, page_money, page_customers, page_line, page_law, page_safety, page_back]


# ---------------------------------------------------------------- layout

def fit(make, d):
    """Build a page's flowables at the largest base size that fits, 11.5 pt down to 8.5 pt."""
    aw, ah = W - ML - MR, H - MT - MB
    size = 11.5
    while size >= 8.5:
        st = styles(size)
        items = make(d, st)
        total = 0
        for it in items:
            total += it.wrap(aw, ah)[1] + getattr(getattr(it, "style", None), "spaceBefore", 0)
        if total <= ah:
            return items, size
        size -= 0.25
    raise SystemExit(f"{d['name']}: page {make.__name__} doesn't fit at 8.5 pt")


def draw_page(c, n, items, d):
    """Draw one booklet page with its lower-left corner at the current origin."""
    frame = Frame(ML, MB, W - ML - MR, H - MT - MB, 0, 0, 0, 0, showBoundary=0)
    frame.addFromList(list(items), c)
    c.setFont(FONT, 7.5)
    c.setFillColor(INK2)
    if n == 0:
        c.drawString(ML, 14, f"Free to print and share. General information, not legal or tax advice.")
    else:
        c.drawCentredString(W / 2, 13, f"{n + 1}")
        c.drawString(ML, 13, SITE_SHORT)
        c.drawRightString(W - MR, 13, f"{d['name']} edition")
    c.setStrokeColor(RULE)
    c.setLineWidth(0.5)
    c.line(ML, 22, W - MR, 22)


def build(slug, preview=False):
    d = state_data(slug)
    pages, sizes = [], []
    for make in PAGES:
        items, size = fit(make, d)
        pages.append(items)
        sizes.append(size)
    OUT.mkdir(parents=True, exist_ok=True)
    meta = dict(title=f"New dancer training: {d['name']} pocket booklet", author="Strip Club Etiquette",
                subject="The new dancer training in eight small pages, with QR codes to the full training.")

    # Reading order, real size.
    pages_pdf = OUT / f"dancer-training-{d['slug']}-pages.pdf"
    c = canvas.Canvas(str(pages_pdf), pagesize=(W, H), pageCompression=1, invariant=1, initialFontName=FONT)
    set_meta(c, meta)
    for n, make in enumerate(PAGES):
        items, _ = fit(make, d)
        draw_page(c, n, items, d)
        c.showPage()
    c.save()

    # Print file: one US Letter sheet, both sides. Pages 8|1 and 6|3 on the front,
    # 2|7 and 4|5 on the back, so it folds into one booklet.
    sheet_pdf = OUT / f"dancer-training-{d['slug']}-booklet.pdf"
    c = canvas.Canvas(str(sheet_pdf), pagesize=(2 * W, 2 * H), pageCompression=1, invariant=1,
                      initialFontName=FONT)
    set_meta(c, dict(meta, subject=meta["subject"] + " Print double-sided, flip on long edge, cut across the "
                     "middle, fold each half, and put the half with pages 3 to 6 inside the other."))
    for side in SIDES:
        for n, col, row in side:
            items, _ = fit(PAGES[n], d)
            c.saveState()
            c.translate(col * W, row * H)
            draw_page(c, n, items, d)
            c.restoreState()
        marks(c)
        c.showPage()
    c.save()

    # The same sheet with a white bleed, for print shops that ask for one.
    bleed_pdf = OUT / f"dancer-training-{d['slug']}-booklet-bleed.pdf"
    c = canvas.Canvas(str(bleed_pdf), pagesize=(2 * W + 2 * BLEED, 2 * H + 2 * BLEED), pageCompression=1,
                      invariant=1, initialFontName=FONT)
    set_meta(c, dict(meta, subject=meta["subject"] + " Print shop copy: 0.125 in bleed, trim to 8.5 x 11 in."))
    for side in SIDES:
        c.setTrimBox((BLEED, BLEED, 2 * W + BLEED, 2 * H + BLEED))
        c.setBleedBox((0, 0, 2 * W + 2 * BLEED, 2 * H + 2 * BLEED))
        c.translate(BLEED, BLEED)
        for n, col, row in side:
            items, _ = fit(PAGES[n], d)
            c.saveState()
            c.translate(col * W, row * H)
            draw_page(c, n, items, d)
            c.restoreState()
        marks(c)
        c.showPage()
    c.save()

    if preview:
        make_preview(pages_pdf, OUT / f"dancer-training-{d['slug']}-preview.png")
    return d["name"], sizes


def set_meta(c, meta):
    c.setTitle(meta["title"])
    c.setAuthor(meta["author"])
    c.setSubject(meta["subject"])
    c.setCreator("print/pamphlet.py")


def marks(c):
    """Short cut marks on the middle line and fold marks on the center line, at the sheet edges."""
    c.saveState()
    c.setStrokeColor(HexColor("#9a96a8"))
    c.setLineWidth(0.4)
    for x0, x1 in ((6, 16), (2 * W - 16, 2 * W - 6)):
        c.line(x0, H, x1, H)                      # cut across the middle
    c.setDash(2, 2)
    for y0, y1 in ((6, 16), (H - 5, H + 5), (2 * H - 16, 2 * H - 6)):
        c.line(W, y0, W, y1)                      # fold down the center
    c.restoreState()


def make_preview(pdf, png):
    """All eight pages in two rows, as one picture."""
    if not shutil.which("pdftoppm"):
        print("pdftoppm not found, skipping the preview")
        return
    from PIL import Image
    tmp = png.parent / "_preview"
    tmp.mkdir(exist_ok=True)
    subprocess.run(["pdftoppm", "-r", "110", "-png", str(pdf), str(tmp / "p")], check=True)
    shots = sorted(tmp.glob("p-*.png"))
    ims = [Image.open(p).convert("RGB") for p in shots]
    pw, ph = ims[0].size
    gap = 16
    sheet = Image.new("RGB", (4 * pw + 5 * gap, 2 * ph + 3 * gap), (225, 222, 235))
    for i, im in enumerate(ims):
        sheet.paste(im, (gap + (i % 4) * (pw + gap), gap + (i // 4) * (ph + gap)))
    sheet.save(png, optimize=True)
    shutil.rmtree(tmp)


def main(argv):
    preview = "--preview" in argv
    wanted = [a for a in argv if not a.startswith("--")]
    slugs = wanted or sorted(p.stem for p in training.STATES.glob("*.md"))
    failed, built = [], set()
    for slug in slugs:
        try:
            name, sizes = build(slug, preview=preview)
            built.add(slug)
            print(f"{name}: 8 pages, body text {min(sizes)} to {max(sizes)} pt")
        except SystemExit as err:
            failed.append(str(err))
            print(f"skipped: {err}")
    if not wanted:  # a full run also drops booklets for states that are gone or no longer fit
        for pdf in OUT.glob("dancer-training-*.pdf"):
            slug = re.sub(r"^dancer-training-(.+)-(booklet-bleed|booklet|pages)$", r"\1", pdf.stem)
            if slug not in built:
                pdf.unlink()
                print(f"removed {pdf.name}")
    if failed and wanted:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
