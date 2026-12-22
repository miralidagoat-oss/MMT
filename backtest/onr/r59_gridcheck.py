#!/usr/bin/env python3
"""usage: python3 -I r59_gridcheck.py R59_DATA_DIR R59_RUNS_DIR [FROM TO]

The opposite of the grid, traded as a real strategy: buy stops every k ADR above the open, sell stops every k ADR below,
at most m a side; each unit has a stop one step back; the rest out at the close. Three fill rules:
  as scored   what the round's opposite column assumes (triggered only a tick through, never stopped in its own minute)
  fair        a stop order triggers when touched; in the entry minute the unit is stopped if the minute CLOSED a step back
  cautious    a stop order triggers when touched; in the entry minute the unit is stopped if the minute's range reaches it"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from numba import njit
import r59_engine as E

@njit(cache=True)
def walk(O,H,L,C,end,adr,ok,a,b,k,m,tick,mode):
    n=len(O); g=np.zeros(n); t=np.zeros(n)
    at=np.zeros(m)
    for i in range(n):
        if not ok[i] or end[i]<=a: continue
        ref,w=O[i,a],k*adr[i]; e=min(b,end[i])
        for s in (1,-1):              # s=+1 buys above the open
            op=0
            for j in range(a,e):
                hi=H[i,j] if s>0 else -L[i,j]; lo=L[i,j] if s>0 else -H[i,j]
                o_=O[i,j]*s; c_=C[i,j]*s; r_=ref*s
                # stops of the units already open, first
                st=False
                while op>0 and lo<=at[op-1]-w:
                    px=min(at[op-1]-w, o_) if j>a else at[op-1]-w
                    g[i]+=(px-at[op-1])/adr[i]; op-=1; st=True
                new=0
                while op<m and hi>=r_+(op+1)*w and (not st or c_>=r_+(op+1)*w):
                    lv=r_+(op+1)*w
                    at[op]=max(lv,o_); op+=1; t[i]+=1; new+=1
                # the entry minute
                while new>0 and op>0:
                    back = (lo<=at[op-1]-w) if mode==2 else (c_<=at[op-1]-w)
                    if not back: break
                    g[i]-=k; op-=1; new-=1
            px=(O[i,b] if b<end[i] else C[i,end[i]-1])*s
            for q in range(op): g[i]+=(px-at[q])/adr[i]
    return g,t

if __name__=="__main__":
    D, RUNS = sys.argv[1:3]; lo,hi=(sys.argv[3:5] if len(sys.argv)>4 else ("2011-01-01","2022-12-31"))
    import json
    for mk in ("NQ","ES","GC","SI"):
        M=E.Market(mk,D)
        q=(M.days<=E.dn(hi))&(M.days>=E.dn(lo))&M.ok
        keys=[tuple(x) for x in json.load(open(f"{RUNS}/{mk}/book_keys.json"))]
        G=np.load(f"{RUNS}/{mk}/book_g.npy",mmap_mode="r"); T=np.load(f"{RUNS}/{mk}/book_t.npy",mmap_mode="r")
        for k,m,name in ((0.1,5,"grid around the open: 0.1 ADR steps, 5 a side"),(0.2,3,"grid around the open: 0.2 ADR steps, 3 a side")):
            v=[x[0] for x in keys].index(name)
            g0,t0=-np.array(G[v],float)[q],np.array(T[v],float)[q]
            f=lambda g,t:(g.sum()/(len(g)/252),t.mean(),(g-M.cost*t).mean()*252,(g-M.cost*t).mean()/(g-M.cost*t).std(ddof=1)*np.sqrt(len(g)))
            r=[f(g0,t0)]
            for mode in (1,2):
                g,t=walk(M.O,M.H,M.L,M.C,M.end,np.nan_to_num(M.adr),M.ok,M.d0,M.d1,k,m,M.tick,mode)
                r.append(f(g[q],t[q]))
            print(f"{mk} {k} x{m}: "+"; ".join(f"{n}: {a:+.1f} a year before costs, {b:.1f} trades a day, after costs {c:+.1f} (t {d:+.2f})" for n,(a,b,c,d) in zip(("as scored","fair fills","cautious fills"),r)))
