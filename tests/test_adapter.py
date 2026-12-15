from test_engine import *
del Checks
from unittest.mock import patch
import service
from http.server import BaseHTTPRequestHandler,HTTPServer
import threading,urllib.request
class Mock(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        assert self.path=='/api/generate'
        x=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert x['format']=='json' and not x['stream']
        z=dict(question='q',failure='f',rationale='x',controls='c',severity='MINOR',detection='NONE',evidence=['event'])
        if 'inject' in x['prompt']:z.update(S=5)
        self.send_response(200);self.end_headers()
        self.wfile.write(dump(dict(response=dump(z))).encode())
class Adapter(unittest.TestCase):
    def test_mock_model_and_injection(self):
        with HTTPServer(('127.0.0.1',0),Mock) as http:
            worker=threading.Thread(target=http.serve_forever,daemon=True)
            worker.start()
            def local(url,*args):
                return urllib.request.Request(url.replace(':11434',':'+str(http.server_port)),*args)
            try:
                with patch.object(service,'Request',local):
                    self.assertEqual(advice('normal',{'event':'data'},[])['draft']['failure'],'f')
                    self.assertRaises(ValueError,advice,'inject',{'event':'data'},[])
            finally:http.shutdown()
    def test_refresh(self):
        s=capture(accept(submitted()))
        r=step(s,'refresh',dict(reference='new',finding='renewed'),day='2026-01-15')
        self.assertEqual(r['expires'],'2027-01-15')
    def test_f4_full(self):
        s=choose(tri(quant=True,knowledge='LIMITED'),'FMECA+FTA')
        s=step(step(assess(s),'control',control()),'submit',dict(outcome='ok'))
        s=step(s,'challenge',dict(report='report'),'challenge')
        self.assertRaises(ValueError,accept,s)
        s=step(s,'approve',dict(meaning='approved'),'head')
        self.assertEqual(capture(s)['state'],'MONITORING')
    def test_limited_gate(self):
        s=choose(tri(knowledge='LIMITED'),'FMECA_LIMITED')
        self.assertRaises(ValueError,assess,s)
        s=step(s,'waiver',dict(owner='owner',deadline='2026-04-01',decision='gap'),'head')
        self.assertEqual(assess(s)['sensitivity']['D'],[45,75])
    def test_f2_different_reviewer(self):
        a=step(start(hazard='DOCUMENT',purpose='known'),'triage',basis())
        b=assess(choose(a,'MATRIX'),values(2,'CERTAIN','MINOR'))
        c=step(b,'submit',dict(outcome='ok'))
        self.assertRaises(ValueError,step,c,'approve',dict(meaning='approved'))
        self.assertEqual(step(c,'approve',dict(meaning='approved'),'reviewer2')['state'],'APPROVED')
    def test_family(self):
        with sqlite3.connect(':memory:') as db:
            db.execute('create table events(seq integer primary key,cid text,entry text,seal text)')
            actor=dict(id='reviewer',role='QA_REVIEWER')
            secret=b'unit-test'
            for hazard in ['PATIENT','PATIENT','PROCESS']:
                data=dict(event='demo',question='question',narrative='text',purpose='known',hazard=hazard)
                commit(db,secret,actor,dict(cid='',token='',op='create',data=data),TODAY)
            records,_=read(db,secret)
            token=sha({k:r['token'] for k,r in records.items() if r['data']['hazard']=='PATIENT'})
            request=dict(cid='QRA-00001',op='family_signal',token=token,data=dict(hazard='PATIENT',reason='alert'))
            self.assertEqual(commit(db,secret,actor,request,TODAY)['affected'],2)
            updated,_=read(db,secret,True)
            self.assertEqual([r['data']['rev'] for r in updated.values()],[2,2,1])
            self.assertRaisesRegex(ValueError,'STALE_FAMILY',commit,db,secret,actor,request,TODAY)
