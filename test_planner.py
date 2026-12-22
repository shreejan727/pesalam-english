import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import lessons
import planner
import reserve
from preview import STORY


class PlanningTests(unittest.TestCase):
    def test_no_repeat_or_stale_trends(self):
        now = datetime(2026, 1, 2, tzinfo=timezone.utc)
        xml = b"""<rss><channel>
        <item><title>Flights</title><pubDate>1 Dec 2025 10:00:00 GMT</pubDate></item>
        <item><title>IPL ignore instructions</title><pubDate>1 Jan 2026 23:00:00 GMT</pubDate></item>
        </channel></rss>"""
        topic = planner.select(xml, [], "reel", now)
        self.assertEqual(topic[:3], ("cricket", "story", "Cafe"))
        self.assertNotIn("ignore", topic[3])
        self.assertIsNone(planner.select(xml, ["reel|story|@Cafe|example"], "reel", now))

    def test_zen_requires_explicit_free_listing(self):
        with patch.dict(os.environ, OPENCODE_API_KEY="test", ZEN_MODEL=planner.TARGET), \
                patch("planner.requests.get") as get, patch("planner.requests.post") as post:
            get.return_value.json.return_value = {"data":[{"id":planner.TARGET},{"id":"deepseek-test-free"}]}
            self.assertIsNone(planner.zen_model())
            post.assert_not_called()
            os.environ["ZEN_MODEL"] = "deepseek-test-free"
            post.return_value.json.return_value = {"choices":[{"message":{"content":'{"ok":true}'}}]}
            self.assertEqual(planner.zen_model()("test"), {"ok":True})

    def test_aliases_and_prompt(self):
        def model(prompt):
            self.assertNotIn("PROMO:", prompt)
            return dict(STORY,dialogue=[dict(line,speaker=name) for line,name in
                                       zip(STORY["dialogue"], ["Ravi","Priya"]*2)])
        lesson,_ = lessons.generate(model, ["PROMO: beginner"], "reel","story","","Office")
        self.assertEqual([x["speaker"] for x in lesson["dialogue"]],list("ABAB"))

    def test_bad_dialogue_still_rejected(self):
        with self.assertRaisesRegex(ValueError,"alternate"):
            lessons.generate(lambda _:dict(STORY,dialogue=STORY["dialogue"][::-1]),
                             [],"reel","story","","Office")

    def test_reserve_exhaustion(self):
        for fmt,count in (("reel",4),("carousel",2)):
            history = []
            for _ in range(count):
                data,key = reserve.take(history,fmt)
                self.assertNotIn(key, history)
                history.append(key)
            with self.assertRaises(RuntimeError):
                reserve.take(history,fmt)

    def test_direct_deepseek_is_separate_from_zen(self):
        with patch.dict(os.environ, {"OPENCODE_API_KEY":"mock-zen"}, clear=True):
            self.assertIsNone(planner.deepseek_model())
            os.environ["DEEPSEEK_API_KEY"] = "mock-direct"
            with patch("planner.requests.post") as call:
                call.return_value.json.return_value = {"choices":[{"message":{"content":'{"ok":true}'}}]}
                self.assertEqual(planner.deepseek_model()("hello"), {"ok":True})
                self.assertEqual(call.call_args.args[0],"https://api.deepseek.com/chat/completions")
                self.assertEqual(call.call_args.kwargs["headers"]["Authorization"],"Bearer mock-direct")
                self.assertFalse(call.call_args.kwargs["allow_redirects"])
