"""Persistent domain foundation; extraction and web integration are separate stages."""
import hashlib
import hmac
import json
import secrets
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import uuid4


PRICE_LINE = re.compile(r'^\s*(?:price|total|rate)\s*:\s*(\d[\d,.]*)\s*([A-Z]{3})', re.I)

def conflicting_labeled_prices(content):
    """Conservative single-price policy; not a general quote parser."""
    prices={(m[1],m[2].upper()) for line in content.splitlines() if (m:=PRICE_LINE.match(line))}
    return len(prices)>1


class PolicyError(ValueError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 310_000).hex()


SCHEMA = '''
CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, salt TEXT NOT NULL,
    password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('coordinator','approver','viewer')));
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES users,
    expires TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY, yacht TEXT, category TEXT NOT NULL,
    summary TEXT NOT NULL, source_label TEXT NOT NULL, received_at TEXT NOT NULL,
    coordinator TEXT NOT NULL REFERENCES users, status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES requests,
    vendor TEXT NOT NULL, label TEXT NOT NULL, received_at TEXT NOT NULL, content TEXT NOT NULL,
    sha256 TEXT NOT NULL, kind TEXT NOT NULL, revision_of TEXT REFERENCES sources,
    duplicate_of TEXT REFERENCES sources, active INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS source_exclusions(source_id TEXT PRIMARY KEY REFERENCES sources, actor TEXT NOT NULL REFERENCES users, reason TEXT NOT NULL, excluded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pdf_originals(source_id TEXT PRIMARY KEY REFERENCES sources, original BLOB NOT NULL, pages INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS briefs(id TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES requests, payload TEXT NOT NULL, current INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES sources,
    field TEXT NOT NULL, proposed TEXT, evidence TEXT, line INTEGER, status TEXT NOT NULL,
    reviewed_value TEXT, reviewed_evidence TEXT, reviewed_line INTEGER, UNIQUE(source_id,field));
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL,
    action TEXT NOT NULL, entity TEXT NOT NULL, old TEXT, new TEXT, at TEXT NOT NULL,
    version TEXT NOT NULL);
'''
FIELDS = {'scope','price','currency','price_basis','availability','duration','exclusions','terms','vendor'}
TRANSITIONS = {'Open': {'Collecting Quotes'}, 'Collecting Quotes': {'Review Needed'},
               'Review Needed': {'Ready for Decision'}, 'Ready for Decision': {'Approved'},
               'Approved': {'Closed'}, 'Closed': set()}
