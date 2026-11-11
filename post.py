import os, json, time, random, asyncio, subprocess, math, re, array, datetime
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
HANDLE = "@pesalam.english"
IG_BASE = "https://graph.instagram.com/v23.0"
HISTORY_FILE = "used.json"

# ---- voices (two different people, so the story sounds real) ----
VOICES = {"A": os.environ.get("TTS_VOICE_MALE") or "en-IN-PrabhatNeural",
          "B": os.environ.get("TTS_VOICE_FEMALE") or "en-IN-NeerjaExpressiveNeural"}
VOICE_FALLBACKS = {"A": ["en-US-GuyNeural", "en-GB-RyanNeural"],
                   "B": ["en-IN-NeerjaNeural", "en-US-AvaMultilingualNeural"]}

# ---- delivery: a real person changes speed and pitch on every sentence ----
# edge-tts accepts rate as "+N%" and pitch as "+NHz" ONLY (anything else raises
# ValueError, which would silently drop us to the robotic gTTS fallback).
PROSODY = {"A": dict(rate=["-2%", "+0%", "+2%", "+4%"], pitch=["+0Hz", "+1Hz", "+2Hz"]),
           "B": dict(rate=["-1%", "+1%", "+3%", "+5%"], pitch=["+1Hz", "+2Hz", "+4Hz"])}
# tone of each kind of line: hook = bright and quick, phrase card = slow and
# clear so learners can repeat it, call-to-action = warm and unhurried
KIND_RATE = {"hook": "+6%", "phrase": "-12%", "cta": "-4%"}
KIND_PITCH = {"hook": "+4Hz", "phrase": "+0Hz", "cta": "+2Hz"}

# ---- guide posts: no book name, no price. People comment a KEYWORD and an automation DMs the link ----
EBOOKS = [
    {"name": "beginner",
     "keyword": (os.environ.get("EBOOK1_KEYWORD") or "START").upper(),
     "level": "beginner-friendly",
     "desc": os.environ.get("EBOOK1_DESC") or
     "A beginner-friendly spoken English guide for Tamil speakers: daily-use phrases, simple sentences, "
     "common mistakes and easy explanations."},
    {"name": "interview",
     "keyword": (os.environ.get("EBOOK2_KEYWORD") or "INTERVIEW").upper(),
     "level": "advanced, for job interviews",
     "desc": os.environ.get("EBOOK2_DESC") or
     "An advanced guide to speak confidently in English job interviews: strong answers, useful phrases "
     "and common mistakes to avoid."},
]
POST_TYPE = (os.environ.get("POST_TYPE") or "auto").lower()          # auto | promo | value
PROMO_EVERY = int(os.environ.get("PROMO_EVERY") or 3)                # every 3rd post is a guide post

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

# the two story characters
CHARS = {
    "A": dict(name="RAVI", color=(70, 140, 245), shirt=(60, 120, 230), hair=(30, 24, 28),
              skin=(222, 170, 122), female=False, x=290),
    "B": dict(name="PRIYA", color=(240, 105, 150), shirt=(232, 92, 138), hair=(38, 24, 28),
              skin=(236, 188, 148), female=True, x=790),
}
W, H, FPS = 1080, 1920, 24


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


