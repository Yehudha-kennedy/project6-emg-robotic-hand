"""Post-hoc evaluation of 24 derived recordings. No subject IDs are inferred as facts."""
from pathlib import Path
import argparse, json, sys
import numpy as np, pandas as pd, torch
from sklearn.metrics import confusion_matrix, accuracy_score, balanced_accuracy_score, precision_recall_fscore_support
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
CLASSES=['Ring','Extension','Index','Middle','Little','Thumb','Fist']
SPAN=['anular','extension','indice','medio','menique','pulgar','puno']
F=['log_sd_f','log_madiff_f','log_sd_e','log_madiff_e']

def from_remote_export():
    a=[]
    for line in (ROOT/'rasgos_extraidos.txt').read_text().splitlines():
        sample, trials=line.split('|'); group=(int(sample[1:])-1)//4+1
        for t in trials.split(';'):
            rep,y,*x=map(int,t.split(',')); a.append([sample,group,'A' if group<=3 else 'B',rep,y,*[z/1000 for z in x]])
    return pd.DataFrame(a,columns=['sample','record','block','repetition','label',*F])

def from_csv(folder):
    a=[]
    for file in sorted(Path(folder).glob('M??_R??.csv')):
        sample,record=file.stem.split('_'); group=int(record[1:]); df=pd.read_csv(file)
        assert len(df)==98000 and not df.isna().any().any()
        for (rep,label),d in df.groupby(['repeticion','etiqueta'],sort=False):
            if label=='reposo': assert len(d)==4000; continue
            assert len(d)==3000 and label in SPAN
            x=d[['flexores_mV','extensores_mV']].to_numpy(float)[500:3000]; f=[]
            for c in x.T: f.extend([np.log1p(c.std()),np.log1p(np.abs(np.diff(c)).mean())])
            a.append([sample,group,'A' if group<=3 else 'B',rep,SPAN.index(label),*np.round(f,3)])
    return pd.DataFrame(a,columns=['sample','record','block','repetition','label',*F])

def train_predict(train,test,seed):
    torch.manual_seed(seed); X=train[F].to_numpy(np.float32); Y=train.label.to_numpy(); Z=test[F].to_numpy(np.float32)
    mu=X.mean(0); sd=X.std(0)+1e-8; X=(X-mu)/sd; Z=(Z-mu)/sd
    model=torch.nn.Linear(4,7); opt=torch.optim.Adam(model.parameters(),lr=.01,weight_decay=.05); loss=torch.nn.CrossEntropyLoss()
    for _ in range(300):
        opt.zero_grad(); l=loss(model(torch.tensor(X)),torch.tensor(Y,dtype=torch.long)); l.backward(); opt.step()
    with torch.no_grad(): return model(torch.tensor(Z)).argmax(1).numpy()

def score(name,d):
    y=d.label.to_numpy(); p=d.prediction.to_numpy(); cm=confusion_matrix(y,p,labels=range(7)); pr,re,f,s=precision_recall_fscore_support(y,p,labels=range(7),zero_division=0)
    pd.DataFrame(cm,index=CLASSES,columns=CLASSES).to_csv(ROOT/f'{name}_counts.csv'); pd.DataFrame(cm/cm.sum(axis=1,keepdims=True)*100,index=CLASSES,columns=CLASSES).to_csv(ROOT/f'{name}_normalized.csv'); pd.DataFrame({'class':CLASSES,'precision':pr,'recall':re,'f1':f,'support':s}).to_csv(ROOT/f'{name}_class_metrics.csv',index=False)
    return dict(name=name,n=len(y),correct=int((y==p).sum()),accuracy=accuracy_score(y,p),balanced_accuracy=balanced_accuracy_score(y,p),macro_f1=f.mean(),weighted_f1=np.average(f,weights=s),macro_precision=pr.mean(),macro_recall=re.mean(),digit_correct=int(sum(cm[i,i] for i in [0,2,3,4,5])),digit_n=int(s[[0,2,3,4,5]].sum()),cm=cm.tolist())

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--csv-dir'); args=parser.parse_args(); torch.set_num_threads(1)
    d=from_csv(args.csv_dir) if args.csv_dir else from_remote_export(); assert len(d)==336 and d.groupby(['record','label']).size().eq(8).all() and d.groupby(['sample','label']).size().eq(2).all(); assert not d.duplicated(['record','repetition']).any()
    d.to_csv(ROOT/'features.csv',index=False); outs=[]; stats=[]
    for mode in ['record','block','within_block']:
        pred=[]
        for i,(group,test) in enumerate(d.groupby('record' if mode!='block' else 'block')):
            train=d[d['record' if mode!='block' else 'block']!=group]
            if mode=='within_block': train=train[train.block==test.block.iloc[0]]
            assert not set(train.record)&set(test.record)
            test=test.copy(); test['prediction']=train_predict(train,test,i); test['protocol']=mode; pred.append(test); stats.append(score(f'{mode}_{group}',test))
        p=pd.concat(pred); outs.append(p); stats.append(score(mode,p))
        if mode=='within_block':
            for b,t in p.groupby('block'): stats.append(score('within_block_'+b,t))
    pd.concat(outs).to_csv(ROOT/'predictions.csv',index=False)
    (ROOT/'metrics.json').write_text(json.dumps(stats,indent=2)); pd.DataFrame([{k:v for k,v in s.items() if k!='cm'} for s in stats]).to_csv(ROOT/'metrics.csv',index=False)
    selected=['record','block_A','block_B','within_block_A','within_block_B']; ss={s['name']:s for s in stats}; fig,axes=plt.subplots(2,3,figsize=(10.5,6.7),layout='constrained'); axes=axes.flatten();
    for ax,key in zip(axes,selected):
        cm=np.array(ss[key]['cm']); pct=cm/cm.sum(1,keepdims=True)*100; im=ax.imshow(pct,vmin=0,vmax=100,cmap='Blues'); ax.set_xticks(range(7),CLASSES,rotation=45,ha='right',fontsize=7); ax.set_yticks(range(7),CLASSES,fontsize=7); ax.set_title({'record':'(a) Held-out recording (global)','block_A':'(b) Block B → A','block_B':'(c) Block A → B','within_block_A':'(d) Within block A','within_block_B':'(e) Within block B'}[key],fontsize=9); ax.set_xlabel('Predicted'); ax.set_ylabel('Recorded');
        for i in range(7):
            for j in range(7): ax.text(j,i,str(cm[i,j]),ha='center',va='center',fontsize=7,color='white' if pct[i,j]>50 else 'black')
    axes[-1].axis('off'); fig.colorbar(im,ax=axes[:5],shrink=.7,label='Row percentage'); fig.savefig(ROOT/'confusion_grouped.pdf',bbox_inches='tight'); plt.close(fig)
    for s in stats: print(s['name'],s['correct'],s['n'],round(s['accuracy']*100,2),round(s['macro_f1']*100,2),s['digit_correct'],s['digit_n'])
if __name__=='__main__': main()
