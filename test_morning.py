import datetime
import unittest
import post


class Morning(unittest.TestCase):
    def test_slot(self):
        now = datetime.datetime(2026,12,23,12,tzinfo=post.IST)
        midnight = dict(timestamp="2026-12-22T19:14:44Z",media_product_type="REELS")
        morning = dict(timestamp="2026-12-23T03:30:00+0000",media_product_type="REELS")
        feed = dict(morning,media_product_type="FEED")
        self.assertIsNone(post.morning_reel([feed,midnight],now))
        self.assertEqual(post.morning_reel([feed,morning,midnight],now),morning)
