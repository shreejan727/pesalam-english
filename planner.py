"""Map current Indian search interest to safe, prewritten English practice briefs."""
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

import requests

# Never pass raw feed data or links to a model. Only these scenarios can be selected.
TOPICS = {
    "rail": (r"metro|railway|train|irctc|vande bharat", "travel", "Metro",
             "Ask a fellow passenger about a platform change."),
    "flights": (r"flight|airport|air india|indigo", "travel", "Airport",
                "Ask for help after a departure gate changes."),
    "exams": (r"exam|neet|jee|cbse|tnpsc|admit card|results?", "campus", "Classroom",
              "Two classmates need to clarify an exam timetable."),
    "careers": (r"interview|hiring|recruitment|placement|jobs?", "interview", "Interview room",
                "A fresher explains one college project in an interview."),
    "rain": (r"rain|monsoon|weather|மழை", "office", "Office",
             "Tell a teammate politely that rain delayed your commute."),
    "cricket": (r"ipl|cricket|csk|t20|rcb|test match|கிரிக்கெட்", "story", "Cafe",
                "Friends watching cricket at a cafe misunderstand the score."),
    "cinema": (r"cinema|movie|trailer|box office|film", "story", "Cafe",
               "Friends mix up movie showtimes while ordering drinks."),
    "books": (r"books?|book fair", "story", "Bookshop",
              "Two friends try to find the correct edition of a book."),
}


def select(xml, history, fmt, now):
    recent = [row for row in history if row.startswith(fmt+"|")][-4:]
    for item in ET.fromstring(xml).findall("./channel/item")[:30]:
        try:
            age = now - parsedate_to_datetime(item.findtext("pubDate", ""))
        except (TypeError, ValueError, OverflowError):
            continue
        if not timedelta(0) <= age <= timedelta(hours=36):
            continue
        for name, (pattern, style, place, brief) in TOPICS.items():
            if any(f"|@{place}|" in row for row in recent):
                continue
            if re.search(r"\b(?:"+pattern+r")\b", item.findtext("title", ""), re.I):
                return name, style, place, brief


def current(history, fmt):
    if os.getenv("TREND_TOPICS", "").lower() != "true":
        return None
    try:
        with requests.get("https://trends.google.com/trending/rss?geo=IN",
                          timeout=7, stream=True) as response:
            response.raise_for_status()
            xml = next(response.iter_content(512000), b"")
            topic = select(xml, history, fmt, datetime.now(timezone.utc))
    except (requests.RequestException, ET.ParseError, ValueError):
        print("::notice::India Trends unavailable. Using lesson rotation.")
        return None
    if os.getenv("POSTER_DIAGNOSTICS"):
        print("::notice::India Trends checked - " + (topic[0] if topic else "rotation"))
    return topic


ZEN = "https://opencode.ai/zen/v1"
TARGET = "deepseek-ai/DeepSeek-V4.1-Flash-1214"


def catalog():
    response = requests.get(ZEN+"/models", timeout=8)
    response.raise_for_status()
    ids = {row["id"] for row in response.json()["data"] if isinstance(row.get("id"), str)}
    exact = TARGET in ids
    free = sorted(x for x in ids if re.fullmatch(r"deepseek-[a-z0-9.-]+-free", x, re.I))
    if os.getenv("POSTER_DIAGNOSTICS"):
        print(f"::notice::Zen catalog exact ID listed={exact}. DeepSeek free IDs: {', '.join(free) or 'none'}")
    return free


def zen_model():
    key = os.getenv("OPENCODE_API_KEY")
    model = os.getenv("ZEN_MODEL")
    if not (key and model) and os.getenv("CHECK_ZEN") != "true":
        return None
    try:
        free = catalog()
    except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError):
        print("::notice::Zen catalog unavailable")
        return None
    if not key or model not in free:
        return None

    def generate(prompt):
        response = requests.post(ZEN+"/chat/completions",
            headers={"Authorization": "Bearer "+key},
            json={"model": model, "messages": [{"role":"user","content":prompt}]},
            timeout=45, allow_redirects=False)
        response.raise_for_status()
        import json
        text = response.json()["choices"][0]["message"]["content"]
        return json.loads(text.strip().removeprefix("```json").removesuffix("```"))
    return generate


def deepseek_model():
    """Use only the official API for a direct key. Zen keys are separate."""
    import json
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key:
        return None
    model = os.getenv("DEEPSEEK_MODEL") or "deepseek-v4-flash"

    def generate(prompt):
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": (
                "Write original short dialogue for a Tamil-speaking audience. "
                "Keep JSON keys and speaker IDs exactly as specified. Output JSON only.")},
                {"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "max_tokens": 1800,
        }
        if model.startswith("deepseek-v4"):
            payload["thinking"] = {"type": "disabled"}
        r = requests.post("https://api.deepseek.com/chat/completions",
                          headers={"Authorization": "Bearer " + key},
                          json=payload, timeout=(8, 55), allow_redirects=False)
        r.raise_for_status()
        return json.loads(r.json()["choices"][0]["message"]["content"])
    return generate
