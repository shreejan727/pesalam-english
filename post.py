import growth
import os, json, time, random, asyncio, subprocess, math, re, array, datetime
import requests
import lessons
import agent_writer
import planner
import reserve
import studio
import soundtrack
import base64

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
IG_TOKEN = os.getenv("IG_TOKEN")
IG_ID = os.environ.get("IG_USER_ID") or "me"
CLOUD = os.environ.get("CLOUDINARY_CLOUD", "")
PRESET = os.environ.get("CLOUDINARY_PRESET", "")
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "")      # optional
TG_CHAT = os.environ.get("TG_CHAT_ID", "")          # optional
DRY_RUN = (os.environ.get("DRY_RUN") or "").lower() in ("1", "true", "yes")
POST_FORMAT = (os.environ.get("POST_FORMAT") or "auto").lower()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite"
IG_BASE = "https://graph.instagram.com/v23.0"
HISTORY_FILE = "used.json"

# ---- voices (two different people, so the story sounds real) ----
VOICES = {"A": os.environ.get("TTS_VOICE_MALE") or "en-IN-PrabhatNeural",
          "B": os.environ.get("TTS_VOICE_FEMALE") or "en-IN-NeerjaExpressiveNeural"}
VOICE_FALLBACKS = {"A": ["en-IN-PrabhatNeural", "en-GB-RyanNeural"],
                   "B": ["en-IN-NeerjaNeural", "en-GB-SoniaNeural"]}

# Optional guide CTAs require separately configured fulfilment.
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
    except FileNotFoundError:
        return []


def save_history(h):
    with open(HISTORY_FILE, "w") as f:
        json.dump(h, f, indent=1, ensure_ascii=False)


def notify(text):
    if not (TG_TOKEN and TG_CHAT):
        return
    try:
        requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                      data={"chat_id": TG_CHAT, "text": text[:3500]}, timeout=30)
    except Exception:
        pass


def discover_models():
    """Asks Google which text models THIS api key can use right now (names change over time)."""
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                         headers={"x-goog-api-key": GEMINI_KEY}, params={"pageSize": 200}, timeout=60)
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
                r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY}, json=body, timeout=55)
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
                status = getattr(getattr(e, "response", None), "status_code", None)
                if isinstance(e, RuntimeError) and str(e).startswith("HTTP "):
                    status = str(e).split()[1]
                if attempt == 1 and os.getenv("GITHUB_ACTIONS"):
                    print(f"::warning::Gemini request failed ({status or type(e).__name__})")
                if attempt == attempts:
                    break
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


def promotion(history):
    if os.getenv("ENABLE_PROMOS", "").lower() != "true" or POST_TYPE == "value":
        return None
    if PROMO_EVERY < 1:
        raise ValueError("PROMO_EVERY must be positive")
    if POST_TYPE == "promo" or (len(history)+1) % PROMO_EVERY == 0:
        return EBOOKS[(len(history)//PROMO_EVERY) % len(EBOOKS)]
    return None


def speak(who, kind="line", text="", key_phrase=""):
    """Keep a stable voice and let punctuation drive the performance."""
    if kind in ("phrase", "answer"):
        return "-6%", "+0Hz"
    if kind == "hook":
        return "+2%", "+1Hz"
    if key_phrase and key_phrase.casefold() in text.casefold():
        return "-3%", "+0Hz"
    if text.rstrip().endswith("!"):
        return "+3%", "+1Hz"
    return "+0%", "+0Hz"


def tts(text, out, who="B", rate="+0%", pitch="+0Hz", *, cast=None):
    import edge_tts
    cast = {} if cast is None else cast
    preferred = [VOICES[who], *VOICE_FALLBACKS[who]]
    if os.getenv("VOICE_ENGINE") == "conversation":
        preferred = (["en-US-AndrewNeural","en-US-BrianNeural"] if who=="A"
                     else ["en-US-AvaNeural","en-US-EmmaNeural"])
    candidates = [cast[who]] if who in cast else preferred

    async def render(voice):
        stream = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
        marks = []
        with open(out, "wb") as f:
            async for chunk in stream.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    marks.append(chunk["offset"]/10_000_000)
        return marks

    for voice in dict.fromkeys(candidates):
        if voice in (v for speaker, v in cast.items() if speaker != who):
            continue
        for attempt in range(3):
            try:
                marks = asyncio.run(render(voice))
                if os.path.getsize(out) < 1500 or media_duration(out) <= 0:
                    raise RuntimeError("Invalid speech audio")
                cast[who] = voice
                print(f"TTS ok [{who}] voice={voice} rate={rate}")
                return marks
            except Exception as exc:
                print(f"TTS failed {voice} attempt {attempt+1}: {type(exc).__name__}")
                if attempt < 2:
                    time.sleep(2 ** attempt)
    raise RuntimeError(f"Neural speech unavailable for {who}. Reel publication stopped.")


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


def expressive_line(text, path, who, kind):
    voice = "Puck" if who=="A" else "Aoede"
    mood = {"hook":"Sound curious, like sharing a surprising detail.",
            "answer":"Give a short, friendly answer.",
            "phrase":"Speak just a little slower, with a relaxed smile."}.get(
                kind, "React to your friend naturally. Use everyday rhythm and connected speech.")
    prompt = ("Speak only the line after the colon, in conversational Indian English. "
              "You are a young adult from Chennai talking to a close friend. "
              "Avoid announcer or classroom delivery. " + mood + "\nLine: " + text)
    response = requests.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-tts-preview:generateContent",
        headers={"x-goog-api-key": GEMINI_KEY}, timeout=35,
        json={"contents":[{"parts":[{"text":prompt}]}],
              "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{
                  "voiceConfig":{"prebuiltVoiceConfig":{"voiceName":voice}}}}})
    response.raise_for_status()
    block = response.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    raw = base64.b64decode(block["data"],validate=True)
    if not block["mimeType"].lower().startswith("audio/l16") or not 9600 < len(raw) < 480000:
        raise ValueError("Unexpected speech format or duration")
    subprocess.run(["ffmpeg","-y","-v","error","-f","s16le","-ar","24000","-ac","1","-i","-",
                    "-af","silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.06",
                    "-b:a","128k",path],input=raw,check=True)
    return []


