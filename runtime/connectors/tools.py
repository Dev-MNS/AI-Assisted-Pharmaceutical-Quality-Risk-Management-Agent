"""Stdlib server-side example. Do not embed a gateway secret in a browser."""
import argparse,json,os,sys,urllib.request,urllib.error
from pathlib import Path
class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):raise ValueError('Redirect refused')
def call(tool,payload):
    if tool not in ('demo','info','preview','submit','status','advise'):raise ValueError('Unknown tool')
    home=Path(os.getenv('QRM_HOME',str(Path.home()/'PQIMS-Engage-1.1')))
    token=(home/'integration.token').read_text(encoding='ascii').strip()
    port=int(os.getenv('QRM_PORT','8765'))
    req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/qrm_'+tool,json.dumps(payload).encode(),
        {'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),LocalOnly()).open(req,timeout=125) as r:
        return json.load(r)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tool',choices=['demo','info','preview','submit','status','advise'])
    parser.add_argument('file',nargs='?',help='JSON path or - for stdin')
    a=parser.parse_args()
    data=json.load(sys.stdin) if a.file=='-' else json.loads(Path(a.file).read_text(encoding='utf-8-sig')) if a.file else {}
    try:print(json.dumps(call(a.tool,data),ensure_ascii=False,indent=2))
    except urllib.error.HTTPError as exc:sys.exit(exc.read().decode())
