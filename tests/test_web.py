import json
import tempfile
import unittest
from pathlib import Path
from starlette.testclient import TestClient
from src.pipeline import Pipeline
from src.web import create_app, CSRF


class WebTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'web.db'
        self.client=TestClient(create_app(self.path))
        db=Pipeline(self.path)
        for name,role in [('coord','coordinator'),('viewer','viewer'),('owner','approver')]:
            db.bootstrap_user(name,'test-only-password',role)
        db.close()

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def login(self,name='coord'):
        self.client.get('/login')
        r=self.client.post('/login',data={'csrf':self.client.cookies[CSRF],'username':name,'password':'test-only-password'},follow_redirects=False)
        self.assertEqual(r.status_code,303)

    def post(self,op,**data):
        return self.client.post('/action/'+op,data={'csrf':self.client.cookies[CSRF],**data},follow_redirects=False)

    def demo(self):
        r=self.post('demo')
        self.assertEqual(r.status_code,303)
        return r.headers['location'].split('/')[-1]

    def test_login_and_logout(self):
        self.assertEqual(self.client.get('/',follow_redirects=False).headers['location'],'/login')
        self.login()
        self.assertIn('Workspace',self.client.get('/').text)
        self.assertEqual(self.post('logout').status_code,303)
        self.assertEqual(self.client.get('/',follow_redirects=False).status_code,303)

    def test_csrf_and_viewer_policy(self):
        self.login('viewer')
        self.assertEqual(self.client.post('/action/demo',data={}).status_code,403)
        self.assertEqual(self.post('demo').status_code,403)
        self.assertEqual(self.client.get('/audit').status_code,403)

    def test_end_to_end_web_review(self):
        self.login(); rid=self.demo()
        self.assertIn('Harbor Climate',self.client.get('/request/'+rid).text)
        db=Pipeline(self.path)
        ids=[s[0] for s in db.db.execute('SELECT id FROM sources WHERE request_id=?',(rid,))]
        db.close()
        for sid in ids:
            self.assertEqual(self.post('extract',rid=rid,sid=sid,mode='offline').status_code,303)
            db=Pipeline(self.path)
            candidates=db.db.execute('SELECT id,proposed FROM candidates WHERE source_id=?',(sid,)).fetchall(); db.close()
            for c in candidates:
                self.assertEqual(self.post('review',rid=rid,sid=sid,cid=c['id'],decision='approve' if c['proposed'] else 'open').status_code,303)
        self.assertEqual(self.post('transition',rid=rid,state='Ready for Decision').status_code,303)
        self.assertEqual(self.post('brief',rid=rid).status_code,303)
        db=Pipeline(self.path); bid=db.db.execute('SELECT id FROM briefs WHERE current=1').fetchone()[0]; db.close()
        report=self.client.get('/brief/'+bid).json()
        self.assertEqual([o['fields']['price']['value'] for o in report['offers']],['1250','95','1100'])
        self.assertIn('source line',self.client.get('/request/'+rid).text)
        self.assertEqual(self.post('transition',rid=rid,state='Approved').status_code,403)
        self.post('logout'); self.login('owner')
        self.assertEqual(self.post('transition',rid=rid,state='Approved',note='Reviewed remaining differences.').status_code,303)
        self.assertIn('Approved',self.client.get('/request/'+rid).text)

    def test_html_escaping_and_live_consent(self):
        self.login(); rid=self.demo()
        db=Pipeline(self.path); sid=db.db.execute('SELECT id FROM sources LIMIT 1').fetchone()[0]; db.close()
        self.assertEqual(self.post('extract',rid=rid,sid=sid,mode='live').status_code,403)
        self.assertEqual(self.post('source',rid=rid,vendor='<script>alert(1)</script>',label='X',content='Price: 10 EUR',authorized='yes').status_code,303)
        html=self.client.get('/request/'+rid).text
        self.assertNotIn('<script>alert(1)</script>',html)
        self.assertIn('&lt;script&gt;',html)

    def test_pdf_upload_and_download(self):
        import fitz
        self.login(); rid=self.demo()
        with fitz.open() as doc:
            doc.new_page().insert_text((72,72),'Price: 100 EUR fixed total'); raw=doc.tobytes()
        r=self.client.post('/action/source',data={'csrf':self.client.cookies[CSRF],'rid':rid,'vendor':'PDF Vendor','label':'PDF quote','authorized':'yes'},files={'pdf':('quote.pdf',raw,'application/pdf')},follow_redirects=False)
        self.assertEqual(r.status_code,303)
        db=Pipeline(self.path); sid=db.db.execute("SELECT id FROM sources WHERE kind='pdf'").fetchone()[0]; db.close()
        self.assertEqual(self.client.get('/pdf/'+sid).content,raw)
        self.post('logout')
        self.assertEqual(self.client.get('/pdf/'+sid).status_code,403)

    def test_review_returns_to_field_and_readable_status(self):
        self.login()
        rid=self.demo()
        db=Pipeline(self.path)
        sid=db.db.execute('SELECT id FROM sources WHERE request_id=?',(rid,)).fetchone()[0]
        db.close()
        response=self.post('extract',rid=rid,sid=sid,mode='offline')
        self.assertEqual(response.headers['location'],'/request/'+rid+'#'+sid)
        db=Pipeline(self.path)
        cid=db.db.execute("SELECT id FROM candidates WHERE source_id=? AND field='price'",(sid,)).fetchone()[0]
        db.close()
        response=self.post('review',rid=rid,sid=sid,cid=cid,decision='approve')
        self.assertEqual(response.headers['location'],'/request/'+rid+'#'+cid)
        html=self.client.get('/request/'+rid).text
        self.assertIn('id="'+cid+'" name="candidate-review"',html)
        self.assertEqual(html.count('name="candidate-review"'),9)
        self.assertIn('Approved',html)
        self.assertIn('/static/review.js',html)
        self.assertEqual(self.client.get('/static/review.js').status_code,200)

    def test_input_modes_and_audited_exclusion(self):
        self.login()
        rid=self.demo()
        html=self.client.get('/request/'+rid).text
        for mode in ['text','pdf','manual']:
            self.assertIn('data-input-mode="'+mode+'"',html)
        self.assertEqual(self.post('source',rid=rid,vendor='Manual',label='Phone',
            input_mode='manual',manual_scope='Inspect two units',manual_price='99',
            manual_currency='EUR',manual_price_basis='/hour',authorized='yes').status_code,303)
        self.assertEqual(self.post('source',rid=rid,vendor='Mixed',label='Mixed',
            input_mode='manual',manual_scope='Inspect two units',content='Text too',authorized='yes').status_code,400)
        db=Pipeline(self.path)
        sid=db.db.execute("SELECT id FROM sources WHERE kind='manual'").fetchone()[0]
        db.close()
        self.assertIn('Human-entered record',self.client.get('/request/'+rid).text)
        response=self.post('exclude',rid=rid,sid=sid,reason='Incorrect source')
        self.assertEqual(response.status_code,303)
        self.assertEqual(response.headers['location'],'/request/'+rid+'#'+sid)
        html=self.client.get('/request/'+rid).text
        self.assertIn('Original evidence retained',html)
        self.assertIn('source_excluded',self.client.get('/audit').text)

    def test_bulk_review_buttons_and_route(self):
        self.login()
        rid=self.demo()
        db=Pipeline(self.path)
        sid=db.db.execute('SELECT id FROM sources WHERE request_id=?',(rid,)).fetchone()[0]
        db.close()
        self.assertEqual(self.post('extract',rid=rid,sid=sid,mode='offline').status_code,303)
        html=self.client.get('/request/'+rid).text
        for label in ['Approve all','Leave all open','Reject all']:
            self.assertIn(label,html)
        self.assertEqual(self.client.post('/action/bulk_review',data={'rid':rid,'sid':sid,'decision':'approve'}).status_code,403)
        response=self.post('bulk_review',rid=rid,sid=sid,decision='approve')
        self.assertEqual(response.status_code,303)
        self.assertEqual(response.headers['location'],'/request/'+rid+'#'+sid)
        db=Pipeline(self.path)
        rows=db.db.execute('SELECT status FROM candidates WHERE source_id=?',(sid,)).fetchall()
        db.close()
        self.assertEqual([r['status'] for r in rows],['approve']*9)
        self.assertIn('bulk_review',self.client.get('/audit').text)

    def test_pdf_export_diagnostics_and_review_controls(self):
        import fitz
        self.login()
        rid=self.demo()
        db=Pipeline(self.path)
        # Use the same coordinator session to prepare deterministic test evidence.
        token=self.client.cookies['ys_session']
        for source in db.sources(token,rid):
            db.extract(token,source['id'],__import__('src.pipeline',fromlist=['OfflineProvider']).OfflineProvider())
            db.bulk_review(token,rid,source['id'],'approve')
        db.transition(token,rid,'Ready for Decision')
        bid,_=db.compose_brief(token,rid)
        db.close()
        html=self.client.get('/request/'+rid).text
        for marker in ('Review progress','Workflow progress','Download PDF','data-filter-group="sources"','source-line','9/9 reviewed'):
            self.assertIn(marker,html)
        pdf=self.client.get('/report/'+bid)
        self.assertEqual(pdf.status_code,200)
        self.assertEqual(pdf.headers['content-type'],'application/pdf')
        with fitz.open(stream=pdf.content,filetype='pdf') as doc:
            text=' '.join(p.get_text() for p in doc)
            self.assertIn('1250',text)
            self.assertIn('line 3',text)
            self.assertIn('Unknown',text)
            self.assertIn('(Approved)',text)
            self.assertIn('(Unresolved)',text)
            self.assertNotIn('(approve)',text)
        self.assertIn('AI performance',self.client.get('/diagnostics').text)
        self.assertIn('data-filter-group="audit"',self.client.get('/audit').text)
        self.assertIn('data-filter-group="requests"',self.client.get('/').text)
        self.post('logout')
        self.assertEqual(self.client.get('/report/'+bid).status_code,403)

    def test_success_notification_and_exception_form(self):
        self.login()
        rid=self.demo()
        html=self.client.get('/request/'+rid).text
        self.assertIn('Changes saved.',html)
        db=Pipeline(self.path)
        token=self.client.cookies['ys_session']
        flag=db.comparison(token,rid)['flags'][0]
        db.close()
        response=self.post('acknowledge',rid=rid,fingerprint=flag['fingerprint'],note='Await extraction')
        self.assertEqual(response.status_code,303)
        html=self.client.get('/request/'+rid).text
        self.assertIn('Exception acknowledged.',html)
        self.assertIn('Acknowledged by',html)

    def test_sidebar_guide_health_and_role_visibility(self):
        self.login()
        html=self.client.get('/').text
        for text in ('class="sidebar"','User guide','System health','AI diagnostics'):
            self.assertIn(text,html)
        self.assertEqual(self.client.get('/guide').status_code,200)
        self.assertIn('Local academic workspace',self.client.get('/guide').text)
        self.assertEqual(self.client.get('/health').status_code,200)
        self.post('logout')
        self.login('viewer')
        self.assertNotIn('href="/audit"',self.client.get('/').text)
        self.assertEqual(self.client.get('/health').status_code,200)

    def test_health_key_never_exposed_or_used(self):
        import os
        from unittest.mock import patch
        self.login()
        with patch.dict(os.environ,{'OPENAI_API_KEY':'test-secret-do-not-display'}):
            with patch('src.pipeline.OpenAIProvider.extract',side_effect=AssertionError('Unexpected call')):
                html=self.client.get('/health').text
        self.assertIn('Configured',html)
        self.assertIn('Connection not yet verified',html)
        self.assertNotIn('test-secret-do-not-display',html)

    def test_all_demonstration_scenarios(self):
        self.login()
        for key,category in [('ac_maintenance','AC maintenance'),('generator_repair','Generator repair'),('electrical_maintenance','Electrical maintenance')]:
            response=self.post('demo',scenario=key)
            self.assertEqual(response.status_code,303)
            rid=response.headers['location'].split('/')[-1]
            db=Pipeline(self.path)
            t=self.client.cookies['ys_session']
            self.assertEqual(db.request(t,rid)['category'],category)
            sources=db.sources(t,rid)
            self.assertEqual(len(sources),3)
            self.assertTrue(all(not db.runs(t,s['id']) for s in sources))
            db.close()
        self.assertEqual(self.post('demo',scenario='../private').status_code,400)

    def test_evidence_export_scope_permissions_and_original_pdf(self):
        import io
        import fitz
        from zipfile import ZipFile
        from src.pipeline import OfflineProvider
        self.login()
        rid=self.demo()
        unrelated=self.demo()
        t=self.client.cookies['ys_session']
        db=Pipeline(self.path)
        with fitz.open() as doc:
            doc.new_page().insert_text((72,72),'Price: 100 EUR fixed total')
            raw=doc.tobytes()
        sid=db.register_pdf(t,rid,'PDF Vendor','Original PDF',raw,authorized=True)
        for source in db.sources(t,rid):
            db.extract(t,source['id'],OfflineProvider())
            db.bulk_review(t,rid,source['id'],'approve')
        db.transition(t,rid,'Ready for Decision')
        bid,_=db.compose_brief(t,rid)
        db.close()
        self.assertEqual(self.post('export',rid=rid).status_code,400)
        response=self.post('export',rid=rid,authorized='yes')
        self.assertEqual(response.status_code,200)
        with ZipFile(io.BytesIO(response.content)) as z:
            manifest=json.loads(z.read('manifest.json'))
            self.assertEqual(manifest['request_id'],rid)
            self.assertEqual(manifest['sources'],4)
            self.assertEqual(z.read('sources/'+sid+'.pdf'),raw)
            self.assertTrue(z.read('briefs/'+bid+'.pdf').startswith(b'%PDF'))
            self.assertNotIn(unrelated,z.read('audit.json').decode())
            self.assertNotIn('password_hash',z.read('audit.json').decode())
            self.assertIn('evidence_exported',z.read('audit.json').decode())
            self.assertFalse(any(name.startswith(('users','sessions')) for name in z.namelist()))
        self.post('logout')
        self.login('viewer')
        self.assertEqual(self.post('export',rid=rid,authorized='yes').status_code,403)

    def test_review_distribution_mixed_outcomes(self):
        from src.pipeline import OfflineProvider
        self.login()
        response=self.post('demo',scenario='generator_repair')
        rid=response.headers['location'].split('/')[-1]
        t=self.client.cookies['ys_session']
        db=Pipeline(self.path)
        source=db.sources(t,rid)[0]
        sid=source['id']
        db.extract(t,sid,OfflineProvider())
        def panel():
            html=self.client.get('/request/'+rid).text
            start=html.index('id="'+sid+'"')
            return html[start:html.index('</article>',start)]
        html=panel()
        self.assertIn('0/9 reviewed',html)
        self.assertIn('outcome-pending" data-count="9" style="flex-grow:9"',html)
        db.bulk_review(t,rid,sid,'approve')
        html=panel()
        self.assertIn('9/9 reviewed',html)
        self.assertIn('5 approved or corrected, 4 unresolved, 0 rejected, 0 pending out of 9 fields',html)
        self.assertIn('outcome-approved" data-count="5" style="flex-grow:5"',html)
        self.assertIn('outcome-unresolved" data-count="4" style="flex-grow:4"',html)
        candidate=next(c for c in db.candidates(t,sid) if c['field']=='duration')
        db.review(t,candidate['id'],'reject')
        html=panel()
        self.assertIn('4 approved or corrected, 4 unresolved, 1 rejected, 0 pending out of 9 fields',html)
        self.assertIn('outcome-rejected" data-count="1" style="flex-grow:1"',html)
        db.close()

    def test_exception_vendor_and_source_labels(self):
        from src.pipeline import OfflineProvider
        self.login()
        response=self.post('demo',scenario='generator_repair')
        rid=response.headers['location'].split('/')[-1]
        t=self.client.cookies['ys_session']
        db=Pipeline(self.path)
        for source in db.sources(t,rid):
            db.extract(t,source['id'],OfflineProvider())
            db.bulk_review(t,rid,source['id'],'approve')
        payload=db.comparison(t,rid)
        conflict=next(f for f in payload['flags'] if f['type']=='conflict')
        db.acknowledge_exception(t,rid,conflict['fingerprint'],'Await vendor clarification')
        db.close()
        html=self.client.get('/request/'+rid).text
        section=html.split('<h3>Exceptions & differences</h3>',1)[1].split('</section>',1)[0]
        group=section.split('data-exception-group="'+conflict['source_id']+'"',1)[1].split('<details class="exception-group"',1)[0]
        self.assertEqual(group.count('Dockside Power (fictional) — Conflicting email'),1)
        self.assertIn('<b>Conflict · price</b>',group)
        self.assertIn('<b>Missing · availability</b>',group)
        self.assertIn('5 exceptions',group)
        self.assertIn('Cross-vendor comparison</span>',section)
        self.assertIn('<b>Difference · scope</b>',section)
        self.assertEqual(section.count('class="exception-group"'),2)
        self.assertNotIn('Harbor Generator (fictional) — Quote B',section)
        self.assertNotIn('Marine Power (fictional) — Quote C',section)
        self.assertIn('Compared reviewed values: Dockside Power (fictional); Harbor Generator (fictional); Marine Power (fictional)',section)
        self.assertIn('Await vendor clarification',section)
        self.assertIn('Dockside Power (fictional) — Conflicting email</span><b>Conflict · price</b>',section)

    def test_grouped_exceptions_controls_and_status_colors(self):
        from src.pipeline import OfflineProvider
        self.login()
        response=self.post('demo',scenario='generator_repair')
        rid=response.headers['location'].split('/')[-1]
        t=self.client.cookies['ys_session']
        db=Pipeline(self.path)
        sources=db.sources(t,rid)
        for s in sources:
            db.extract(t,s['id'],OfflineProvider())
            db.bulk_review(t,rid,s['id'],'approve')
        marine=sources[2]
        price=next(c for c in db.candidates(t,marine['id']) if c['field']=='price')
        db.review(t,price['id'],'reject')
        db.close()
        html=self.client.get('/request/'+rid).text
        section=html.split('<div id="exception-list">',1)[1].split('<p class="sub">Acknowledgment',1)[0]
        self.assertEqual(section.count('class="exception-group"'),3)
        self.assertEqual(section.count('Marine Power (fictional) — Quote C'),1)
        self.assertNotIn('Harbor Generator (fictional) — Quote B',section)
        self.assertIn('data-flag-filter="conflict"',section)
        self.assertIn('data-flag-type="conflict"',section)
        self.assertIn('data-panel-target=".exception-group"',section)
        self.assertIn('data-group-count>1 exception',section)
        for marker in ('field-status-approve','field-status-open','field-status-reject',
                       'workflow-status-review-needed','data-candidate-filter',
                       'data-panel-target=".vendor-panel"','request-tabs','href="#request-top"'):
            self.assertIn(marker,html)
        panel=html.split('id="'+marine['id']+'"',1)[1].split('</article>',1)[0]
        self.assertIn('1 exception',panel)
        self.assertIn('data-review-status="reject"',panel)
        options=panel.split('<select data-candidate-filter>',1)[1].split('</select>',1)[0]
        self.assertEqual(options.count('<option '),5)
        self.assertIn('<option value="approved">Approved / corrected</option>',options)
        self.assertNotIn('<option value="approve">',options)
        self.assertNotIn('<option value="correct">',options)
        self.assertIn('workflow-status-review-needed',self.client.get('/').text)

    def test_vendor_display_order_does_not_change_saved_comparison(self):
        self.login()
        rid=self.demo()
        t=self.client.cookies['ys_session']
        db=Pipeline(self.path)
        original=db.comparison(t,rid)
        source_ids={s['vendor']:s['id'] for s in db.sources(t,rid)}
        db.close()
        html=self.client.get('/request/'+rid).text
        table=html.split('<h2>Reviewed comparison</h2>',1)[1].split('</table>',1)[0]
        source_section=html.split('<h2>Source registry & review workbench</h2>',1)[1]
        names=sorted(source_ids,key=str.casefold)
        self.assertEqual([table.index('<th>'+name+'</th>') for name in names],
                         sorted(table.index('<th>'+name+'</th>') for name in names))
        self.assertEqual([source_section.index('id="'+source_ids[name]+'"') for name in names],
                         sorted(source_section.index('id="'+source_ids[name]+'"') for name in names))
        db=Pipeline(self.path)
        self.assertEqual(db.comparison(t,rid),original)
        db.close()
