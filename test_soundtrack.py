import tempfile
import wave
import unittest
from unittest.mock import patch
from pathlib import Path

import post
import soundtrack


class AudioTests(unittest.TestCase):
    def test_score_and_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder)/"music.wav")
            def read(events):
                soundtrack.score(1, events, 0, path)
                with wave.open(path, "rb") as wav:
                    self.assertEqual(wav.getnframes(), soundtrack.RATE)
                    return wav.readframes(soundtrack.RATE)
            bed = read([])
            self.assertTrue(any(bed))
            self.assertNotEqual(read([dict(kind="answer",start=.4)]), bed)

    @patch.dict("os.environ", VOICE_ENGINE="gemini")
    @patch.object(post,"GEMINI_KEY",True)
    def test_retry_whole_reel(self):
        with patch.object(post,"render_story",side_effect=[post.SpeechUnavailable, "reel.mp4"]) as render:
            self.assertEqual(post.build_story_reel({}, "story"),"reel.mp4")
            self.assertEqual([call.args[-1] for call in render.call_args_list],[True,False])
