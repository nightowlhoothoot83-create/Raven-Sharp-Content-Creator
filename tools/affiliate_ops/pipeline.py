"""Evidence-only offer screening and review drafts. No network, spend or publishing."""
import argparse
import hashlib
import json
import math
import sqlite3
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

REQUIRED = ('id','network','name','audience','geography','research_date','evidence_url')

def https(value):
    p=urlsplit(value or '')
    return p.scheme=='https' and bool(p.hostname) and not p.username and not p.password

def evaluate(offer, audience, today=None):
    today=today or date.today()
    missing=[key for key in REQUIRED if not offer.get(key)]
    blockers=['Missing '+key for key in missing]
    if offer.get('source_kind')!='verified_account_data': blockers.append('Authenticated offer evidence unverified')
    if offer.get('approved') is not True: blockers.append('Advertiser approval unverified')
    if offer.get('audience')!=audience: blockers.append('Audience mismatch')
    if not https(offer.get('affiliate_url')): blockers.append('Exact authorised HTTPS affiliate link missing')
    if not https(offer.get('evidence_url')): blockers.append('Evidence URL missing')
    try:
        age=(today-date.fromisoformat(offer.get('research_date',''))).days
        if age<0 or age>30: blockers.append('Evidence date requires refresh')
    except ValueError: blockers.append('Invalid research date')
    for field in ('net_commission','refund_rate','payout_delay_days'):
        value=offer.get(field)
        if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or value<0:
            blockers.append('Unverified '+field)
    if isinstance(offer.get('refund_rate'),(int,float)) and offer['refund_rate']>1:
        blockers.append('Refund rate must be a fraction')
    if offer.get('commission_currency') is None: blockers.append('Commission currency missing')
    if offer.get('restrictions_reviewed') is not True: blockers.append('Channel restrictions unreviewed')
    actual=offer.get('conversion_evidence_type')=='actual' and https(offer.get('conversion_evidence_url'))
    # Unknown conversion evidence never becomes a fabricated conversion score.
    return {'offer':offer,'eligible_for_review':not blockers,'blockers':blockers,
            'conversion_confidence':'actual' if actual else 'unverified'}

def build(offers,audience,today=None):
    ids=[o.get('id') for o in offers]
    if len(set(ids))!=len(ids): raise ValueError('Duplicate offer IDs')
    evaluated=[evaluate(o,audience,today) for o in offers]
    # Compare money only within currency; no invented FX or EPC.
    evaluated.sort(key=lambda r:(not r['eligible_for_review'],r['offer'].get('commission_currency') or '',
        r['conversion_confidence']!='actual',r['offer'].get('payout_delay_days') if isinstance(r['offer'].get('payout_delay_days'),(int,float)) else float('inf'),
        -(r['offer'].get('net_commission') or 0) if isinstance(r['offer'].get('net_commission'),(int,float)) else 0))
    drafts=[]
    for row in evaluated:
        offer=row['offer']; link=offer.get('affiliate_url') if row['eligible_for_review'] else None
        campaign_id=hashlib.sha256(json.dumps({'offer':offer,'audience':audience},sort_keys=True).encode()).hexdigest()
        copy=offer.get('editorial_copy') or f"Research option for {audience}: {offer.get('name','Research candidate')}. Compare seller terms and suitability."
        drafts.append({'campaign_id':campaign_id,'offer_id':offer.get('id'),'status':'needs_review' if row['eligible_for_review'] else 'research_draft_blocked',
            'blockers':row['blockers'],'name':offer.get('name','Research candidate'),
            'buyer_task':offer.get('buyer_task'),'source_url':offer.get('evidence_url'),
            'posts':[{'platform':platform,'status':'needs_review' if row['eligible_for_review'] else 'blocked',
              'caption':'Ad / affiliate link: I may earn a commission if you buy. '+copy,
              'link':link,'placement':'direct link only if permitted' if platform in ('pinterest','facebook') else 'verify profile or description link eligibility',
              'publication_id':None} for platform in ('pinterest','facebook','instagram','youtube','tiktok')],
            'video_script':[offer.get('buyer_task') or 'Compare options for your task',copy,'Check current price, inclusions and refund terms. Affiliate disclosure must stay visible.'],
            'affiliate_url':link,'disclosure':'Ad / affiliate link: I may earn a commission if you buy.',
            'caption':f"Ad / affiliate link: I may earn a commission if you buy. Research option for {audience}: {offer.get('name','Research candidate')}. Review the seller’s current terms and suitability before buying." + (' '+link if link else ''),
            'ugc':{'status':'brief_only','format':'original product walkthrough',
              'instructions':['Use authorised product media or your own screen recording.','Show a real task and useful limitations.','Do not claim personal use or results without evidence.','Keep disclosure visible; review advertiser channel restrictions.'],
              'missing':['authorised media','verified product experience','creator/account suitability']},
            'publication':None,'conversions':None,'income_received':None})
    return {'schema_version':1,'status':'review_drafts_only','audience':audience,'offers':evaluated,'drafts':drafts,
      'ranking_policy':'Eligibility first; grouped by currency, actual conversion evidence, shortest payout delay, then net commission. No predicted earnings.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--audience',required=True);p.add_argument('--output',required=True)
    p.add_argument('--database',required=True)
    a=p.parse_args();daily(a.input,a.audience,a.database,a.output)


def daily(input_path, audience, database, output, today=None):
    """Durable local-feed daily entrypoint. Network ingestion deliberately absent."""
    raw=Path(input_path).read_bytes()
    if len(raw)>2_000_000: raise ValueError('Feed exceeds 2MB')
    offers=json.loads(raw)
    if not isinstance(offers,list) or len(offers)>200 or any(not isinstance(x,dict) for x in offers):
        raise ValueError('Expected at most 200 offer records')
    if any(x.get('source_kind') not in {'verified_account_data','public_proxy'} for x in offers):
        raise ValueError('Every record needs explicit source_kind')
    for offer in offers:
        if offer['source_kind']=='public_proxy': offer['approved']=False
    key=hashlib.sha256(raw+audience.encode()+str(today or date.today()).encode()).hexdigest()
    with sqlite3.connect(database) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY,status TEXT,attempts INTEGER,result TEXT,error TEXT)')
        row=db.execute('SELECT status,attempts,result FROM runs WHERE id=?',(key,)).fetchone()
        if row and row[0]=='completed':
            Path(output).write_text(row[2]);return json.loads(row[2])
        if row and row[1]>=3: raise ValueError('Failure queue: bounded attempts exhausted')
        if row and row[0]=='running': raise ValueError('Previous run interrupted: reconcile before retry')
        db.execute('INSERT INTO runs VALUES (?,?,1,NULL,NULL) ON CONFLICT(id) DO UPDATE SET attempts=attempts+1,status=excluded.status',(key,'running'));db.commit()
        try:
            result=build(offers,audience,today)
            for draft in result['drafts']:
                offer=next(o for o in offers if o['id']==draft['offer_id'])
                draft['renderer_payload']={'format':'portrait','headline':offer['name'],
                    'body':f"Research option for {audience}. Check current terms and limitations.",
                    'footer':draft['disclosure']}
            text=json.dumps(result,indent=2)+'\n';Path(output).write_text(text)
            db.execute('UPDATE runs SET status=?,result=?,error=NULL WHERE id=?',('completed',text,key))
        except Exception as exc:
            db.execute('UPDATE runs SET status=?,error=? WHERE id=?',('failed',type(exc).__name__,key));db.commit();raise
    return result

if __name__=='__main__':main()
