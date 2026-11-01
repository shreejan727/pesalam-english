import os, json, time, random, asyncio, subprocess
import requests
from PIL import Image, ImageDraw, ImageFont

GEMINI_KEY = os.environ["GEMINI_API_KEY"]
IG_TOKEN = os.environ["IG_TOKEN"]
IG_ID = os.environ.get("IG_USER_ID") or "me"
CLOUD = os.environ.get("CLOUDINARY_CLOUD", "")
PRESET = os.environ.get("CLOUDINARY_PRESET", "")
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "")      # optional
TG_CHAT = os.environ.get("TG_CHAT_ID", "")          # optional
DRY_RUN = (os.environ.get("DRY_RUN") or "").lower() in ("1", "true", "yes")
POST_FORMAT = (os.environ.get("POST_FORMAT") or "auto").lower()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite"
VOICE_EN = os.environ.get("TTS_VOICE_EN", "en-IN-NeerjaExpressiveNeural")   # English parts (female)
VOICE_TA = os.environ.get("TTS_VOICE_TA", "ta-IN-ValluvarNeural")           # Tamil parts (male, for contrast)
VOICE_FALLBACKS = {"en": ["en-IN-NeerjaNeural", "en-US-AvaMultilingualNeural"],
                   "ta": ["ta-IN-PallaviNeural"]}
HANDLE = "@pesalam.english"

# ---- ebooks being sold (change names/descriptions with repo Variables, no code edit needed) ----
# Posts never show the book name or price. They say: comment a KEYWORD -> an automation
# (ManyChat etc.) sends the landing-page link in a DM. Keywords must match that automation.
EBOOKS = [
    {"name": "beginner",
     "keyword": (os.environ.get("EBOOK1_KEYWORD") or "START").upper(),
     "level": "beginner-friendly",
     "desc": os.environ.get("EBOOK1_DESC") or
     "A beginner-friendly spoken English guide for Tamil speakers: daily-use phrases, simple sentences, "
     "common mistakes and easy Tamil explanations."},
    {"name": "interview",
     "keyword": (os.environ.get("EBOOK2_KEYWORD") or "INTERVIEW").upper(),
     "level": "advanced, for job interviews",
     "desc": os.environ.get("EBOOK2_DESC") or
     "An advanced guide to speak confidently in English job interviews: strong answers, useful phrases, "
     "common mistakes to avoid and Tamil explanations."},
]
POST_TYPE = (os.environ.get("POST_TYPE") or "auto").lower()          # auto | promo | value
PROMO_EVERY = int(os.environ.get("PROMO_EVERY") or 3)                # every 3rd post is a sales post
IG_BASE = "https://graph.instagram.com/v23.0"
HISTORY_FILE = "used.json"

FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Bold.ttf"
FALLBACK_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

AREAS = [
    "daily conversation", "office and workplace", "job interview", "phone calls",
    "shopping and travel", "friends and small talk", "polite requests and replies",
    "restaurants and hotels", "college and studies", "asking for help and directions",
]
PALETTES = [
    ((20, 24, 60), (70, 30, 110)),
    ((12, 40, 70), (20, 100, 120)),
    ((50, 20, 40), (140, 50, 70)),
    ((18, 50, 40), (30, 110, 80)),
]
ORANGE, TEAL, PURPLE, RED, GREEN, GOLD = (255, 140, 40), (30, 190, 190), (150, 110, 255), (235, 70, 70), (50, 190, 110), (240, 180, 40)


# ================= helpers =================
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1800:])
        raise RuntimeError("command failed: " + cmd[0])
    return r


def media_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path])
    return float(r.stdout.strip())


def load_history():
    try:
        with open(HISTORY_FILE) as f:
            return json.load(f)
    except Exception:
        return []


def save_history(h):
    with open(HISTORY_FILE, "w") as f:
        json.dump(h[-400:], f, indent=1, ensure_ascii=False)


def notify(text):
    if not (TG_TOKEN and TG_CHAT):
        return
    try:
        requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                      data={"chat_id": TG_CHAT, "text": text[:3500]}, timeout=30)
    except Exception:
        pass


