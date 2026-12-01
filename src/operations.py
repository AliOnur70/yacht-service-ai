"""Local operational diagnostics and request-scoped evidence export."""
import io
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from .pipeline import MODEL, PROMPT_VERSION, RULE_VERSION
from .report import comparison_pdf
from .store import now

VERSION='0.9.0'
SCENARIOS={
    'ac_maintenance':('AC maintenance','Normal comparison, missing availability and a later revision.'),
    'generator_repair':('Generator repair','Conflicting prices, different scope and incomplete availability.'),
    'electrical_maintenance':('Electrical maintenance','Valid quotes, irrelevant input and a simulated prompt injection.')
}

def load_scenario(key):
    if key not in SCENARIOS:
        raise ValueError('Choose a listed synthetic scenario')
    data=json.loads((Path(__file__).resolve().parent.parent/'data'/ (key+'.json')).read_text(encoding='utf-8'))
    if data.get('synthetic') is not True:
        raise ValueError('Only synthetic demonstrations are supported')
    return data

def system_status(db,token):
    db.actor(token)
    configured=bool(os.environ.get('OPENAI_API_KEY','').strip())
    row=db.db.execute("SELECT at,model,status FROM extraction_runs WHERE mode='live' ORDER BY rowid DESC LIMIT 1").fetchone()
    last=dict(row) if row else None
    checks=db.db.execute('PRAGMA quick_check(1)').fetchall()
    return {'version':VERSION,'python':sys.version.split()[0],'sqlite':sqlite3.sqlite_version,
            'database_ok':len(checks)==1 and checks[0][0]=='ok',
            'key_configured':configured,'model':MODEL,'last_live':last,
            'prompt_version':PROMPT_VERSION,'rule_version':RULE_VERSION,
            'formats':'Pasted text, text-based PDF (5 MB / 20 pages), structured manual capture',
            'scenario_count':len(SCENARIOS)}

def evidence_zip(db,token,rid):
    """Export one request only, with explicitly scoped audit events and no auth tables."""
    actor=db.actor(token,{'coordinator','approver'})
    req=db.request(token,rid)
    sources=db.sources(token,rid)
    briefs=[dict(r) for r in db.db.execute('SELECT * FROM briefs WHERE request_id=? ORDER BY rowid',(rid,))]
    approval=db.approval_record(token,rid)
    current=db.comparison(token,rid)
    reviews=[]; runs=[]
    ids={rid}
    buffer=io.BytesIO()
    def as_json(obj):
        return json.dumps(obj,ensure_ascii=False,indent=2).encode('utf-8')
    with ZipFile(buffer,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('request.json',as_json(req))
        z.writestr('current-comparison.json',as_json(current))
        z.writestr('sources/registry.json',as_json(sources))
        for s in sources:
            sid=s['id']
            if not re.fullmatch(r'SRC-[a-f0-9]+',sid):
                raise ValueError('Unexpected source identifier')
            ids.add(sid)
            z.writestr('sources/'+sid+'.txt',s['content'].encode('utf-8'))
            if s['kind']=='pdf':
                z.writestr('sources/'+sid+'.pdf',db.original_pdf(token,sid))
            candidates=db.candidates(token,sid)
            attempts=db.runs(token,sid)
            reviews.extend(candidates); runs.extend(attempts)
            ids.update(c['id'] for c in candidates)
            ids.update(r['id'] for r in attempts)
        z.writestr('reviews.json',as_json(reviews))
        z.writestr('extraction-runs.json',as_json(runs))
        z.writestr('approval.json',as_json(approval))
        acknowledgments=[dict(r) for r in db.db.execute('SELECT * FROM exception_acknowledgments WHERE request_id=? ORDER BY rowid',(rid,))]
        ids.update(r['id'] for r in acknowledgments)
        z.writestr('exception-acknowledgments.json',as_json(acknowledgments))
        for b in briefs:
            bid=b['id']
            if not re.fullmatch(r'BRF-[a-f0-9]+',bid):
                raise ValueError('Unexpected brief identifier')
            ids.add(bid)
            payload=json.loads(b['payload'])
            z.writestr('briefs/'+bid+'.json',as_json({'id':bid,'current':bool(b['current']),'created_at':b['created_at'],'comparison':payload}))
            z.writestr('briefs/'+bid+'.pdf',comparison_pdf(payload,req,b,approval if approval and approval['brief_id']==bid else None))
        with db.db:
            db.audit(actor,'evidence_exported',rid,new={'sources':len(sources),'briefs':len(briefs)})
        audit=[r for r in db.audit_history(token) if r['entity'] in ids]
        z.writestr('audit.json',as_json(audit))
        z.writestr('manifest.json',as_json({'version':VERSION,'request_id':rid,'exported_at':now(),
            'sources':len(sources),'briefs':len(briefs),'review_fields':len(reviews),'extraction_attempts':len(runs),
            'audit_events':len(audit),'scope':'One request; no account, session, environment or API configuration tables.',
            'limitations':'Current records and saved snapshots; source content is retained verbatim. Inspect before sharing.'}))
        z.writestr('README.txt','YachtService AI evidence package\nOne request only. Original source content, reviewed fields, run records, exception notes, saved comparisons and related audit events. No account/session database or API key configuration is included. Source documents and free-text notes may themselves contain confidential content; review the archive before sharing. This is not a full database backup.\n')
    return buffer.getvalue()
