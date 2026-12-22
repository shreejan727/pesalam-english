import unittest
import studio
from did_go import lesson


class Rotation(unittest.TestCase):
    def test_cycle(self):
        history = ["reel|older",studio.PILOT]
        for expected in studio.VISUALS*2:
            history.append("carousel|quiz")
            self.assertEqual(studio.next_visual(history),expected)
            history.append("reel|story")

    def test_frames(self):
        for name in studio.VISUALS:
            for kind in ("hook","question","answer","line","phrase","cta"):
                seg = dict(start=0,kind=kind,text=lesson["phrase"],who="B",marks=[0,.3,.6],
                           cue="எப்படி சொல்வீங்க?",answer="B",choices=[lesson["wrong"],lesson["phrase"]])
                frame = studio.frame(dict(lesson,visual=name),seg,.7,15,0)
                self.assertEqual(frame.size,(1080,1920))
