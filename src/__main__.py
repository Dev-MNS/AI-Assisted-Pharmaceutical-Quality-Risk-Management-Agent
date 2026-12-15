from service import *
import bridge
import threading,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.cookies import SimpleCookie
from contextlib import closing

BASE=bridge.HOME
HOST='127.0.0.1:'+str(int(os.getenv('QRM_PORT','8765')))
sessions={}
failures={}
def dbopen():
    return sqlite3.connect(BASE/'records.db',timeout=15)
def scheduler():
    while True:
        try:
            with closing(dbopen()) as db,db:
                db.execute('BEGIN IMMEDIATE')
                tick(db,KEY,stamp())
        except Exception as e: print('Scheduler alert',e)
        time.sleep(60)
def authenticate(db,u,p):
    need(text(u))
    now=time.monotonic()
    attempts=[t for t in failures.get(u,[]) if now-t<300]
    need(len(attempts)<6,'LOGIN_COOLDOWN')
    try: actor=auth(db,u,p)
    except ValueError:
        if u in ROLES: failures[u]=attempts+[now]
        raise
    failures.pop(u,None)
    return actor
class Handler(BaseHTTPRequestHandler):
    def respond(self,x,html=False):
        body=x if html else dump(x).encode()
        self.send_response(200)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if getattr(self,'cookie',None): self.send_header('Set-Cookie','qrm='+self.cookie+'; HttpOnly; SameSite=Strict; Path=/')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def gateway(self):
        if self.headers.get('Host')!=HOST or self.headers.get('Origin') is not None:
            return self.problem(403,'SERVER_TO_SERVER_ONLY')
        if not hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+TOKEN).encode()):
            return self.problem(401,'TOKEN_REQUIRED')
        if self.headers.get_content_type()!='application/json':
            return self.problem(415,'JSON_REQUIRED')
        try:
            n=int(self.headers.get('Content-Length','0'))
            need(0<n<=180000)
            x=json.loads(self.rfile.read(n))
            need(type(x)==dict)
            with closing(dbopen()) as db,db:
                if self.path=='/mcp':
                    if self.headers.get('MCP-Protocol-Version','2025-03-26') not in ('2025-11-25','2025-06-18','2025-03-26','2024-11-05'):
                        return self.problem(400,'INVALID_PROTOCOL_VERSION')
                    value=bridge.rpc(x,lambda name,args:bridge.execute(name,args,db,KEY))
                    if value is None:
                        self.send_response(202)
                        self.send_header('Content-Length','0')
                        return self.end_headers()
                    if value.get('result',{}).get('isError'):db.rollback()
                    else:db.commit()
                    return self.respond(value)
                if self.path=='/ag-ui':
                    stream=bridge.ag_events(x,db,KEY)
                    self.send_response(200)
                    self.send_header('Content-Type','text/event-stream; charset=utf-8')
                    self.send_header('Cache-Control','no-cache, no-store')
                    self.send_header('Connection','close')
                    self.end_headers()
                    for event in stream:
                        self.wfile.write(('data: '+dump(event)+'\n\n').encode())
                        self.wfile.flush()
                    return
                value=bridge.execute(self.path[4:],x,db,KEY)
            self.respond(value)
        except (ConnectionResetError,BrokenPipeError):return
        except (KeyError,ValueError,TypeError) as err:
            reason=str(err) if type(err)==ValueError else 'INVALID_REQUEST'
            return self.problem(409 if reason=='IDEMPOTENCY_CONFLICT' else 503 if reason.startswith('MODEL_') else 400,reason)
        except Exception:
            return self.problem(503,'SERVICE_UNAVAILABLE')
    def problem(self,code,reason):
        body=dump(dict(error=reason)).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path=='/mcp':
            if self.headers.get('Origin') is not None:return self.problem(403,'SERVER_TO_SERVER_ONLY')
            self.send_response(405)
            self.send_header('Allow','POST')
            self.end_headers()
            return
        if self.path!='/' or self.headers['Host']!=HOST: return self.send_error(403)
        self.respond(resource('index.html'),True)
    def do_POST(self):
        if self.path.startswith('/v1/') or self.path in ('/mcp','/ag-ui'):return self.gateway()
        if self.headers['Host']!=HOST or self.headers['Origin']!='http://'+HOST or self.headers['X-Engage']!='1':
            return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            need(0<n<=180000)
            x=json.loads(self.rfile.read(n))
            need(type(x)==dict)
            with closing(dbopen()) as db,db:
                answer=self.dispatch(db,x)
        except ValueError as err: answer=dict(error=str(err))
        except Exception as err:
            print(type(err).__name__)
            answer=dict(error='REQUEST_FAILED')
        self.respond(answer)
    def dispatch(self,db,x):
        cookie=SimpleCookie(self.headers.get('Cookie','')).get('qrm')
        sid=cookie.value if cookie else ''
        if self.path=='/login':
            who=authenticate(db,x['id'],x['password'])
            sessions.pop(sid,None)
            self.cookie=secrets.token_hex(32)
            sessions[self.cookie]=(who,time.monotonic())
            return who
        if self.path=='/logout':
            sessions.pop(sid,None)
            self.cookie='expired'
            return {}
        who,last=sessions.get(sid,(None,0))
        need(who and time.monotonic()-last<1200,'LOGIN_REQUIRED')
        sessions[sid]=(who,time.monotonic())
        if self.path=='/commit':
            need(authenticate(db,x.pop('id'),x.pop('password'))==who,'SIGNER_MISMATCH')
        db.execute('BEGIN IMMEDIATE')
        tick(db,KEY,stamp())
        if self.path=='/commit':
            if 'external' in x:return bridge.receive(db,KEY,x,who,stamp(),read(db,KEY)[1])
            return commit(db,KEY,who,x,stamp())
        rows,logs=read(db,KEY,self.path=='/replay')
        if self.path=='/playground':
            need(x.get('name') in ('qrm_preview','qrm_demo','qrm_info'),'UNKNOWN_TOOL')
            return bridge.execute(x['name'],x.get('args',{}),db,KEY)
        if self.path=='/replay':
            return dict(verified=len(logs),replayed=sum(e['type']=='transition' for e in logs),head=logs[-1]['seal'] if logs else '')
        if self.path=='/desk':
            for cid,row in rows.items():
                family={k:r['token'] for k,r in rows.items() if r['data']['hazard']==row['data']['hazard']}
                row.update(family=list(family),family_token=sha(family))
                row['actions']=permissions(row['data'],who['role'],who['id'],row['policy'])
            return dict(rows=rows,who=who,policy=P,example=bridge.DEMO,inbox=bridge.inbox(logs) if who['role'] in ('OWNER','QA_REVIEWER') else [],provider=os.getenv('QRM_PROVIDER','ollama'),today=stamp()[:10],new=permissions({},who['role'],who['id'],P),
                history=[{k:e[k] for k in ('seq','cid','op','utc','actor','type','meaning','seal')} for e in logs])
        cid=x['cid']
        need(cid in rows,'CASE_NOT_FOUND')
        subset=[e for e in logs if e['cid']==cid]
        if self.path=='/export': return dict(id=cid,history=subset,version='1.1.0')
        if self.path=='/assistant':
            q=x['message']
            need(text(q))
            row=rows[cid]
            docs=retrieve(row['data'],q,rows)
            history=[(e['input']['message'],e['output'].get('draft')) for e in subset if e['type']=='advisory'][-3:]
            db.commit()
            if x.get('model') is True:
                try: out=advice(q,docs,history)
                except Exception: out={'notice':'Local model unavailable or rejected output. Retrieved excerpts only.'}
            else: out={'notice':'Local search • excerpts only'}
            db.execute('BEGIN IMMEDIATE')
            current,logs=read(db,KEY)
            need(current[cid]['token']==row['token'],'STALE_REVISION')
            append(db,KEY,logs,cid,who,'assistant',dict(message=q,docs=docs,token=row['token']),out,'advisory',stamp(),row['policy'])
            return dict(out,sources=docs)
        raise ValueError('UNKNOWN_ROUTE')
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)>1:
        mode=sys.argv[1]
        if mode=='mcp':bridge.mcp()
        elif mode=='configure':bridge.configs()
        elif mode=='demo':print(json.dumps(bridge.demo(),indent=2))
        elif mode=='check':
            for name in ('qrm_info','qrm_demo'):
                print(name,bridge.call_api(name,{})['version' if name=='qrm_info' else 'initial'])
        elif mode=='check-model':
            print(dump(bridge.call_api('qrm_advise',dict(question='Describe the possible failure and controls.',evidence='Synthetic audit log contains unexplained changes.'))))
        else:sys.exit('Modes: configure | mcp | demo | check | check-model')
        sys.exit(0)
    config=Path(sys.argv[0]).resolve().with_name('local-model.json')
    if config.exists():
        settings=json.loads(config.read_text(encoding='utf-8-sig'))
        need(type(settings)==dict and set(settings)<= {'provider','model','port'},'INVALID_LOCAL_SETTINGS')
        for k,v in settings.items():os.environ.setdefault('QRM_'+('MODEL_PORT' if k=='port' else k.upper()),str(v))
    server=ThreadingHTTPServer(('127.0.0.1',int(HOST.split(':')[1])),Handler)
    KEY=initialize(BASE)
    with closing(dbopen()) as db:
        current,_=read(db,KEY)
        need(all(r['engine']==ENGINE for r in current.values()),'Use a separate QRM_HOME for this build.')
    TOKEN=bridge.ensure_token()
    print('AG-UI '+bridge.URL+'/ag-ui | Server credential: '+str(bridge.token_file()))
    print('PQIMS Engage 1.1.0 • TRAINING ONLY\nhttp://'+HOST+'\nAccounts: '+str(BASE/'Training-accounts.txt'),flush=True)
    threading.Thread(target=scheduler,daemon=True).start()
    if not os.getenv('QRM_HEADLESS'): threading.Timer(1,lambda:webbrowser.open('http://'+HOST)).start()
    server.serve_forever()
