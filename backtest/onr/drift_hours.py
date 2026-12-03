# 2019-22 ONLY: mean drift by hour of the Globex night, in ADR units, all nights and above-EMA nights.
import pickle, numpy as np, pandas as pd
nights=[x for x in pickle.load(open('nights.pkl','rb')) if x['entry_t']<pd.Timestamp('2023-01-01')]
hrs=list(range(18,24))+list(range(0,10))
rows={}
for x in nights:
    t=pd.DatetimeIndex(x['t']); hr=t.hour; mi=t.minute
    for H in hrs:
        k=np.where(hr==H)[0]
        if H==9: k=k[mi[k]<30]
        if not len(k): continue
        mv=(x['c'][k[-1]]-x['o'][k[0]])/x['adr']
        rows.setdefault(H,[]).append((mv,x['f_daily'],x['entry_t'].dayofweek))
out=[]
for H in hrs:
    a=np.array([r[0] for r in rows[H]]); f=np.array([r[1] for r in rows[H]])
    out.append(dict(hour=H,n=len(a),mean_all=a.mean()*100,t_all=a.mean()/a.std()*np.sqrt(len(a)),
                    mean_ema=a[f].mean()*100,t_ema=a[f].mean()/a[f].std()*np.sqrt(f.sum()),
                    mean_below=a[~f].mean()*100))
print(pd.DataFrame(out).round(2).to_string(index=False))
# whole night by weekday (entry day), above EMA
w={}
for x in nights:
    mv=(x['o'][-1]-x['o'][0])/x['adr']; w.setdefault((x['entry_t'].day_name(),x['f_daily']),[]).append(mv)
for k,v in sorted(w.items()): print(k, len(v), round(np.mean(v)*100,2), round(np.mean(v)/np.std(v)*np.sqrt(len(v)),2))
