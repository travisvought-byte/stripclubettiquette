"""Voices the new dancer training with ElevenLabs.

A workflow that holds the ElevenLabs key runs this on a fresh copy of the repo
after a site build, and the Copy training narration workflow
(.github/workflows/voices-copy.yml) brings the results back here. It reads each
state's training page from _site/, takes the text of modules 1 to 7 the way the
Listen button reads it, and makes one MP3 per module in
_build/static/assets/audio/. Files are named by a hash of the voice and the
text, so a module that reads the same in two states is voiced once and paid for
once. manifest.json records which page section uses which file, and when each
sentence starts, so the page can highlight along.

Before voicing anything it reads how many characters the ElevenLabs plan has
left and stops before it would go past them, keeping a reserve. Without
ELEVENLABS_API_KEY it does nothing.

    python3 _build/narrate.py            # voice what's missing, Ohio first
    python3 _build/narrate.py --plan     # show what it would voice; no API calls

Settings come from the environment: ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID
(optional; otherwise a warm premade voice), ELEVENLABS_MODEL (default
eleven_multilingual_v2), NARRATE_STATES (state slugs in order, comma separated;
default Ohio, then the biggest club markets, then the rest), NARRATE_RESERVE
(credits to leave unused; default 2000), NARRATE_MAX (most characters to voice
in one run; default no limit), NARRATE_MINUTES (start no new module after this
many minutes; default no limit) and NARRATE_AUDIO_DIR (where the clips and
manifest go; default _build/static/assets/audio).

Flash and Turbo models cost half a credit a character, so the budget for a run
is the credits left, less the reserve, divided by the model's rate.
"""
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
AUDIO = Path(os.environ.get("NARRATE_AUDIO_DIR") or ROOT / "_build/static/assets/audio")
MANIFEST = AUDIO / "manifest.json"
API = "https://api.elevenlabs.io/v1"
PRIORITY = ["ohio", "texas", "florida", "oregon", "michigan", "california", "illinois", "nevada",
            "arizona", "georgia", "colorado"]
VOICE_NAMES = ["Matilda", "Sarah", "Alice", "Jessica"]
FALLBACK_VOICE = "EXAVITQu4vr4xnSDxMaL"  # Sarah, an ElevenLabs premade voice
CHUNK = 4500

