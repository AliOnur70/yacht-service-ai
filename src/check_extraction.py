"""Evaluate candidate extraction against known synthetic values; no approvals are performed."""
import argparse
import json
import secrets
import tempfile
from pathlib import Path

from .pipeline import Pipeline, OfflineProvider, OpenAIProvider

EXPECTED = [
    {'price':'1250','currency':'EUR','price_basis':'fixed total','availability':'December 3'},
    {'price':'95','currency':'EUR','price_basis':'/hour','availability':None},
    {'price':'1100','currency':'EUR','price_basis':'fixed total','availability':'December 4'},
]


def evaluate(live=False):
    import fitz
    data = json.loads((Path(__file__).parents[1]/'data/ac_maintenance.json').read_text())
    provider = OpenAIProvider() if live else OfflineProvider()
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        db = Pipeline(Path(tmp)/'check.db')
        try:
            password = secrets.token_urlsafe(24)
            db.bootstrap_user('checker',password,'coordinator')
            token = db.login('checker',password)
            rid = db.create_request(token,**data['request'],authorized=True)
            for i, quote in enumerate(data['quotes']):
                if i==2:
                    with fitz.open() as doc:
                        doc.new_page().insert_text((72,72),quote['content'])
                        raw = doc.tobytes()
                    sid = db.register_pdf(token,rid,quote['vendor'],'Synthetic quote C.pdf',raw,authorized=True)
                else:
                    sid = db.register_source(token,rid,**quote,authorized=True)
                try:
                    db.extract(token,sid,provider,allow_external=live)
                except ValueError:
                    results.append({'vendor':quote['vendor'],'error':'Extraction failed; check local API configuration'})
                    continue
                fields = {c['field']:c['proposed'] for c in db.candidates(token,sid)}
                checks = {f:{'expected':v,'actual':fields[f],'passed':fields[f]==v} for f,v in EXPECTED[i].items()}
                run = db.runs(token,sid)[-1]
                results.append({'vendor':quote['vendor'],'model':run['model'],'elapsed_seconds':round(run['elapsed'],3),
                                'checks':checks,'candidate_status':'pending','guardrail_flags':json.loads(run['issues'])})
        finally:
            db.close()
    passed = sum(c['passed'] for r in results for c in r.get('checks',{}).values())
    total = sum(map(len,EXPECTED))
    return {'mode':'live' if live else 'offline','passed':passed,'total':total,'results':results,
            'note':'Exact-match checks on 12 selected candidate fields; not a full semantic accuracy or latency study. No human approvals simulated.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Send only the fictional fixture data to the configured OpenAI API')
    args=parser.parse_args()
    report=evaluate(args.live)
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report['passed']==report['total'] else 1)
