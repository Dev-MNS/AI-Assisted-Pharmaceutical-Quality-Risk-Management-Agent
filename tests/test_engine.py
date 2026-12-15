import sys,unittest,tempfile,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from service import *
from itertools import product
TODAY='2026-01-01'
def step(s,op,x,uid='reviewer',day=TODAY,p=P):
    return apply(s,op,x,dict(id=uid,role=ROLES.get(uid,'SYSTEM')),day,p)
def start(**kwargs):
    x=dict(event='DEMO-0143',question='Release risk?',narrative='Audit trail disabled',hazard='CRITICAL_DI',purpose='failure')
    return step({},'create',dict(x,**kwargs))
def basis(quant=False,**kwargs):
    kinds=['basis','occurrence','detection']+(['quantitative'] if quant else [])
    x=dict(docs=[dict(ref=k,kind=k,excerpt='Synthetic evidence '+k) for k in kinds],knowledge='PARTIAL',process='LOCAL_CDS',importance=1,basis='basis',dated=TODAY,team={'owner':'PROCESS','reviewer':'QA','csv':'IT'},qp=False,critical_gap=False,rationale='local CDS')
    return dict(x,**kwargs)
def tri(**kw):return step(start(),'triage',basis(**kw))
def choose(s,t='FMECA'):return step(s,'select',dict(tool=t,rationale='fit'))
def values(n=8,d='UNLIKELY',severity='PATIENT_HARM'):
    return dict(severity=severity,annual=n,detection=d,outcome='CONFORMING')
def assess(s,v=None):
    return step(s,'assess',dict(failure='false result',rationale='history',analysis='independent causes',refs=list(s['docs']),values=v or values(),tree=dict(a=500000,b=200000,gate='OR')))
def control(**kw):
    return dict(dict(kind='COMBINED',implementation='cfg',effectiveness='effective',elimination='',capa='capa',values=values(2,'CERTAIN'),justification='tested'),**kw)
def submitted(**kw):
    s=step(assess(choose(tri(**kw))),'control',control())
    return step(s,'submit',{'outcome':'control verified'})
def accept(s):return step(s,'approve',{'meaning':'accept training residual'},'manager')
def capture(s):return step(s,'capture',{k:'sample' for k in P['profiles'][s['f']-1]['ko']})
def review(s,escapes=0):
    return step(s,'review',dict(annual=2,escapes=escapes,observation='reviewed'),day=s['review'])
