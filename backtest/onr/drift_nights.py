# Build per-night 1-minute paths 18:00 -> 09:30 (Sun-Thu reopen), with EMA flag, ADR, from the trades file's nights.
import pandas as pd, numpy as np, pickle
d=pd.read_parquet('nq1m.parquet')
N=pd.read_csv('/home/claude/mmt/backtest/onr/results_overnight200/overnight200g_trades.csv',parse_dates=['entry_t','exit_t'])
et=d.et.values; o=d.open.values; h=d.high.values; l=d.low.values; c=d.close.values
pos=pd.Series(np.arange(len(d)),index=d.et)
# full-session (18:00-17:00) ranges for ADR
sess_id=np.cumsum((d.et.dt.hour*60+d.et.dt.minute).values==1080)
g=pd.DataFrame({'s':sess_id,'h':h,'l':l,'t':et}).groupby('s').agg(h=('h','max'),l=('l','min'),t0=('t','first'))
g['rng']=g.h-g.l; g['adr']=g.rng.shift(1).rolling(14).mean()
adr_at=pd.Series(g.adr.values,index=pd.DatetimeIndex(g.t0.values))
nights=[]
for r in N.itertuples():
    a=pos[r.entry_t]; b=pos[r.exit_t]
    nights.append(dict(entry_t=r.entry_t,exit_t=r.exit_t,f_daily=r.f_daily,adr=adr_at.get(r.entry_t,np.nan),
        t=et[a:b],o=o[a:b+1],h=h[a:b],l=l[a:b],c=c[a:b]))
pickle.dump(nights,open('nights.pkl','wb'))
print(len(nights), sum(np.isnan(x['adr']) for x in nights))
