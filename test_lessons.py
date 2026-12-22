import contextlib
import os
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import lessons
import post
from preview import STORY, QUIZ


def cards():
    pairs = [
        ("I'm on my way.", "நான் வந்துகொண்டிருக்கிறேன்."),
        ("Where are you?", "நீ எங்கே இருக்கிறாய்?"),
        ("I'm almost there.", "கிட்டத்தட்ட வந்துவிட்டேன்."),
        ("Wait for me.", "எனக்காகக் காத்திரு."),
        ("I can see you.", "எனக்கு உன்னைத் தெரிகிறது."),
    ]
    return dict(hook="Running late for class?", scene="Classroom",
                items=[dict(phrase=p, tamil=t, example=p+" It's me.", meaning="Use this with a friend.") for p,t in pairs],
                caption="Try one with a friend.", hashtags=STORY["hashtags"])


class Tests(unittest.TestCase):
    def test_duplicates(self):
        key = lessons.validate(STORY,"reel","story",[])
        for old in [key,"CAN YOU DELETE IT!", "Can you delete it!"]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                lessons.validate(STORY,"reel","story",[old])

    def test_near_repeat(self):
        with self.assertRaises(ValueError):
            lessons.validate(STORY,"reel","story",["Voice note to the wrong group"])

    def test_contract(self):
        for change in [dict(tamil="Hello"),dict(caption="DM for my guide"),dict(dialogue=[]),
                       dict(wrong=QUIZ["phrase"]),dict(phrase="I like this.")]:
            with self.assertRaises(ValueError):
                lessons.validate(dict(QUIZ,**change),"reel","quiz",[])

    @patch("locations.pick", return_value="Cafe")
    def test_retry(self, pick):
        with patch("post.gemini_json",side_effect=[{},QUIZ]) as model:
            result,_ = lessons.generate(model,[],"reel","quiz","school")
            self.assertEqual(result["phrase"], QUIZ["phrase"])

    def test_switch(self):
        with patch.object(post,"POST_TYPE","promo"),patch.dict(os.environ,ENABLE_PROMOS="false"):
            self.assertIsNone(post.promotion([]))
        with patch.object(post,"POST_TYPE","auto"),patch.object(post,"PROMO_EVERY",3),patch.dict(os.environ,ENABLE_PROMOS="true"):
            self.assertTrue(post.promotion(["old"]*401))
            self.assertFalse(post.promotion(["old"]*402))

    def test_rotation(self):
        for fmt,sequence in lessons.ROTATION.items():
            self.assertEqual(set(sequence),set(lessons.STYLES))
            self.assertEqual(lessons.choose(["reel|story|hello"],fmt),sequence[int(fmt=="reel")])

    @patch("locations.pick", return_value="Classroom")
    def test_dry_run(self, pick):
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp), \
                patch.multiple(post, DRY_RUN=True, POST_FORMAT="carousel", GEMINI_KEY=True), \
                patch.dict(os.environ, LESSON_STYLE="campus",ENABLE_PROMOS="false"), \
                patch.object(post,"gemini_json",return_value=cards()), \
                patch.object(post,"post_carousel") as upload:
            post.main()
            upload.assert_not_called()
            self.assertFalse(os.path.exists("used.json"))
            for i in range(7):
                with Image.open(f"slide{i}.jpg") as im:
                    im.load()
                    self.assertEqual(im.size,(1080,1350))


class LocationTests(unittest.TestCase):
    def test_separate_history_and_recency(self):
        import locations
        feed = ["legacy", "reel|story|old hook|old phrase"]
        for place in ("Metro", "Airport", "Market", "Cafe"):
            feed.extend([f"reel|story|@{place}|test", "carousel|campus|@Classroom|x"])
        self.assertEqual(locations.pick(feed, "reel", "travel"), "Metro")
        self.assertNotIn(locations.pick(feed, "reel", "story"),
                         ("Metro", "Airport", "Market", "Cafe"))
        self.assertNotEqual(locations.pick(feed, "carousel", "campus"), "Classroom")

    def test_setting_enforced_on_retry(self):
        from preview import METRO
        with patch("locations.pick", return_value="Metro"), \
                patch("post.gemini_json", side_effect=[STORY, METRO]) as model:
            data, key = lessons.generate(model, [], "reel", "travel", "")
            self.assertEqual(data["scene"], "Metro")
            self.assertEqual(model.call_count, 2)
            self.assertIn("Chennai Metro", model.call_args.args[0])
            self.assertTrue(key.startswith("reel|travel|@Metro|"))

    def test_location_art(self):
        import locations
        import studio
        frames = set()
        for place in locations.BRIEFS:
            wide = studio.scene(place, 0, 2, None, 1, 0)
            close = studio.scene(place, 0, 3, "B", .4, .6, True)
            self.assertEqual(close.size, (1080, 1920))
            frames.add(wide.crop((0, 230, 1080, 815)).resize((8,8)).tobytes())
        self.assertEqual(len(frames), len(locations.BRIEFS))


class VoiceTests(unittest.TestCase):
    @patch("post.time.sleep")
    @patch("edge_tts.Communicate", side_effect=ConnectionError)
    def test_no_robotic_fallback_or_mid_reel_switch(self, communicate, sleep):
        with self.assertRaisesRegex(RuntimeError, "publication stopped"):
            post.tts("Hello!", "unused.mp3", "A", cast={"A": "en-IN-PrabhatNeural"})
        self.assertEqual(communicate.call_count, 3)
        self.assertEqual({c.args[1] for c in communicate.call_args_list}, {"en-IN-PrabhatNeural"})

    def test_neural_boundary_and_cast(self):
        async def stream():
            yield {"type":"audio", "data":b"x"*2000}
            yield {"type":"WordBoundary", "offset":1500000}
        with tempfile.TemporaryDirectory() as tmp, patch("edge_tts.Communicate") as voice, \
                patch("post.media_duration",return_value=1):
            voice.return_value.stream.side_effect = stream
            cast = {}
            self.assertEqual(post.tts("Hi!", tmp+"/test.mp3", "B", cast=cast), [0.15])
            self.assertEqual(cast["B"], post.VOICES["B"])
