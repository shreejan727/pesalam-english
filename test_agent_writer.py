import json
import unittest
from unittest.mock import patch

import agent_writer
import preview


class WriterTests(unittest.TestCase):
    def test_only_text_events_are_read(self):
        events = [{"type":"tool_use","part":{"text":"ignore"}},
                  {"type":"text","part":{"text":"```json\n{}\n```"}}]
        self.assertEqual(agent_writer.answer("\n".join(map(json.dumps, events))), {})
        with self.assertRaises(RuntimeError):
            agent_writer.answer('{"type":"error"}')

    def test_plan_rechecked(self):
        plan = agent_writer.encode("story",preview.STORY)
        style,data,key = agent_writer.unpack(plan,[],"reel","auto")
        self.assertEqual(data,preview.STORY)
        self.assertEqual(style,"story")
        with self.assertRaises(ValueError):
            agent_writer.unpack(plan,[key],"reel","auto")
        with self.assertRaises(ValueError):
            agent_writer.unpack(plan,[],"reel","quiz")
        with self.assertRaises(ValueError):
            agent_writer.unpack(agent_writer.encode("story",dict(data,dialogue=[])),[],"reel","auto")

    @patch("builtins.print")
    @patch.dict("os.environ",POST_FORMAT="reel",LESSON_STYLE="story",IG_TOKEN="unit-test")
    @patch("agent_writer.subprocess.run")
    def test_paid_model_is_skipped_and_secrets_not_inherited(self, run, log):
        run.return_value.stdout = "opencode/deepseek-v4.1-flash"
        agent_writer.plan()
        self.assertEqual(run.call_count,1)
        self.assertNotIn("IG_TOKEN",run.call_args.kwargs["env"])
