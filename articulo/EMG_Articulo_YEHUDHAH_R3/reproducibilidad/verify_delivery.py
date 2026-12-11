from pathlib import Path
import re, json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
M=ROOT.parent/'manuscrito'
D=pd.read_csv(ROOT/'features.csv'); P=pd.read_csv(ROOT/'predictions.csv'); A=pd.read_csv(ROOT/'audit_rows.csv'); S=pd.read_csv(ROOT/'metrics.csv').set_index('name')
assert len(A)==24 and A.rows.sum()==2352000 and A.phase_groups.sum()==672
assert A.missing_or_invalid.sum()==0 and A.incorrect_group_sizes.sum()==0
assert len(D)==336 and not D.duplicated(['record','repetition']).any()
assert D.groupby(['record','label']).size().eq(8).all()
assert len(P)==1008 and set(P.protocol)=={'record','block','within_block'}
for k,v in {'record':130,'block':77,'within_block':163}.items():
 d=P[P.protocol==k]; assert len(d)==336 and not d.duplicated(['record','repetition']).any(); assert (d.label==d.prediction).sum()==v
 cm=pd.read_csv(ROOT/f'{k}_counts.csv',index_col=0).to_numpy(); assert cm.sum()==336 and np.trace(cm)==v and np.all(cm.sum(1)==48)
 assert np.isclose(S.loc[k,'accuracy'],v/336)
tex=(M/'main.tex').read_text(); refs=(M/'references_ieee.tex').read_text(); bib=(M/'references.bib').read_text()
cites={k.strip() for s in re.findall(r'\\cite\{([^}]+)\}',tex) for k in s.split(',')}; keys=re.findall(r'\\bibitem\{([^}]+)\}',refs); bkeys=re.findall(r'@\w+\{([^,]+),',bib)
assert len(keys)==len(set(keys)) and cites==set(keys)==set(bkeys),(cites-set(keys),set(keys)-cites,set(keys)-set(bkeys))
labels=re.findall(r'\\label\{([^}]+)\}',tex); assert len(labels)==len(set(labels)); assert set(re.findall(r'\\ref\{([^}]+)\}',tex))<=set(labels)
figs=re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}',tex)
for f in figs: assert (M/'figures'/f).exists(),f
for n in ('main','institutional'):
 assert (M/f'{n}.pdf').stat().st_size>10000
 log=(M/f'{n}.log').read_text(errors='replace')
 assert not re.search(r'Overfull|undefined references|Citation .* undefined|Reference .* undefined|Rerun to get',log)
result={'csv_count':len(A),'rows':int(A.rows.sum()),'trial_count':len(D),'predictions':len(P),'primary_correct':130,'block_correct':77,'within_correct':163,'references':len(keys),'labels':len(labels),'figures':len(set(figs)),'status':'PASS (local consistency and compilation logs; not external scientific validation)'}
(ROOT/'delivery_checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
