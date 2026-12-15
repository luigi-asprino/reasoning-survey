"""Summarise the raw results and write results/ecmo-cq-results-jena-<dul>.csv.

Usage: python report.py [dul43|lite]
Rules: a positive SELECT passes if it returns a row when non_empty is expected (none when empty is
expected); a negative ASK passes if it answers false; a SHACL CQ passes if it reports no violation
(the fixtures are meant to be clean). Rows are not compared with expected values.
"""
import json,csv,sys,collections
from pathlib import Path
FUS=Path(__file__).resolve().parent.parent; v=sys.argv[1] if len(sys.argv)>1 else 'dul43'
Q={q['id']:q for q in json.load(open(FUS/'data/queries.json'))['q']}
R=['none','transitive','rdfs','owl-micro','owl-mini','owl','compiled']
def load(r):
    d={}; p=FUS/f'results/raw/res_{v}_{r}.jsonl'
    if p.exists():
        for l in open(p):
            try: x=json.loads(l)
            except Exception: continue
            d[x['id']]=x
    return d
def ok(q,x):
    if x is None or 'error' in x: return None
    if q['kind']=='sparql_select': return (x['n']>0)==(q['expected']=='non_empty')
    if q['kind']=='sparql_ask': return x['ask']==False
    return x['n']==0
D={r:load(r) for r in R}
def cell(i,r):
    q=Q[i]; x=D[r].get(i)
    if x is None: return 'not run'
    if 'error' in x: return 'timeout' if x['error']=='timeout' else 'error'
    if q['kind']=='sparql_select': return f"{x['n']} rows"
    if q['kind']=='sparql_ask': return 'yes' if x['ask'] else 'no'
    return f"{x['n']} violations"
with open(FUS/f'results/ecmo-cq-results-jena-{v}.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['CQ','test','polarity','expected','least profile (Appendix D)']+R)
    for i,q in Q.items(): w.writerow([i,q['kind'],q['polarity'],q['expected'],q['profile']]+[cell(i,r) for r in R])
print('reasoner  answered  positive-pass/107  negative-yes/35  shacl-violations/13')
for r in R:
    ans=[i for i in Q if D[r].get(i) and 'error' not in D[r][i]]
    pos=sum(1 for i in ans if Q[i]['polarity']=='positive' and Q[i]['kind']!='shacl' and ok(Q[i],D[r][i]))
    neg=sum(1 for i in ans if Q[i]['polarity']=='negative' and Q[i]['kind']!='shacl' and D[r][i].get('ask'))
    sh=sum(1 for i in ans if Q[i]['kind']=='shacl' and D[r][i]['n']>0)
    print(f'{r:12}{len(ans):6}{pos:12}{neg:14}{sh:14}')