# ================= Gemini =================
def discover_models():
    """Asks Google which text models THIS api key can use right now (names change over time)."""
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
    """Retries temporary errors (503/429/5xx); if the main model keeps failing or is gone,
    tries the models that work for this key."""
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
Write ONLY in very simple, clear, natural English: short sentences and everyday words, the way a friendly teacher would speak slowly. Never use Tamil or Tanglish. Never childish, never rude.
The English must be correct and natural.
The characters are real friends talking, not actors reading a script: use everyday contractions (I'm, I've, don't, it's, that's, we're) and a natural reaction word where it truly fits (Oh, Nice, Hmm, Really, Aha). Never write formal, textbook or word-by-word translation English. The words must be easy to say out loud."""


def is_promo(history):
    if POST_TYPE == "promo":
        return True
    if POST_TYPE == "value":
        return False
    return len(history) % PROMO_EVERY == PROMO_EVERY - 1


def current_eb(history):
    return EBOOKS[(len(history) // PROMO_EVERY) % len(EBOOKS)]


def clean_dialogue(data):
    dlg = []
    for x in data.get("dialogue") or []:
        sp = str(x.get("speaker", "")).strip().upper()[:1]
        tx = str(x.get("text", "")).strip()
        if sp in ("A", "B") and tx:
            dlg.append({"speaker": sp, "text": tx})
    return dlg


def value_story_content(history):
    area = random.choice(AREAS)
    style = random.choice([
        "a useful natural phrase that people really use",
        "a common mistake that Tamil speakers make, which the friend politely corrects with the right sentence",
    ])
    recent = "\n".join("- " + x for x in history[-100:])
    prompt = f"""{INTRO}
Make ONE short story-style Instagram Reel lesson told as a conversation between two friends:
A = Ravi (a young man), B = Priya (a young woman).
Topic area: {area}. Teaching focus: {style}.
Do NOT repeat or closely resemble these earlier lessons:
{recent}

Return ONLY JSON with keys:
- "hook": a curious opening line for the video, in simple English (max 9 words), for example "Can you say this at work?"
- "scene": a short place label (max 3 words), for example "At the office"
- "dialogue": array of 5 or 6 objects {{"speaker": "A" or "B", "text": one natural spoken sentence, with contractions, the way people really talk, max 14 words}}. Speakers must alternate and start with A. The key phrase must clearly appear in the conversation.
- "phrase": the key phrase or sentence being taught, copied EXACTLY as it appears in the dialogue (max 8 words)
- "meaning": what it means, in very simple English (max 12 words)
- "caption": caption in simple English: a hook line, 2 short lines recapping the lesson, and one easy question for people to answer in the comments. No hashtags, no call to action, no link.
- "hashtags": array of 5 relevant hashtags starting with #"""
    data = gemini_json(prompt)
    dlg = clean_dialogue(data)
    for k in ("hook", "scene", "phrase", "meaning", "caption", "hashtags"):
        if not data.get(k):
            raise RuntimeError(f"Gemini response missing '{k}': {data}")
    if len(dlg) < 3:
        raise RuntimeError(f"Dialogue too short: {data}")
    data["dialogue"] = dlg
    return data, data["phrase"]


def promo_story_content(history):
    eb = current_eb(history)
    kw = eb["keyword"]
    area = "job interviews" if eb["name"] == "interview" else random.choice(AREAS)
    prompt = f"""{INTRO}
Make ONE short story-style Instagram Reel as a conversation between two friends:
A = Ravi (a young man), B = Priya (a young woman).
Story: Ravi struggles with speaking English in this area: {area}. Priya explains that a complete step-by-step guide ({eb['level']}) helped her a lot, and she tells him how to get it.
About the guide: {eb['desc']}
IMPORTANT: It must NOT sound like an advertisement. Two friends, honest and warm. Never use the words: buy, sale, price, offer, discount, order, purchase, ebook, book, PDF, download, pay, paid, free. Never give a name or price for the guide. Do not invent facts, guarantees, testimonials, numbers or results.
In the LAST line, Priya tells Ravi to comment the word {kw} under this post, and the link will come to his DM.

Return ONLY JSON with keys:
- "hook": curious opening line, simple English (max 9 words)
- "scene": short place label (max 3 words)
- "dialogue": array of exactly 6 objects {{"speaker": "A" or "B", "text": one natural spoken sentence, with contractions, the way people really talk, max 16 words}}. Alternate speakers, start with A, end with B.
- "caption": caption in simple English: a hook line, 2 short helpful lines, and one easy question. No hashtags, no link, no call to action.
- "hashtags": array of 5 relevant hashtags starting with #"""
    data = gemini_json(prompt)
    dlg = clean_dialogue(data)
    for k in ("hook", "scene", "caption", "hashtags"):
        if not data.get(k):
            raise RuntimeError(f"Gemini promo response missing '{k}': {data}")
    if len(dlg) < 4:
        raise RuntimeError(f"Promo dialogue too short: {data}")
    data["dialogue"] = dlg
    return data, eb, "PROMO: " + eb["name"]