def build_story_reel(data, style, cta="", out="reel.mp4"):
    expressive = bool(GEMINI_KEY and os.getenv("VOICE_ENGINE")=="gemini")
    try:
        return render_story(data, style, cta, out, expressive)
    except SpeechUnavailable:
        print("::notice::Expressive speech unavailable. Rebuilding every line with Edge.")
        return render_story(data, style, cta, out, False)


class SpeechUnavailable(Exception):
    pass


def render_story(data, style, cta, out, expressive):
    tl, voices, cast = [], [], {}
    cur = 0.
    mode = random.randrange(3)

    def say(text, who, kind, **extra):
        nonlocal cur
        path = f"voice{len(voices)}.mp3"
        if expressive:
            try:
                marks = expressive_line(text,path,who,kind)
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as exc:
                reason = getattr(getattr(exc,"response",None),"status_code",None) or type(exc).__name__
                print(f"::notice::Speech service response {reason}")
                raise SpeechUnavailable from exc
        else:
            marks = tts(text, path, who, *speak(who, kind, text, data["phrase"]), cast=cast)
        normalize_audio(path)
        dur = media_duration(path)
        env = envelope(path)
        words = text.split()
        if len(marks) != len(words):
            marks = [dur*i/len(words) for i in range(len(words))]
        voices.append((path,cur+.08,who,env,dur))
        pause = .36 if text.endswith("?") else .23
        length = max(dur+pause, 3.35 if kind=="phrase" else 2.8 if kind=="answer" else 1.35)
        tl.append(dict(kind=kind, start=cur, end=cur+length, text=text, who=who,
                       pop=cur, marks=marks, env=env, **extra))
        cur += length

    cue = {"quiz":"Which is correct?", "translation":"எப்படி சொல்வீங்க?",
           "mistake":"Spot the mistake"}.get(style,"What would you say?")
    say(data["hook"],"B","hook",cue=cue)
    if style in ("quiz","mistake","translation"):
        question = dict(kind="question", start=cur, end=cur+3, pop=cur)
        if style != "translation":
            question["choices"] = random.sample([data["phrase"],data["wrong"]],2)
        tl.append(question)
        cur += 3
        if "choices" in question:
            answer = "AB"[question["choices"].index(data["phrase"])]
            say(data["phrase"],"B","answer",answer=answer)
    shots = {"reaction": (1,2), "payoff": (3,), "opening": (0,)}.get(
        str(data.get("shot")), random.choice(((1,2), (0,3), (2,), (1,3))))
    for index, line in enumerate(data["dialogue"]):
        say(line["text"],line["speaker"],"line",
            close=index in shots, tip=data["meaning"] if index == 3 else "")
    say(data["phrase"],"B","phrase")
    if cta:
        say(cta,"B","cta")
    engine = "Gemini" if expressive else "standard"
    if not expressive and os.getenv("VOICE_ENGINE")=="conversation" and len(cast)==2:
        engine = " and ".join(cast.values())
    print("::notice::Speech engine " + engine)
    total = cur
    cmd = ["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
           "-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","19",
           "-pix_fmt","yuv420p","silent.mp4"]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(math.ceil(total*FPS)):
            t = i/FPS
            seg = next(s for s in tl if t < s["end"])
            proc.stdin.write(studio.frame(data,seg,t,total,mode).tobytes())
    if proc.returncode:
        raise RuntimeError("Reel encoding failed")

    pad = soundtrack.score(total,tl,mode)
    inputs = ["-i", "silent.mp4", "-i", pad]
    parts, labels = [], []
    k = 2
    for (p, vs, who, env, vdur) in voices:
        inputs += ["-i", p]
        parts.append(f"[{k}:a]adelay={int(vs * 1000)}:all=1[a{k}]")
        labels.append(f"[a{k}]")
        k += 1
    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0,apad=whole_dur={total:.3f},asplit=2[dialogue][key];"
    fc += ("[1:a]volume=1.15[score];[score][key]sidechaincompress=threshold=0.075:ratio=2:attack=15:release=230[bed];"
           "[dialogue][bed]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.9:level=false:latency=true,"
           "loudnorm=I=-14:TP=-1.5:LRA=8,aresample=48000[a]")
    run(["ffmpeg", "-y"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
         "-t", f"{total:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
         "-movflags", "+faststart", out])
    print(f"Reel: {total:.1f}s, {os.path.getsize(out) // 1024} KB")
    return out