NEXT = {'Open':'Register quotes','Collecting Quotes':'Collect more quotes',
        'Review Needed':'Extract and review active quotes','Ready for Decision':'Human decision',
        'Approved':'Close request','Closed':'No further action'}


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def audit(self, actor, action, entity, old=None, new=None):
        self.db.execute('INSERT INTO audit(actor,action,entity,old,new,at,version) VALUES(?,?,?,?,?,?,?)',
                        (actor,action,entity,json.dumps(old),json.dumps(new),now(),'domain-v1'))

    def bootstrap_user(self, username, password, role):
        """Local administrator setup only; never expose as a public route."""
        if not username.strip() or len(password) < 12 or role not in {'coordinator','approver','viewer'}:
            raise ValueError('Invalid account configuration')
        salt = secrets.token_hex(16)
        with self.db:
            self.db.execute('INSERT INTO users VALUES(?,?,?,?)',(username,salt,password_hash(password,salt),role))
            self.audit('local-admin','user_created',username,new={'role':role})

    def login(self, username, password):
        user = self.db.execute('SELECT * FROM users WHERE username=?',(username,)).fetchone()
        actual = password_hash(password, user['salt'] if user else '00'*16)
        if not user or not hmac.compare_digest(actual,user['password_hash']):
            self.deny('anonymous','login','authentication')
        token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc)+timedelta(hours=8)).isoformat()
        with self.db:
            self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),username,expires))
            self.audit(username,'login','authentication')
        return token

    def deny(self, actor, action, entity):
        with self.db:
            self.audit(actor,'denied',entity,new={'action':action})
        raise PolicyError('Action not authorized')

    def actor(self, token, roles=None):
        user = self.db.execute('SELECT u.username,u.role FROM sessions s JOIN users u ON u.username=s.username WHERE s.token_hash=? AND s.expires>?',
                               (digest(token or ''),now())).fetchone()
        if not user or (roles and user['role'] not in roles):
            self.deny(user['username'] if user else 'anonymous','access','workspace')
        return user['username']

    def logout(self, token):
        actor = self.actor(token)
        with self.db:
            self.db.execute('DELETE FROM sessions WHERE token_hash=?',(digest(token),))
            self.audit(actor,'logout','authentication')

    def request(self, token, request_id):
        self.actor(token)
        row = self.db.execute('SELECT * FROM requests WHERE id=?',(request_id,)).fetchone()
        if not row:
            raise ValueError('Unknown request')
        return dict(row) | {'next_action':NEXT[row['status']]}

    def create_request(self, token, category, summary, yacht=None, source_label='Synthetic request', authorized=False):
        actor = self.actor(token, {'coordinator'})
        if authorized is not True:
            self.deny(actor,'unauthorized_input','request')
        if not category.strip() or not summary.strip() or len(summary)>10000:
            raise ValueError('Category and bounded summary required')
        rid = 'SR-'+uuid4().hex[:12]
        with self.db:
            self.db.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?)',
                            (rid,yacht,category,summary,source_label,now(),actor,'Open'))
            self.audit(actor,'request_created',rid,new={'status':'Open'})
        return rid

    def _status(self, actor, rid, old, new):
        self.db.execute('UPDATE requests SET status=? WHERE id=?',(new,rid))
        self.audit(actor,'status_changed',rid,old,new)

    def register_source(self, token, rid, vendor, label, content, revision_of=None, authorized=False, pdf_bytes=None, pages=None, manual_values=None):
        actor = self.actor(token, {'coordinator'})
        if authorized is not True:
            self.deny(actor,'unauthorized_input',rid)
        req = self.request(token,rid)
        if req['status'] in {'Approved','Closed'}:
            self.deny(actor,'source_after_decision',rid)
        if not vendor.strip() or not label.strip() or not content.strip() or len(content)>100000:
            raise ValueError('Vendor, label and bounded source text required')
        if manual_values is not None and (pdf_bytes is not None or set(manual_values)!=FIELDS):
            raise ValueError('Invalid manual source fields')
        if len(vendor)>200 or len(label)>200:
            raise ValueError('Vendor and source labels must not exceed 200 characters')
        if manual_values is not None:
            for field,item in manual_values.items():
                if item is None:
                    continue
                value,evidence,line=item
                lines=content.splitlines()
                if not value or not evidence or type(line) is not int or not 1<=line<=len(lines) or evidence!=lines[line-1] or value not in evidence:
                    raise ValueError('Manual field lacks supporting capture record')
        kind='manual' if manual_values is not None else 'pdf' if pdf_bytes is not None else 'text'
        vendor = vendor.strip()
        old = self.db.execute('SELECT * FROM sources WHERE id=?',(revision_of,)).fetchone() if revision_of else None
        if revision_of and (not old or old['request_id']!=rid or old['vendor']!=vendor or not old['active']):
            raise ValueError('Revision must reference the active quote for this vendor and request')
        current = self.db.execute('SELECT * FROM sources WHERE request_id=? AND vendor=? AND active=1',(rid,vendor)).fetchone()
        if pdf_bytes is not None and (not isinstance(pdf_bytes, bytes) or not 1<=pages<=20):
            raise ValueError('Invalid PDF metadata')
        hashed = hashlib.sha256(pdf_bytes).hexdigest() if pdf_bytes is not None else digest(content)
        duplicate = self.db.execute('SELECT id FROM sources WHERE request_id=? AND vendor=? AND sha256=? ORDER BY rowid LIMIT 1',(rid,vendor,hashed)).fetchone()
        # Identical active source is a duplicate; reverting to an older version is a new revision.
        is_duplicate = bool(duplicate and (not revision_of or old['sha256']==hashed))
        if current and not revision_of and not is_duplicate:
            raise ValueError('New quote for existing vendor must identify the revision')
        sid = 'SRC-'+uuid4().hex[:12]
        with self.db:
            self.db.execute('INSERT INTO sources VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                            (sid,rid,vendor,label,now(),content,hashed,kind,revision_of,duplicate['id'] if is_duplicate else None,int(not is_duplicate)))
            if pdf_bytes is not None:
                self.db.execute('INSERT INTO pdf_originals VALUES(?,?,?)',(sid,pdf_bytes,pages))
            self.audit(actor,'source_registered',sid,new={'request':rid,'vendor':vendor,'revision_of':revision_of,'duplicate':is_duplicate,'sha256':hashed,'kind':kind})
            if old and not is_duplicate:
                self.db.execute('UPDATE sources SET active=0 WHERE id=?',(revision_of,))
                self.audit(actor,'source_superseded',revision_of,{'active':True},{'active':False,'replacement':sid})
            if not is_duplicate:
                for brief in self.db.execute('SELECT id FROM briefs WHERE request_id=? AND current=1',(rid,)).fetchall():
                    self.db.execute('UPDATE briefs SET current=0 WHERE id=?',(brief['id'],))
                    self.audit(actor,'brief_invalidated',brief['id'],True,False)
                state = req['status']
                if state=='Open':
                    self._status(actor,rid,state,'Collecting Quotes')
                elif state=='Ready for Decision':
                    self._status(actor,rid,state,'Review Needed')
                if manual_values is not None:
                    for field,item in sorted(manual_values.items()):
                        value,evidence,line=item if item is not None else (None,None,None)
                        cid='FLD-'+uuid4().hex[:12]
                        self.db.execute('INSERT INTO candidates VALUES(?,?,?,?,?,?,?,?,?,?)',
                                        (cid,sid,field,value,evidence,line,'pending',None,None,None))
                        self.audit(actor,'candidate_added',cid,new={'source':sid,'field':field,'value':value,'origin':'manual'})
                    self.audit(actor,'manual_capture',sid,new={'fields':len(manual_values),'format':'manual-v1','review_required':True})
                    state=self.db.execute('SELECT status FROM requests WHERE id=?',(rid,)).fetchone()[0]
                    if state=='Collecting Quotes':
                        self._status(actor,rid,state,'Review Needed')
        return sid

    def sources(self, token, rid):
        self.request(token,rid)
        return [dict(r) for r in self.db.execute(
            'SELECT s.*,e.reason AS exclusion_reason,e.actor AS excluded_by,e.excluded_at FROM sources s LEFT JOIN source_exclusions e ON s.id=e.source_id WHERE s.request_id=? ORDER BY s.rowid',(rid,))]

    def exclude_source(self,token,rid,sid,reason):
        """Retain the original and candidate history; remove the offer from active review."""
        actor=self.actor(token,{'coordinator'})
        req=self.request(token,rid)
        if req['status'] in {'Approved','Closed'}:
            self.deny(actor,'exclude_after_decision',rid)
        src=self.db.execute('SELECT * FROM sources WHERE id=? AND request_id=? AND active=1',(sid,rid)).fetchone()
        if not src:
            raise ValueError('An active source in this request is required')
        reason=reason.strip()
        if not reason or len(reason)>500:
            raise ValueError('An exclusion reason of 1 to 500 characters is required')
        with self.db:
            self.db.execute('INSERT INTO source_exclusions VALUES(?,?,?,?)',(sid,actor,reason,now()))
            self.db.execute('UPDATE sources SET active=0 WHERE id=?',(sid,))
            self.audit(actor,'source_excluded',sid,{'active':True},{'active':False,'reason':reason,'request':rid})
            for brief in self.db.execute('SELECT id FROM briefs WHERE request_id=? AND current=1',(rid,)).fetchall():
                self.db.execute('UPDATE briefs SET current=0 WHERE id=?',(brief['id'],))
                self.audit(actor,'brief_invalidated',brief['id'],True,False)
            if req['status']=='Ready for Decision':
                self._status(actor,rid,'Ready for Decision','Review Needed')

    def add_candidate(self, token, sid, field, value, evidence=None, line=None):
        """Internal extraction boundary. Only literal source-supported candidates enter review."""
        actor = self.actor(token, {'coordinator'})
        src = self.db.execute('SELECT * FROM sources WHERE id=? AND active=1',(sid,)).fetchone()
        if not src or field not in FIELDS:
            raise ValueError('Invalid source or field')
        req = self.request(token,src['request_id'])
        if req['status'] not in {'Collecting Quotes','Review Needed'}:
            self.deny(actor,'candidate_outside_review',sid)
        lines = src['content'].splitlines()
        if value is not None and (not isinstance(value,str) or not value.strip() or not evidence or not isinstance(line,int)
                or not 1<=line<=len(lines) or evidence not in lines[line-1] or value not in evidence):
            raise ValueError('Candidate lacks literal source evidence')
        if value is None:
            evidence,line = None,None
        cid = 'FLD-'+uuid4().hex[:12]
        with self.db:
            self.db.execute('INSERT INTO candidates VALUES(?,?,?,?,?,?,?,?,?,?)',(cid,sid,field,value,evidence,line,'pending',None,None,None))
            self.audit(actor,'candidate_added',cid,new={'source':sid,'field':field,'value':value})
            if req['status']=='Collecting Quotes':
                self._status(actor,src['request_id'],'Collecting Quotes','Review Needed')
        return cid

    def review(self, token, cid, action, value=None, evidence=None, line=None):
        actor = self.actor(token, {'coordinator'})
        c = self.db.execute('SELECT c.*,s.content,s.active,s.request_id FROM candidates c JOIN sources s ON s.id=c.source_id WHERE c.id=?',(cid,)).fetchone()
        if not c or not c['active'] or self.request(token,c['request_id'])['status']!='Review Needed':
            self.deny(actor,'review_outside_active_review',cid)
        if c['field']=='price' and action in {'approve','correct'} and conflicting_labeled_prices(c['content']):
            self.deny(actor,'conflicting_price_requires_revision',cid)
        if action=='approve' and c['proposed'] is not None:
            value,evidence,line=c['proposed'],c['evidence'],c['line']
        elif action=='correct':
            lines=c['content'].splitlines()
            if not value or not evidence or not isinstance(line,int) or not 1<=line<=len(lines) or evidence not in lines[line-1] or value not in evidence:
                raise ValueError('Correction requires literal supporting source evidence')
        elif action in {'reject','open'}:
            value,evidence,line=None,None,None
        else:
            raise ValueError('Invalid review action or unknown value')
        with self.db:
            self._write_review(actor,c,action,value,evidence,line)

    def _write_review(self,actor,c,action,value,evidence,line):
        self.db.execute('UPDATE candidates SET status=?,reviewed_value=?,reviewed_evidence=?,reviewed_line=? WHERE id=?',(action,value,evidence,line,c['id']))
        self.audit(actor,'field_reviewed',c['id'],{'status':c['status'],'value':c['reviewed_value'],'evidence':c['reviewed_evidence'],'line':c['reviewed_line']},
                   {'status':action,'value':value,'source':c['source_id'],'evidence':evidence,'line':line})

    def bulk_review(self,token,rid,sid,action):
        """Explicit coordinator action for one source; never approves a vendor or spend."""
        actor=self.actor(token,{'coordinator'})
        req=self.request(token,rid)
        if req['status']!='Review Needed':
            self.deny(actor,'bulk_review_outside_review',rid)
        if action not in {'approve','open','reject'}:
            raise ValueError('Invalid bulk review action')
        src=self.db.execute('SELECT * FROM sources WHERE id=? AND request_id=? AND active=1',(sid,rid)).fetchone()
        if not src:
            raise ValueError('An active source in this request is required')
        candidates=self.db.execute('SELECT * FROM candidates WHERE source_id=? ORDER BY field',(sid,)).fetchall()
        if {c['field'] for c in candidates}!=FIELDS:
            raise ValueError('Extract or capture all candidate fields before bulk review')
        lines=src['content'].splitlines()
        counts={'approve':0,'open':0,'reject':0,'preserved_corrections':0}
        with self.db:
            for c in candidates:
                decision,value,evidence,line=action,None,None,None
                if action=='approve' and c['field']=='price' and conflicting_labeled_prices(src['content']):
                    decision='open'
                elif action=='approve':
                    # Preserve explicit human corrections, rather than restoring a superseded proposal.
                    if c['status']=='correct':
                        value,evidence,line=c['reviewed_value'],c['reviewed_evidence'],c['reviewed_line']
                        decision='correct'
                    else:
                        value,evidence,line=c['proposed'],c['evidence'],c['line']
                    valid=isinstance(value,str) and bool(value.strip()) and isinstance(evidence,str) and bool(evidence) and type(line) is int and 1<=line<=len(lines) and evidence in lines[line-1] and value in evidence
                    if not valid:
                        decision,value,evidence,line='open',None,None,None
                    elif decision=='correct':
                        counts['preserved_corrections']+=1
                        continue
                self._write_review(actor,c,decision,value,evidence,line)
                counts[decision]+=1
            self.audit(actor,'bulk_review',sid,new={'request':rid,'action':action,'counts':counts})
        return counts

    def transition(self, token, rid, new):
        actor = self.actor(token, {'approver'} if new in {'Approved','Closed'} else {'coordinator'})
        req = self.request(token,rid)
        if new not in TRANSITIONS[req['status']]:
            self.deny(actor,'invalid_transition',rid)
        if new=='Ready for Decision':
            # Require explicit disposition of every expected field across two or more active offers.
            rows=self.db.execute('SELECT s.id,s.content,c.field,c.status,c.reviewed_value FROM sources s LEFT JOIN candidates c ON c.source_id=s.id WHERE s.request_id=? AND s.active=1',(rid,)).fetchall()
            reviewed={}
            supported={}
            for row in rows:
                reviewed.setdefault(row['id'],set())
                supported.setdefault(row['id'],set())
                if row['status'] in {'approve','correct'} and row['reviewed_value'] and not (row['field']=='price' and conflicting_labeled_prices(row['content'])):
                    supported[row['id']].add(row['field'])
                if row['status'] in {'approve','correct','reject','open'}:
                    reviewed[row['id']].add(row['field'])
            if len(reviewed)<2 or any(fields!=FIELDS for fields in reviewed.values()):
                raise ValueError('Every field of at least two active offers must be reviewed')
            core={'scope','price','currency','price_basis'}
            if sum(core<=fields for fields in supported.values())<2:
                raise ValueError('At least two active offers need reviewed scope, price, currency and price basis')
        with self.db:
            self._status(actor,rid,req['status'],new)

    def audit_history(self, token):
        self.actor(token,{'coordinator','approver'})
        return [dict(r) for r in self.db.execute('SELECT * FROM audit ORDER BY id')]