def build_caption(data, kw):
    cap = data["caption"].strip()
    cap += f'\n\nWant the full guide? Comment "{kw}" and the link will come to your DM \U0001F4E9'
    return cap + "\n\n" + " ".join(data["hashtags"])


# ================= voice =================
def speak(who, kind="line", text="", key_phrase=""):
    """Speed/pitch for one utterance. Varies every line so the conversation
    never sounds like a metronome, with a tone that fits the kind of line."""
    p = PROSODY.get(who, PROSODY["B"])
    rate = KIND_RATE.get(kind) or random.choice(p["rate"])
    pitch = KIND_PITCH.get(kind) or random.choice(p["pitch"])
    if kind == "line" and key_phrase and key_phrase.lower() in (text or "").lower():
        rate, pitch = "-6%", "+1Hz"        # slow down for the key phrase
    return rate, pitch


def tts(text, out, who="B", rate="+0%", pitch="+0Hz"):
    voices = [VOICES[who]] + VOICE_FALLBACKS[who]
    try:
        import edge_tts
        for v in voices:
            for attempt in range(2):
                try:
                    async def go():
                        await edge_tts.Communicate(text, v, rate=rate, pitch=pitch).save(out)
                    asyncio.run(go())
                    if os.path.getsize(out) < 2000:
                        raise RuntimeError("empty audio")
                    print(f"TTS ok [{who}] voice={v} rate={rate} pitch={pitch}")
                    return out
                except Exception as e:
                    print(f"edge-tts failed voice={v} try={attempt + 1}: {e}")
                    time.sleep(2)
    except ImportError as e:
        print("edge-tts not installed:", e)
    print("All edge-tts voices failed, using robotic gTTS fallback")
    from gtts import gTTS
    gTTS(text, lang="en", tld="co.in").save(out)
    return out


def normalize_audio(path):
    """Same loudness for every line, so the male/female voices do not jump
    around in volume (non-fatal: keeps the original if ffmpeg disagrees)."""
    tmp = path + ".norm.mp3"
    try:
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path,
                            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", tmp],
                           capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 1500:
            os.replace(tmp, path)
        else:
            print("loudness normalize skipped:", (r.stderr or "").strip()[-200:])
    except Exception as e:
        print("loudness normalize skipped:", e)


