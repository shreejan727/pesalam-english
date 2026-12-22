"""Offline sample. Requires FFmpeg with flite. No uploads or API requests."""
from pathlib import Path
import sys
import post
import lessons

STORY = dict(hook="A voice note to the wrong group?",scene="Office",
    phrase="Can you delete it?", tamil="அதை நீக்க முடியுமா?",meaning="Ask someone to remove a message.",
    caption="What would you do?",hashtags=["#English","#Tamil","#Practice","#Learn","#Speak"])
STORY["dialogue"] = [dict(speaker=s,text=t) for s,t in zip("ABAB",[
    "I sent my singing to the office group!",
    "Can you delete it?",
    "Too late. My boss just replied.",
    "He wants an encore!"])]
QUIZ = dict(STORY, scene="Cafe", hook="Which reply sounds right?",phrase="She works here.",
    tamil="அவள் இங்கே வேலை செய்கிறாள்.",wrong="She work here.",
    meaning="With she, add s to work in the present simple.",
    dialogue=[dict(speaker=s,text=t) for s,t in zip("ABAB",[
    "Is Meena visiting today?", "She works here.", "Since when?", "Since Monday. She's your new manager!"])])


METRO = dict(STORY, scene="Metro", hook="Wait! Was that our stop?",
    phrase="We missed our stop.", tamil="நாம் இறங்க வேண்டிய இடத்தைத் தாண்டிவிட்டோம்.",
    meaning="We stayed on the train too long.",
    dialogue=[dict(speaker=s,text=t) for s,t in zip("ABAB",[
    "Why is my college getting smaller?", "We missed our stop.",
    "Can we get off here?", "Yes! Let's take the train back."])])
MARKET = dict(STORY, scene="Market", hook="What does half a dozen mean?",
    phrase="Just six, please.", tamil="ஆறு மட்டும் போதும்.", meaning="Half a dozen means six.",
    dialogue=[dict(speaker=s,text=t) for s,t in zip("ABAB",[
    "I'd like half a dozen apples.", "Do you want six or twelve?",
    "Just six, please.", "Good! I only have six left."])])
AIRPORT = dict(STORY, scene="Airport", hook="Same suitcase. Wrong name!",
    phrase="Is this yours?", tamil="இது உங்களுடையதா?", meaning="Ask who owns something.",
    dialogue=[dict(speaker=s,text=t) for s,t in zip("ABAB",[
    "This bag has your name on it.", "Is this yours?",
    "Yes! How did you know?", "Your photo is on the tag!"]) ])


def offline(text,path,who,*args,cast=None):
    Path("speech.txt").write_text(text)
    voice = "slt" if who=="B" else "rms"
    post.run(["ffmpeg","-y","-f","lavfi","-i",f"flite=textfile=speech.txt:voice={voice}",path])
    return []


if __name__ == "__main__":
    import tempfile, contextlib
    sample = sys.argv[1] if len(sys.argv)>1 else "story"
    data = {"story":STORY,"quiz":QUIZ,"metro":METRO,"market":MARKET,"airport":AIRPORT}[sample]
    style = "quiz" if sample=="quiz" else "story"
    lessons.validate(data,"reel",style,[])
    dest = Path(sample+".mp4").resolve()
    if "--neural" not in sys.argv:
        post.GEMINI_KEY = None
        post.tts = offline
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        post.build_story_reel(data,style,out=str(dest))
