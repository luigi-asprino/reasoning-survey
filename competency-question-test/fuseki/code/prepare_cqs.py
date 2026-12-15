"""Extract the competency questions of ECMO 0.3.1 and write the Jena run inputs.

Reads the CQs (ecmo-cqs.ttl) and the shapes from the ECMO release, restricts them
to the 155 CQs assessed in Appendix D of the ECMO-031 reference report
(data/appendix-d-profiles.csv), and writes:

  data/queries.json          one entry per CQ: id, kind, query, expected, polarity, profile
  work/onto_<dul>.txt        manifest of ontology files (input of compile_rules.py)
  work/all_<dul>.txt         manifest of ontology + DUL + d0 + case fixtures (input of RunCQ)

Usage: python prepare_cqs.py [--dul DUL43.ttl|DUL-lite.ttl] [--ecmo DIR]
Requires rdflib. Paths are resolved from this script (reasoning/ is three levels up).
"""
import rdflib,glob,json,re,csv,argparse
from pathlib import Path
from rdflib import RDF,Namespace,BNode,URIRef
CQS=Namespace('http://data.europa.eu/h8v/ecmo/cqs/'); CPA=Namespace('http://www.ontologydesignpatterns.org/schemas/cpannotationschema.owl#'); SH=Namespace('http://www.w3.org/ns/shacl#')
HERE=Path(__file__).resolve().parent; FUS=HERE.parent; REASONING=FUS.parents[1]
ap=argparse.ArgumentParser(); ap.add_argument('--dul',default='DUL43.ttl'); ap.add_argument('--ecmo',default=str(REASONING.parent/'ecmo/0.3.1_audited'))
args=ap.parse_args()
E=Path(args.ecmo); T=E/'0.3.1-unittests'
(FUS/'work').mkdir(exist_ok=True)
onto=sorted(map(str,E.glob('ecmo-*.ttl')))+sorted(map(str,(E/'0.3.1-alignments').glob('*.ttl')))
data=[str(T/f) for f in ["ecmo-ebola-case.ttl","ecmo-hantavirus-case.ttl","ecmo-coreference-pattern-fixture.ttl","ecmo-phsm-fixtures.ttl"]]
d0=str(REASONING/'data/ecmo-deps/d0.owl')
dul=str(REASONING/'data/dul-variants'/args.dul)
tag=args.dul.split('.')[0].lower().replace('dul-','').replace('dul','dul')
(FUS/f'work/onto_{tag}.txt').write_text('\n'.join([dul,d0]+onto))
(FUS/f'work/all_{tag}.txt').write_text('\n'.join([dul,d0]+onto+data))
# prefixes: CQ files win
pref={}
files=onto+[str(T/f) for f in ['ecmo-cqs.ttl','ecmo-consistency-shapes.ttl','ecmo-phsm-shapes.ttl','ecmo-coreference-pattern-cqs.ttl','ecmo-phsm-cqs.ttl']]
for f in files:
    for p,u in re.findall(r'@prefix\s+([\w-]*):\s*<([^>]*)>',Path(f).read_text()): pref[p]=u
for p,u in (('rdf','http://www.w3.org/1999/02/22-rdf-syntax-ns#'),('prov','http://www.w3.org/ns/prov#')): pref.setdefault(p,u)
g=rdflib.Graph().parse(T/'ecmo-cqs.ttl')
shapes=rdflib.Graph()
for f in ['ecmo-consistency-shapes.ttl','ecmo-phsm-shapes.ttl','ecmo-coreference-pattern-cqs.ttl']: shapes.parse(T/f)
prof={r['cq']:r['least_profile'] for r in csv.DictReader(open(FUS/'data/appendix-d-profiles.csv'))}; print('appendix rows',len(prof))
def cbd(src,node,out,seen):
    if node in seen: return
    seen.add(node)
    for p,o in src.predicate_objects(node):
        out.add((node,p,o))
        if isinstance(o,BNode): cbd(src,o,out,seen)
Q=[];bad=[]
def used(text): return ''.join(f'PREFIX {p}: <{pref[p]}>\n' for p in sorted(set(re.findall(r'(?<![\w/#<-])([A-Za-z][\w-]*)?:(?=[\w])',text))) if p in pref)
for c in sorted(g.subjects(CPA.hasUnitTest,None)):
    i=str(c).split('/')[-1]
    if i not in prof: continue
    kind=str(g.value(c,CQS.testKind)); body=str(g.value(c,CPA.hasUnitTest))
    exp=g.value(c,CQS.expectedAnswer); pol=str(g.value(c,CQS.hasPolarity))
    if kind=='shacl':
        m=re.search(r'(?:See|#\s*See)\s+(?:ecmo-phsm-shapes\.ttl\s*:\s*)?(\w*:\w+)',body)
        if body.lstrip().startswith('[') or re.search(r'^\s*\[\s*a sh:NodeShape',body,re.M):
            text=body[body.index('['):].rstrip().rstrip('.')+' .'
            text=re.sub(r'(sh:select\s+\"\"\")',lambda m:m.group(1)+'\n'+used(text),text)
            ttl=''.join(f'@prefix {p}: <{u}> .\n' for p,u in pref.items())+text
        else:
            p,l=m.group(1).split(':'); node=URIRef(pref[p]+l); out=rdflib.Graph()
            cbd(shapes,node,out,set())
            for pp,u in pref.items(): out.bind(pp,u)
            assert len(out),(i,m.group(1))
            # keep prefix declarations reachable from the shape
            for s,_,o in list(out.triples((None,SH.prefixes,None))): cbd(shapes,o,out,set())
            ttl=out.serialize(format='turtle')
        body=ttl
        try: rdflib.Graph().parse(data=body,format='turtle')
        except Exception as e: bad.append((i,str(e)[:200]))
    else:
        have=set(re.findall(r'PREFIX\s+([\w-]*):',body,re.I))
        body=''.join(l for l in used(body).splitlines(True) if l.split()[1][:-1] not in have)+body
    Q.append(dict(id=i,kind=kind,query=body,expected=str(exp),polarity=pol,profile=prof[i]))
print(len(Q),bad)
(FUS/'data/queries.json').write_text(json.dumps({'q':Q}))