def envelope(path):
    """Loudness per video frame (0..1). The mouth opens and closes with it."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "8000", "-"],
                       capture_output=True)
    a = array.array("h")
    raw = r.stdout
    a.frombytes(raw[: len(raw) // 2 * 2])
    win = 8000 // FPS
    vals = []
    for i in range(0, len(a), win):
        seg = a[i:i + win]
        if not seg:
            break
        vals.append(math.sqrt(sum(x * x for x in seg) / len(seg)))
    if not vals:
        return [0.5]
    peak = max(sorted(vals)[int(len(vals) * 0.9)], 1.0)
    env = [min(1.0, v / peak) for v in vals]
    sm = env[:]
    for i in range(1, len(env) - 1):
        sm[i] = 0.5 * env[i] + 0.25 * (env[i - 1] + env[i + 1])
    return sm


# ================= drawing: text =================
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


def mark_words(text, phrase):
    ws = text.split()
    flags = [False] * len(ws)
    norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower())
    pw = [norm(x) for x in (phrase or "").split() if norm(x)]
    nw = [norm(x) for x in ws]
    if pw:
        for i in range(len(nw) - len(pw) + 1):
            if nw[i:i + len(pw)] == pw:
                for j in range(len(pw)):
                    flags[i + j] = True
    return list(zip(ws, flags))


def layout_words(d, words, font, max_w):
    space = d.textlength(" ", font=font)
    lines, cur = [[]], 0
    for w, hl in words:
        wl = d.textlength(w, font=font)
        if lines[-1] and cur + space + wl > max_w:
            lines.append([])
            cur = 0
        if lines[-1]:
            cur += space
        lines[-1].append((w, hl, cur, wl))
        cur += wl
    return lines


def draw_bubble(d, text, phrase, ch, font_path, t_in):
    words = mark_words(text, phrase)
    inner = 804
    for s in range(60, 36, -2):
        font = ImageFont.truetype(font_path, s)
        lines = layout_words(d, words, font, inner)
        lh = int(s * 1.32)
        if len(lines) * lh <= 520:
            break
    pad, x0, bw, bottom = 48, 90, 900, 1090
    off = int(46 * (1 - min(t_in / 0.25, 1)) ** 2)
    hgt = lh * len(lines) + 2 * pad
    top = bottom - hgt + off
    col = ch["color"]
    d.rounded_rectangle([x0, top, x0 + bw, bottom + off], radius=48, fill=(255, 255, 255), outline=col, width=8)
    sx = min(max(ch["x"], x0 + 110), x0 + bw - 110)
    d.polygon([(sx - 50, bottom + off - 4), (sx + 50, bottom + off - 4), (sx, bottom + off + 84)], fill=col)
    d.polygon([(sx - 36, bottom + off - 10), (sx + 36, bottom + off - 10), (sx, bottom + off + 62)], fill=(255, 255, 255))
    nf = ImageFont.truetype(font_path, 34)
    nw = d.textlength(ch["name"], font=nf)
    d.rounded_rectangle([x0 + 36, top - 28, x0 + 36 + nw + 48, top + 26], radius=26, fill=col)
    d.text((x0 + 36 + (nw + 48) / 2, top - 1), ch["name"], font=nf, fill="white", anchor="mm")
    y = top + pad
    for line in lines:
        lw = line[-1][2] + line[-1][3]
        ox = x0 + pad + (inner - lw) / 2
        for w, hl, x, wl in line:
            d.text((ox + x, y + font.getmetrics()[0]), w, font=font, fill=(225, 105, 15) if hl else (35, 35, 62), anchor="ls")
        y += lh


def draw_center(d, label, color, big, small, font_path, cy):
    """Big centered message with a coloured label pill (used for hook / phrase / call-to-action)."""
    max_w = W - 200
    bf, blines, blh = fit(d, big, font_path, range(104, 48, -4), max_w, 520)
    sf, slines, slh = (None, [], 0)
    if small:
        sf, slines, slh = fit(d, small, font_path, range(50, 30, -2), max_w, 220, 1.3)
    lf = ImageFont.truetype(font_path, 44)
    pill_h, gap = 92, 56
    block = pill_h + gap + len(blines) * blh + (46 + len(slines) * slh if slines else 0)
    y = int(cy - block / 2)
    lw = d.textlength(label, font=lf)
    x0 = (W - lw) / 2 - 44
    d.rounded_rectangle([x0, y, x0 + lw + 88, y + pill_h], radius=46, fill=color)
    d.text((W / 2, y + pill_h / 2), label, font=lf, fill="white", anchor="mm")
    y += pill_h + gap
    for line in blines:
        by = y + bf.getmetrics()[0]
        d.text((W / 2 + 3, by + 3), line, font=bf, fill=(0, 0, 0), anchor="ms")
        d.text((W / 2, by), line, font=bf, fill="white", anchor="ms")
        y += blh
    if slines:
        y += 46
        for line in slines:
            d.text((W / 2, y + sf.getmetrics()[0]), line, font=sf, fill=(255, 226, 160), anchor="ms")
            y += slh


# ================= drawing: characters =================
def draw_char(d, ch, t, talking, mouth, happy=False):
    cx, base = ch["x"], 1690
    dy = -9 * abs(math.sin(t * 9)) if talking else 4 * math.sin(t * 2 + cx)
    top = base - 300 + dy
    skin, shirt, hair = ch["skin"], ch["shirt"], ch["hair"]
    side = 1 if cx < W / 2 else -1            # +1 = character on the left, faces right

    # body
    d.rounded_rectangle([cx - 125, top, cx + 125, base + 140], radius=64, fill=shirt)
    # arms
    for s in (-1, 1):
        sh = (cx + s * 108, top + 50)
        if talking and s == side:                 # the inner arm gestures while speaking
            hd = (cx + s * (140 + 26 * math.sin(t * 6)), top + 20 + 38 * math.sin(t * 7))
        else:
            hd = (cx + s * 138, top + 215 + 5 * math.sin(t * 2 + s))
        d.line([sh, hd], fill=shirt, width=46)
        d.ellipse([sh[0] - 23, sh[1] - 23, sh[0] + 23, sh[1] + 23], fill=shirt)
        d.ellipse([hd[0] - 29, hd[1] - 29, hd[0] + 29, hd[1] + 29], fill=skin)
    # neck + head
    d.rectangle([cx - 30, top - 34, cx + 30, top + 14], fill=skin)
    hy = top - 108
    if ch["female"]:
        d.ellipse([cx - 138, hy - 132, cx + 138, hy + 200], fill=hair)       # long hair behind
    d.ellipse([cx - 116, hy - 116, cx + 116, hy + 116], fill=skin)
    d.chord([cx - 124, hy - 128, cx + 124, hy + 112], 192, 348, fill=hair)    # hair on top
    if ch["female"]:
        d.ellipse([cx + 30, hy - 160, cx + 100, hy - 100], fill=hair)         # small bun
    # face
    blink = (t % 3.6) < 0.13
    for ex in (-45, 45):
        if blink:
            d.line([cx + ex - 16, hy + 8, cx + ex + 16, hy + 8], fill=(40, 30, 30), width=5)
        else:
            d.ellipse([cx + ex - 19, hy - 12, cx + ex + 19, hy + 28], fill=(255, 255, 255))
            d.ellipse([cx + ex - 9 + side * 3, hy - 2, cx + ex + 9 + side * 3, hy + 18], fill=(35, 25, 25))
        d.line([cx + ex - 20, hy - 26, cx + ex + 20, hy - 30 + (6 if talking else 0)], fill=hair, width=7)
    cheek = (min(255, skin[0] + 14), skin[1] - 26, skin[2] - 22)
    for ex in (-72, 72):
        d.ellipse([cx + ex - 17, hy + 32, cx + ex + 17, hy + 52], fill=cheek)
    if talking:
        oh = 8 + 40 * mouth
        d.ellipse([cx - 24, hy + 54, cx + 24, hy + 54 + oh], fill=(110, 30, 40))
        if oh > 26:
            d.ellipse([cx - 14, hy + 54 + oh - 16, cx + 14, hy + 54 + oh - 2], fill=(210, 90, 100))
    else:
        w = 36 if happy else 26
        d.arc([cx - w, hy + 40, cx + w, hy + 80 + (6 if happy else 0)], 20, 160, fill=(120, 40, 45), width=6)
    # name tag
    nf = ImageFont.truetype(CHAR_FONT[0], 36)
    nw = d.textlength(ch["name"], font=nf)
    d.rounded_rectangle([cx - nw / 2 - 28, 1800, cx + nw / 2 + 28, 1856], radius=28, fill=ch["color"])
    d.text((cx, 1828), ch["name"], font=nf, fill="white", anchor="mm")


CHAR_FONT = [FALLBACK_FONT]


def add_logo(img, y=48, size_px=118):
    if not os.path.exists("logo.png"):
        return
    try:
        logo = Image.open("logo.png").convert("RGBA").resize((size_px, size_px))
        mask = Image.new("L", (size_px, size_px), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size_px - 1, size_px - 1], fill=255)
        img.paste(logo, ((img.width - size_px) // 2, y), mask)
    except Exception as e:
        print("logo.png skipped:", e)


def make_bg(palette, accent):
    top, bot = palette
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([-250, -200, 450, 500], fill=accent + (36,))
    od.ellipse([W - 430, 520, W + 270, 1220], fill=accent + (26,))
    od.rectangle([0, 1640, W, H], fill=(0, 0, 0, 70))                 # floor
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    add_logo(img)
    return img


# ================= story reel =================
def build_story_reel(data, kw, with_phrase, out="reel.mp4"):
    """Hook -> two friends talk (bubbles + moving mouths) -> phrase card (value posts) -> comment-keyword outro."""
    font_path = get_font_path()
    CHAR_FONT[0] = font_path
    palette = random.choice(PALETTES)
    bg = make_bg(palette, ORANGE)
    scene_label = data["scene"].upper()
    # the keyword is what people must comment, so promo lines slow down on it
    # and the bubble highlights it in orange
    phrase = data.get("phrase") if with_phrase else kw

    # ----- voices -----
    tl = []          # timeline segments
    voices = []      # (file, start_seconds, who, envelope)
    cur = 0.0

    def add_voice(text, who, start, kind="line"):
        rate, pitch = speak(who, kind, text, phrase)
        p = tts(text, f"voice{len(voices)}.mp3", who, rate, pitch)
        normalize_audio(p)
        dur = media_duration(p)
        voices.append((p, start, who, envelope(p), dur))
        return dur

    dur = add_voice(data["hook"], "B", cur + 0.30, "hook")
    L = max(2.4, dur + 0.8)
    tl.append(dict(kind="hook", start=cur, end=cur + L))
    cur += L
    for line in data["dialogue"]:
        lead = random.uniform(0.14, 0.24)      # human timing, not a fixed beat
        gap = random.uniform(0.26, 0.46)
        dur = add_voice(line["text"], line["speaker"], cur + lead, "line")
        L = lead + dur + gap
        tl.append(dict(kind="line", start=cur, end=cur + L, who=line["speaker"],
                       text=line["text"], pop=cur + lead * 0.7))
        cur += L
    if with_phrase:
        dur = add_voice(data["phrase"], "B", cur + 0.35, "phrase")
        L = max(3.6, dur + 1.5)
        tl.append(dict(kind="phrase", start=cur, end=cur + L))
        cur += L
    cta_text = f"Want the full guide? Comment {kw}, and I will send the link to your DM."
    dur = add_voice(cta_text, "B", cur + 0.3, "cta")
    L = dur + 1.1
    tl.append(dict(kind="cta", start=cur, end=cur + L))
    cur += L
    total = cur
    n_frames = int(total * FPS)

    # ----- frames -> silent video -----
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "silent.mp4"],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    hf = ImageFont.truetype(font_path, 36)
    sf = ImageFont.truetype(font_path, 38)
    for i in range(n_frames):
        t = i / FPS
        seg = next((s for s in tl if s["start"] <= t < s["end"]), tl[-1])
        img = bg.copy()
        d = ImageDraw.Draw(img)
        # who is speaking right now, and how wide is the mouth?
        mouth = {"A": None, "B": None}
        for (p, vs, who, env, vdur) in voices:
            if vs <= t < vs + vdur and seg["kind"] == "line" and who == seg.get("who"):
                idx = int((t - vs) * FPS)
                mouth[who] = env[min(idx, len(env) - 1)]
        happy = seg["kind"] in ("hook", "phrase", "cta")
        for key in ("A", "B"):
            draw_char(d, CHARS[key], t, mouth[key] is not None, mouth[key] or 0, happy)
        # scene label
        pw = d.textlength(scene_label, font=sf)
        d.rounded_rectangle([(W - pw) / 2 - 34, 190, (W + pw) / 2 + 34, 250], radius=30, fill=(0, 0, 0))
        d.text((W / 2, 220), scene_label, font=sf, fill=(255, 226, 160), anchor="mm")
        # main content
        if seg["kind"] == "hook":
            draw_center(d, "ENGLISH STORY", GOLD, data["hook"], "", font_path, 700)
        elif seg["kind"] == "line":
            draw_bubble(d, seg["text"], phrase, CHARS[seg["who"]], font_path, t - seg["start"])
        elif seg["kind"] == "phrase":
            draw_center(d, "TODAY'S PHRASE", ORANGE, data["phrase"], data.get("meaning", ""), font_path, 700)
        else:
            draw_center(d, "FULL GUIDE", GREEN, f'Comment "{kw}"', "The link will come to your DM", font_path, 700)
        d.text((W / 2, 1888), HANDLE, font=hf, fill=(225, 220, 240), anchor="mm")
        d.rectangle([0, 0, int(W * t / total), 9], fill=(255, 255, 255))      # progress line
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg video encode failed")

    # ----- audio: two voices + soft pop for each bubble + quiet music pad -----
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=880:duration=0.12:sample_rate=44100",
         "-af", "afade=t=out:st=0.02:d=0.1,volume=0.8,aformat=channel_layouts=stereo", "pop.wav"])
    pad = make_pad(total + 0.5)
    inputs = ["-i", "silent.mp4", "-i", pad]
    parts, labels = [], []
    k = 2
    for (p, vs, who, env, vdur) in voices:
        inputs += ["-i", p]
        parts.append(f"[{k}:a]adelay={int(vs * 1000)}:all=1[a{k}]")
        labels.append(f"[a{k}]")
        k += 1
    for s in tl:
        if s["kind"] == "line":
            inputs += ["-i", "pop.wav"]
            parts.append(f"[{k}:a]adelay={int(s['pop'] * 1000)}:all=1,volume=0.3[a{k}]")
            labels.append(f"[a{k}]")
            k += 1
    parts.append("[1:a]volume=0.12[pad]")
    labels.append("[pad]")
    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0[a]"
    run(["ffmpeg", "-y"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
         "-t", f"{total:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
         "-movflags", "+faststart", out])
    print(f"Reel: {total:.1f}s, {os.path.getsize(out) // 1024} KB")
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


# ================= CAROUSEL =================
def draw_frame(label, color, big, small, palette, font_path, out, extra="", size=(1080, 1350)):
    w, h = size
    top, bot = palette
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
    d = ImageDraw.Draw(img)
    max_w = w - 220
    bf, blines, blh = fit(d, big, font_path, range(112, 50, -4), max_w, int(h * 0.34))
    slines, elines, slh, elh, sf, ef = [], [], 0, 0, None, None
    if small:
        sf, slines, slh = fit(d, small, font_path, range(50, 28, -2), max_w, int(h * 0.14), 1.3)
    if extra:
        ef, elines, elh = fit(d, extra, font_path, range(42, 26, -2), max_w, int(h * 0.12), 1.3)
    lf = ImageFont.truetype(font_path, 44)
    pill_h, gap = 92, 60
    block = pill_h + gap + len(blines) * blh
    if slines:
        block += 50 + len(slines) * slh
    if elines:
        block += 40 + len(elines) * elh
    y = int(h * 0.47 - block / 2)
    lw = d.textlength(label, font=lf)
    x0 = (w - lw) / 2 - 44
    d.rounded_rectangle([x0, y, x0 + lw + 88, y + pill_h], radius=46, fill=color)
    d.text((w / 2, y + pill_h / 2), label, font=lf, fill="white", anchor="mm")
    y += pill_h + gap
    for line in blines:
        by = y + bf.getmetrics()[0]
        d.text((w / 2 + 3, by + 3), line, font=bf, fill=(0, 0, 0), anchor="ms")
        d.text((w / 2, by), line, font=bf, fill="white", anchor="ms")
        y += blh
    if slines:
        y += 50
        for line in slines:
            d.text((w / 2, y + sf.getmetrics()[0]), line, font=sf, fill=(255, 226, 160), anchor="ms")
            y += slh
    if elines:
        y += 40
        for line in elines:
            d.text((w / 2, y + ef.getmetrics()[0]), line, font=ef, fill=(215, 215, 235), anchor="ms")
            y += elh
    hf = ImageFont.truetype(font_path, 38)
    d.text((w / 2, 1270), HANDLE, font=hf, fill=(225, 220, 240), anchor="mm")
    img.save(out, quality=93)


def carousel_content(history):
    area = random.choice(AREAS)
    recent = "\n".join("- " + x for x in history[-100:])
    prompt = f"""{INTRO}
