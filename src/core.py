"""Deterministic event reducer. No network, files, identity checks or system clock."""
import json, hashlib, calendar
from datetime import date,timedelta
from decimal import Decimal

def dump(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def sha(x):
    return hashlib.sha256(dump(x).encode()).hexdigest()
def need(test,code='REJECT_SCHEMA'):
    if not test: raise ValueError(code)
def exact(x,keys):
    need(type(x)==dict and set(x)==set(keys.split()))
def text(x):
    return type(x)==str and 0<len(x.strip())<=8000
def filled(x,*keys):
    need(all(text(x.get(k)) for k in keys),'INSUFFICIENT_EVIDENCE')
def due(day,months):
    d=date.fromisoformat(day)
    y,m=divmod(d.month+months-1,12)
    return d.replace(year=d.year+y,month=m+1,day=min(d.day,calendar.monthrange(d.year+y,m+1)[1])).isoformat()
def form(i,u,c,p,critical=False):
    need(all(type(n)==int and 1<=n<=p['max'] for n in [i,u,c]))
    a,b,v=p['combined']
    return max([r[n-1] for r,n in zip(p['drivers'],[i,u,c])]+[v if i>=a and u>=b else 1,p['critical_floor'] if critical else 1])
def band(n,p,table='bands'):
    return max(t for t in p[table] if n>=t[0])[1]
def occurrence(n,p):
    need(type(n)==int and 0<=n<=100000000)
    return sum(n>=t for t in p['annual'])
def score(x,mode,p):
    exact(x,'severity annual detection outcome')
    if mode=='qual':
        need(x['outcome'] in p['qual'],'REJECT_VOCAB')
        return dict(band=p['qual'][x['outcome']],flags=[],outcome=x['outcome'])
    need(x['severity'] in p['severity'] and x['detection'] in p['detection'],'REJECT_VOCAB')
    s,o,d=p['severity'].index(x['severity'])+1,occurrence(x['annual'],p),p['detection'].index(x['detection'])+1
    flags=[]
    if s>=p['critical']: flags+=['CRITICAL_S5','CAPA_MANDATORY']
    if d>=p['blind'][1] and s>=p['blind'][0]: flags+=['BLIND_SPOT']
    r=dict(S=s,O=o,D=d,flags=flags)
    if mode=='matrix': r.update(SO=s*o,band=band(s*o,p,'matrix'))
    else: r.update(RPN=s*o*d,band=band(s*o*d,p))
    return r
def governance(f,results,p):
    profile=p['profiles'][f-1]
    rank,days=f,profile['days']
    for r in results:
        _,_,a,t=next(q for q in p['bands'] if q[1]==r['band'])
        rank=max(rank,a,p['critical_role'] if r['flags'] else 1)
        days=min(days,t)
    return p['profiles'][rank-1]['role'],days
def options(s,p,f):
    return [k for k in p['profiles'][f-1]['tools'] if
        s['purpose'] in p['tools'][k][0].split(',') and
        s['hazard'] in p['fit'].get(k,[s['hazard']]) and
        s['coverage']>=p['tools'][k][1] and
        (p['tools'][k][2]!='limited' or not s['quant'])]
def refs(x):
    need(type(x)==list and x,'INSUFFICIENT_EVIDENCE')
    docs={}
    for item in x:
        exact(item,'ref kind excerpt')
        filled(item,'ref','excerpt')
        need(item['kind'] in ('basis','occurrence','detection','quantitative','other'))
        need(item['ref'].strip() not in docs,'DUPLICATE_REFERENCE')
        docs[item['ref'].strip()]=item
    return docs
def evidence(s,ids,minimum):
    need(type(ids)==list and all(text(k) and k in s['docs'] for k in ids) and len(set(ids))>=minimum,'INSUFFICIENT_EVIDENCE')
    return {s['docs'][k]['kind'] for k in ids}
def tree(x):
    exact(x,'gate a b')
    need(x['gate'] in ('AND','OR'))
    need(all(type(x[k])==int and 0<=x[k]<=1000000 for k in ['a','b']))
    a,b=(Decimal(x[k])/1000000 for k in ['a','b'])
    fn=lambda x,y:x*y if xgate=='AND' else x+y-x*y
    xgate=x['gate']
    return dict(probability=str(fn(a,b)),a_removed=str(fn(0,b)),b_removed=str(fn(a,0)))
def rescore(a,b,x,p):
    need(x['kind'] in p['effects'],'REJECT_VOCAB')
    if 'S' in a and b['S']<a['S']:
        need(x['kind']=='REDESIGN' and text(x['elimination']),'SEVERITY_INVARIANT')
    need(p['effects'][x['kind']],'NO_CREDIT_R09')
    need(all(b[k]>=a[k] or k in p['effects'][x['kind']] for k in 'SOD' if k in a),'CONTROL_EFFECT_MISMATCH')
    need(text(x['implementation']) and text(x['effectiveness']) and x['implementation'].strip()!=x['effectiveness'].strip(),'UNVERIFIED_CONTROL')
    need('CAPA_MANDATORY' not in a['flags'] or text(x['capa']),'CAPA_REQUIRED')
def permissions(s,role,user,p):
    st=s.get('state','NEW')
    act=[]
    if st=='NEW': return ['create'] if role in ('OWNER','QA_REVIEWER') else []
    if role=='SYSTEM': return ['tick']
    if role=='QA_REVIEWER':
        if st in ('DRAFT','REOPENED'): act+=['triage']
        act+=['family_signal']
        if st=='FORMALITY_SET': act+=['select','raise']
        if st=='TOOL_SELECTED': act+=['assess']
        if st in ('CONTROLS_REQUIRED','EVALUATED'): act+=['control']
        if st in ('EVALUATED','VERIFIED'): act+=['submit']
        if st=='APPROVED': act+=['capture']
        if st in ('MONITORING','REVIEW_DUE'): act+=['review']
        if st=='MONITORING': act+=['close','refresh']
        if st=='NO_ADMISSIBLE_TOOL': act+=['action','raise']
    if role=='QA_HEAD':
        if st=='LIMITED': act+=['waiver']
        if st=='GAP': act+=['interim']
        if st=='MONITORING': act+=['lower']
    if st=='CHALLENGE' and role=='CHALLENGER' and user not in s['team']: act+=['challenge']
    if st=='PENDING_APPROVAL' and role==s['authority'] and user!=s['assessor']: act+=['approve']
    if st=='QP_REQUIRED' and role=='QP': act+=['countersign']
    if role in ('OWNER','QA_REVIEWER','QA_MANAGER','QA_HEAD','QP','CHALLENGER'):
        act+=['signal','revise']
    return act
def reset(s,reason,p,inc=0):
    keep='event question narrative hazard purpose rev umin f prior creator latest'
    r={k:s[k] for k in keep.split() if k in s}
    r.update(state='REOPENED',rev=s['rev']+1,reason=reason,cycles=0)
    if 'u' in s or 'umin' in s:
        r['umin']=min(p['max'],s.get('u',s.get('umin',1))+inc)
        if 'i' in s:
            r.update(i=s['i'],c=s['c'],u=r['umin'])
            r['f']=max(s['f'],form(r['i'],r['u'],r['c'],p,s['hazard'] in p['critical_hazards']))
    return r
def route(s,p):
    s['options']=options(s,p,s['f'])
    s['state']='FORMALITY_SET' if s['options'] else 'NO_ADMISSIBLE_TOOL'
    if not s['options']: s['reason']='NO_ADMISSIBLE_TOOL'
def apply(old,op,x,who,day,p):
    """Return new JSON state from a trusted actor, frozen date, payload and site policy."""
    s=json.loads(dump(old))
    role,user=who['role'],who['id']
    need(op in permissions(s,role,user,p),'ROLE_OR_STATE_BLOCKED')
    if op=='create':
        exact(x,'event question narrative hazard purpose')
        filled(x,*x)
        need(x['hazard'] in p['hazards'] and x['purpose'] in p['questions'],'REJECT_VOCAB')
        return dict(x,state='DRAFT',rev=1,creator=user,cycles=0)
    if op=='triage':
        exact(x,'docs knowledge process importance basis dated team qp critical_gap rationale')
        filled(x,'rationale')
        need(type(x['qp'])==bool and type(x['critical_gap'])==bool)
        need(x['knowledge'] in p['knowledge'] and x['process'] in p['process'],'REJECT_VOCAB')
        need(type(x['importance'])==int and 1<=x['importance']<=p['max'])
        need(type(x['team'])==dict and all(text(k) and text(v) for k,v in x['team'].items()))
        s['docs']=refs(x['docs'])
        need(text(x['basis']) and x['basis'] in s['docs'] and s['docs'][x['basis']]['kind']=='basis','INSUFFICIENT_FORMALITY_BASIS')
        need(x['dated']<=day and due(x['dated'],p['ttl_months'])>day,'STALE_BASIS_REFRESH_REQUIRED')
        i=max(p['hazards'][s['hazard']],x['importance'],s.get('i',1))
        u=max(s.get('umin',1),p['knowledge'][x['knowledge']])
        c=p['process'][x['process']]
        f=max(form(i,u,c,p,s['hazard'] in p['critical_hazards']),s.get('f',1))
        kinds={v['kind'] for v in x['docs']}
        quant={'basis','occurrence','detection','quantitative'}<=kinds
        coverage=next(r['level'] for r in p['coverage'] if set(r['kinds'])<=kinds and len(s['docs'])>=r['min'])
        s.update(i=i,u=u,c=c,f=f,coverage=coverage,quant=quant,team=x['team'],qp=x['qp'],gap=x['critical_gap'],expires=due(x['dated'],p['ttl_months']))
        route(s,p)
    elif op=='raise':
        exact(x,'reason')
        filled(x,'reason')
        candidates=[n for n in range(s['f']+1,len(p['profiles'])+1) if options(s,p,n)]
        need(candidates,'NO_HIGHER_TOOL')
        s.update(f=min(candidates),reason='FORMALITY_ESCALATED')
        route(s,p)
    elif op in ('action','waiver'):
        exact(x,'owner deadline decision')
        filled(x,*x)
        need(date.fromisoformat(x['deadline'])>date.fromisoformat(day),'ACTION_DATE_REQUIRED')
        s.update(knowledge_action=x,state='TOOL_SELECTED' if op=='waiver' else 'ACTION_OPEN')
    elif op=='select':
        exact(x,'tool rationale')
        need(x['tool'] in s['options'],'TOOL_NOT_ADMISSIBLE')
        filled(x,'rationale')
        mode=p['tools'][x['tool']][2]
        s.update(tool=x['tool'],mode=mode,state='LIMITED' if mode=='limited' else 'TOOL_SELECTED')
        if mode=='limited': s['warning']='DATA_LIMITATION'
    elif op=='assess':
        exact(x,'failure rationale refs values analysis tree')
        filled(x,'failure','rationale','analysis')
        profile=p['profiles'][s['f']-1]
        kinds=evidence(s,x['refs'],profile['evidence'])
        if profile.get('anchors'): need({'occurrence','detection'}<=kinds,'INSUFFICIENT_EVIDENCE')
        if s['mode']=='tree':
            need('quantitative' in kinds,'QUANTITATIVE_ANCHOR_REQUIRED')
            s['sensitivity']=tree(x['tree'])
        a=score(x['values'],s['mode'],p)
        f=max(p['escalate'][a['band']],form(max(s['i'],a.get('S',1)),s['u'],s['c'],p))
        if f>s['f']:
            s.update(f=f,i=max(s['i'],a.get('S',1)),reason='FORMALITY_ESCALATED',preliminary=a)
            route(s,p)
            return s
        if s['mode']=='limited':
            s['sensitivity']={k:[max(1,a[k]-1)*a['S']*a[other],min(p['max'],a[k]+1)*a['S']*a[other]] for k,other in [('O','D'),('D','O')]}
        if 'BLIND_SPOT' in a['flags']: s['escalation']='BLIND_SPOT'
        s.update(i=max(s['i'],a.get('S',1)),initial=a,assessor=user,failure=x['failure'],state='CONTROLS_REQUIRED' if a['flags'] or a['band']=='HIGH' else 'EVALUATED')
        s['authority'],s['days']=governance(s['f'],[a],p)
    elif op=='control':
        exact(x,'kind implementation effectiveness elimination capa values justification')
        filled(x,'justification')
        a=s['initial']
        b=score(x['values'],s['mode'],p)
        rescore(a,b,x,p)
        need(b['band']!='HIGH' and 'BLIND_SPOT' not in b['flags'],'MORE_CONTROLS_REQUIRED')
        need('S' not in b or b['S']<=a['S'],'REASSESS_WORSENED_SEVERITY')
        s.update(residual=b,state='VERIFIED',control=x)
        s['authority'],s['days']=governance(s['f'],[a,b],p)
    elif op=='submit':
        exact(x,'outcome')
        filled(x,'outcome')
        profile=p['profiles'][s['f']-1]
        functions=set(s['team'].values())
        need(len(functions)>=profile['functions'] and (set(profile['required'])<=functions),'PROFILE_VIOLATION')
        s.update(state='CHALLENGE' if profile.get('challenge') else 'GAP' if s['gap'] else 'PENDING_APPROVAL',outcome=x['outcome'])
    elif op=='challenge':
        exact(x,'report')
        filled(x,'report')
        s.update(challenge=x,state='GAP' if s['gap'] else 'PENDING_APPROVAL')
    elif op=='interim':
        exact(x,'controls justification')
        filled(x,*x)
        s.update(interim=x,state='PENDING_APPROVAL')
    elif op in ('approve','countersign'):
        exact(x,'meaning')
        filled(x,'meaning')
        need(day<s['expires'],'STALE_BASIS')
        if op=='approve' and s['qp']: s['state']='QP_REQUIRED'
        else: s.update(state='APPROVED',review=(date.fromisoformat(day)+timedelta(days=s['days'])).isoformat())
    elif op=='capture':
        need(set(x)==set(p['profiles'][s['f']-1]['ko']) and all(text(v) for v in x.values()),'KNOWLEDGE_NOT_CAPTURED')
        s.update(knowledge=x,state='MONITORING')
    elif op=='refresh':
        exact(x,'reference finding')
        filled(x,'reference','finding')
        need(day<s['expires'] and day<s['review'],'REFRESH_BEFORE_EXPIRY')
        s.update(refresh=x,expires=due(day,p['ttl_months']))
    elif op=='close':
        exact(x,'resolution')
        need(s.get('knowledge'),'KNOWLEDGE_NOT_CAPTURED')
        filled(x,'resolution')
        need(s['cycles'] and day<s['review'],'SUCCESSFUL_REVIEW_REQUIRED')
        s.update(state='CLOSED',resolution=x)
    elif op=='review':
        exact(x,'annual escapes observation')
        filled(x,'observation')
        need(day>=s['review'],'REVIEW_NOT_DUE')
        need(type(x['escapes'])==int and x['escapes']>=0)
        b=s.get('residual',s['initial'])
        obs=occurrence(x['annual'],p)
        delta=obs-b['O'] if 'O' in b else None
        s['latest']=dict(observed=obs,delta=delta,predicted_D=b.get('D'),escapes=x['escapes'],note=x['observation'])
        if x['escapes'] and b.get('D',p['max'])<=p['escape_detection']: s['latest']['warning']='DETECTION_FAILURE'
        if x['escapes'] or (delta or 0)>0:
            return reset(s,'CONTROL_ESCAPE' if x['escapes'] else 'RECURRENCE',p,1)
        s.update(cycles=s['cycles']+1,state='MONITORING',review=(date.fromisoformat(day)+timedelta(days=s['days'])).isoformat())
    elif op=='lower':
        exact(x,'knowledge evidence')
        filled(x,'evidence')
        need(x['knowledge'] in p['knowledge'])
        u=p['knowledge'][x['knowledge']]
        need(s['cycles']>=p['successful_cycles'] and u<s['u'] and day<s['review'] and s['f']>form(s['i'],u,s['c'],p,s['hazard'] in p['critical_hazards']),'F08_BLOCKED')
        s.update(f=s['f']-1,u=u)
        return reset(s,'QA_HEAD_DOWNGRADE',p)
    elif op=='family_signal':
        exact(x,'reason hazard')
        filled(x,'reason')
        need(x['hazard']==s['hazard'],'HAZARD_MISMATCH')
        return reset(s,'EXTERNAL_FAMILY_ALERT',p,1)
    elif op in ('signal','revise'):
        exact(x,'reason')
        filled(x,'reason')
        return reset(s,'SIGNAL' if op=='signal' else 'REVISION',p,int(op=='signal'))
    elif op=='tick':
        exact(x,'')
        if s.get('expires','9999')<=day and s['state']!='CLOSED': return reset(s,'STALE_KNOWLEDGE',p,1)
        if s['state']=='MONITORING' and s['review']<=day: s['state']='REVIEW_DUE'
    return s
