#!/usr/bin/env python3
# usage: python3 -I overnight200_check.py   (reads data_es/NQFUT.npz and results_overnight200/overnight200_trades.csv; paths inside)
# Independent check: NQFUT.npz (the vendor's own back-adjusted 5-min NQ to Aug 9 2024), plain numpy, no roll handling.
import numpy as np, csv, datetime as dt
z=np.load('/home/claude/data_es/NQFUT.npz'); t,o,c=z['t'],z['o'],z['c']
day=t//1440; mn=t%1440
rth=(mn>=570)&(mn<960)
opens={};closes={}
for i in np.where(rth)[0]:
    dd=int(day[i])
    if mn[i]==570: opens[dd]=o[i]
    closes[dd]=c[i]          # last RTH bar of the day wins
ds=sorted(d for d in closes if d in opens)
cl=np.array([closes[d] for d in ds]); op=np.array([opens[d] for d in ds])
# EMA200 seeded with SMA
e=np.full(len(cl),np.nan); e[199]=cl[:200].mean()
for i in range(200,len(cl)): e[i]=e[i-1]+2/201*(cl[i]-e[i-1])
lim=(dt.date(2024,8,9)-dt.date(1970,1,1)).days
res={}
mine={}
for r in csv.DictReader(open('/home/claude/mmt/backtest/onr/results_overnight200/overnight200_trades.csv')):
    k=r['entry_t'][:10]; mine[k]=(float(r['pts']), r['f_daily']=='True')
agree=[];
for i in range(len(ds)-1):
    if ds[i+1]>lim: break
    d0=str(dt.date(1970,1,1)+dt.timedelta(ds[i]))
    if d0<'2019-12-02': continue
    p=op[i+1]-cl[i]; y=d0[:4]
    res.setdefault(y,[0,0,0,0]); res[y][0]+=p; res[y][1]+=1
    if not np.isnan(e[i]) and cl[i]>e[i]: res[y][2]+=p; res[y][3]+=1
    if d0 in mine: agree.append((p,mine[d0][0],d0))
print('year  every-night pts (check)  n | above-EMA pts (EMA from Oct 2020) n')
for y,v in sorted(res.items()): print(y, round(v[0],1), v[1], '|', round(v[2],1), v[3])
a=np.array([(x,y) for x,y,_ in agree]); diff=a[:,0]-a[:,1]
print('matched nights',len(a),'median |diff| pts',np.median(abs(diff)),'p99',np.percentile(abs(diff),99),'sum diff',diff.sum())
big=[(round(x-y,2),d) for x,y,d in agree if abs(x-y)>20]; print('nights differing >20 pts:',len(big),big[:15])