Make ONE Instagram swipe carousel: 5 useful phrases for this topic area: {area}.
Do NOT repeat or closely resemble these earlier items:
{recent}

Return ONLY JSON with keys:
- "title": cover title, max 8 words (example: "5 phrases for office meetings")
- "items": array of exactly 5 objects, each with "phrase" (natural English, max 8 words), "meaning" (very simple English, max 12 words), "example" (English sentence using it, max 14 words)
- "caption": caption in simple English: a hook line, 2 short lines about what they will learn, and one easy question for people to answer. No hashtags, no call to action, no link.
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
    fp = get_font_path()
    items = data["items"][:5]
    colors = [ORANGE, TEAL, PURPLE, GREEN, GOLD]
    paths = []
    draw_frame("SWIPE >>", ORANGE, data["title"], "Save this post for later", palette, fp, "slide0.jpg")
    paths.append("slide0.jpg")
    for i, it in enumerate(items, 1):
        p = f"slide{i}.jpg"
        draw_frame(f"PHRASE {i}/{len(items)}", colors[(i - 1) % len(colors)], it["phrase"], it["meaning"],
                   palette, fp, p, extra="Example: " + it["example"])
        paths.append(p)
    p = f"slide{len(items) + 1}.jpg"
    draw_frame("FULL GUIDE", GREEN, f'Comment "{kw}"', "The link will come to your DM", palette, fp, p)
    paths.append(p)
    return paths


