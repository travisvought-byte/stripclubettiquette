"""Builds the new dancer training for each state from one template.

training/template.md holds what every state shares. Each file in
training/states/ holds one state's law module and the lines that depend on
its law. generate() writes:

- guides/dancer-training-<slug>.md for each state,
- guides/dancer-training.md, the state picker,
- the generated state sections of guides/laws-by-state.md, between the
  START and END markers below.

Edit the template or a state file, never the generated guides: the build
writes them again every time.

A state file starts with "key: value" lines (name, code, checked,
code_label, liquor), then sections that each start with a line "@@ slot".
A slot left out falls back to DEFAULTS. Links in a state file are written as
if the file were in guides/.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "training/template.md"
STATES = ROOT / "training/states"
GUIDES = ROOT / "guides"
LAWS = GUIDES / "laws-by-state.md"
START = "<!-- State sections below are generated from training/states. Edit them there. -->"
END = "<!-- End of generated state sections. -->"

DEFAULTS = {
    "liquor": "liquor license",
    "work": ("In most {{name}} clubs you work as an independent contractor. That means:\n\n"
             "- You pay to work (a house fee), and you keep what you earn after the club's share and tip-outs.\n"
             "- Nobody withholds taxes for you. Module 2 covers that.\n"
             "- You'll have great nights and dead nights. Plan your money around your average night, not your best one."),
    "money": "",
    "scenario1": ("Decline kindly and clearly: \"That's not something I do, but I'd love to keep you company.\" "
                  "It's a crime for you in {{name}} (Module 5), and the customer could be testing you or could be "
                  "law enforcement. If they keep pushing, end the session and tell security."),
    "scenario3": ("Stop the dance, step back and signal security. Don't let it slide. Grabbing someone without "
                  "consent can be a crime anywhere, and touching can break your club's or your city's rules "
                  "even when you allow it (Module 5)."),
    "quiz9": "If a manager says a VIP \"extra\" is fine tonight, who can be charged? **You, personally.**",
    "checklist": "",
    "ask": "",
    "help": "",
    "summary": "",
    "summary_sources": "",
}
REQUIRED = ["name", "code", "checked", "code_label", "taxes", "law", "law_check", "quiz1", "quiz2", "quiz6", "sources"]


def anchor(text):
    """The id Python-Markdown's toc extension gives a heading."""
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[-\s]+", "-", text).strip("-")


def slug(name):
    return anchor(name)


def parse(path):
    text = path.read_text(encoding="utf-8")
    head, *parts = re.split(r"^@@ (\w+)[ \t]*$", text, flags=re.M)
    data = {}
    for line in head.strip().splitlines():
        if line.strip() and not line.startswith("#"):
            key, _, value = line.partition(":")
            data[key.strip()] = value.strip()
    for key, body in zip(parts[0::2], parts[1::2]):
        data[key] = body.strip("\n")
    missing = [k for k in REQUIRED if not data.get(k)]
    if missing:
        raise SystemExit(f"{path.relative_to(ROOT)}: missing {', '.join(missing)}")
    data.setdefault("slug", slug(data["name"]))
    data.setdefault("anchor", anchor(data["name"]))
    for key, value in DEFAULTS.items():
        data.setdefault(key, value)
    return data


def fill(template, data):
    # A slot alone on its line, left empty, takes its line with it.
    lines = [ln for ln in template.split("\n")
             if not (re.fullmatch(r"\{\{(\w+)\}\}", ln) and not data.get(ln[2:-2]))]
    text = "\n".join(lines)
    for _ in range(3):  # slot values may hold {{name}} and the like
        text = re.sub(r"\{\{(\w+)\}\}", lambda m: data[m.group(1)], text)
    if "{{" in text:
        raise SystemExit(f"training: unfilled slot in {data['name']}")
    return re.sub(r"\n{3,}", "\n\n", text)


def states():
    return sorted((parse(p) for p in STATES.glob("*.md")), key=lambda d: d["name"])


def picker(all_states):
    items = "".join(f'<li><a href="dancer-training-{d["slug"]}.md">{d["name"]}</a></li>\n' for d in all_states)
    return f"""# New dancer training

A free training for dancers starting out: how the money works, what customers are really paying for, how to hold your boundaries, and what your state's law says. Pick your state.

<p class="tip">First night, or 18 to 20 and brand new? Start with <a href="baby-stripper.md">Baby stripper: start here</a>: three things to know, in about two minutes.</p>

<ul class="statelist">
{items}</ul>

Every version has the same seven modules, scenarios, quiz and first-week checklist. The law module, and every answer that depends on the law, is written for that state and links to its official sources.

There's a version for all 50 states and DC. Your city or county may add its own rules, so ask your club which local rules apply, and see [Laws by state](laws-by-state.md) for a short summary of each state.

Club owners: hand every new dancer the version for your state, and answer their [questions about your club](dancer-training-ohio.md#ask-your-club-before-your-first-shift) in writing.
"""


def laws_sections(all_states, laws_text):
    covered = set(re.findall(r"^## (.+)$", laws_text.split(START)[0], re.M))
    out = []
    for d in all_states:
        if not d["summary"] or d["name"] in covered:
            continue
        module = f"dancer-training-{d['slug']}.md#module-5-{d['anchor']}-law-in-plain-words"
        out.append(f"## {d['name']}\n\n{d['summary']}\n"
                   f"- **For dancers:** the [new dancer training for {d['name']}]({module}) explains these rules "
                   f"in plain words, with what they mean on a shift.\n")
        if d["summary_sources"]:
            out[-1] += f"\nSources: {d['summary_sources']}\n"
    return "\n".join(out)


def generate():
    """Write the generated guides. Returns [(code, name, slug)] for each state."""
    template = TEMPLATE.read_text(encoding="utf-8")
    all_states = states()
    for d in all_states:
        # The pocket booklet comes from print/pamphlet.py (run by print.yml on main). A new state gets
        # its link on the first build after its booklet exists.
        booklet = f"_build/static/print/dancer-training-{d['slug']}-booklet.pdf"
        d["print"] = (f"Prefer paper? [Print the pocket version](../{booklet}) (PDF): one sheet, printed "
                      "on both sides, then cut and folded into an 8-page booklet that fits a pocket."
                      if (ROOT / booklet).is_file() else "")
        (GUIDES / f"dancer-training-{d['slug']}.md").write_text(fill(template, d), encoding="utf-8")
    (GUIDES / "dancer-training.md").write_text(picker(all_states), encoding="utf-8")
    laws = LAWS.read_text(encoding="utf-8")
    if START in laws and END in laws:
        before, rest = laws.split(START, 1)
        _old, after = rest.split(END, 1)
        block = laws_sections(all_states, laws)
        laws = f"{before}{START}\n\n{block}\n{END}{after}" if block else f"{before}{START}\n{END}{after}"
        LAWS.write_text(re.sub(r"\n{3,}", "\n\n", laws), encoding="utf-8")
    return [(d["code"], d["name"], d["slug"]) for d in all_states]


if __name__ == "__main__":
    for code, name, s in generate():
        print(code, name, f"guides/dancer-training-{s}.md")
