// Simulated DOM. Runs actual JS handlers against the isolated HTTP process.
const fs=require('fs'),assert=require('assert')
;(async()=>{
const base=process.argv[2],passwords=Object.fromEntries(fs.readFileSync(process.argv[3],'utf8').trim().split('\n').slice(1).map(l=>{let a=l.trim().split(' ');return [a[0],a[2]]}))
const html=await (await global.fetch(base)).text()
let cookie='',elts={}
const fetch=async (path,opts)=>{
 let r=await global.fetch(base+path,{...opts,headers:{...opts.headers,Cookie:cookie,Origin:base}})
 if(r.headers.get('set-cookie'))cookie=r.headers.get('set-cookie').split(';')[0]
 return r
}
const unesc=v=>v.replace(/&#(\d+);/g,(_,c)=>String.fromCharCode(+c))
function elem(id){
 return elts[id]??={querySelector(){return {}},insertAdjacentHTML(){},value:'',get valueAsNumber(){return Number(this.value)},set innerHTML(v){
   this.html=v
   for(let r of v.matchAll(/<input id="(\w+)"[^>]*value="([^"]*)"/g))elem(r[1]).value=unesc(r[2])
   for(let r of v.matchAll(/<textarea[^>]* id="(\w+)">([\s\S]*?)<\/textarea>/g))elem(r[1]).value=unesc(r[2])
   for(let r of v.matchAll(/<select id="(\w+)">([\s\S]*?)<\/select>/g))elem(r[1]).value=(r[2].match(/<option selected>([^<]+)/)||r[2].match(/<option >([^<]+)/))[1]
 }}
}
const document={getElementById:elem},window={scrollTo:()=>{}}
await eval('(async()=>{'+html.split('<script>')[1].split('</script>')[0]+`
const ev={preventDefault(){}}
async function enter(id){$('uid').value=id;$('pw').value=passwords[id];await $('auth').onsubmit(ev)}
async function perform(a){
 edit(a,true);$('signer').value=d.who.id;$('secret').value=passwords[d.who.id]
 if(a=='submit')$('outcome').value='verified'
 if(a=='approve')$('meaning').value='accept for training'
 await $('act').onsubmit(ev);console.log(a,s.state)
}
const token=fs.readFileSync(require('path').join(require('path').dirname(process.argv[3]),'integration.token'),'utf8')
const post=await global.fetch(base+'/v1/qrm_submit',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+token},body:JSON.stringify({external_id:'ui',event:'DEMO-007',question:'Test?',narrative:'Training',hazard:'CRITICAL_DI',purpose:'failure'})})
assert.equal(post.ok,true)
await enter('reviewer')
queue();receive(0);assert.equal(val('event'),'DEMO-007');$('share').checked=false;$('signer').value='reviewer';$('secret').value=passwords.reviewer
await $('act').onsubmit(ev);assert.equal(s.state,'DRAFT');assert.equal(d.inbox.length,0);console.log('PASS operator inbox form')
show('')
for(let a of ['create','triage','select','assess','control','submit'])await perform(a)
assert.equal(s.initial.RPN,60);assert.equal(s.residual.RPN,10)
await $('exit').onclick();await enter('manager');await perform('approve');assert.equal(s.state,'APPROVED')
await verify();console.log('PASS', $('alert').textContent)
})()`)
})().catch(e=>{console.error(e);process.exitCode=1})