def build_promo_carousel(data, kw):
    """The same friendly story, as swipeable chat slides."""
    palette = random.choice(PALETTES)
    fp = get_font_path()
    paths = []

    def slide(label, color, big, small=""):
        p = f"slide{len(paths)}.jpg"
        draw_frame(label, color, big, small, palette, fp, p)
        paths.append(p)

    slide("SWIPE >>", GOLD, data["hook"], data["scene"])
    for line in data["dialogue"][:6]:
        ch = CHARS[line["speaker"]]
        slide(ch["name"], ch["color"], line["text"])
    slide("FULL GUIDE", GREEN, f'Comment "{kw}"', "The link will come to your DM")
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
    ist = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    return "reel" if ist.hour < 16 else "carousel"


def main():
    history = load_history()
    fmt = pick_format()
    promo = is_promo(history)
    print("Format:", fmt, "| dry run:", DRY_RUN, "| post type:", "guide post" if promo else "value")

    if promo:
        data, eb, key = promo_story_content(history)
        kw = eb["keyword"]
        media = build_story_reel(data, kw, False) if fmt == "reel" else build_promo_carousel(data, kw)
    else:
        kw = current_eb(history)["keyword"]
        if fmt == "reel":
            data, key = value_story_content(history)
            media = build_story_reel(data, kw, True)
        else:
            data, key = carousel_content(history)
            media = build_carousel(data, kw)
    print("Item:", key, "| keyword:", kw)
    caption = build_caption(data, kw)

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
