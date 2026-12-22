"""Lesson rotation, prompt contracts and checks before rendering."""
import re
import json
import locations
import os
from difflib import SequenceMatcher

STYLES = {
    "story": "Open mid-crisis. A makes a relatable slip. B helps. End with a witty callback.",
    "translation": "Give a Tamil thought to translate, then use the natural English answer in context.",
    "mistake": "Show a plausible grammar mistake. Contrast it with the correct sentence and explain why.",
    "interview": "Roleplay a specific HR question and an honest fresher answer with concrete evidence.",
    "quiz": "Give two English choices. Only one is grammatically correct. Explain the rule.",
    "office": "Turn a blunt chat message into a polite request with a clear deadline.",
    "phone": "Act out a bad connection and how to clarify what was missed.",
    "confidence": "Demonstrate how to politely disagree or say no to a friend.",
    "campus": "Resolve a funny college misunderstanding between friends.",
    "travel": "Solve a travel mix-up using one useful question.",
}
ROTATION = {
    "reel": "story translation story mistake interview story quiz office story phone campus story confidence travel".split(),
    "carousel": "mistake office quiz translation interview campus travel story phone confidence".split(),
}


def choose(history, fmt, requested="auto"):
    if requested != "auto":
        if requested not in STYLES:
            raise ValueError("Unknown lesson style")
        return requested
    count = sum(x.startswith(fmt + "|") for x in history)
    return ROTATION[fmt][count % len(ROTATION[fmt])]


def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", s.lower().replace("’", "").replace("'", "")))


def contains(sentence, phrase):
    return f" {norm(phrase)} " in f" {norm(sentence)} "


def validate(data, fmt, style, history):
    def check(ok, why):
        if not ok:
            raise ValueError(why)

    def field(obj, key, limit=10, tamil=False):
        value = obj.get(key)
        check(isinstance(value, str) and 0 < len(value.split()) <= limit, key)
        check(bool(re.search("[஀-௿]" if tamil else "[a-zA-Z]", value)), key)
        if tamil:
            check(not re.search("[A-Za-z]", value), "Tamil script required")
        else:
            check(not re.search("[஀-௿]", value), "English only in " + key)
        return value.strip()

    check(isinstance(data, dict), "object required")
    check(not re.search(r"\b(ebooks?|e-books?|guides?|dms?|download|link in bio|buy now)\b|https?://", str(data), re.I), "promotion")
    field(data, "caption", 45)
    tags = data.get("hashtags")
    check(isinstance(tags, list) and len(tags) == 5 and all(
        isinstance(x, str) and re.fullmatch(r"#\w+", x) for x in tags), "hashtags")
    hook = field(data, "hook", 8)
    field(data, "scene", 3)
    items = [data] if fmt == "reel" else data.get("items")
    check(isinstance(items, list) and len(items) == (1 if fmt == "reel" else 5), "item count")
    past = []
    for entry in history[-100:]:
        parts = entry.split("|")
        past.extend(norm(s) for s in (parts[2:] if len(parts)>2 else parts))
    keys = [hook]
    for item in items:
        check(isinstance(item, dict), "item")
        phrase = field(item, "phrase", 8)
        field(item, "tamil", 9, True)
        field(item, "meaning", 12)
        keys.append(phrase)
        if fmt == "carousel":
            check(contains(field(item, "example", 14), phrase), "example must use phrase")
        if style in ("quiz", "mistake"):
            check(norm(field(item, "wrong", 8)) != norm(phrase), "identical choices")
    for key in keys:
        clean = norm(key)
        check(not any(clean == old or (min(len(clean),len(old)) >= 14 and
                  SequenceMatcher(None, clean, old).ratio() > .89) for old in past), "repeat " + key)
        past.append(clean)
    if fmt == "reel":
        lines = data.get("dialogue")
        check(isinstance(lines, list) and len(lines) == 4, "four lines")
        for line, who in zip(lines, "ABAB"):
            check(isinstance(line, dict) and line.get("speaker") == who, "alternate A B A B")
            field(line, "text", 9)
        check(any(contains(line["text"], phrase) for line in lines), "missing spoken phrase")
    return "|".join([fmt, style, "@"+data["scene"], *keys])