def get_font_path():
    path = "Poppins-Bold.ttf"
    if not os.path.exists(path):
        try:
            r = requests.get(FONT_URL, timeout=30)
            r.raise_for_status()
            open(path, "wb").write(r.content)
        except Exception as e:
            print("Font download failed, using fallback:", e)
            return FALLBACK_FONT
    return path


def discover_models():
    """Asks Google which text models THIS api key can use right now (names change over time,
    so we never hard-code backup names). Returns text 'flash' models, stable ones first, newest first."""
    import re
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                         params={"key": GEMINI_KEY, "pageSize": 200}, timeout=60)
        r.raise_for_status()
    except Exception as e:
        print("Could not list Gemini models:", e)
        return []
    skip = ("tts", "image", "live", "audio", "embedding", "robotics", "computer", "vision", "aqa", "veo", "imagen")
    found = []
    for m in r.json().get("models", []):
        if "generateContent" not in m.get("supportedGenerationMethods", []):
            continue
        name = m["name"].split("/")[-1]
        low = name.lower()
        if "flash" not in low or any(s in low for s in skip):
            continue
        ver = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
        found.append((("preview" in low or "exp" in low), -(float(ver.group(1)) if ver else 0), "lite" in low, name))
    found.sort()
    names = [f[-1] for f in found]
    print("Gemini models available to this key:", names[:8])
    return names


def gemini_json(prompt):
    """Calls Gemini. Temporary errors (503 overloaded, 429, 5xx) are retried with waiting.
    If the main model keeps failing or does not exist, it asks Google for the list of models that
    work for this key and tries those instead, so one busy/removed model cannot kill the run."""
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0},
    }
    last_err = None

    def try_model(model, attempts):
        nonlocal last_err
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(1, attempts + 1):
            try:
                r = requests.post(url, params={"key": GEMINI_KEY}, json=body, timeout=180)
                if r.status_code == 404:
                    last_err = RuntimeError(f"model {model} not found")
                    print(f"Gemini model {model} not found")
                    return None
                if r.status_code in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"HTTP {r.status_code} (temporary)")
                r.raise_for_status()
                data = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
                print(f"Gemini ok with model {model}")
                return data[0] if isinstance(data, list) else data
            except (RuntimeError, requests.exceptions.RequestException, KeyError, IndexError, ValueError) as e:
                last_err = e
                wait = 6 * attempt
                print(f"Gemini {model} attempt {attempt}/{attempts} failed: {e} | waiting {wait}s")
                time.sleep(wait)
        return None

    result = try_model(GEMINI_MODEL, 3)
    if result is not None:
        return result
    for model in discover_models():
        if model == GEMINI_MODEL:
            continue
        result = try_model(model, 2)
        if result is not None:
            return result
    raise RuntimeError(f"Gemini failed on all models: {last_err}")


INTRO = """You run an Instagram page "Pesalam English" that teaches spoken English to Tamil speakers (students, freshers, working people).
Style: friendly Tanglish (Tamil written in English letters mixed with English), like a friend talking. Never childish, never rude.
The English must be correct and natural. The Tanglish must be simple and easy to read."""


# ================= drawing =================
def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(draw, text, font_path, sizes, max_w, max_h, lh=1.25):
    for s in sizes:
        f = ImageFont.truetype(font_path, s)
        lines = wrap(draw, text, f, max_w)
        if len(lines) * int(s * lh) <= max_h:
            break
    return f, lines, int(s * lh)


