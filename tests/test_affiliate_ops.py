import sys,unittest
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from affiliate_ops.pipeline import build
class AffiliateTests(unittest.TestCase):
 def offer(self):
  return dict(id='d1',network='Digistore24',source_kind='verified_account_data',name='Research candidate',audience='makers',geography='AU',research_date='2026-11-15',evidence_url='https://merchant.test/terms',approved=True,affiliate_url='https://merchant.test/?signed=opaque',net_commission=10,commission_currency='AUD',refund_rate=.1,payout_delay_days=30,restrictions_reviewed=True)
 def test_unknown_approval_no_draft(self):
  o=self.offer();o['approved']=False;r=build([o],'makers',date(2026,11,15));self.assertEqual(r['drafts'][0]['status'],'research_draft_blocked')
 def test_preserve_link_disclosure_and_no_results_claim(self):
  o=self.offer();r=build([o],'makers',date(2026,11,15));d=r['drafts'][0];self.assertEqual(d['affiliate_url'],o['affiliate_url']);self.assertTrue(d['caption'].startswith('Ad / affiliate'));self.assertIsNone(d['income_received']);self.assertEqual(r['offers'][0]['conversion_confidence'],'unverified')
 def test_stale_missing_refunds_mismatch_block(self):
  o=self.offer();o['research_date']='2020-01-01';o['refund_rate']=None;r=build([o],'other',date(2026,11,15));self.assertEqual(r['drafts'][0]['status'],'research_draft_blocked');self.assertGreaterEqual(len(r['offers'][0]['blockers']),3)
 def test_repeat_identity_duplicate_rejected(self):
  o=self.offer();self.assertEqual(build([o],'makers',date(2026,11,15)),build([o],'makers',date(2026,11,15)))
  with self.assertRaises(ValueError):build([o,o],'makers')
