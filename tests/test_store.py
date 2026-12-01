import json
import tempfile
import unittest
from pathlib import Path
from src.store import Store, PolicyError, FIELDS


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'test.sqlite'
        self.store=Store(self.path)
        for user,role in [('coord','coordinator'),('viewer','viewer'),('owner','approver')]:
            self.store.bootstrap_user(user,'test-only-password',role)
        self.token=self.store.login('coord','test-only-password')
        self.data=json.loads((Path(__file__).parents[1]/'data/ac_maintenance.json').read_text())
        self.rid=self.store.create_request(self.token,**self.data['request'],authorized=True)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def quote(self,index=0,**kw):
        return self.store.register_source(self.token,self.rid,**self.data['quotes'][index],authorized=True,**kw)

    def ready(self):
        for i in range(2):
            sid=self.quote(i)
            for field in FIELDS:
                core={'scope':('two',2),'price':(('1250' if i==0 else '95'),3),'currency':('EUR',3),'price_basis':(('fixed total' if i==0 else '/hour'),3)}
                value,line=core.get(field,(None,None))
                evidence=self.data['quotes'][i]['content'].splitlines()[line-1] if line else None
                cid=self.store.add_candidate(self.token,sid,field,value,evidence,line)
                self.store.review(self.token,cid,'approve' if value else 'open')
        self.store.transition(self.token,self.rid,'Ready for Decision')

    def test_request_persists(self):
        self.store.close()
        self.store=Store(self.path)
        self.assertEqual(self.store.request(self.token,self.rid)['status'],'Open')
        self.assertEqual(self.store.request(self.token,self.rid)['yacht'],'Demo Yacht 01')

    def test_unknown_yacht(self):
        rid=self.store.create_request(self.token,'AC','Demo',authorized=True)
        self.assertIsNone(self.store.request(self.token,rid)['yacht'])

    def test_source_duplicate_preserved(self):
        first,second=self.quote(),self.quote()
        rows=self.store.sources(self.token,self.rid)
        self.assertNotEqual(first,second)
        self.assertEqual(rows[1]['duplicate_of'],first)
        self.assertEqual([x['active'] for x in rows],[1,0])
        self.assertEqual(self.store.request(self.token,self.rid)['status'],'Collecting Quotes')

    def test_revision_preserves_original_and_reopens(self):
        self.ready()
        prior=self.store.sources(self.token,self.rid)[0]
        new=self.store.register_source(self.token,self.rid,**self.data['revision'],revision_of=prior['id'],authorized=True)
        rows=self.store.sources(self.token,self.rid)
        self.assertIn('1250 EUR',rows[0]['content'])
        self.assertEqual(rows[0]['active'],0)
        self.assertEqual(rows[-1]['revision_of'],prior['id'])
        self.assertEqual(rows[-1]['id'],new)
        self.assertEqual(self.store.request(self.token,self.rid)['status'],'Review Needed')
        with self.assertRaises(ValueError):
            self.store.transition(self.token,self.rid,'Ready for Decision')

    def test_unauthorized_source_not_saved(self):
        with self.assertRaises(PolicyError):
            self.store.register_source(self.token,self.rid,**self.data['quotes'][0])
        self.assertEqual(self.store.sources(self.token,self.rid),[])
        self.assertTrue(any(r['action']=='denied' for r in self.store.audit_history(self.token)))

    def test_viewer_cannot_write(self):
        viewer=self.store.login('viewer','test-only-password')
        self.assertEqual(self.store.request(viewer,self.rid)['status'],'Open')
        with self.assertRaises(PolicyError):
            self.store.create_request(viewer,'AC','Demo',authorized=True)
        with self.assertRaises(PolicyError):
            self.store.request('invalid',self.rid)

    def test_invalid_transition_and_approval_role(self):
        with self.assertRaises(PolicyError):
            self.store.transition(self.token,self.rid,'Approved')
        self.ready()
        with self.assertRaises(PolicyError):
            self.store.transition(self.token,self.rid,'Approved')
        owner=self.store.login('owner','test-only-password')
        self.store.transition(owner,self.rid,'Approved')
        self.assertEqual(self.store.request(owner,self.rid)['status'],'Approved')

    def test_grounded_correction_keeps_candidate(self):
        sid=self.quote()
        cid=self.store.add_candidate(self.token,sid,'price','1250','Price: 1250 EUR fixed total',3)
        self.store.review(self.token,cid,'correct','1250 EUR','Price: 1250 EUR fixed total',3)
        row=self.store.db.execute('SELECT * FROM candidates WHERE id=?',(cid,)).fetchone()
        self.assertEqual(row['proposed'],'1250')
        self.assertEqual(row['reviewed_value'],'1250 EUR')
        self.assertEqual(row['reviewed_evidence'],'Price: 1250 EUR fixed total')
        self.assertEqual(row['reviewed_line'],3)
        self.assertTrue(any(x['action']=='field_reviewed' and '1250 EUR' in x['new'] for x in self.store.audit_history(self.token)))

    def test_unsupported_candidate_and_unknown_approval(self):
        sid=self.quote()
        with self.assertRaises(ValueError):
            self.store.add_candidate(self.token,sid,'price','9999','Price: 1250 EUR fixed total',3)
        cid=self.store.add_candidate(self.token,sid,'availability',None)
        with self.assertRaises(ValueError):
            self.store.review(self.token,cid,'approve')
        self.store.review(self.token,cid,'open')

    def test_bad_revision_and_missing_review(self):
        sid=self.quote()
        with self.assertRaises(ValueError):
            self.quote(1,revision_of=sid)
        self.store.add_candidate(self.token,sid,'scope',None)
        with self.assertRaises(ValueError):
            self.store.transition(self.token,self.rid,'Ready for Decision')

    def test_logout_revokes_session(self):
        self.store.logout(self.token)
        with self.assertRaises(PolicyError):
            self.store.request(self.token,self.rid)


if __name__=='__main__':
    unittest.main()
