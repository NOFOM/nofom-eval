"""Fixed software rehearsal, no triage rule and no medical prediction."""
import json
from grading import ROOT,read,require,load_map,score,ratio
DEMO=ROOT/'synthetic'
NAMES=['scheduled','priority','immediate']

def canonical(x):
    if x['site']=='A':
        require(set(x)=={'site','key','band','duration','signals','complete'})
        i,band,course,codes,complete=(x[y] for y in ['key','band','duration','signals','complete'])
    else:
        require(x['site']=='B' and set(x)=={'site','encounter','age_group','course',
                'observation_codes','form_status'})
        i,band=x['encounter'],x['age_group']
        course={'S':'short','P':'persistent','U':'unknown'}[x['course']]
        codes=x['observation_codes'].split('|')
        complete={'ok':True,'partial':False}[x['form_status']]
    require(i.startswith('FIC-') and band in ('0-4','5-9','10-14','15-19'))
    require(course in ('unknown','short','persistent') and type(complete) is bool)
    require(isinstance(codes,list) and 0<len(codes)==len(set(codes)))
    require(set(codes)<={'finding-X','finding-Y','finding-Z','finding-W'})
    return dict(id=i,ageBand=band,course=course,codes=sorted(codes),recordComplete=complete)

def inputs():
    rows=read(DEMO/'encounters.json')
    items=[canonical(x) for x in rows]
    require(len(items)==len({row['id'] for row in items})==24)
    return {'numClasses':3,'items':items}

def demo():
    data=inputs()
    require(data==read(DEMO/'input'/'index.json'))
    ids=[x['id'] for x in data['items']]
    y=load_map(DEMO/'reference.json',ids,3,full=True)
    z=load_map(DEMO/'response.json',ids,3)
    require(set(z)=={row['id'] for row in data['items'] if row['recordComplete']})
    cells=[[0]*4 for _ in NAMES]
    for i in ids:
        cells[y[i]][z.get(i,3)]+=1
    def split(t):
        m=score(y,z,3,t)
        pos=sum(v>=t for v in y.values())
        match=sum(y[i]>=t for i in z)
        return {'truePositivesAmongAnswered':sum(y[i]>=t and z[i]>=t for i in z),
                'referencePositivesAnswered':match,'referencePositivesTotal':pos,
                'sensitivityOnAnswered':m['referableSensitivity'],
                'specificityOnAnswered':m['referableSpecificity']}
    result=score(y,z,3,2)
    return {'scope':'fabricated reference labels and scripted responses, no clinical or model inference',
            'task':'one urgency level per structured encounter', 'rows':NAMES,
            'columns':NAMES+['unanswered'],'confusion':cells, 'encounters':len(y),
            'answered':len(z),'correct':sum(y[i]==z[i] for i in z),
            'inputFormats':len({row['site'] for row in read(DEMO/'encounters.json')}), 'coverage':result['coverage'],'qwkOnAnswered':result['qwk'],
            'exactAgreementOnAnswered':result['accuracy'],
            'underprioritized':sum(z[i]<y[i] for i in z),'overprioritized':sum(z[i]>y[i] for i in z),
            'priorityOrHigher':split(1),'immediate':split(2),
            'immediateCalledScheduled':cells[2][0],
            'immediateCalledPriority':cells[2][1],
            'immediateUnanswered':cells[2][3],
            'immediateIdentifiedAcrossAll':ratio(cells[2][2],sum(cells[2])),
            'fallback':'unanswered requires human review, no automatic default',
            'clinicalValidation':False}

if __name__=='__main__':
    report = demo()
    if report != read(ROOT / "expected.json"):
        raise SystemExit("Results differ from expected.json")
    print(json.dumps(report, indent=2))