BLOCKS = {"h1", "h2", "h3", "h4", "h5", "p", "li", "dt", "dd", "figcaption", "td", "th", "caption", "blockquote"}
SKIP_TAGS = {"script", "style", "svg", "nav", "button", "select", "noscript", "details", "summary"}
SKIP_CLASSES = {"listen", "sr", "mark-done"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SENTENCE = re.compile(r"[^.!?]+(?:[.!?]+[\"'”’)]*|$)")


class Reader(HTMLParser):
    """Collects the readable text of each h2 section, using the same rules as
    the Listen button in site.js: skip hidden, decorative and closed content,
    and group text by the block it sits in."""

    def __init__(self):
        super().__init__()
        self.stack = []  # (tag, skip, block_id)
        self.next_id = 0
        self.section = None
        self.groups = []  # [section, block_id, text]

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        a = dict(attrs)
        classes = set((a.get("class") or "").split())
        parent_skip = self.stack[-1][1] if self.stack else False
        skip = (parent_skip or tag in SKIP_TAGS or bool(classes & SKIP_CLASSES)
                or "hidden" in a or a.get("aria-hidden") == "true")
        block = self.stack[-1][2] if self.stack else None
        if tag in BLOCKS:
            self.next_id += 1
            block = self.next_id
        if tag == "h2" and a.get("id"):
            self.section = a["id"]
        self.stack.append((tag, skip, block))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if not self.stack or self.stack[-1][1]:
            return
        block = self.stack[-1][2]
        if self.groups and self.groups[-1][1] == block and self.groups[-1][0] == self.section:
            self.groups[-1][2] += data
        else:
            self.groups.append([self.section, block, data])


def key(sentence):
    return re.sub(r"[^a-z0-9]", "", sentence.lower())[:32]


def sections(page):
    """Maps each module's section id to its list of blocks, each a list of sentences."""
    r = Reader()
    r.feed(page.read_text(encoding="utf-8"))
    out = {}
    for sec, _block, text in r.groups:
        if not sec or not sec.startswith("module-"):
            continue
        sents = [m.group(0).strip() for m in SENTENCE.finditer(text)]
        sents = [s for s in sents if re.search(r"[A-Za-z0-9]", s)]
        if sents:
            out.setdefault(sec, []).append(sents)
    return out


def script(blocks):
    """The text sent to the voice, and where each sentence starts in it."""
    text, starts, keys = "", [], []
    for b, sents in enumerate(blocks):
        if b:
            text += "\n\n"
        for i, s in enumerate(sents):
            if i:
                text += " "
            starts.append(len(text))
            keys.append(key(s))
            text += s if re.search(r"[.!?:][\"'”’)]*$", s) else s + "."
    return text, starts, keys


def chunks(text):
    parts, cur = [], ""
    for para in text.split("\n\n"):
        if cur and len(cur) + 2 + len(para) > CHUNK:
            parts.append(cur)
            cur = para
        else:
            cur = f"{cur}\n\n{para}" if cur else para
    if cur:
        parts.append(cur)
    return parts


def call(path, key_, body=None):
    """One API call, tried again after a short wait when ElevenLabs is busy or the network drops."""
    waits = [5, 20, 60]
    while True:
        req = urllib.request.Request(API + path, headers={"xi-api-key": key_, "Accept": "application/json"})
        if body is not None:
            req.data = json.dumps(body).encode()
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as err:
            if not waits or (err.code != 429 and err.code < 500):
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if not waits:
                raise
        time.sleep(waits.pop(0))


def pick_voice(key_, manifest):
    """The voice to use: ELEVENLABS_VOICE_ID if set, else the one already used,
    else a warm premade voice from the account's list."""
    if os.environ.get("ELEVENLABS_VOICE_ID"):
        return os.environ["ELEVENLABS_VOICE_ID"].strip(), "your chosen voice"
    if manifest.get("voice_id"):
        return manifest["voice_id"], manifest.get("voice") or "the earlier voice"
    try:
        voices = call("/voices", key_).get("voices", [])
    except urllib.error.HTTPError as err:
        print(f"Couldn't list voices ({err.code}); using Sarah, a premade voice.")
        return FALLBACK_VOICE, "Sarah"
    for name in VOICE_NAMES:
        for v in voices:
            if v.get("name", "").split(" ")[0] == name:
                return v["voice_id"], name
    if voices:
        return voices[0]["voice_id"], voices[0].get("name", "first voice").split(" ")[0]
    raise SystemExit("No ElevenLabs voices are available to this key.")


def quota(key_):
    """Characters the plan has left this period, or None if the key can't read it."""
    try:
        sub = call("/user/subscription", key_)
        return sub["character_limit"] - sub["character_count"]
    except (urllib.error.HTTPError, KeyError, TypeError) as err:
        print(f"Couldn't read the plan's character count ({getattr(err, 'code', err)}).")
        return None


def credits_per_char(model):
    """ElevenLabs bills Flash and Turbo models at half a credit a character, the others at one."""
    return 0.5 if ("turbo" in model or "flash" in model) else 1.0


def usable_model(key_, model):
    """The model asked for if the account can use it for speech, else eleven_multilingual_v2, with its credits per
    character as ElevenLabs lists it (credits_per_char when the list doesn't say)."""
    try:
        models = {m["model_id"]: m for m in call("/models", key_) if m.get("can_do_text_to_speech")}
    except (urllib.error.URLError, TimeoutError, ConnectionError, KeyError, TypeError):
        return model, credits_per_char(model)
    if models and model not in models and "eleven_multilingual_v2" in models:
        print(f"{model} is not available, so this run uses eleven_multilingual_v2.")
        model = "eleven_multilingual_v2"
    rate = (models.get(model, {}).get("model_rates") or {}).get("character_cost_multiplier")
    return model, float(rate) if isinstance(rate, (int, float)) and rate > 0 else credits_per_char(model)


def voice_text(text, key_, voice, model):
    """Returns MP3 bytes and the start time in seconds of every character."""
    audio, times, offset = b"", [], 0.0
    parts = chunks(text)
    for i, part in enumerate(parts):
        body = {"text": part, "model_id": model,
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}
        if i:
            body["previous_text"] = parts[i - 1][-500:]
        if i + 1 < len(parts):
            body["next_text"] = parts[i + 1][:500]
        res = call(f"/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_64", key_, body)
        audio += base64.b64decode(res["audio_base64"])
        al = res.get("alignment") or {}
        starts = al.get("character_start_times_seconds") or []
        ends = al.get("character_end_times_seconds") or [0]
        times += [offset + t for t in starts] + ([offset + ends[-1]] * (len(part) - len(starts)))
        times.append(offset + ends[-1])  # the "\n\n" between chunks
        times.append(offset + ends[-1])
        offset += ends[-1]
    return audio, times


def order(pages):
    wanted = [s.strip() for s in os.environ.get("NARRATE_STATES", "").split(",") if s.strip()]
    rank = wanted or PRIORITY
    slug = lambda p: p.name[len("dancer-training-"):-len(".html")]
    return sorted(pages, key=lambda p: (rank.index(slug(p)) if slug(p) in rank else len(rank), slug(p)))


def main():
    plan_only = "--plan" in sys.argv
    key_ = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key_ and not plan_only:
        print("No ELEVENLABS_API_KEY secret is set, so nothing was voiced.")
        return
    model = os.environ.get("ELEVENLABS_MODEL") or "eleven_multilingual_v2"
    reserve = int(os.environ.get("NARRATE_RESERVE") or 2000)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    manifest.setdefault("files", {})
    manifest.setdefault("pages", {})
    rate = credits_per_char(model)
    if plan_only:
        voice, voice_name = os.environ.get("ELEVENLABS_VOICE_ID") or manifest.get("voice_id") or "VOICE", "planned"
    else:
        voice, voice_name = pick_voice(key_, manifest)
        model, rate = usable_model(key_, model)

    # Work out every module's script first, so a run with nothing new makes no calls.
    pages = order(sorted(SITE.glob("dancer-training-*.html")))
    if not pages:
        raise SystemExit("No training pages in _site/. Run _build/build.py first.")
    work, pages_now, todo = {}, {}, []
    for page in pages:
        pages_now[page.name] = {}
        for sid, blocks in sections(page).items():
            text, starts, keys = script(blocks)
            h = hashlib.sha256(f"{voice}|{model}|{text}".encode()).hexdigest()[:20]
            pages_now[page.name][sid] = h
            if h in work:
                continue
            work[h] = (page.name, sid, text, starts, keys)
            if not (h in manifest["files"] and (AUDIO / f"{h}.mp3").exists()):
                todo.append(h)

    if plan_only:
        for name, secs in pages_now.items():
            print(f"{name}: {sum(len(work[h][2]) for h in secs.values())} characters across {len(secs)} modules")
        print(f"Unique modules: {len(work)}; still to voice: {len(todo)}, "
              f"{sum(len(work[h][2]) for h in todo)} characters.")
        return

    left = None
    cap = int(os.environ.get("NARRATE_MAX") or 0)
    if todo:
        credits = quota(key_)
        if credits is None:
            left = cap or 9000
        else:
            print(f"The plan has {credits:,} credits left this period; keeping {reserve:,} back.")
            left = max(int((credits - reserve) / rate), 0)
            if cap and cap < left:
                left = cap
        print(f"Voice: {voice_name} on {model} at {rate:g} credit a character. {len(todo)} modules to voice; "
              f"at most {left:,} characters this run.")
    else:
        print("Every module already has its narration.")

    made = spent = 0
    stopped = False
    minutes = float(os.environ.get("NARRATE_MINUTES") or 0)
    deadline = time.monotonic() + 60 * minutes if minutes > 0 else None
    for h in todo:
        name, sid, text, starts, keys = work[h]
        if deadline and time.monotonic() > deadline:
            print("Time is up for this run; the rest waits for the next one.")
            stopped = True
            break
        if len(text) > left:
            print(f"Stopping before {name} {sid} ({len(text)} characters) to stay inside the plan.")
            stopped = True
            break
        try:
            audio, times = voice_text(text, key_, voice, model)
        except urllib.error.HTTPError as err:
            print(f"ElevenLabs refused {name} {sid}: {err.code} {err.read()[:300]!r}")
            stopped = True
            break
        except (OSError, ValueError, KeyError) as err:
            # Keep what's already voiced: the manifest below still gets written.
            print(f"Stopped at {name} {sid}: {err!r}")
            stopped = True
            break
        AUDIO.mkdir(parents=True, exist_ok=True)
        (AUDIO / f"{h}.mp3").write_bytes(audio)
        manifest["files"][h] = {"chars": len(text), "keys": keys,
                                "starts": [round(times[min(s, len(times) - 1)], 2) for s in starts]}
        left -= len(text)
        spent += len(text)
        made += 1
        print(f"Voiced {name} {sid}: {len(text)} characters.")

    # Point each page section at its file where the file exists, and drop old files.
    manifest["pages"] = {}
    for name, secs in pages_now.items():
        have = {sid: h for sid, h in secs.items() if h in manifest["files"] and (AUDIO / f"{h}.mp3").exists()}
        if have:
            manifest["pages"][name] = have
    used = {h for secs in manifest["pages"].values() for h in secs.values()}
    for h in list(manifest["files"]):
        if h not in used:
            del manifest["files"][h]
            (AUDIO / f"{h}.mp3").unlink(missing_ok=True)
    if manifest["pages"]:
        manifest["voice"], manifest["voice_id"], manifest["model"] = voice_name, voice, model
    if manifest["pages"] or MANIFEST.exists():
        AUDIO.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(f"Voiced {made} modules ({spent} characters)." + (" More are left for the next run." if stopped else ""))


if __name__ == "__main__":
    main()
