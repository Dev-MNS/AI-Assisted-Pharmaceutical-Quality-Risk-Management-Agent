"""Exercise the delivered zipapp in an isolated temporary directory."""
import json,os,subprocess,tempfile,time,sys,sqlite3,socket,threading,urllib.request,urllib.error,http.cookiejar
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from test_engine import basis,values,control
def check(ok,label):
    if not ok: raise RuntimeError(label)
    print('PASS',label)
def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]
def run(binary):
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp)
        n=port()
        addr='http://127.0.0.1:'+str(n)
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def post(action,**kw):
            req=urllib.request.Request(addr+'/'+action,json.dumps(kw).encode(),{'Origin':addr,'X-Engage':'1','Content-Type':'application/json'})
            return json.load(opener.open(req,timeout=12))
        def start():
            proc=subprocess.Popen([sys.executable,str(binary)],env=dict(os.environ,QRM_HOME=tmp,QRM_HEADLESS='1',QRM_PORT=str(n)),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            for _ in range(200):
                try:
                    if b'Engage' in opener.open(addr,timeout=2).read():return proc
                except OSError:time.sleep(.1)
            proc.terminate()
            raise RuntimeError('startup')
        proc=start()
        try:
            keys={line.split()[0]:line.split()[2] for line in (home/'Training-accounts.txt').read_text().splitlines()[1:]}
            uid='reviewer'
            def login(user):
                nonlocal uid
                uid=user
                check(post('login',id=uid,password=keys[uid]).get('id')==uid,'Login '+uid)
            check(post('desk').get('error')=='LOGIN_REQUIRED','No anonymous read')
            check(post('login',id=uid,password='invalid').get('error')=='AUTH_FAILED','Invalid password')
            login(uid)
            c=''
            token=''
            def act(op,data,blocked=None,**kw):
                nonlocal c,token
                req=dict(cid=c,token=token,id=uid,password=keys[uid],op=op,data=data)
                req.update(kw)
                result=post('commit',**req)
                if blocked:
                    check(result.get('error')==blocked,op+' blocked '+blocked)
                    return
                check('cid' in result,op+' '+str(result))
                c=result['cid']
                r=post('desk')['rows'][c]
                token=r['token']
                return r['data']
            act('create',dict(event='DEMO',question='Release?',narrative='Synthetic manual integrations',hazard='CRITICAL_DI',purpose='failure'))
            act('triage',{},'STALE_REVISION',token='old')
            act('triage',{},'AUTH_FAILED',password='bad')
            act('triage',basis(dated=post('desk')['today']))
            act('select',dict(tool='FMECA',rationale='failure'))
            s=act('assess',dict(failure='manual integration',rationale='data',refs=['basis','occurrence','detection'],values=values(),analysis='failure',tree=None))
            check(s['initial']['RPN']==60,'RPN 60')
            s=act('control',control())
            check(s['residual']['RPN']==10,'Residual RPN 10')
            act('submit',dict(outcome='review'))
            act('approve',dict(meaning='accept'),'ROLE_OR_STATE_BLOCKED')
            login('manager')
            act('approve',dict(meaning='training approval'))
            login('reviewer')
            act('close',dict(resolution='skip'),'ROLE_OR_STATE_BLOCKED')
            act('capture',dict(lesson='lesson',prior='prior',detection='det',effectiveness='eff',gap='gap'))
            r=post('assistant',cid=c,message='manual integrations',model=False)
            check('event' in r['sources'],'Retrieval')
            s=act('signal',dict(reason='two further instruments'))
            check(s['f']==4 and s['rev']==2,'Escalate to F4')
            check(post('replay')['replayed']==9,'Full replay')
            record=post('export',cid=c)
            check(all(k not in json.dumps(record) for k in keys.values()),'No passwords exported')
            proc.terminate();proc.wait()
            proc=start();login(uid)
            check(post('replay')['replayed']==9,'Replay after restart')
            with sqlite3.connect(home/'records.db') as db:
                try:db.execute('DELETE FROM events')
                except sqlite3.IntegrityError:print('PASS append-only SQL guard')
                else:raise RuntimeError('guard')
                db.execute('DROP TRIGGER immutable')
                db.execute("UPDATE events SET seal='altered' WHERE seq=2")
            check(post('replay').get('error')=='AUDIT_INTEGRITY_ERROR','Alteration detected')
        finally:
            proc.terminate();proc.wait()
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
