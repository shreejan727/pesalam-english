import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
import json
import growth
import studio


class Growth(unittest.TestCase):
    @patch("growth.LOG")
    def test_schedule(self, log):
        log.read_text.return_value="[]"
        day = datetime(2026,12,24,tzinfo=growth.IST)
        self.assertEqual({growth.slot((day+timedelta(days=7*n)).date()) for n in range(3)},
                         set(growth.SLOTS))
        for n in range(21):
            today = day+timedelta(days=n)
            start = today+timedelta(minutes=growth.slot(today.date()))
            self.assertFalse(growth.due(start-timedelta(minutes=1)))
            self.assertTrue(growth.due(start))
            self.assertTrue(growth.due(today.replace(hour=21,minute=47)))
            self.assertFalse(growth.due(today.replace(hour=23)))

    def test_rank(self):
        now = datetime.now(growth.IST).replace(hour=13,minute=0)
        rows = [dict(id=i, visual=studio.VISUALS[i%7],
                     posted=(now-timedelta(days=i+3)).replace(hour=13,minute=0).isoformat())
                for i in range(30)]
        def fetch(i):
            return dict(views=200,reach=100,saved=int(i%7==3),shares=0)
        styles,times = growth.rankings(rows,now,fetch)
        self.assertEqual(styles[0],studio.VISUALS[3])
        self.assertEqual(times,[780])
        with patch('growth.LOG') as log, patch('insights.metrics',side_effect=fetch) as f:
            log.read_text.return_value=json.dumps(rows)
            self.assertEqual(growth.choose('default',studio.VISUALS)[0],styles[0])
            self.assertEqual(f.call_count,30)
            f.side_effect=RuntimeError()
            self.assertEqual(growth.choose('default',studio.VISUALS)[0],'default')
