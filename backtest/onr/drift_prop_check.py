# Separate check of the pick (exit 03:00, stop 0.25 ADR, no wide filter) on 2023-26: nights rebuilt from the raw
# 1-minute parquet (not the pickle), ADR recomputed, eval pass/fail by cumulative sums, compared with drift_prop's runs.
import pandas as pd, numpy as np, sys
sys.path.insert(0,'/home/claude/mmt/backtest/onr')
d=pd.read_parquet('nq1m.parquet')
N=pd.read_csv('/home/claude/mmt/backtest/onr/results_overnight200/overnight200g_trades.csv',parse_dates=['entry_t'])
N=N[(N.entry_t>='2023-01-01')&N.f_daily]
d['m']=d.et.dt.hour*60+d.et.dt.minute
sess=np.cumsum(d.m.values==1080)
rng=d.groupby(sess).agg(h=('high','max'),l=('low','min'),t=('et','first'))
rng['adr']=(rng.h-rng.l).shift(1).rolling(14).mean()
adr=pd.Series(rng.adr.values,index=rng.t.values)
idx=pd.Series(np.arange(len(d)),index=d.et)
pts=[];lows=[];ts=[];sds=[]
for e in N.entry_t:
    a=idx[e]; A=adr[e]
    b=idx[(e.normalize()+pd.Timedelta(days=1,hours=3))] if (e.normalize()+pd.Timedelta(days=1,hours=3)) in idx.index else None
    if b is None:
        w=d.iloc[a:a+600]; b=a+int(np.argmax((w.et>=e.normalize()+pd.Timedelta(days=1,hours=3)).values))
    E=d.open.values[a]+0.25; stp=E-0.25*A
    seg=d.iloc[a:b]
    hit=np.nonzero(seg.low.values<=stp)[0]
    if len(hit): px=min(seg.open.values[hit[0]],stp)-0.25; lo=px-E
    else: px=d.open.values[b]-0.25; lo=min(seg.low.min()-E,px-E)
    pts.append(px-E); lows.append(lo); ts.append(e); sds.append(0.25*A)
pts=np.array(pts); lows=np.array(lows); sds=np.array(sds)
print('nights',len(pts),'mean $/MNQ/night',round((pts*2-2).mean(),2))
for acc,mll,tgt,pc in (("25K",1000,1250,0.4),("25K_add-on",1000,1250,0.5)):
    n=np.maximum(1,(0.2*mll//(sds*2)).astype(int)); ok=sds*2<=0.4*mll
    p=np.where(ok,n*(pts*2-2),0); lo=np.where(ok,n*(lows*2-2),0)
    t=np.array(ts,dtype='datetime64[ns]'); res=[]
    for i0 in range(len(p)):
        if t[i0]>np.datetime64('2025-11-28'): break
        sel=np.where(t[i0:]<=t[i0]+np.timedelta64(365,'D'))[0]+i0
        eq=np.cumsum(p[sel]); bef=np.r_[0,eq[:-1]]; pk=np.maximum.accumulate(np.r_[0,eq])[:-1]
        fl=np.where(pk>=mll+100,100,pk-mll); fk=np.nonzero(bef+lo[sel]<=fl)[0]
        best=np.maximum.accumulate(p[sel]); pk2=np.nonzero(eq>=np.maximum(tgt,best/pc))[0]
        f=fk[0] if len(fk) else 10**9; q=pk2[0] if len(pk2) else 10**9
        res.append('pass' if q<f else 'fail' if f<10**9 else 'open')
    R=pd.read_csv(f'/home/claude/mmt/backtest/onr/results_drift_prop/drift_prop_test_runs_{acc}.csv')
    print(acc,'check pass %',round(100*np.mean(np.array(res)=='pass'),1),'| agreement with drift_prop',round(100*np.mean([a==b for a,b in zip(res,R['eval'])]),1),'%',len(res),len(R))