def generate(model, history, fmt, style, area, place=None):
    place = place or locations.pick(history, fmt, style)
    task = """Use top-level phrase, tamil, meaning, and dialogue. Dialogue is exactly four
short turns alternating Ravi and Priya, starting with Ravi. Format each as
{"speaker":"A" or "B","text":"max 9 English words"}. Use the exact phrase aloud.
Start in the middle of the action. The first spoken turn reveals a concrete
problem. Use a helpful reply, a short reaction, then a payoff that makes sense.
Keep the hook to 3-6 punchy words, with no greeting. Teach one reusable phrase.
Write for the ear. Use contractions, short reactions and natural punctuation.
Vary turn length. Avoid textbook repetition and exaggerated exclamations.
Show the consequence in the last turn. For a quiz or translation, dialogue follows the reveal."""
    if fmt == "carousel":
        task = """Give items, exactly five distinct objects each containing phrase, tamil,
meaning and example (a natural sentence using phrase verbatim, max 14 words).
Build one practical sequence with five steps. Adapt the style to a swipe lesson."""
    extra = ""
    if style in ("quiz", "mistake"):
        extra = "Alongside each phrase include wrong (one incorrect variant, max 8 words). Explain the error in meaning."
    template = dict(scene=place, hook="...", caption="...", hashtags=["#tag"]*5)
    item = dict(phrase="...", tamil="...", meaning="...")
    if extra:
        item["wrong"] = "..."
    if fmt == "reel":
        template.update(item, dialogue=[dict(speaker=x, text="...") for x in "ABAB"])
    else:
        template["items"] = [dict(item, example="...") for _ in range(5)]
    recent = [row for row in history if not row.upper().startswith("PROMO:")][-45:]
    prompt = f"""Teach Tamil-speaking beginners spoken English. Style: {STYLES[style]}
Required setting: {place}. {locations.BRIEFS[place]}
Anchor the hook and dialogue or examples to a specific object or task here.
Both characters are in this location except on a video call. Never change locations.
{area} Return one JSON object. All fields English except tamil.
hook: an urgent or funny specific dilemma/question, max 8 words. No greeting, statistics,
answer spoilers or clickbait. scene: exactly "{place}". caption: brief practice question
(max 45 words). hashtags: array of five #tags. No ads, guides, links, DM promises or emoji.
phrase: natural correct English, max 8 words. tamil: idiomatic translation in Tamil script
(max 9 words). meaning: simple English explanation, max 12 words.
{task} {extra}
Avoid these recent hooks and phrases: {recent}
Use this exact JSON structure. Keep scene and speaker values. Replace all placeholders.
{json.dumps(template)}
Use the exact English phrase in a spoken turn or its example. Tamil script only for tamil.
Use short hashtags with no spaces. Keep the hook distinct from the phrase."""
    for attempt in range(3):
        data = model(prompt)
        try:
            if not isinstance(data, dict) or data.get("scene") != place:
                raise ValueError(f'Set scene to exactly "{place}" and use that setting throughout')
            # Only normalize known aliases. Never reorder or relabel a wrong turn.
            if fmt == "reel" and isinstance(data.get("dialogue"), list):
                for line in data["dialogue"]:
                    if isinstance(line, dict):
                        who = str(line.get("speaker", "")).strip().upper()
                        line["speaker"] = {"RAVI":"A", "PRIYA":"B"}.get(who, who)
            return data, validate(data, fmt, style, history)
        except ValueError as error:
            if os.getenv("POSTER_DIAGNOSTICS"):
                category = str(error).split()[0] if str(error) else "invalid"
                if re.fullmatch("[a-zA-Z]+", category):
                    print(f"::warning::Lesson validation failed - {category}")
            if attempt == 2:
                raise
            reason = str(error)
            if reason == "promotion":
                reason = "Write only the lesson. Omit sales, resources, links and contact requests from every field."
            prompt += f"\nRetry with a fresh example. Previous issue: {reason}"