def host_file(path, kind):
    """kind = 'video' or 'image'. Returns a public URL."""
    if CLOUD and PRESET:
        with open(path, "rb") as f:
            r = requests.post(f"https://api.cloudinary.com/v1_1/{CLOUD}/{kind}/upload",
                              data={"upload_preset": PRESET}, files={"file": f}, timeout=300)
        print("Cloudinary:", r.status_code)
        r.raise_for_status()
        return r.json()["secure_url"]
    print("Cloudinary not configured, trying catbox.moe")
    with open(path, "rb") as f:
        r = requests.post("https://catbox.moe/user/api.php", data={"reqtype": "fileupload"},
                          files={"fileToUpload": f}, timeout=300)
    print("Catbox:", r.status_code)
    r.raise_for_status()
    return r.text.strip()


def ig_headers():
    return {"Authorization": f"Bearer {IG_TOKEN}"}


def ig_create(data):
    data = dict(data, access_token=IG_TOKEN)
    r = requests.post(f"{IG_BASE}/{IG_ID}/media", headers=ig_headers(), data=data, timeout=90)
    print("IG create:", r.status_code)
    r.raise_for_status()
    return r.json()["id"]


def ig_wait(container_id, tries=36, delay=10):
    for _ in range(tries):
        time.sleep(delay)
        response = requests.get(f"{IG_BASE}/{container_id}", headers=ig_headers(),
                                params={"fields": "status_code"}, timeout=60)
        response.raise_for_status()
        code = response.json().get("status_code")
        print("IG status:", code)
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {code}")
    raise RuntimeError("Instagram processing timed out")


def ig_publish(container_id):
    p = requests.post(f"{IG_BASE}/{IG_ID}/media_publish", headers=ig_headers(),
                      data={"creation_id": container_id, "access_token": IG_TOKEN}, timeout=90)
    print("IG publish:", p.status_code)
    p.raise_for_status()
    media_id = p.json().get("id")
    if not media_id:
        raise RuntimeError("Instagram returned no media ID. Check the account before retrying.")
    return media_id


def report_permalink(media_id):
    """Never retry publication when the subsequent read is delayed."""
    for delay in (0, 4, 10):
        time.sleep(delay)
        try:
            result = requests.get(f"{IG_BASE}/{media_id}", headers=ig_headers(),
                                  params={"fields": "id,permalink"}, timeout=15)
            result.raise_for_status()
            data = result.json()
            link = data.get("permalink") or ""
            if data.get("id") == media_id and re.fullmatch(
                    r"https://(?:www[.])?instagram[.]com/(?:reel|p)/[A-Za-z0-9_-]+/?", link):
                print(f"::notice::Instagram published {link}")
                return
        except (requests.RequestException, ValueError):
            continue
    print("::notice::Instagram accepted the post. Permalink not available yet.")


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


IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def morning_reel(items, now):
    start = now.astimezone(IST).replace(hour=9, minute=0, second=0, microsecond=0)
    for item in items:
        stamp = datetime.datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00"))
        if stamp >= start and item["media_product_type"] == "REELS":
            return item
    return None


