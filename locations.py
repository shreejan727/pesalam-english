"""Pick a location before writing the lesson so scripts and artwork agree."""
import random

BRIEFS = {
    "Metro": "Inside a moving Chennai Metro train. Use the doors, stop names or a missed connection.",
    "Office": "At a shared desk with an open laptop. Solve a work problem between colleagues.",
    "Classroom": "At a college blackboard with textbooks. Build around an assignment or class mix-up.",
    "Market": "At a fruit stall. Ravi is shopping and Priya is selling fruit.",
    "Airport": "At a departure gate with luggage. Use a boarding or baggage dilemma.",
    "Bookshop": "Between shelves of books. One person is trying to find or return a title.",
    "Cafe": "In a busy cafe. Use a drink order, a bill or a mix-up between friends.",
    "Video call": "A split-screen call from two separate rooms. Build the exchange around the call.",
    "Interview room": "Across a hiring desk. Priya is interviewing Ravi for his first job.",
}
POOLS = {
    "interview": ("Interview room", "Video call"),
    "office": ("Office", "Video call"),
    "travel": ("Metro", "Airport"),
    "phone": ("Video call",),
    "campus": ("Classroom", "Bookshop", "Cafe"),
}
GENERAL = tuple(place for place in BRIEFS if place not in ("Interview room", "Video call"))


def pick(history, fmt, style):
    pool = POOLS.get(style, GENERAL)
    # Track the two feeds separately so an evening post can't hide a repeated morning set.
    recent = [row.split("|")[2][1:] for row in reversed(history)
              if row.startswith(fmt+"|") and row.count("|") >= 2 and row.split("|")[2].startswith("@")]
    unseen = [place for place in pool if place not in recent[:4]]
    if unseen:
        return random.choice(unseen)
    return max(pool, key=recent.index)
