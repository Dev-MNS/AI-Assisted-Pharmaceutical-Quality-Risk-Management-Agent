"""Local operator CLI for PQIMS hand-off, search and advisory chat."""
import argparse,json,os,getpass,http.cookiejar,urllib.request
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('action',choices=['list','import','export','search','chat','replay'])
parser.add_argument('target',nargs='?',help='case ID or intake JSON for import')
parser.add_argument('--user',default='reviewer')
a=parser.parse_args()
addr='http://127.0.0.1:'+str(int(os.getenv('QRM_PORT','8765')))
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def send(path,**fields):
    req=urllib.request.Request(addr+'/'+path,json.dumps(fields).encode(),{'Content-Type':'application/json','Origin':addr,'X-Engage':'1'})
    response=json.load(opener.open(req,timeout=125))
    if 'error' in response:raise SystemExit(response['error'])
    return response
def display(obj):print(json.dumps(obj,ensure_ascii=False,indent=2))
if a.action not in ('list','replay') and not a.target:parser.error('target required')
send('login',id=a.user,password=getpass.getpass('Training password: '))
try:
    if a.action=='list':
        for k,row in send('desk')['rows'].items():print(k,row['data']['event'],row['data']['state'])
    if a.action=='replay':display(send('replay'))
    if a.action=='import':
        payload=json.loads(Path(a.target).read_text(encoding='utf8'))
        display(payload)
        print('Sign to create a training draft only. Ctrl+C cancels.')
        display(send('commit',op='create',id=input('Re-enter user: '),password=getpass.getpass('Confirm password: '),cid='',token='',data=payload))
    if a.action=='export':
        obj=send('export',cid=a.target)
        with open(obj['id']+'.json','x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
        print('Exported',obj['id'])
    if a.action in ('chat','search'):
        print('Advisory only. Empty line exits.')
        while True:
            q=input('> ').strip()
            if not q:break
            display(send('assistant',cid=a.target,message=q,model=a.action=='chat'))
finally:send('logout')
