import json,sqlite3,tempfile,unittest,sys
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from affiliate_ops.pipeline import daily
from affiliate_ops.render import render

class DailyTests(unittest.TestCase):
 def test_proxy_is_blocked_and_replay_has_one_record(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);feed=p/'feed.json';db=p/'jobs.db';out=p/'result.json'
   feed.write_text(json.dumps([dict(id='real',network='digistore24',name='Marketplace research',audience='buyers',geography='AU',research_date='2026-12-29',evidence_url='https://www.digistore24.com/affiliates/',source_kind='public_proxy',approved=True)]))
   r=daily(feed,'buyers',db,out,date(2026,12,29));self.assertFalse(r['offers'][0]['eligible_for_review']);self.assertIsNone(r['drafts'][0]['affiliate_url'])
   self.assertEqual(r,daily(feed,'buyers',db,out,date(2026,12,29)))
   with sqlite3.connect(db) as c:self.assertEqual(c.execute('select count(*),max(attempts) from runs').fetchone(),(1,1))
   assets=render(r,p/'assets',video=False);self.assertEqual(len(assets),4)
 def test_repeated_failure_is_bounded(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);feed=p/'feed.json';db=p/'jobs.db';out=p/'out.json'
   feed.write_text(json.dumps([{'id':'dup','source_kind':'public_proxy'}]*2))
   for _ in range(3):
    with self.assertRaises(ValueError):daily(feed,'buyers',db,out)
   with self.assertRaisesRegex(ValueError,'Failure queue'):daily(feed,'buyers',db,out)
   with sqlite3.connect(db) as c:self.assertEqual(c.execute('select status,attempts from runs').fetchone(),('failed',3))
 def test_interrupted_run_does_not_blindly_retry(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);feed=p/'feed.json';db=p/'jobs.db';out=p/'out.json';feed.write_text('[]')
   daily(feed,'buyers',db,out)
   with sqlite3.connect(db) as c:c.execute("update runs set status='running'")
   with self.assertRaisesRegex(ValueError,'reconcile'):daily(feed,'buyers',db,out)
