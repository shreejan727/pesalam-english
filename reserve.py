"""Reviewed lessons for provider outages. Never reuse a published reserve lesson."""
import lessons

STORIES = [
    ("Metro","The doors just closed!", "When's the next train?", "அடுத்த ரயில் எப்போது வரும்?",
     "Ask when another train will arrive.",
     ["We missed it by two seconds!", "When's the next train?",
      "In three minutes.", "Good. This time, let's put our phones away."]),
    ("Cafe","Two coffees, one wallet at home!", "It's on me.", "நான் பணம் கொடுக்கிறேன்.",
     "You're offering to pay for someone.",
     ["I left my wallet at home.", "It's on me.",
      "Can I get the next one?", "Deal. I'm ordering cake next time!"]),
    ("Classroom","Did you bring the wrong notebook?", "Can we share?", "நாம் இருவரும் பகிர்ந்து கொள்ளலாமா?",
     "Ask to use something together.",
     ["I brought my recipe book to maths class.", "Can we share?",
      "Sure. Want my cake recipe?", "I meant my maths book!"]),
    ("Office","Your boss wants the file now!", "Give me a minute.", "எனக்கு ஒரு நிமிடம் கொடுங்கள்.",
     "Ask for a little time.",
     ["Is the report ready?", "Give me a minute.", "What's missing?", "The attachment. Again!"]),
]
CARDS = [
    ("Bookshop","Looking for a book?",
     [("I'm looking for", "நான் தேடுகிறேன்", "Say what you need.", "I'm looking for a picture book."),
      ("Who wrote it?", "அதை எழுதியவர் யார்?", "Ask for the author's name.", "I like this story. Who wrote it?"),
      ("Is it in stock?", "அது கையிருப்பில் உள்ளதா?", "Check if the shop has it.", "Is it in stock? I need it today."),
      ("Can I order it?", "நான் அதை முன்பதிவு செய்யலாமா?", "Ask the shop to get it.", "Can I order it? I can wait."),
      ("I'll take it.", "நான் இதை வாங்கிக்கொள்கிறேன்.", "Say you've decided to buy it.", "This is perfect. I'll take it.")]),
    ("Market","Buying fruit without the confusion?",
     [("How much per kilo?", "ஒரு கிலோ என்ன விலை?", "Ask about the price.", "These apples look good. How much per kilo?"),
      ("Are these ripe?", "இவை பழுத்துள்ளனவா?", "Check if fruit is ready to eat.", "Are these ripe? We need them today."),
      ("Half a kilo, please.", "அரை கிலோ கொடுங்கள்.", "Ask for five hundred grams.", "Half a kilo, please. That's enough."),
      ("No bag, thanks.", "பை வேண்டாம், நன்றி.", "Politely decline a bag.", "No bag, thanks. I have one."),
      ("Can I pay by card?", "நான் அட்டையால் பணம் செலுத்தலாமா?", "Check a payment option.", "Can I pay by card? I have no cash.")])
]


def take(history, fmt):
    for place, hook, *details in STORIES if fmt == "reel" else CARDS:
        if any(hook.casefold() in row.casefold() for row in history):
            continue
        data = dict(scene=place, hook=hook, caption="How would you reply in this situation?",
                    hashtags=["#SpokenEnglish","#Tamil","#LearnEnglish","#DailyEnglish","#PesalamEnglish"])
        if fmt == "reel":
            phrase, tamil, meaning, lines = details
            data.update(phrase=phrase, tamil=tamil, meaning=meaning,
                        dialogue=[dict(speaker=s,text=t) for s,t in zip("ABAB",lines)])
        else:
            data["items"] = [dict(phrase=p,tamil=t,meaning=m,example=e) for p,t,m,e in details[0]]
        try:
            return data, lessons.validate(data, fmt, "story", history)
        except ValueError:
            continue
    raise RuntimeError("No unused reserve lessons remain")
