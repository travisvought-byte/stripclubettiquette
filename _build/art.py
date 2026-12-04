"""Draws the stick-figure pictures for the new dancer training and the main pages.

Run by hand after changing a picture:  python3 _build/art.py
It writes _build/static/assets/training/*.svg (the training) and
_build/static/assets/art/*.svg (the home page and the start pages). Each picture carries its own
light and dark colors, so it follows the reader's color scheme. The alt text
and caption live in training/template.md for the training, and in ROLES and
home_page() in build.py for the main pages.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent / "static/assets/training"
ART = Path(__file__).resolve().parent / "static/assets/art"

STYLE = """<style>
.k{fill:none;stroke:#1c1a24;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.thin{stroke-width:2}
.d{fill:none;stroke:#4b2fb4;stroke-width:3.5;stroke-linecap:round;stroke-linejoin:round}
.c{fill:none;stroke:#0b6b5c;stroke-width:3.5;stroke-linecap:round;stroke-linejoin:round}
.s{fill:none;stroke:#b4460b;stroke-width:3.5;stroke-linecap:round;stroke-linejoin:round}
.fk{fill:#1c1a24}.fd{fill:#4b2fb4}.fc{fill:#0b6b5c}.fs{fill:#b4460b}
.fp{fill:#f5f3fb}.fm{fill:#d8f0dd}.fw{fill:#fff1d6}.fr{fill:#fde4e4}.fv{fill:#ece6ff}
.m{fill:#d8f0dd;stroke:#1d6b33;stroke-width:2.5}
.mt{font:700 13px system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;fill:#1d6b33}
.t{font:600 15px system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;fill:#1c1a24}
.ts{font:500 13px system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;fill:#4a4658}
.tb{font:700 17px system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;fill:#1c1a24}
.ok{fill:none;stroke:#0f5132;stroke-width:4;stroke-linecap:round;stroke-linejoin:round}
.no{fill:none;stroke:#b3261e;stroke-width:4;stroke-linecap:round;stroke-linejoin:round}
.dash{stroke-dasharray:7 7}
@media (prefers-color-scheme:dark){
.k{stroke:#ecebf3}.d{stroke:#b9a8ff}.c{stroke:#7fd6c4}.s{stroke:#fdba74}
.fk{fill:#ecebf3}.fd{fill:#b9a8ff}.fc{fill:#7fd6c4}.fs{fill:#fdba74}
.fp{fill:#1f1c2b}.fm{fill:#12321f}.fw{fill:#3d2a05}.fr{fill:#431514}.fv{fill:#2b2350}
.m{fill:#12321f;stroke:#9be3b5}.mt{fill:#9be3b5}
.t,.tb{fill:#ecebf3}.ts{fill:#c3c0d1}
.ok{stroke:#9be3b5}.no{stroke:#ffb4ae}
}
</style>"""


def svg(name, w, h, body, out=None):
    out = out or OUT
    out.mkdir(parents=True, exist_ok=True)
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f"{STYLE}{''.join(body)}</svg>\n")
    (out / f"{name}.svg").write_text(text, encoding="utf-8")


def face(x, hy, mood="smile"):
    eyes = f'<circle class="fk" cx="{x-5}" cy="{hy-3}" r="2"/><circle class="fk" cx="{x+5}" cy="{hy-3}" r="2"/>'
    if mood == "dizzy":
        eyes = (f'<path class="k thin" d="M{x-8} {hy-6}l5 5m0-5l-5 5M{x+3} {hy-6}l5 5m0-5l-5 5"/>')
    mouths = {
        "smile": f'<path class="k thin" d="M{x-6} {hy+4}q6 6 12 0"/>',
        "grin": f'<path class="k thin" d="M{x-7} {hy+3}q7 9 14 0z"/>',
        "flat": f'<path class="k thin" d="M{x-5} {hy+6}h10"/>',
        "worried": f'<path class="k thin" d="M{x-6} {hy+8}q6 -6 12 0"/>',
        "o": f'<circle class="k thin" cx="{x}" cy="{hy+6}" r="3"/>',
        "dizzy": f'<path class="k thin" d="M{x-6} {hy+6}q3 -3 6 0t6 0"/>',
    }
    return eyes + mouths[mood]


def cap(hx, hy):
    """Hair over the top of the head, stopping just above the eyes."""
    return f'<path class="fd" d="M{hx-12.6} {hy-6}A14 14 0 0 1 {hx+12.6} {hy-6}z"/>'


def hair(style, hx, hy):
    """A dancer's hair, a different silly style in each picture. Returns (behind, front):
    'behind' is drawn before the head (the face covers it), 'front' after it."""
    if style == "poof":  # a giant cloud
        dots = [(17, a) for a in range(-180, 1, 30)] + [(27, a) for a in (-150, -120, -90, -60, -30)]
        behind = "".join(f'<circle class="fd" cx="{hx + r * math.cos(math.radians(a)):.1f}" '
                         f'cy="{hy + r * math.sin(math.radians(a)):.1f}" r="11"/>' for r, a in dots)
        return behind, cap(hx, hy)
    if style == "beehive":  # far too tall, and a bee has moved in
        behind = (f'<path class="fd" d="M{hx-14} {hy-2}C{hx-21} {hy-40} {hx-12} {hy-64} {hx} {hy-64}'
                  f'C{hx+12} {hy-64} {hx+21} {hy-40} {hx+14} {hy-2}z"/>'
                  f'<path class="k thin" d="M{hx-9} {hy-26}q9 6 18 0M{hx-8} {hy-40}q8 5 16 0M{hx-6} {hy-52}q6 4 12 0"/>')
        bee = (f'<path class="k thin dash" d="M{hx+10} {hy-60}q14 -12 22 -2"/>'
               f'<ellipse class="k thin fp" cx="{hx+34}" cy="{hy-70}" rx="4" ry="3"/>'
               f'<ellipse class="k thin fp" cx="{hx+40}" cy="{hy-70}" rx="4" ry="3"/>'
               f'<ellipse class="k thin fw" cx="{hx+37}" cy="{hy-63}" rx="6" ry="4.5"/>'
               f'<path class="k thin" d="M{hx+36} {hy-67}v8"/>')
        return behind, cap(hx, hy) + bee
    if style == "spacebuns":
        behind = (f'<circle class="fd" cx="{hx-12}" cy="{hy-13}" r="9"/>'
                  f'<circle class="fd" cx="{hx+12}" cy="{hy-13}" r="9"/>')
        return behind, cap(hx, hy)
    if style == "pony":  # a ponytail that sprays up like a fountain
        front = (cap(hx, hy) +
                 f'<path class="d" d="M{hx} {hy-16}Q{hx-8} {hy-46} {hx-19} {hy-22}'
                 f'M{hx} {hy-16}Q{hx-2} {hy-50} {hx+5} {hy-46}'
                 f'M{hx} {hy-16}Q{hx+5} {hy-46} {hx+12} {hy-27}"/>'
                 f'<ellipse class="k thin fw" cx="{hx}" cy="{hy-16}" rx="6" ry="3.5"/>')
        return "", front
    if style == "pigtails":  # stiff braids that stick straight out, with bows
        def side(d):
            links = "".join(f'<ellipse class="fd" cx="{hx + d * (17 + i * 7)}" cy="{hy - 7 - i * 2}" rx="5" ry="4.5"/>'
                            for i in range(6))
            ex, ey = hx + d * 58, hy - 18
            return (links + f'<path class="k thin fr" d="M{ex} {ey}l{d*-8} -8v16zM{ex} {ey}l{d*8} -8v16z"/>'
                    f'<circle class="k thin fr" cx="{ex}" cy="{ey}" r="3"/>')
        return side(-1) + side(1), cap(hx, hy) + f'<path class="k thin" d="M{hx} {hy-14}v7"/>'
    if style == "mohawk":  # spikes on top, one side shaved
        behind = (f'<path class="fd" d="M{hx-9} {hy-8}L{hx-8} {hy-31}L{hx-3} {hy-14}L{hx+1} {hy-38}'
                  f'L{hx+4} {hy-14}L{hx+9} {hy-31}L{hx+9} {hy-8}z"/>')
        front = (f'<path class="fd" d="M{hx-6} {hy-13}A14 14 0 0 1 {hx+12.6} {hy-6}H{hx-6}z"/>'
                 f'<path class="k thin" d="M{hx-12} {hy-6}l2 -2M{hx-10} {hy-10}l2 -2M{hx-7} {hy-12}l2 -2"/>')
        return behind, front
    if style == "bow":  # a neat bob under an enormous bow
        behind = f'<path class="fd" d="M{hx-17} {hy+10}V{hy-1}A17 17 0 0 1 {hx+17} {hy-1}V{hy+10}z"/>'
        front = (cap(hx, hy) +
                 f'<path class="k thin fr" d="M{hx} {hy-17}l-20 -13v26zM{hx} {hy-17}l20 -13v26z"/>'
                 f'<circle class="k thin fr" cx="{hx}" cy="{hy-17}" r="4.5"/>')
        return behind, front
    if style == "braid":  # one braid that reaches the knees
        links = "".join(f'<ellipse class="fd" cx="{hx + 13 + i*1.2:.1f}" cy="{hy + 6 + i*9}" rx="5" ry="5.5"/>'
                        for i in range(9))
        front = (cap(hx, hy) + links +
                 f'<path class="d" d="M{hx+24} {hy+86}l-3 8m3 -8l3 8"/>'
                 f'<ellipse class="k thin fw" cx="{hx+24}" cy="{hy+85}" rx="4" ry="2.5"/>')
        return "", front
    if style == "pencilbun":  # a messy bun with a pencil stuck through it
        behind = (f'<circle class="fd" cx="{hx}" cy="{hy-21}" r="11"/>'
                  f'<path class="d" d="M{hx+6} {hy-30}q9 -3 6 -10"/>')
        front = (cap(hx, hy) +
                 f'<path class="k thin fw" d="M{hx-17} {hy-26}L{hx+11} {hy-12}l2 -4L{hx-15} {hy-30}z"/>'
                 f'<path class="k thin fk" d="M{hx+11} {hy-12}l6 1l-4 -5z"/>')
        return behind, front
    if style == "curls":  # a ring of curls
        behind = "".join(
            f'<circle class="fd" cx="{hx + 15 * math.cos(math.radians(a)):.1f}" '
            f'cy="{hy + 15 * math.sin(math.radians(a)):.1f}" r="6.5"/>'
            f'<circle class="fp" cx="{hx + 15 * math.cos(math.radians(a)):.1f}" '
            f'cy="{hy + 15 * math.sin(math.radians(a)):.1f}" r="2"/>'
            for a in range(-205, 26, 23))
        return behind, cap(hx, hy)
    raise ValueError(style)


def person(x, fy, role="dancer", left=(-22, 30), right=(22, 30), mood="smile", lean=0, do="spacebuns"):
    """A stick figure standing with its feet at y=fy. Arms are (dx, dy) from the shoulder.
    A dancer's hairdo is 'do' (see hair())."""
    cls = {"dancer": "d", "customer": "c", "staff": "s"}[role]
    hx, hy = x + lean, fy - 112
    sx, sy = x + lean * 0.7, fy - 88
    parts = []
    behind, front = hair(do, hx, hy) if role == "dancer" else ("", "")
    parts.append(behind)
    parts.append(f'<circle class="k fp" cx="{hx}" cy="{hy}" r="14"/>')
    parts.append(front)
    if role == "customer":  # a ball cap
        parts.append(f'<path class="fc" d="M{hx-14} {hy-4}a14 14 0 0 1 28 0z"/>'
                     f'<path class="c" d="M{hx+12} {hy-5}h12"/>')
    if role == "staff":
        parts.append(f'<path class="fs" d="M{hx-14} {hy-4}a14 14 0 0 1 28 0z"/>')
    parts.append(face(hx, hy, mood))
    parts.append(f'<path class="{cls}" d="M{hx} {hy+14}L{x} {fy-50}"/>')
    parts.append(f'<path class="{cls}" d="M{x} {fy-50}l-14 50M{x} {fy-50}l14 50"/>')
    parts.append(f'<path class="{cls}" d="M{sx} {sy}l{left[0]} {left[1]}M{sx} {sy}l{right[0]} {right[1]}"/>')
    return "".join(parts)


def hand(x, y):
    return f'<circle class="k thin fp" cx="{x}" cy="{y}" r="6"/>'


def bill(x, y, label="$"):
    return (f'<rect class="m" x="{x-17}" y="{y-10}" width="34" height="20" rx="3"/>'
            f'<text class="mt" x="{x}" y="{y+5}" text-anchor="middle">{label}</text>')


def bubble(x, y, w, text, tail="left", cls="t"):
    h = 34
    tx = x + 14 if tail == "left" else x + w - 14
    tail_d = f"M{tx} {y+h}l{-6 if tail == 'left' else 6} 12l12 -12" if tail else ""
    return (f'<path class="k thin fp" d="M{x+8} {y}h{w-16}a8 8 0 0 1 8 8v{h-16}a8 8 0 0 1 -8 8'
            f'h{-(w-16)}a8 8 0 0 1 -8 -8v{-(h-16)}a8 8 0 0 1 8 -8z"/>'
            + (f'<path class="k thin fp" d="{tail_d}"/><path class="fp" d="M{tx-4} {y+h-2}h12v4h-12z"/>' if tail else "")
            + f'<text class="{cls}" x="{x + w/2}" y="{y+22}" text-anchor="middle">{text}</text>')


def label(x, y, text, cls="t"):
    return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="middle">{text}</text>'


def arrow(x1, y1, x2, y2, cls="k"):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    l = 10
    p1 = (x2 - l * math.cos(a - 0.5), y2 - l * math.sin(a - 0.5))
    p2 = (x2 - l * math.cos(a + 0.5), y2 - l * math.sin(a + 0.5))
    return (f'<path class="{cls}" d="M{x1} {y1}L{x2} {y2}M{p1[0]:.1f} {p1[1]:.1f}L{x2} {y2}L{p2[0]:.1f} {p2[1]:.1f}"/>')


def clock(x, y, r):
    ticks = "".join(
        f'<path class="k thin" d="M{x} {y-r+5}v6" transform="rotate({a} {x} {y})"/>' for a in range(0, 360, 30))
    return (f'<circle class="k fw" cx="{x}" cy="{y}" r="{r}"/>{ticks}'
            f'<path class="k" d="M{x} {y}v{-r*0.6:.0f}M{x} {y}l{r*0.45:.0f} {r*0.2:.0f}"/>'
            f'<circle class="fk" cx="{x}" cy="{y}" r="3"/>')


def check(x, y, s=1.0, cls="ok"):
    return f'<path class="{cls}" d="M{x-8*s} {y}l{6*s} {6*s}l{11*s} {-13*s}"/>'


def cross(x, y, s=1.0, cls="no"):
    return f'<path class="{cls}" d="M{x-7*s} {y-7*s}l{14*s} {14*s}m0 {-14*s}l{-14*s} {14*s}"/>'


def heart(x, y, s=1.0, cls="fd"):
    return (f'<path class="{cls}" d="M{x} {y+9*s}c-14 -10 -14 -22 -6 -24c4 -1 6 2 6 4c0 -2 2 -5 6 -4'
            f'c8 2 8 14 -6 24z" transform="translate(0 0)"/>')


def star(x, y, r=10, cls="fd"):
    import math
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{x + rr*math.cos(a):.1f},{y + rr*math.sin(a):.1f}")
    return f'<polygon class="{cls}" points="{" ".join(pts)}"/>'


# 1. Your time is the product
svg("time", 520, 230, [
    person(110, 205, "customer", left=(-20, 32), right=(70, -12)),
    bill(195, 82),
    clock(265, 80, 46),
    label(265, 150, "Your time", "tb"),
    person(410, 205, "dancer", left=(-84, -22), right=(22, 30), mood="grin", do="beehive"),
    label(110, 225, "Customer", "ts"), label(410, 225, "You", "ts"),
])

# 2. Where the money goes
svg("money-flow", 640, 300, [
    person(70, 250, "customer", right=(55, -8)),
    bill(140, 172), arrow(162, 172, 222, 172),
    person(270, 250, "dancer", left=(-24, 20), right=(30, -6), mood="grin", do="curls"),
    label(70, 280, "Customer pays", "ts"), label(270, 280, "You", "ts"),
    arrow(310, 158, 420, 52), arrow(312, 168, 420, 125), arrow(312, 178, 420, 198), arrow(310, 188, 420, 268),
    # club
    '<path class="k fv" d="M436 54h40v-22l-20 -14l-20 14z"/>', label(540, 47, "House fee"),
    # staff
    '<circle class="s" cx="440" cy="118" r="6"/><circle class="s" cx="456" cy="114" r="6"/><circle class="s" cx="472" cy="118" r="6"/>'
    '<path class="s" d="M432 136q8 -10 16 0M448 132q8 -10 16 0M464 136q8 -10 16 0"/>', label(545, 128, "Tip-outs"),
    # tax jar
    '<path class="k fw" d="M440 186h30v6q6 4 6 12v22q0 6 -6 6h-30q-6 0 -6 -6v-22q0 -8 6 -12z"/>',
    '<text class="mt" x="455" y="218" text-anchor="middle">TAX</text>', label(552, 207, "Taxes, 25 to 30%"),
    # wallet
    '<rect class="k fm" x="434" y="254" width="42" height="28" rx="5"/><path class="k thin" d="M462 262h14v12h-14z"/>',
    label(548, 274, "Yours to keep"),
])

# 3. What customers are really buying
def eye(x, y):
    return (f'<path class="k fw" d="M{x-24} {y}q24 -22 48 0q-24 22 -48 0z"/>'
            f'<circle class="fd" cx="{x}" cy="{y}" r="7"/>')


def chat(x, y):
    return (f'<rect class="k thin fp" x="{x-26}" y="{y-20}" width="30" height="22" rx="6"/>'
            f'<rect class="k thin fv" x="{x-6}" y="{y-6}" width="30" height="22" rx="6"/>')


def party(x, y):
    return (f'<path class="k fw" d="M{x-14} {y+18}l14 -38l14 38z"/><circle class="fd" cx="{x}" cy="{y-22}" r="4"/>'
            + star(x - 26, y - 8, 6, "fs") + star(x + 26, y - 10, 5, "fd"))


body = [
    person(80, 262, "customer", mood="smile"),
    '<circle class="k thin fp" cx="118" cy="128" r="5"/><circle class="k thin fp" cx="138" cy="106" r="8"/>',
    '<rect class="k fp" x="160" y="14" width="470" height="236" rx="28"/>',
]
items = [
    (250, 70, eye(250, 70), "Your attention"),
    (395, 70, heart(395, 66, 1.4), "Comfort"),
    (540, 70, chat(540, 72), "Someone to relate to"),
    (322, 172, party(322, 176), "Fun"),
    (468, 172, '<circle class="k thin dash" cx="468" cy="172" r="24"/>' + star(468, 172, 13), "A fantasy, with limits"),
]
for x, y, pic, text in items:
    body.append(pic)
    body.append(label(x, y + 48, text, "ts"))
svg("what-they-buy", 640, 280, body)

# 4. Read the room
svg("customer-types", 720, 240, [
    person(60, 200, "customer", mood="worried"),
    '<path class="c thin" d="M83 62q4 6 0 10M38 70q-4 6 0 10"/>', label(60, 48, "?", "tb"),
    person(170, 200, "customer", left=(-24, -30), right=(24, -30), mood="grin"),
    '<path class="k fw" d="M160 74l10 -26l10 26z"/>', star(140, 60, 6, "fs"), star(202, 56, 5, "fd"),
    person(285, 200, "customer", right=(26, -32), mood="smile"),
    bubble(305, 30, 88, "Hi again!", tail="left", cls="ts"),
    person(440, 200, "customer", mood="flat"),
    bubble(410, 30, 90, "Discount?", tail="left", cls="ts"),
    person(560, 200, "customer", right=(46, 4), mood="flat"),
    '<path class="k thin dash" d="M612 116h22"/>',
    person(665, 200, "customer", left=(-22, 30), right=(26, 10), mood="dizzy", lean=8),
    '<path class="k thin" d="M690 110h10l-2 16h-6z"/>', label(700, 76, "hic", "ts"),
    label(60, 228, "First-timer", "ts"), label(170, 228, "Celebration", "ts"), label(285, 228, "Regular", "ts"),
    label(440, 228, "Negotiator", "ts"), label(560, 228, "Boundary pusher", "ts"), label(670, 228, "Too drunk", "ts"),
])

# 5. Your line
svg("boundary", 560, 250, [
    person(160, 225, "customer", mood="o"),
    '<path class="k thin dash" d="M280 40v190"/>', label(280, 246, "Your line", "ts"),
    person(400, 225, "dancer", left=(-58, -18), right=(22, 30), mood="flat", do="pigtails"),
    hand(342, 119),
    bubble(370, 20, 180, "Not something I do.", tail="left"),
    bubble(40, 40, 110, "Oh, OK.", tail="right", cls="ts"),
])

# 6. The slow push
panels = []
for i, (reach, title, mark) in enumerate([(4, "Song 1", "ok"), (24, "Song 2", "stop"), (46, "Song 3", "no")]):
    x0 = 10 + i * 220
    dash = " dash" if mark == "no" else ""
    panels.append(f'<rect class="k thin{dash}" x="{x0}" y="10" width="200" height="200" rx="10"/>')
    panels.append(label(x0 + 100, 34, title, "t"))
    panels.append(person(x0 + 55, 190, "customer", right=(reach + 20, 14), mood="smile"))
    panels.append(person(x0 + 150, 190, "dancer", left=(-26 if mark != "stop" else -40, 30 if mark != "stop" else -14),
                         mood="flat" if mark == "stop" else "smile", do="pony"))
    if mark == "ok":
        panels.append(check(x0 + 178, 50))
    elif mark == "stop":
        panels.append(hand(x0 + 110, 88))
        panels.append(label(x0 + 100, 228, "Stop it here", "tb"))
        panels.append(check(x0 + 178, 50))
    else:
        panels.append(cross(x0 + 178, 50))
        panels.append(label(x0 + 100, 228, "Not this far", "ts"))
svg("slow-push", 670, 240, panels)

# 7. The law is the same in VIP
svg("law", 520, 230, [
    '<path class="k fv" d="M330 20h170v190h-170z"/>',
    '<path class="d" d="M330 20q30 60 0 190M500 20q-30 60 0 190"/>',
    label(415, 120, "VIP", "tb"),
    '<path class="k" d="M170 40v150M120 190h100M100 70h140"/>',
    '<path class="k" d="M100 70l-28 60h56zM240 70l-28 60h56z"/>',
    '<path class="k fw" d="M72 130a28 12 0 0 0 56 0zM212 130a28 12 0 0 0 56 0z"/>',
    '<circle class="fk" cx="170" cy="40" r="6"/>',
    label(170, 222, "Same rules here", "ts"), label(415, 228, "and here", "ts"),
])

# 8. Walk out together
svg("walk-out", 640, 250, [
    '<path class="k fw" d="M560 30a18 18 0 1 0 14 30a14 14 0 1 1 -14 -30z"/>',
    star(480, 34, 6, "fk"), star(420, 56, 4, "fk"),
    '<path class="k" d="M40 230v-170q0 -12 14 -12h18"/><path class="k fw" d="M66 44h26l-6 12h-14z"/>',
    '<path class="k thin dash" d="M80 60l-30 150"/>',
    person(170, 230, "staff", right=(34, -4), mood="smile"),
    '<path class="s" d="M204 138h12"/><path class="k thin dash" d="M216 132l60 -16M216 144l60 12"/>',
    person(300, 230, "dancer", left=(-20, 30), right=(28, 24), mood="smile", do="mohawk"),
    person(380, 230, "dancer", left=(-28, 24), right=(22, 30), mood="grin", do="spacebuns"),
    '<path class="k fv" d="M470 220v-28q0 -10 10 -14l24 -14q8 -4 18 -4h42q10 0 16 8l18 22q10 2 10 14v16z"/>',
    '<circle class="k fp" cx="500" cy="222" r="12"/><circle class="k fp" cx="580" cy="222" r="12"/>',
    label(240, 248, "Security walks you out", "ts"), label(530, 248, "Your car", "ts"),
])

# 9. Buddy check
svg("buddy", 560, 240, [
    person(170, 215, "dancer", right=(30, -26), mood="grin", do="bow"),
    person(390, 215, "dancer", left=(-30, -26), mood="grin", do="braid"),
    bubble(36, 28, 120, "Start of shift", tail="right", cls="ts"),
    bubble(410, 28, 116, "End of shift", tail="left", cls="ts"),
    '<path class="k thin dash" d="M220 140q60 -40 120 0"/>',
    label(280, 236, "Check in with your buddy", "ts"),
])

# 10. Who's who
staff = [(70, "Manager"), (210, "House mom"), (350, "DJ"), (490, "Security"), (630, "Bartender")]
body = []
for x, name in staff:
    body.append(person(x, 200, "staff", right=(26, -10) if name != "DJ" else (22, 30), mood="smile"))
    body.append(label(x, 230, name, "ts"))
body += [
    '<rect class="k fp" x="92" y="90" width="22" height="28" rx="2"/><path class="k thin" d="M97 100h12M97 108h12"/>',
    heart(210, 140, 0.7, "fd"), '<path class="k thin" d="M236 102l14 -14"/><circle class="k thin" cx="252" cy="86" r="3"/>',
    '<path class="k" d="M336 82a14 14 0 0 1 28 0"/><rect class="fs" x="331" y="80" width="7" height="12" rx="2"/>'
    '<rect class="fs" x="362" y="80" width="7" height="12" rx="2"/>',
    '<path class="k thin" d="M390 60v18a5 5 0 1 1 -3 -5M390 60l10 -3v14a5 5 0 1 1 -3 -5"/>',
    star(490, 138, 7, "fk"), '<path class="k" d="M516 102h14"/><path class="k thin dash" d="M532 98l24 -8M532 106l24 8"/>',
    '<path class="k fw" d="M656 92h16l-3 22h-10z"/>',
]
svg("team", 700, 240, body)

# 11. What would you do?
svg("think", 480, 210, [
    person(150, 200, "dancer", left=(-22, 30), right=(14, -40), mood="flat", do="pencilbun"),
    '<circle class="k thin" cx="190" cy="80" r="4"/><circle class="k thin" cx="206" cy="64" r="6"/>',
    '<path class="k fp" d="M226 20h220a14 14 0 0 1 14 14v40a14 14 0 0 1 -14 14h-220a14 14 0 0 1 -14 -14v-40a14 14 0 0 1 14 -14z"/>',
    label(336, 61, "What would you do?", "tb"),
])

# 12. Baby stripper: start here. A new dancer with a name tag and a bag, and the three things.
steps = []
for i, text in enumerate(["Bring what you need", "Relax, and have your person", "Know what's going on"]):
    y = 26 + i * 68
    steps.append(f'<rect class="k fp" x="232" y="{y}" width="388" height="54" rx="12"/>'
                 f'<circle class="k fv" cx="262" cy="{y+27}" r="17"/>'
                 + label(262, y + 33, str(i + 1), "tb")
                 + f'<text class="t" x="292" y="{y+32}">{text}</text>')
svg("start-here", 640, 240, [
    person(100, 222, "dancer", left=(-26, -30), right=(36, 22), mood="grin", do="curls"),
    '<rect class="k thin fw" x="84" y="138" width="34" height="18" rx="3"/>',
    '<text class="mt" x="101" y="152" text-anchor="middle">NEW</text>',
    '<path class="k" d="M146 150c0 -16 26 -16 26 0"/>',
    '<rect class="k fm" x="132" y="150" width="54" height="40" rx="6"/>',
    '<path class="k thin" d="M140 166h38"/>',
    star(52, 70, 7, "fs"), star(180, 52, 6, "fd"),
    *steps,
])

# Main pages: the home page and the start pages for visitors and the curious.
svg("welcome", 560, 240, [
    person(110, 205, "customer", left=(-22, 30), right=(26, -34), mood="grin"),
    person(280, 205, "dancer", left=(-26, -34), right=(26, -34), mood="grin", do="poof"),
    person(450, 205, "staff", left=(-26, -34), right=(22, 30), mood="grin"),
    star(195, 60, 8, "fd"), star(365, 52, 7, "fs"), heart(280, 30, 0.9, "fd"),
    label(110, 232, "Customers", "ts"), label(280, 232, "Dancers", "ts"), label(450, 232, "Club staff", "ts"),
], ART)

checks = []
for i, text in enumerate(["ID", "Cash and a budget", "Ask the prices first"]):
    y = 70 + i * 50
    checks.append(f'<rect class="k thin fp" x="250" y="{y-16}" width="24" height="24" rx="4"/>' + check(262, y - 4))
    checks.append(f'<text class="t" x="288" y="{y+1}">{text}</text>')
svg("visit", 520, 240, [
    person(120, 215, "customer", left=(-22, 30), right=(100, -8), mood="smile"),
    hand(222, 119),
    '<rect class="k fw" x="228" y="24" width="270" height="176" rx="12"/>',
    label(363, 46, "Before you go", "tb"),
    *checks,
], ART)

svg("learn", 520, 240, [
    person(110, 215, "customer", left=(-22, 30), right=(70, -30), mood="o"),
    '<path class="k" d="M180 97l26 -12"/><circle class="k fp" cx="226" cy="70" r="24"/>',
    '<rect class="k fp" x="266" y="24" width="240" height="176" rx="12"/>',
    '<path class="k thin" d="M286 170h200"/>',
    '<rect class="k fv" x="300" y="120" width="28" height="50"/><rect class="k fm" x="346" y="90" width="28" height="80"/>'
    '<rect class="k fw" x="392" y="60" width="28" height="110"/><rect class="k fr" x="438" y="104" width="28" height="66"/>',
    label(386, 48, "Where the facts come from", "ts"),
    label(386, 194, "Every claim has a source", "ts"),
], ART)

print("Wrote", len(list(OUT.glob("*.svg"))) + len(list(ART.glob("*.svg"))), "pictures")
