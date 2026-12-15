// Run from Node 18+ on the same workstation as Engage. No external packages.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {homedir} from 'node:os';
import {randomUUID} from 'node:crypto';
const home = process.env.QRM_HOME || join(homedir(),'PQIMS-Engage-1.1');
const port = Number(process.env.QRM_PORT||8765);
const token = readFileSync(join(home,'integration.token'),'utf8').trim();
const body = JSON.parse(readFileSync(new URL('ag-ui.json', import.meta.url),'utf8'));
body.runId = randomUUID();
const res = await fetch('http://127.0.0.1:'+port+'/ag-ui',{method:'POST',redirect:'error',
 headers:{'Content-Type':'application/json','Accept':'text/event-stream','Authorization':'Bearer '+token},
 body:JSON.stringify(body)});
if(!res.ok)throw Error('HTTP '+res.status);
const events = (await res.text()).split('\n').filter(l=>l.startsWith('data: ')).map(l=>JSON.parse(l.slice(6)));
const text = events.filter(e=>e.type==='TEXT_MESSAGE_CONTENT').map(e=>e.delta).join('');
if (events[0]?.type!=='RUN_STARTED'||events.at(-1)?.type!=='RUN_FINISHED'||!text.includes('60 HIGH'))throw Error('Unexpected result');
console.log('PASS AG-UI Node client',text);