def add_logo(img, y=120, size_px=150):
    """If a file named logo.png exists in the repo, put it (as a circle) at the top."""
    if not os.path.exists("logo.png"):
        return
    try:
        logo = Image.open("logo.png").convert("RGBA").resize((size_px, size_px))
        mask = Image.new("L", (size_px, size_px), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size_px - 1, size_px - 1], fill=255)
        img.paste(logo, ((img.width - size_px) // 2, y), mask)
    except Exception as e:
        print("logo.png skipped:", e)


def draw_frame(label, color, big, small, cta, palette, font_path, out,
               size=(1080, 1920), center=0.41, handle_y=None, extra="",
               bg_only=False, text_only=False):
    """bg_only = save only the gradient background (+logo).
    text_only = save only the text on a transparent layer (so it can be animated in).
    Neither = the full picture (used for carousel slides)."""
    w, h = size
    handle_y = handle_y or int(h * 0.755)
    top, bot = palette
    if text_only:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
    else:
        img = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(img)
        for y in range(h):
            t = y / h
            d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse([-250, -200, 450, 500], fill=color + (38,))
        od.ellipse([w - 430, h - 700, w + 270, h + 0], fill=color + (30,))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        if size[1] > 1500:          # reel only: logo at top
            add_logo(img)
        if bg_only:
            img.save(out)
            return
        d = ImageDraw.Draw(img)

    max_w = w - 220
    bf, blines, blh = fit(d, big, font_path, range(112, 50, -4), max_w, int(h * 0.34))
    sf = ef = None
    slines, elines, slh, elh = [], [], 0, 0
    if small:
        sf, slines, slh = fit(d, small, font_path, range(50, 28, -2), max_w, int(h * 0.14), 1.3)
    if extra:
        ef, elines, elh = fit(d, extra, font_path, range(42, 26, -2), max_w, int(h * 0.12), 1.3)
    cf = ImageFont.truetype(font_path, 40)
    lf = ImageFont.truetype(font_path, 44)

    pill_h, gap = 92, 60
    block = pill_h + gap + len(blines) * blh
    if slines:
        block += 50 + len(slines) * slh
    if elines:
        block += 40 + len(elines) * elh
    if cta:
        block += 70 + 60
    y = int(h * center - block / 2)

    lw = d.textlength(label, font=lf)
    x0 = (w - lw) / 2 - 44
    d.rounded_rectangle([x0, y, x0 + lw + 88, y + pill_h], radius=46, fill=color)
    d.text((w / 2, y + pill_h / 2), label, font=lf, fill="white", anchor="mm")
    y += pill_h + gap

    for line in blines:
        d.text((w / 2 + 3, y + 3), line, font=bf, fill=(0, 0, 0), anchor="mt")
        d.text((w / 2, y), line, font=bf, fill="white", anchor="mt")
        y += blh
    if slines:
        y += 50
        for line in slines:
            d.text((w / 2, y), line, font=sf, fill=(255, 226, 160), anchor="mt")
            y += slh
    if elines:
        y += 40
        for line in elines:
            d.text((w / 2, y), line, font=ef, fill=(215, 215, 235), anchor="mt")
            y += elh
    if cta:
        y += 70
        d.text((w / 2, y), cta, font=cf, fill=color, anchor="mt")

    hf = ImageFont.truetype(font_path, 38)
    d.text((w / 2, handle_y), HANDLE, font=hf, fill=(225, 220, 240), anchor="mm")
    if out.lower().endswith((".jpg", ".jpeg")):
        img.save(out, quality=93)
    else:
        img.save(out)


# ================= REEL =================
def reel_content(history):
    kind = random.choice(["phrase", "mistake"])
    area = random.choice(AREAS)
    recent = "\n".join("- " + x for x in history[-100:])
    if kind == "phrase":
        fields = ('- "phrase": a natural English phrase or sentence people really use (max 8 words)\n'
                  '- "meaning": its meaning in Tanglish (max 12 words)\n'
                  '- "meaning_ta": the same meaning written in TAMIL SCRIPT, spoken-style Tamil (max 14 words), for a Tamil voice to read\n')
        need = ["phrase", "meaning", "meaning_ta"]
    else:
        fields = ('- "wrong": a REAL common mistake Tamil speakers make in English (max 8 words)\n'
                  '- "right": the correct version (max 8 words)\n'
                  '- "reason": why, in Tanglish (max 14 words)\n'
                  '- "reason_ta": the same reason written in TAMIL SCRIPT, spoken-style Tamil (max 16 words), for a Tamil voice to read\n')
        need = ["wrong", "right", "reason", "reason_ta"]
    prompt = f"""{INTRO}
Make ONE Instagram Reel lesson. Topic area: {area}.
Do NOT repeat or closely resemble these earlier items:
{recent}

Return ONLY JSON with keys:
- "hook": a scroll-stopping opening line in Tanglish that makes people curious to keep watching (max 9 words, e.g. "Interview-la idha sollunga, impress aagiduvanga!" or "Indha mistake neenga pannureengala?")
{fields}- "example": one natural example sentence using it (max 14 words)
- "hook_ta": the same hook written in TAMIL SCRIPT, spoken-style Tamil (max 12 words), for a Tamil voice to read
- "example_meaning": Tanglish meaning of the example (max 16 words)
- "example_meaning_ta": the same meaning written in TAMIL SCRIPT, spoken-style Tamil (max 18 words), for a Tamil voice to read
- "caption": Tanglish caption: a hook line, 2-3 short lines recapping the lesson, a line asking people to save and share, and one easy question to comment. No hashtags in it.
- "hashtags": array of 5 relevant hashtags starting with #"""
    data = gemini_json(prompt)
    for k in need + ["hook", "hook_ta", "example", "example_meaning", "example_meaning_ta", "caption", "hashtags"]:
        if not data.get(k):
            raise RuntimeError(f"Gemini response missing '{k}': {data}")
    key = data["phrase"] if kind == "phrase" else data["right"]
    return kind, data, key


def cta_voice(seg, kw):
    """Spoken call-to-action on the last slide: Tamil voice, then the keyword in English, then Tamil again."""
    return [(seg, "முழு கைடு வேணும்னா, கமெண்ட்ல இந்த வார்த்தையை டைப் பண்ணுங்க", "ta"),
            (seg, kw, "en"),
            (seg, "லிங்க் உங்க DM-ல வந்துடும்!", "ta")]


def current_keyword(history):
    """Keyword of the guide that the next sales post will talk about."""
    return EBOOKS[(len(history) // PROMO_EVERY) % len(EBOOKS)]["keyword"]


def is_promo(history):
    if POST_TYPE == "promo":
        return True
    if POST_TYPE == "value":
        return False
    return len(history) % PROMO_EVERY == PROMO_EVERY - 1


def promo_content(history):
    eb = EBOOKS[(len(history) // PROMO_EVERY) % len(EBOOKS)]
    prompt = f"""{INTRO}
You are making a helpful, friendly Instagram post that quietly introduces a complete guide ({eb['level']}) to the audience.
About the guide: {eb['desc']}
IMPORTANT STYLE RULES: It must NOT feel like an advertisement. Sound like a friend sharing something useful.
Never use the words: buy, sale, price, offer, discount, order, purchase, ebook, book, PDF, download, pay, paid, free.
Never mention any name of the guide or any price. Do not invent facts, guarantees, testimonials, page counts or numbers. Do not promise jobs or results. Use only the "About the guide" line plus general benefits.

Return ONLY JSON with keys:
- "hook": scroll-stopping Tanglish line about the audience's problem (max 9 words)
- "hook_ta": the same hook in TAMIL SCRIPT, spoken-style Tamil (max 12 words), for a Tamil voice to read
- "pain": the problem the viewer has, in Tanglish (max 12 words)
- "pain_ta": the same in TAMIL SCRIPT (max 14 words)
- "tagline": one short Tanglish line saying what the full guide helps them do (max 10 words)
- "tagline_ta": the same in TAMIL SCRIPT (max 14 words)
- "benefits": array of exactly 3 short Tanglish benefits (max 7 words each)
- "benefits_ta": all 3 benefits in ONE TAMIL SCRIPT sentence (max 24 words)
- "caption": Tanglish caption: a hook line, 3 short helpful lines, and one easy question to comment. Do NOT include any call-to-action, link, keyword or hashtag line (it is added separately).
- "hashtags": array of 5 relevant hashtags starting with #"""
    data = gemini_json(prompt)
    for k in ("hook", "hook_ta", "pain", "pain_ta", "tagline", "tagline_ta", "benefits", "benefits_ta",
              "caption", "hashtags"):
        if not data.get(k):
            raise RuntimeError(f"Gemini promo response missing '{k}': {data}")
    if len(data["benefits"]) < 3:
        raise RuntimeError(f"Promo needs 3 benefits: {data}")
    return data, eb, "PROMO: " + eb["name"]


def promo_reel_frames(d, eb):
    kw = eb["keyword"]
    b = d["benefits"][:3]
    frames = [("HEY!", GOLD, d["hook"], "", ""),
              ("PROBLEM", RED, d["pain"], "", ""),
              ("THE FIX", GREEN, d["tagline"], "", ""),
              ("INSIDE", PURPLE, " • ".join(b), "", ""),
              ("FULL GUIDE", ORANGE, f'Comment "{kw}"', "Link ungalukku DM-la varum", "")]
    voice = [(0, d["hook_ta"], "ta"), (1, d["pain_ta"], "ta"),
             (2, d["tagline_ta"], "ta"), (3, d["benefits_ta"], "ta")] + cta_voice(4, kw)
    return frames, voice


def build_caption(data, promo, kw):
    cap = data["caption"].strip()
    if promo:
        cap += f'\n\nFull guide venum-na ippo comment pannunga: "{kw}" \U0001F447\nLink ungalukku DM-la varum \U0001F4E9'
    else:
        cap += f'\n\nInnum detail-a full guide venum-na comment pannunga: "{kw}" \U0001F447\nLink DM-la varum \U0001F4E9'
    return cap + "\n\n" + " ".join(data["hashtags"])


def reel_frames(kind, d, kw):
    """Structure: HOOK -> lesson -> EXAMPLE -> comment-keyword outro.
    Returns (frames, voice_items) where voice_items = [(frame_index, text_to_speak, lang)]."""
    hook = (d["hook"], GOLD)
    outro = ("FULL GUIDE", GOLD, f'Comment "{kw}"',
             "Full guide link DM-la varum", "")
    hook_frame = ("ENGLISH TIP", hook[1], hook[0], "Full-a paarunga", "")
    if kind == "phrase":
        frames = [hook_frame,
                  ("DAILY PHRASE", ORANGE, d["phrase"], "", ""),
                  ("TAMIL-LA", TEAL, d["meaning"], "", ""),
                  ("EXAMPLE", PURPLE, d["example"], d["example_meaning"], ""),
                  outro]
        voice = [(0, d["hook_ta"], "ta"),
                 (1, d["phrase"], "en"),
                 (2, d["meaning_ta"], "ta"),
                 (3, d["example"], "en"), (3, d["example_meaning_ta"], "ta")] + cta_voice(4, kw)
    else:
        frames = [hook_frame,
                  ("WRONG", RED, d["wrong"], "", ""),
                  ("RIGHT", GREEN, d["right"], d["reason"], ""),
                  ("EXAMPLE", PURPLE, d["example"], d["example_meaning"], ""),
                  outro]
        voice = [(0, d["hook_ta"], "ta"),
                 (1, d["wrong"], "en"), (1, "இது தப்பு!", "ta"),
                 (2, "சரியா இப்படி சொல்லணும்", "ta"), (2, d["right"], "en"), (2, d["reason_ta"], "ta"),
                 (3, d["example"], "en"), (3, d["example_meaning_ta"], "ta")] + cta_voice(4, kw)
    return frames, voice


def tts(text, out, lang="en"):
    """lang = 'en' (English voice) or 'ta' (Tamil voice, text must be in Tamil script)."""
    main_voice = VOICE_EN if lang == "en" else VOICE_TA
    rate = "-8%" if lang == "en" else "+0%"
    voices = [main_voice] + VOICE_FALLBACKS.get(lang, [])
    try:
        import edge_tts
        for v in voices:
            for attempt in range(2):
                try:
                    async def go():
                        await edge_tts.Communicate(text, v, rate=rate).save(out)
                    asyncio.run(go())
                    if os.path.getsize(out) < 2000:
                        raise RuntimeError("empty audio")
                    print(f"TTS ok [{lang}] voice={v}")
                    return out
                except Exception as e:
                    print(f"edge-tts failed voice={v} try={attempt + 1}: {e}")
                    time.sleep(2)
    except ImportError as e:
        print("edge-tts not installed:", e)
    print(f"All edge-tts voices failed for [{lang}], using robotic gTTS fallback")
    from gtts import gTTS
    if lang == "ta":
        gTTS(text, lang="ta").save(out)
    else:
        gTTS(text, lang="en", tld="co.in").save(out)
    return out


def make_pad(dur, out="pad.wav"):
    chords = [[130.81, 164.81, 196.00, 246.94], [110.00, 130.81, 164.81, 196.00],
              [174.61, 220.00, 261.63, 329.63], [146.83, 185.00, 220.00, 277.18]]
    notes = random.choice(chords)
    freqs = notes + [n + 1.5 for n in notes]
    cmd = ["ffmpeg", "-y"]
    for f in freqs:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency={f}:duration={dur:.2f}:sample_rate=44100"]
    ins = "".join(f"[{i}:a]" for i in range(len(freqs)))
    fc = (f"{ins}amix=inputs={len(freqs)}:normalize=0,volume=1.2,tremolo=f=0.3:d=0.35,lowpass=f=1200,"
          f"aecho=0.8:0.8:60|120:0.3|0.2,afade=t=in:st=0:d=1.2,afade=t=out:st={max(dur - 1.5, 0):.2f}:d=1.5,"
          "aformat=channel_layouts=stereo[a]")
    run(cmd + ["-filter_complex", fc, "-map", "[a]", "-t", f"{dur:.2f}", out])
    return out


def make_whoosh(out="whoosh.wav"):
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.5:c=pink:r=44100:a=0.6",
         "-af", "highpass=f=400,lowpass=f=3500,afade=t=in:st=0:d=0.2,afade=t=out:st=0.2:d=0.3,"
                "aformat=channel_layouts=stereo", out])
    return out


def base_len(label):
    return {"ENGLISH TIP": 2.8, "HEY!": 2.8,                      # hooks
            "FULL GUIDE": 4.0,                                        # last slide (comment keyword)
            "EXAMPLE": 4.2, "INSIDE": 4.2}.get(label, 3.0)


def build_reel(frames, voice_items, out="reel.mp4"):
    palette = random.choice(PALETTES)
    font_path = get_font_path()
    n_seg = len(frames)
    GAP = 0.35   # pause between two voices in the same slide
    voices = {}  # slide index -> list of (audio path, duration)
    for i, (seg, text, lang) in enumerate(voice_items):
        p = tts(text, f"v{i}.mp3", lang)
        voices.setdefault(seg, []).append((p, media_duration(p)))

    seg_lens = []
    for i, fr in enumerate(frames):
        base = base_len(fr[0])
        if i in voices:
            need = 0.5 + sum(dur for _, dur in voices[i]) + GAP * (len(voices[i]) - 1) + 1.0
            seg_lens.append(max(base, need))
        else:
            seg_lens.append(base)
    total = sum(seg_lens)

    seg_starts = [sum(seg_lens[:i]) for i in range(n_seg)]
    # thin progress line at the top that slowly fills across the whole reel
    Image.new("RGBA", (1080, 12), (255, 255, 255, 200)).save("bar.png")

    segs = []
    for i, (label, color, big, small, cta) in enumerate(frames):
        # background and text are separate layers so the text can pop in with animation
        draw_frame(label, color, big, small, cta, palette, font_path, f"bg{i}.png", bg_only=True)
        draw_frame(label, color, big, small, cta, palette, font_path, f"tx{i}.png", text_only=True)
        L = seg_lens[i]
        n = int(L * 30)
        fcx = (
            f"[0:v]scale=1188:2112,zoompan=z='1+0.0006*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={n}:s=1080x1920:fps=30,format=yuv420p[bg];"
            f"[1:v]format=rgba,fade=t=in:st=0.1:d=0.4:alpha=1[tx];"
            f"[bg][tx]overlay=x=0:y='70*pow(1-min(t/0.5,1),2)':format=auto:shortest=1[o];"
            f"[o][2:v]overlay=x='-1080+1080*({seg_starts[i]:.3f}+t)/{total:.3f}':y=40:shortest=1,"
            f"fade=t=in:st=0:d=0.2"
        )
        if i == n_seg - 1:
            fcx += f",fade=t=out:st={L - 0.5:.2f}:d=0.5"
        fcx += ",format=yuv420p[v]"
        run(["ffmpeg", "-y",
             "-i", f"bg{i}.png",
             "-loop", "1", "-framerate", "30", "-t", f"{L:.2f}", "-i", f"tx{i}.png",
             "-loop", "1", "-framerate", "30", "-t", f"{L:.2f}", "-i", "bar.png",
             "-filter_complex", fcx, "-map", "[v]", "-t", f"{L:.2f}", "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", f"seg{i}.mp4"])
        segs.append(f"seg{i}.mp4")
    with open("list.txt", "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "concat.mp4"])

    pad = make_pad(total + 0.5)
    whoosh = make_whoosh()
    inputs = ["-i", "concat.mp4", "-i", pad]
    parts, labels = [], []
    n = 0
    for seg, lst in voices.items():
        t = seg_starts[seg] + 0.5
        for p, dur in lst:
            inputs += ["-i", p]
            parts.append(f"[{n + 2}:a]adelay={int(t * 1000)}:all=1[v{n}]")
            labels.append(f"[v{n}]")
            t += dur + GAP
            n += 1
    # soft whoosh sound at every slide change
    sfx = []
    for i in range(n_seg):
        inputs += ["-i", whoosh]
        parts.append(f"[{n + 2 + i}:a]adelay={int(seg_starts[i] * 1000)}:all=1,volume=0.45[s{i}]")
        sfx.append(f"[s{i}]")
    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0[voice];"
    fc += f"{''.join(sfx)}amix=inputs={len(sfx)}:normalize=0[sfx];"
    fc += "[1:a]volume=0.15[pad];[voice][sfx][pad]amix=inputs=3:duration=longest:normalize=0[a]"
    run(["ffmpeg", "-y"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
         "-t", f"{total:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
         "-movflags", "+faststart", out])
    print(f"Reel: {total:.1f}s, {os.path.getsize(out) // 1024} KB")
    return out


# ================= CAROUSEL =================
def carousel_content(history):
    area = random.choice(AREAS)
    recent = "\n".join("- " + x for x in history[-100:])
    prompt = f"""{INTRO}
Make ONE Instagram swipe carousel: 5 useful phrases for this topic area: {area}.
Do NOT repeat or closely resemble these earlier items:
{recent}

Return ONLY JSON with keys:
- "title": cover title, max 8 words (example: "5 phrases for office meetings")
- "items": array of exactly 5 objects, each with "phrase" (natural English, max 8 words), "meaning" (Tanglish, max 12 words), "example" (English sentence using it, max 14 words)
- "caption": Tanglish caption: a hook line, 2 short lines about what they will learn, a line asking people to save and share, and one easy question to comment. No hashtags in it.
- "hashtags": array of 5 relevant hashtags starting with #"""
    data = gemini_json(prompt)
    items = data.get("items") or []
    if len(items) < 3 or not data.get("title") or not data.get("caption") or not data.get("hashtags"):
        raise RuntimeError(f"Gemini carousel response incomplete: {data}")
    for it in items:
        for k in ("phrase", "meaning", "example"):
            if not it.get(k):
                raise RuntimeError(f"Carousel item missing '{k}': {it}")
    return data, data["title"]


def build_carousel(data, kw):
    palette = random.choice(PALETTES)
    font_path = get_font_path()
    size, kw_draw = (1080, 1350), dict(center=0.47, handle_y=1270)
    items = data["items"][:5]
    colors = [ORANGE, TEAL, PURPLE, GREEN, GOLD]
    paths = []
    draw_frame("SWIPE >>", ORANGE, data["title"], "Save pannikonga, apram use pannalam", "",
               palette, font_path, "slide0.jpg", size=size, **kw_draw)
    paths.append("slide0.jpg")
    for i, it in enumerate(items, 1):
        p = f"slide{i}.jpg"
        draw_frame(f"PHRASE {i}/{len(items)}", colors[(i - 1) % len(colors)], it["phrase"], it["meaning"], "",
                   palette, font_path, p, size=size, extra="Eg: " + it["example"], **kw_draw)
        paths.append(p)
    p = f"slide{len(items) + 1}.jpg"
    draw_frame("FULL GUIDE", GREEN, f'Comment "{kw}"',
               "Full guide link DM-la varum", "", palette, font_path, p, size=size, **kw_draw)
    paths.append(p)
    return paths


def build_promo_carousel(d, eb):
    palette = random.choice(PALETTES)
    font_path = get_font_path()
    size, kw = (1080, 1350), dict(center=0.47, handle_y=1270)
    benefits = d["benefits"][:3]
    paths = []

    def slide(label, color, big, small=""):
        p = f"slide{len(paths)}.jpg"
        draw_frame(label, color, big, small, "", palette, font_path, p, size=size, **kw)
        paths.append(p)

    slide("READ THIS", GOLD, d["hook"], d["pain"])
    slide("THE FIX", GREEN, d["tagline"])
    for i, b in enumerate(benefits, 1):
        slide(f"POINT {i}/{len(benefits)}", [ORANGE, TEAL, PURPLE][i - 1], b)
    slide("FULL GUIDE", ORANGE, f'Comment "{eb["keyword"]}"', "Link ungalukku DM-la varum")
    return paths


# ================= hosting + Instagram =================
def host_file(path, kind):
    """kind = 'video' or 'image'. Returns a public URL."""
    if CLOUD and PRESET:
        with open(path, "rb") as f:
            r = requests.post(f"https://api.cloudinary.com/v1_1/{CLOUD}/{kind}/upload",
                              data={"upload_preset": PRESET}, files={"file": f}, timeout=300)
        print("Cloudinary:", r.status_code, r.text[:200])
        r.raise_for_status()
        return r.json()["secure_url"]
    print("Cloudinary not configured, trying catbox.moe")
    with open(path, "rb") as f:
        r = requests.post("https://catbox.moe/user/api.php", data={"reqtype": "fileupload"},
                          files={"fileToUpload": f}, timeout=300)
    print("Catbox:", r.status_code, r.text[:200])
    r.raise_for_status()
    return r.text.strip()


def ig_headers():
    return {"Authorization": f"Bearer {IG_TOKEN}"}


def ig_create(data):
    data = dict(data, access_token=IG_TOKEN)
    r = requests.post(f"{IG_BASE}/{IG_ID}/media", headers=ig_headers(), data=data, timeout=90)
    print("IG create:", r.status_code, r.text[:300])
    r.raise_for_status()
    return r.json()["id"]


def ig_wait(container_id, tries=36, delay=10):
    for _ in range(tries):
        time.sleep(delay)
        s = requests.get(f"{IG_BASE}/{container_id}", headers=ig_headers(),
                         params={"fields": "status_code,status", "access_token": IG_TOKEN}, timeout=60).json()
        print("IG status:", s)
        code = s.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {s}")
    raise RuntimeError("Instagram processing timed out")


def ig_publish(container_id):
    p = requests.post(f"{IG_BASE}/{IG_ID}/media_publish", headers=ig_headers(),
                      data={"creation_id": container_id, "access_token": IG_TOKEN}, timeout=90)
    print("IG publish:", p.status_code, p.text[:300])
    p.raise_for_status()
    return p.json().get("id")


def post_reel(video_path, caption):
    url = host_file(video_path, "video")
    cid = ig_create({"media_type": "REELS", "video_url": url, "caption": caption, "share_to_feed": "true"})
    ig_wait(cid)
    return ig_publish(cid)


def post_carousel(image_paths, caption):
    children = []
    for p in image_paths:
        url = host_file(p, "image")
        cid = ig_create({"image_url": url, "is_carousel_item": "true"})
        ig_wait(cid, tries=12, delay=5)
        children.append(cid)
    parent = ig_create({"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption})
    ig_wait(parent)
    return ig_publish(parent)


# ================= main =================
def pick_format():
    if POST_FORMAT in ("reel", "carousel"):
        return POST_FORMAT
    import datetime
    ist = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    return "reel" if ist.hour < 16 else "carousel"


def main():
    history = load_history()
    fmt = pick_format()
    print("Format:", fmt, "| dry run:", DRY_RUN)

    promo = is_promo(history)
    kw = current_keyword(history)
    print("Post type:", "guide post (comment keyword)" if promo else "value (free tip)", "| keyword:", kw)

    if promo:
        data, eb, key = promo_content(history)
        kw = eb["keyword"]
        if fmt == "reel":
            frames, voice_items = promo_reel_frames(data, eb)
            media = build_reel(frames, voice_items)
        else:
            media = build_promo_carousel(data, eb)
    elif fmt == "reel":
        kind, data, key = reel_content(history)
        frames, voice_items = reel_frames(kind, data, kw)
        media = build_reel(frames, voice_items)
    else:
        data, key = carousel_content(history)
        media = build_carousel(data, kw)
    print("Item:", key)
    caption = build_caption(data, promo, kw)

    if DRY_RUN:
        print("DRY RUN: files created, nothing published. Download them from the run's Artifacts.")
        print("Caption preview:\n" + caption)
        return

    media_id = post_reel(media, caption) if fmt == "reel" else post_carousel(media, caption)
    history.append(key)
    save_history(history)
    notify(f"Posted {fmt} to Instagram: {key} (id {media_id})")
    print("Posted successfully")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        notify(f"Instagram auto-post FAILED: {str(e)[:300]}")
        raise