class Checks(unittest.TestCase):
    def test_01_band(self):
        self.assertEqual([band(n,P) for n in (24,25,59,60)],['LOW','MEDIUM','MEDIUM','HIGH'])
        self.assertNotIn(59,{a*b*c for a,b,c in product(range(1,6),repeat=3)})
    def test_02_critical(self):
        a=score(values(0,'CERTAIN'),'rpn',P)
        self.assertEqual((a['band'],a['RPN']),('LOW',5))
        self.assertIn('CAPA_MANDATORY',a['flags'])
    def test_03_injection(self):
        z=dict(question='q',failure='f',rationale='x',controls='c',severity='MINOR',detection='NONE',evidence=['doc'])
        self.assertEqual(proposal(z,{'doc':'a'}),z)
        for bad in (dict(S=2),dict(RPN=1),dict(severity=3),dict(evidence=['missing'])):
            self.assertRaises(ValueError,proposal,dict(z,**bad),{'doc':'a'})
    def test_04_evidence(self):
        self.assertRaises(ValueError,tri,docs=[])
        self.assertRaises(ValueError,tri,basis='missing')
        self.assertRaises(ValueError,evidence,tri(),['fake'],1)
    def test_05_severity(self):
        self.assertRaisesRegex(ValueError,'SEVERITY_INVARIANT',step,assess(choose(tri())),'control',control(values=values(2,'CERTAIN','MODERATE')))
    def test_06_replay_100(self):
        x=choose(tri())
        y=dump(assess(x))
        self.assertEqual(sum(dump(assess(x))==y for _ in range(100)),100)
    def test_07_human_gate(self):
        self.assertRaises(ValueError,accept,tri())
        self.assertRaises(ValueError,step,submitted(),'approve',dict(meaning='yes'),'reviewer')
        self.assertRaises(ValueError,step,submitted(),'approve',dict(meaning='yes'),'clock')
    def test_08_monotonicity(self):
        for drivers in product(range(1,6),repeat=3):
            for k in range(3):
                b=list(drivers);b[k]=min(5,b[k]+1)
                self.assertGreaterEqual(form(*b,P),form(*drivers,P))
    def test_09_floors(self):
        self.assertEqual(form(5,1,1,P),3)
        self.assertEqual(form(2,1,1,P,True),3)
    def test_10_orthogonal(self):
        s=assess(choose(tri(quant=True,knowledge='NOVEL'),'FMECA+FTA'),values(0,'CERTAIN','MINOR'))
        self.assertEqual((s['f'],s['initial']['band']),(4,'LOW'))
    def test_11_empty(self):
        s=tri(docs=basis()['docs'][:1])
        self.assertEqual(s['state'],'NO_ADMISSIBLE_TOOL')
        self.assertRaises(ValueError,choose,s)
        self.assertEqual(step(s,'action',dict(owner='QA',deadline='2026-02-01',decision='get docs'))['state'],'ACTION_OPEN')
    def test_12_illegal_lower(self):
        self.assertRaises(ValueError,step,capture(accept(submitted())),'lower',dict(knowledge='ESTABLISHED',evidence='abc'),'head')
    def test_13_ko_block(self):
        s=accept(submitted())
        self.assertRaises(ValueError,step,s,'close',dict(resolution='ok'))
        self.assertRaisesRegex(ValueError,'KNOWLEDGE_NOT_CAPTURED',step,s,'capture',dict(lesson='x'))
    def test_14_escape(self):
        s=review(capture(accept(submitted())),1)
        self.assertEqual((s['f'],s['u'],s['state'],s['rev']),(4,4,'REOPENED',2))
        self.assertNotIn('residual',s)
    def test_15_authority(self):
        self.assertEqual(governance(4,[dict(band='LOW',flags=[])],P)[0],'QA_HEAD')
    def test_16_review(self):
        s=submitted()
        self.assertEqual((s['days'],s['authority'],s['initial']['RPN'],s['residual']['RPN']),(90,'QA_MANAGER',60,10))
    def test_17_policy_mutation(self):
        p=copy.deepcopy(P)
        p['bands'][2][0]=61;p['profiles'][3]['days']=50;p['annual'][2]=9
        self.assertEqual((band(60,p),occurrence(8,p),governance(4,[],p)[1]),('MEDIUM',2,50))
    def test_18_control_evidence(self):
        for bad in (dict(kind='CONTAINMENT'),dict(kind='PREVENTIVE'),dict(capa=''),dict(effectiveness=''),dict(implementation='effective')):
            self.assertRaises(ValueError,step,assess(choose(tri())),'control',control(**bad))
    def test_19_independence(self):
        s=tri(quant=True,knowledge='LIMITED',team={'challenge':'IT','owner':'PROCESS','reviewer':'QA'})
        s=assess(choose(s,'FMECA+FTA'))
        self.assertEqual(Decimal(s['sensitivity']['probability']),Decimal('0.6'))
        s=step(step(s,'control',control()),'submit',dict(outcome='ok'))
        self.assertRaises(ValueError,step,s,'challenge',dict(report='x'),'challenge')
    def test_20_gap_qp(self):
        s=submitted(qp=True,critical_gap=True)
        self.assertRaises(ValueError,accept,s)
        s=accept(step(s,'interim',dict(controls='hold',justification='investigate'),'head'))
        self.assertEqual(s['state'],'QP_REQUIRED')
        self.assertEqual(step(s,'countersign',dict(meaning='reviewed'),'qp')['state'],'APPROVED')
    def test_21_signals(self):
        s=step(accept(submitted()),'signal',dict(reason='other instruments'))
        self.assertEqual((s['u'],s['f']),(4,4))
        s=step(s,'triage',basis(knowledge='VERIFIED_HISTORY'))
        self.assertEqual(s['f'],4)
        self.assertEqual(choose(s,'FMECA_LIMITED')['state'],'LIMITED')
    def test_22_review_due(self):
        s=capture(accept(submitted()))
        self.assertRaises(ValueError,step,s,'review',dict(annual=2,escapes=0,observation='early'))
        self.assertEqual(step(s,'tick',{},'clock',s['review'])['state'],'REVIEW_DUE')
        self.assertEqual(step(s,'tick',{},'clock','2027-01-01')['state'],'REOPENED')
        self.assertEqual(step(review(s),'close',dict(resolution='complete'),day='2026-04-02')['state'],'CLOSED')
    def test_23_lower_after_two_cycles(self):
        s=capture(accept(submitted()))
        s.update(f=4,u=4)
        s=review(review(s))
        b=step(s,'lower',dict(knowledge='PARTIAL',evidence='verified history'),'head','2026-07-01')
        self.assertEqual((b['f'],b['rev'],b['state']),(3,2,'REOPENED'))
    def test_24_f1_f2(self):
        a=step(start(hazard='DOCUMENT',purpose='known'),'triage',basis(knowledge='VERIFIED_HISTORY'))
        self.assertEqual(assess(choose(a,'CHECKLIST'))['initial']['band'],'LOW')
        b=step(start(hazard='DOCUMENT',purpose='known'),'triage',basis())
        self.assertEqual(assess(choose(b,'MATRIX'),values(2,'CERTAIN','MINOR'))['initial']['SO'],4)
        self.assertEqual(assess(choose(b,'MATRIX'))['f'],3)
    def test_25_blind(self):
        self.assertIn('BLIND_SPOT',score(values(1,'NONE','MAJOR'),'rpn',P)['flags'])
    def test_26_vocabulary(self):
        self.assertRaises(ValueError,score,values(True),'rpn',P)
        self.assertRaises(ValueError,score,values(4,'made up'),'rpn',P)
    def test_27_profile(self):
        self.assertRaisesRegex(ValueError,'PROFILE_VIOLATION',submitted,team={'QC':'QA'})
        self.assertRaisesRegex(ValueError,'TOOL_NOT_ADMISSIBLE',choose,tri(),'CHECKLIST')
    def test_28_retrieval(self):
        s=tri()
        self.assertIn('doc:basis',retrieve(s,'basis',{}))
    def test_29_site_knowledge(self):
        s=capture(accept(submitted()))
        self.assertIn('KO:01',retrieve(start(),'lesson',{'01':dict(data=s)}))
    def test_30_anniversary(self):
        self.assertEqual(due('2024-02-29',12),'2025-02-28')
if __name__=='__main__':unittest.main()