def skip_morning_reel():
    now = datetime.datetime.now(IST)
    if now.hour < 9 or now.hour >= 23:
        print("::notice::Outside daily Reel recovery window")
        return True
    result = requests.get(f"{IG_BASE}/{IG_ID}/media", headers=ig_headers(),
                          params={"fields":"media_product_type,timestamp,permalink","limit":25},
                          timeout=30)
    result.raise_for_status()
    existing = morning_reel(result.json()["data"], now)
    if existing:
        print("::notice::Morning Reel already published " + existing["permalink"])
        return True
    print("::notice::No Reel since 09:00 IST")
    return False


def main():
    history = load_history()
    fmt = pick_format()
    if not DRY_RUN and not IG_TOKEN:
        raise RuntimeError("Need IG_TOKEN to publish")
    if not DRY_RUN and fmt == "reel" and os.getenv("DAILY_REEL") == "true":
        if skip_morning_reel():
            return
    promo = promotion(history)
    requested = os.getenv("LESSON_STYLE") or "auto"
    style = lessons.choose(history, fmt, requested)
    area, place = "", None
    plan = None
    if not promo and os.getenv("WRITER_PLAN"):
        try:
            plan = agent_writer.unpack(os.environ["WRITER_PLAN"], history, fmt, requested)
        except (ValueError, TypeError, KeyError, AttributeError):
            print("::notice::Plan rejected on recheck")
    if promo:
        style = "interview" if promo["name"]=="interview" else "story"
        area = f"{promo['level']}. Teach one example on this topic: {promo['desc']}"
    elif not plan and requested == "auto":
        topic = planner.current(history, fmt)
        if topic:
            _, style, place, area = topic
    cta = f'Comment {promo["keyword"]} for the guide.' if promo else ""
    if plan:
        style, data, key = plan
        print("::notice::Rendering validated OpenCode CLI DeepSeek lesson")
    else:
        providers = [("DeepSeek", planner.deepseek_model()), ("OpenCode Zen", planner.zen_model()),
                     ("Gemini", gemini_json if GEMINI_KEY else None)]
        if os.getenv("POSTER_DIAGNOSTICS"):
            print("::notice::Configured writers - " + ", ".join(name for name, fn in providers if fn))
        for provider, model in providers:
            if model is None:
                continue
            try:
                data, key = lessons.generate(model, history, fmt, style, area, place)
                if os.getenv("POSTER_DIAGNOSTICS"):
                    print(f"::notice::Validated lesson by {provider}")
                break
            except (RuntimeError, ValueError, requests.RequestException, KeyError, IndexError, TypeError) as exc:
                print(f"{provider} failed: {type(exc).__name__}")
        else:
            if promo or requested not in ("auto", "story"):
                raise RuntimeError("No valid lesson for requested style")
            print("::notice::Using a validated reserve lesson")
            style = "story"
            data, key = reserve.take(history, fmt)
    print("Lesson:", key)
    if fmt == "reel":
        data["visual"] = studio.next_visual(history)
        if not DRY_RUN and not promo:
            data["visual"], tomorrow_slot = growth.choose(data["visual"], studio.VISUALS)
        print("::notice::Reel style " + data["visual"])
    media = (build_story_reel(data, style, cta) if fmt=="reel" else
             studio.carousel(data, style, cta or "Save this for practice", random.randrange(3)))
    caption = "\n\n".join(filter(None,[data["caption"],cta," ".join(data["hashtags"])]))
    if DRY_RUN:
        print("DRY RUN: files created, nothing published. Download them from the run's Artifacts.")
        print("Caption preview:\n" + caption)
        return

    media_id = post_reel(media, caption) if fmt == "reel" else post_carousel(media, caption)
    history.append(key)
    save_history(history)
    report_permalink(media_id)
    if fmt == "reel" and not promo:
        growth.record(media_id, data["visual"], style, tomorrow_slot)
    notify(f"Posted {fmt} to Instagram: {key} (id {media_id})")
    print("Posted successfully")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        if os.getenv("GITHUB_ACTIONS"):
            stages = ("Gemini failed", "Neural speech unavailable", "Reel encoding failed",
                      "Instagram processing failed", "Need GEMINI_API_KEY", "command failed",
                      "Text too long", "Install a Pillow wheel")
            reason = next((stage for stage in stages if str(e).startswith(stage)), type(e).__name__)
            print(f"::error::Poster stopped - {reason}")
        notify(f"Instagram auto-post FAILED: {str(e)[:300]}")
        raise
