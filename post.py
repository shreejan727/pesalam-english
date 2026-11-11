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
