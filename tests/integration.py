"""Real zipapp and MCP SDK client. Local HTTP model server is a controlled double."""
import os,sys,subprocess,time,tempfile,threading,json,asyncio,shutil,importlib.metadata
import http.cookiejar,urllib.request,urllib.error,socket
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
import jsonschema

def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]
def ok(cond,msg):
    if not cond:raise RuntimeError(msg)
    print('PASS',msg)
class Model(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        req=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        draft=dict(question='Q',failure='F',rationale='R',controls='C',severity='MAJOR',detection='NONE',evidence=['event'])
        if 'inject' in str(req):draft['RPN']=5
        if 'fake-reference-999' in str(req):draft['evidence']=['missing']
        if self.path=='/api/generate' and req.get('format')=='json':
            out={'response':json.dumps(draft)}
        elif self.path=='/v1/chat/completions' and req['messages'][0]['role']=='system' and self.headers.get('Authorization')=='Bearer local-test':
            out=dict(choices=[dict(message={'content':json.dumps(draft)})])
        else:self.send_error(400);return
        self.send_response(200);self.end_headers()
        self.wfile.write(json.dumps(out).encode())

def run(binary,tmp,model):
    folder=Path(tmp)/'application folder'
    folder.mkdir()
    app=Path(shutil.copy(binary,folder))
    data=Path(tmp)/'home'
    addr='http://127.0.0.1:'+str(port())
    env=dict(os.environ,QRM_HOME=str(data),QRM_PORT=addr.split(':')[-1],QRM_MODEL_PORT=str(model.server_port),QRM_MODEL_KEY='local-test',QRM_PROVIDER='ollama',QRM_HEADLESS='1')
    subprocess.run([sys.executable,app,'configure'],env=env,check=True,stdout=subprocess.DEVNULL)
    def config(k):return json.loads((folder/'connectors'/'generated'/(k+'.json')).read_text())
    def example(k):return json.loads((binary.parent/'connectors'/(k+'.json')).read_text())
    spec=config('openapi')
    schemas={k[4:]:v['post']['requestBody']['content']['application/json']['schema'] for k,v in spec['paths'].items()}
    for v in schemas.values():jsonschema.Draft202012Validator.check_schema(v)
    ok(len(schemas)==6,'Six OpenAPI tool input schemas')
    op=config('opencode')['mcp']['pqims_qrm']
    ant=config('mcp_config')['mcpServers']['pqims_qrm']
    cc=config('claude_code')['mcpServers']['pqims_qrm']
    ok([ant['command'],*ant['args']]==op['command'] and ant==config('claude_desktop_config')['mcpServers']['pqims_qrm'] and cc['type']=='stdio','Client config generation in path with spaces')
    def start():
        proc=subprocess.Popen([sys.executable,str(app)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for i in range(200):
            try:
                if opener.open(addr+'/',timeout=1).status==200:return proc
            except OSError:time.sleep(.1)
        proc.terminate()
        raise RuntimeError('startup')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    proc=start()
    def post(path,x,web=False,invalid=False,origin=False):
        headers={'Content-Type':'application/json'}
        if web:headers.update({'X-Engage':'1','Origin':addr})
        else:headers['Authorization']='Bearer '+('incorrect' if invalid else (data/'integration.token').read_text())
        if origin:headers['Origin']='https://invalid.example'
        req=urllib.request.Request(addr+path,json.dumps(x).encode(),headers)
        try:
            with opener.open(req,timeout=10) as r:
                if path=='/ag-ui':return [json.loads(l[6:]) for l in r.read().decode().splitlines() if l.startswith('data: ')]
                return json.load(r)
        except urllib.error.HTTPError as e:return e.code
    def api(k,x={}):return post('/v1/qrm_'+k,x)
    intake=example('submit')
    async def check_mcp():
        params=StdioServerParameters(command=ant['command'],args=ant['args'],env=ant['env'])
        async with stdio_client(params) as (r,w):
            async with ClientSession(r,w) as session:
                init=await session.initialize()
                ok(init.serverInfo.version=='1.1.0','MCP SDK '+importlib.metadata.version('mcp')+' initialization '+init.protocolVersion)
                await session.send_ping()
                names=await session.list_tools()
                ok(set(t.name for t in names.tools)==set(schemas),'MCP discovery matches REST')
                for t in names.tools:
                    ok(t.inputSchema==schemas[t.name],'MCP schema '+t.name)
                async def call(k,args={}):
                    r=await session.call_tool('qrm_'+k,arguments=args)
                    if r.isError:raise RuntimeError(r.content[0].text)
                    return r.structuredContent
                ok((await call('info'))['version']=='1.1.0','MCP policy')
                ok((await call('demo'))['after_signal']=='F4','MCP demo')
                ok((await call('preview',example('preview')))['initial']['RPN']==60,'MCP preview')
                bad=await session.call_tool('qrm_preview',arguments=dict(example('preview'),S=1))
                ok(bad.isError,'MCP numeric injection refused')
                ok((await call('advise',{'question':'Q','evidence':'Training'}))['draft']['evidence']==['event'],'MCP to mock Ollama')
                receipt=(await call('submit',intake))['receipt']
                ok((await call('status',dict(receipt=receipt)))['state']=='AWAITING_HUMAN_REVIEW','MCP intake and receipt')
                return receipt
    try:
        ok(post('/v1/qrm_info',{},invalid=True)==401,'No bearer token access')
        ok(post('/v1/qrm_demo',{},origin=True)==403,'Reject browser origin on integration route')
        ok(api('approve',{})==400,'No approval tool')
        ok(api('preview',dict(example('preview'),annual=42))==400,'REST numeric field refusal')
        ok(api('preview',dict(example('preview'),frequency='O3_3'))==400,'Unknown class refusal')
        ok(api('advise',dict(question='inject',evidence='e'))==503,'Reject numeric mock model output')
        ok(api('advise',dict(question='fake-reference-999',evidence='e'))==503,'Reject unknown mock evidence')
        client=binary.parent/'connectors'/'tools.py'
        cli=json.loads(subprocess.check_output([sys.executable,client,'preview',client.with_name('preview.json')],env=env))
        ok(cli['initial']['RPN']==60,'Connector preview CLI')
        subprocess.run(['node',client.with_name('test-ag-ui.mjs')],env=env,check=True)
        subprocess.run([sys.executable,app,'check'],env=env,check=True,stdout=subprocess.DEVNULL)
        ok(json.loads(subprocess.check_output([sys.executable,app,'check-model'],env=env))['draft']['evidence']==['event'],'Diagnostic model probe with mock')
        receipt=asyncio.run(check_mcp())
        async def http_mcp():
            import httpx
            from mcp.client.streamable_http import streamable_http_client
            async with httpx.AsyncClient(headers={'Authorization':'Bearer '+(data/'integration.token').read_text()},trust_env=False) as client:
                async with streamable_http_client(addr+'/mcp',http_client=client) as (r,w,_):
                    async with ClientSession(r,w) as sess:
                        await sess.initialize()
                        ok(len((await sess.list_tools()).tools)==6,'MCP HTTP discovery')
                        r=await sess.call_tool('qrm_demo',arguments={})
                        ok(r.structuredContent['initial']['RPN']==60,'MCP HTTP example')
                        r=await sess.call_tool('qrm_status',arguments={'receipt':receipt})
                        ok(r.structuredContent['state']=='AWAITING_HUMAN_REVIEW','MCP HTTP receipt from stdio')
                        r=await sess.call_tool('qrm_preview',arguments={'S':1})
                        ok(r.isError,'MCP HTTP refuses invalid schema')
        asyncio.run(http_mcp())
        check=dict(receipt=receipt)
        ok(api('submit',intake)['duplicate'],'Retry deduplicated across MCP and REST')
        ok(api('submit',dict(intake,narrative='different'))==409,'Idempotency conflict')
        ok(api('status',dict(receipt='unknown'))==400,'Unknown receipt')
        ag=example('ag-ui')
        frames=post('/ag-ui',ag)
        ok([e['type'] for e in frames]==['RUN_STARTED','TEXT_MESSAGE_START','TEXT_MESSAGE_CONTENT','TEXT_MESSAGE_END','RUN_FINISHED'] and '60 HIGH' in frames[2]['delta'],'AG-UI SSE lifecycle, HPLC example')
        ok(frames[0]['runId']==frames[-1]['runId']==ag['runId'] and frames[1]['messageId']==frames[3]['messageId'],'AG-UI event IDs')
        ag['messages'][0]['content']=[{'type':'text','text':'سؤال تجريبي'}]
        ok('Advisory draft' in post('/ag-ui',ag)[2]['delta'],'AG-UI multipart Arabic request, mock response')
        ag['messages'][0]['content']='/preview {"D":1}'
        ok(post('/ag-ui',ag)[-1]['type']=='RUN_ERROR','AG-UI invalid simulation rejected')
        accounts={l.split()[0]:l.split()[2] for l in (data/'Training-accounts.txt').read_text().splitlines()[1:]}
        user=dict(id='reviewer',password=accounts['reviewer'])
        def web(k,x={}):return post('/'+k,x,web=True)
        web('login',user)
        d=web('desk')
        ok(web('playground',dict(name='qrm_preview',args=d['example']))==api('preview',example('preview')),'Simulator matches REST')
        ok(web('playground',dict(name='qrm_submit',args=intake))['error']=='UNKNOWN_TOOL','No intake from simulator')
        ok(not d['rows'] and len(d['inbox'])==1,'Unsigned submission creates no QRA')
        req=dict(user,cid='',token='',op='create',data={k:v for k,v in intake.items() if k!='external_id'},external=dict(intake=d['inbox'][0]['key'],share=False))
        ok(web('commit',dict(req,password='incorrect'))['error']=='AUTH_FAILED','Intake needs reauthentication')
        ok('cid' in web('commit',req),'Human-signed intake creates draft')
        ok('error' in web('commit',req),'Reject repeated acceptance')
        ok(api('status',check)==dict(state='RECEIVED_BY_REVIEWER'),'Private default')
        shared=api('submit',dict(intake,external_id='unique-next'))['receipt']
        req['external']=dict(intake=web('desk')['inbox'][0]['key'],share=True)
        web('commit',req)
        ok(api('status',dict(receipt=shared))==dict(use='TRAINING_ONLY',state='DRAFT',rev=1),'Opt-in status without narrative')
        ok(web('replay')['replayed']==2,'Replay after two imports')
        proc.terminate();proc.wait()
        env['QRM_PROVIDER']='openai-local'
        proc=start()
        ok(api('advise',dict(question='test',evidence='x'))['provider']=='openai-local','Mock local Chat Completions with authentication')
        ok(api('status',check)==dict(state='RECEIVED_BY_REVIEWER'),'Private receipt survives restart')
        env['QRM_PROVIDER']='disabled'
        proc.terminate();proc.wait();proc=start()
        ok(api('advise',dict(question='test',evidence='x'))==503 and api('demo')['initial']['RPN']==60,'Disabled model leaves deterministic simulation available')
    finally:proc.terminate();proc.wait()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,HTTPServer(('127.0.0.1',0),Model) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:run(Path(sys.argv[1]).resolve(),tmp,server)
        finally:server.shutdown()
