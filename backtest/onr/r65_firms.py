#!/usr/bin/env python3
"""Round 65 (PREREG_R65.md): every futures prop firm's plans whose rules could be read on Dec 22-23 2026, as account types of r65_sim.py.

Where two sources disagree or a rule is unclear, the reading that is worse for the trader stands here; the other one is in ALT. Prices are the lowest public
ones found (codes included). A list gives one value per size; a tuple inside gives one value per payout (the last one goes on). Sources: README, round 65."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r65_sim as A  # noqa: E402

TYPES, INFO = {}, {}
K4 = [25, 50, 100, 150]
ANY = -A.NONE                                                   # a qualifying day of any result


def make(k):
    """(row of the evaluation, row of a second stage or None)"""
    k = dict(k)
    two = k.pop("second", None)
    r = A.row(**k)
    if two is None:
        return r, None
    return r, A.row(**dict({a: k[a] for a in ("mll", "lock", "maxn") if a in k}, **two))


def add(firm, plan, sizes, bots="yes", most=5, note="", **k):
    """bots: may a bot trade there; most: funded accounts at once"""
    for i, s in enumerate(sizes):
        v = {a: b[i] if isinstance(b, list) else b for a, b in k.items() if a != "second"}
        if "second" in k:
            v["second"] = {a: b[i] if isinstance(b, list) else b for a, b in k["second"].items()}
        n = f"{firm} | {plan} | {s}K"
        assert n not in TYPES, n
        TYPES[n] = v
        INFO[n] = dict(firm=firm, plan=plan, size=s, bots=bots, most=most[i] if isinstance(most, list) else most, note=note)


T4, D4 = [1500, 3000, 6000, 9000], [1000, 2000, 3000, 4500]

# ---- the two firms of the plan
add("Lucid", "Flex", K4, price=[50.30, 88.20, 150.50, 226.10], target=[1250, 3000, 6000, 9000], mll=D4, cons=0.4, maxn=[20, 40, 60, 100], fmaxn=[10, 20, 30, 40], qn=5,
    qd=[100, 150, 200, 250], take=0.5, minpay=500, caps=[1000, 2000, 2500, 3000], npay=4)
add("Lucid", "Flex, all 5 payouts", K4, price=[50.30, 88.20, 150.50, 226.10], target=[1250, 3000, 6000, 9000], mll=D4, cons=0.4, maxn=[20, 40, 60, 100], fmaxn=[10, 20, 30, 40],
    qn=5, qd=[100, 150, 200, 250], take=0.5, minpay=500, caps=[1000, 2000, 2500, 3000], npay=5)
add("Lucid", "Pro", K4, price=[81.20, 126, 190.40, 255.50], target=[1250, 3000, 6000, 9000], mll=D4, maxn=[20, 40, 60, 100], buf=[1100, 2100, 3100, 4600], fcons=0.4,
    goal=[250, 500, 750, 1000], minpay=500, caps=[(1000, 1500), (2000, 2500), (2500, 3000), (3000, 3500)], npay=5)
add("Lucid", "Daily", K4, price=[60.20, 85.40, 140, 200.20], target=[1250, 3000, 6000, 9000], mll=D4, cons=0.4, maxn=[20, 40, 60, 100], fintra=1, buf=[1100, 2100, 3100, 4600], minpay=500,
    fflat=1, note="funded: any red-folder US news with a position open closes the account; only CPI, jobs and FOMC are in the test")
add("Topstep", "static (Labs)", K4, price=[75, 149, 199, 279], target=[2000, 4000, 8000, 12000], mll=[1000, 2000, 4000, 6000], lock="static", fpaylock=0, dll=[500, 1000, 2000, 3000],
    fdll=[500, 1000, 2000, 3000], cons=0.5, passc=0.55, days=90, permonth=5, maxn=[20, 40, 100, 150], fmaxn=[6, 6, 10, 10], qn=5, qd=150, take=0.5, minpay=500,
    caps=[4000, 8000, 10000, 12000])
add("Topstep", "monthly", [50, 100, 150], monthly=[95, 149, 229], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, cons=0.5, passc=0.55, permonth=5, maxn=[50, 100, 150],
    fmaxn=[6, 10, 10], qn=5, qd=150, take=0.5, minpay=500, caps=[2000, 3000, 5000], orb=[1, 0, 1])
add("Topstep", "monthly, daily limit", [50, 100, 150], monthly=[85, 129, 199], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, dll=[1000, 2000, 3000], fdll=[1000, 2000, 3000], cons=0.5,
    passc=0.55, permonth=20, maxn=[50, 100, 150], fmaxn=[6, 10, 10], qn=5, qd=150, take=0.5, minpay=500, caps=[4000, 6000, 10000], orb=[1, 0, 1])

# ---- the others, by name
add("Alpha Futures", "Zero", [25, 50, 100], bots="no", fflat=1, monthly=[89, 169, 279], target=[1500, 3000, 6000], mll=[1000, 2000, 3000], lock=0, dll=[500, 1000, 2000], fdll=[500, 1000, 2000],
    maxn=[10, 30, 60], fmaxn=[10, 10, 20], qn=5, qd=200, fcons=0.4, take=0.5, minpay=200, caps=[1000, 1500, 2500], npay=5, life=40000)
add("Alpha Futures", "Standard", [50, 100, 150], bots="no", fflat=1, monthly=[149, 249, 349], fmonthly=[149, 249, 349], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, cons=0.5, mind=2, maxn=[50, 100, 150],
    fmaxn=[20, 30, 30], fdll=[1000, 2000, 3000], qn=5, qd=200, fcons=0.4, take=0.5, minpay=500, caps=[3000, 4000, 5000], npay=5, life=40000)
add("Alpha Futures", "Advanced", [50, 100, 150], bots="no", most=5, monthly=[209, 349, 489], target=[4000, 8000, 12000], mll=[1750, 3500, 5250], lock=0, cons=0.4, mind=3, maxn=[50, 100, 150],
    qn=5, qd=200, take=0.5, minpay=1000, caps=15000, npay=5, life=40000)
add("Alpha Futures", "Daily", [50], bots="no", most=3, price=230.30, target=4000, mll=1750, lock=0, cons=0.4, mind=3, maxn=30, buf=1850, goal=500, minpay=500, caps=15000, npay=5, life=40000,
    note="sold for a limited time; whether it is still on sale is not clear; payouts and total as at its other plans")
add("Alpha Futures", "Static", [5, 10, 15], bots="no", price=[35, 55, 95], target=[400, 800, 1200], mll=[200, 400, 600], lock="static", maxn=[5, 10, 15], qn=5, qd=100, take=0.5, minpay=200,
    caps=[2000, 2500, 3000], npay=5, life=40000, note="sold for a limited time; payouts and total as at its other plans")
APEX = [1000, (1500, 1500, 2000, 2500, 2500, 3000), (2000, 2500, 2500, 3000, 4000, 4000), (2500, 3000, 3000, 3000, 4000, 5000)]
add("Apex", "end of day", K4, bots="no", most=20, price=[49, 59.90, 119, 219], act=[119, 139, 149, 159], target=T4, mll=[1000, 2000, 3000, 4000], dll=[500, 1000, 1500, 2000], days=30,
    maxn=[40, 60, 80, 120], fmaxn=[20, 40, 60, 100], fdll=[500, 1000, 1500, 2000], qn=5, qd=[100, 250, 300, 350], fcons=0.5, buf=[1100, 2100, 3100, 4100], minpay=500, caps=APEX, npay=6, split=1.0)
add("Apex", "intraday", K4, bots="no", most=20, price=[21.90, 26.90, 79, 149], act=[89, 99, 129, 149], target=T4, mll=[1000, 2000, 3000, 4000], intra=1, fintra=1, days=30, maxn=[40, 60, 80, 120],
    fmaxn=[20, 40, 60, 100], qn=5, qd=[100, 200, 250, 300], fcons=0.5, buf=[1100, 2100, 3100, 4100], minpay=500, caps=APEX, npay=6, split=1.0)
AQ = dict(bots="no", split=0.873, note="3% of every payout is a processing fee", target=T4, dll=[600, 1200, 1700, 3000], fdll=[600, 1200, 1700, 3000], hard=1, fhard=1, lock="never", fpaylock=100, maxn=[20, 40, 80, 120],
          minpay=500)
add("Aqua Futures", "Flex 50%", K4, price=[65, 99, 174, 255], mll=D4, cons=0.5, mind=2, qn=5, qd=[125, 250, 500, 750], take=0.5, goal=[500, 1000, 1250, 1500], caps=[1000, 2000, 2500, 3000], **AQ)
add("Aqua Futures", "Flex 40%", K4, price=[60, 89, 151, 229], mll=D4, cons=0.4, mind=3, qn=5, qd=[125, 250, 500, 750], take=0.5, goal=[500, 1000, 1250, 1500], caps=[1000, 2000, 2500, 3000], **AQ)
add("Aqua Futures", "Bolt", K4, price=[69, 109, 189, 269], mll=[1000, 2000, 3500, 5000], qn=3, qd=[125, 250, 500, 750], buf=[1100, 2100, 3600, 5100], fcons=0.35,
    caps=[1000, (2500, 3000), (3000, 3500), (4000, 4500)], **dict(AQ, dll=[600, 1250, 2500, 3750], fdll=[600, 1250, 2500, 3750]))
BG = dict(bots="no", target=T4, minpay=500, npay=5)
add("Blue Guardian", "Reserve, daily limit", K4, price=[59, 99, 179, 249], mll=D4, dll=[600, 1200, 1700, 3000], fdll=[600, 1200, 1700, 3000], cons=0.5, mind=2, maxn=[20, 40, 80, 120],
    fmaxn=[10, 20, 30, 30], qn=5, qd=[100, 150, 200, 250], take=0.5, goal=[500, 750, 1000, 1250], caps=[1000, 2000, 2500, 3000], **BG)
add("Blue Guardian", "Reserve", K4, price=[79, 149, 219, 299], mll=D4, cons=0.5, mind=2, maxn=[20, 40, 80, 120], fmaxn=[10, 20, 30, 30], qn=5, qd=[100, 150, 200, 250], take=0.5,
    goal=[500, 750, 1000, 1250], caps=[1000, 2000, 2500, 3000], **BG)
add("Blue Guardian", "Elite", K4, price=[99, 139, 219, 299], mll=[1000, 2000, 3500, 5000], dll=[None, 1000, 2000, 3000], fdll=[None, 1000, 2000, 3000], maxn=[10, 40, 80, 120],
    buf=[1100, 2100, 3600, 5100], fcons=0.4, wait=3, caps=[(1500, 2000), (2500, 3000), (3000, 3500), (4000, 4500)], **BG)
add("Blue Guardian", "Zero", K4, price=[84, 119, 184, 254], mll=D4, cons=0.4, mind=3, maxn=[20, 40, 80, 120], fintra=1, buf=[1100, 2100, 3100, 4600], fflat=1, **dict(BG, npay=A.NONE))
BS = "a review at $10,000 of total profit: then every funded account there closes, and what is not paid yet goes to a \"Bonus Vault\" or is exchanged for half of the loss limit"
STEPS7 = (1200, 1500, 2000, 2500, 3000, 5000)                   # Launch and Propel bought since Dec 18 2026: paid at most in 7 days, one step up a week
B1 = dict(most=3, fee2=0, note=BS, lock="never", cons=0.55, mind=2, flock="static", minpay=250, goal=250, wait=7, caps=STEPS7, total=10000)
add("BluSky", "Launch", [50, 100], monthly=[59, 69], act=[99, 149], target=[3000, 6000], mll=[2000, 2500], maxn=[50, 100], second=dict(target=[3000, 3500], cons=0.34, mind=3), fmll=[2900, 3400],
    fmaxn=[30, 35], **B1)
add("BluSky", "Launch static", [200], monthly=79, act=179, target=6000, mll=2000, maxn=20, second=dict(target=3000, cons=0.34, mind=3), fmll=2900, fmaxn=30, **dict(B1, lock="static"))
add("BluSky", "Propel", [25, 50, 100], monthly=[105, 112, 154], target=[1500, 3000, 6000], mll=[1200, 2000, 2500], maxn=[25, 50, 100], second=dict(target=[1500, 3000, 3500], cons=0.34, mind=3),
    fmll=[1400, 2900, 3400], fmaxn=[15, 30, 35], **B1)
add("BluSky", "Propel static", [150, 200, 300], monthly=[119, 189, 224], target=[3000, 6000, 20000], mll=[1000, 2000, 5000], dll=[None, None, 2500], maxn=[10, 20, 50],
    second=dict(target=[2000, 3000, 3500], mll=[1000, 2000, 2500], lock="static", cons=[0.34, 0.34, 0.21], mind=[3, 3, 5]), fmll=[1900, 2900, 3400], fmaxn=[20, 30, 35], **dict(B1, lock="static"))
BO = dict(most=3, note=BS, days=30, qn=3, fcons=0.4, minpay=250, goal=250, wait=7)
add("BluSky", "Orbit", [50, 100, 150], price=[199, 299, 419], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, maxn=[50, 100, 150], fmaxn=[20, 30, 50], buf=[2000, 3000, 4500],
    caps=[2000, 2500, 3000], total=[10000, 12500, 15000], **BO)
add("BluSky", "Orbit static", [200], price=419, target=8000, mll=3000, lock="static", maxn=30, buf=3000, caps=2500, total=12500, **BO)
BX = dict(target=[1250, 3000, 6000, 9000], mll=D4, dll=[600, 1200, 1800, 2700], fdll=[600, 1200, 1800, 2700], maxn=[20, 40, 60, 100], minpay=500)
BXN = "its own data file of Dec 21 2026, code ONTRACK, with the daily limit (without it the same trades cost more); it may move you to a live account before the fifth payout, and then unpaid profit is lost"
BXF = dict(fmaxn=[10, 20, 30, 40], qn=5, qd=[100, 150, 200, 250], take=0.5, caps=[1000, 2000, 2500, 3000], npay=5, note=BXN, **BX)
add("Boxcar", "Flex 40%", K4, price=[45, 88, 150, 225], cons=0.4, **BXF)
add("Boxcar", "Flex 50%", K4, price=[58, 96, 170, 250], cons=0.5, passc=0.52, **BXF)
add("Boxcar", "Prime", K4, price=[81, 126, 190, 255], dlloff=1, buf=[1100, 2100, 3100, 4600], fcons=0.4, goal=[250, 500, 750, 1000], caps=[(1000, 1500), (2000, 2500), (2500, 3000), (3000, 3500)], npay=5,
    note=BXN, **BX)
BXP = dict(buf=[1100, 2100, 3100, 4600], fflat=1, note="funded: a position open at high-impact US news closes the account; only CPI, jobs and FOMC are in the test", **BX)
add("Boxcar", "Payout 40%, funded intraday", K4, price=[60, 85, 140, 200], cons=0.4, fintra=1, **BXP)
add("Boxcar", "Payout 50%, funded intraday", K4, price=[65, 95, 155, 220], cons=0.5, passc=0.52, fintra=1, **BXP)
add("Boxcar", "Payout 30%, end of day", K4, price=[90, 130, 215, 305], cons=0.3, **BXP)
add("Boxcar", "Payout 40%, end of day", K4, price=[115, 165, 270, 385], cons=0.4, **BXP)
add("Boxcar", "Payout 40%, intraday", K4, price=[50, 65, 110, 160], cons=0.4, intra=1, fintra=1, **BXP)
add("Boxcar", "Payout 50%, intraday", K4, price=[55, 75, 125, 180], cons=0.5, passc=0.52, intra=1, fintra=1, **BXP)
BU = dict(target=T4, days=30, npay=3, note="after three payouts it may move you to a live account")
add("Bulenox", "Qualification, end of day", K4, price=[36.25, 43.75, 53.75, 81.25], act=[143, 148, 248, 498], mll=[1500, 2500, 3000, 4500], lock="never", flock=100, dll=[500, 1100, 2200, 3300],
    fdll=[500, 1100, 2200, 3300], maxn=[20, 20, 30, 50], qn=10, buf=[1600, 2600, 3100, 4600], fcons=0.4, minpay=1000, caps=[1000, 1500, 1750, 2000], **BU)
add("Bulenox", "Qualification, intraday", K4, price=[15.95, 19.25, 23.65, 35.75], act=[143, 148, 248, 498], mll=[1500, 2500, 3000, 4500], intra=1, fintra=1, lock="never", flock=100, maxn=[30, 70, 120, 150],
    qn=10, buf=[1600, 2600, 3100, 4600], fcons=0.4, minpay=1000, caps=[1000, 1500, 1750, 2000], **BU)
BM = dict(qn=5, qd=[100, 150, 200, 250], fcons=0.35, first=[1500, 3000, 4500, 6500], buf=[1000, 2000, 3000, 4500], minpay=[500, 1000, 1000, 1000], goal=[1000, 2000, 3500, 5000],
          caps=[1000, (1500, 2000, 2500, 3000), (2000, 2500, 3000, 4000), (2500, 3000, 4000, 5000)], maxn=[20, 40, 80, 120], mll=D4, **BU)
add("Bulenox", "Momentum, end of day", K4, price=[65.80, 100.10, 173.60, 250.60], dll=[600, 1200, 2500, 3300], fdll=[600, 1200, 2500, 3300], **BM)
add("Bulenox", "Momentum, intraday", K4, price=[61.10, 77.22, 96.72, 232.70], intra=1, fintra=1, **BM)
DT = dict(act=5, qn=8, fcons=0.3, minpay=500, split=1.0, inact=1, cons=0.5, mind=2, most=15)
add("DayTraders", "end of day", [25, 50, 150], price=[80, 105, 225], target=[1500, 3000, 8500], mll=[1000, 2000, 4000], lock="never", flock=0, dll=[800, 1250, 2000], fdll=[800, 1250, 2000],
    maxn=[60, 100, 240], qd=[100, 200, 300], req=[1600, 2600, 5100], buf=[1000, 2000, 3500], caps=[1000, 2000, 3500], **dict(DT, most=5))
add("DayTraders", "static", K4, price=[40, 50, 75, 90], target=[2500, 3750, 5750, 6750], mll=[750, 1000, 1500, 1750], lock="static", maxn=[40, 60, 80, 80], qd=[100, 200, 300, 300],
    req=[1600, 2600, 3500, 5100], buf=[1000, 2000, 3000, 3500], caps=[1000, 2000, 3000, 3500], **DT)
add("DayTraders", "intraday", [25, 50, 150], price=[55, 70, 100], target=[1500, 3000, 8500], mll=[1500, 2500, 4500], intra=1, fintra=1, lock="never", flock=0, maxn=[60, 100, 240],
    fmaxn=[60, 100, 200], qd=[100, 200, 300], req=[1600, 2600, 5100], buf=[1000, 2000, 3500], caps=[1000, 2000, 3500], **DT)
add("E8 Futures", "Zero Max", [25, 50, 100, 200], bots="no", newonly=1, price=[149, 214, 383, 708], target=[1500, 3000, 6500, 13500], mll=[1000, 1500, 3000, 6000], lock=0, cons=0.4, maxn=[20, 40, 80, 160],
    fmaxn=[10, 20, 40, 80], minpay=100, caps=[1500, 3000, 5000, 7000], npay=4, split=0.8, note="opens 18:15 ET: the overnight trade would start 5 minutes later")
add("E8 Futures", "Signature", K4, bots="no", price=[90, 128, 210, 338], target=T4, mll=[1000, 2000, 3000, 4000], lock=0, fdll=[500, 1000, 2000, 3000], maxn=[20, 40, 80, 120], qn=0, qn2=5,
    qd=[75, 150, 300, 450], newonly=1, fcons=0.35, buf=[1000, 2000, 3000, 4000], minpay=100, npay=4, split=0.8, caps=[(1000, 1000, 1250, 1250), (1250, 1250, 2000, 2000), (2000, 2000, 3000, 3000),
    (3000, 3000, 3495, 3495)], note="opens 18:15 ET; after four payouts the account closes and a new challenge is free")
add("Earn2Trade", "Access", K4, most=3, price=[65.40, 99, 159, 221.40], target=T4, mll=D4, lock=0, flock=100, cons=0.4, mind=3, days=60, maxn=[20, 40, 80, 120], qn=5, qd=[100, 150, 200, 250],
    take=0.5, minpay=125, wait=7, caps=[(500, 500, 625), (1000, 1000, 1250), (1250, 1250, 1750), (1500, 1500, 2250)], npay=3,
    note="its page says half of an approved request is withdrawn: caps halved here; no trade copiers")
add("Earn2Trade", "Gauntlet Mini", [50], most=3, price=85, act=139, target=3000, mll=2000, lock=0, dll=1100, hard=1, fdll=1100, fhard=1, cons=0.3, days=60, maxn=40, qn=5, qd=150, wait=7, minpay=2250,
    split=0.8, life=5000, note="a withdrawal below $2,250 pays only half; at most $5,000 from the simulated account, then live; no trade copiers")
ET = dict(bots="no", most=20, mind=5, minpay=100, split=1.0, flock=100, npay=1,
          note="its help pages: it may move you to a live account from the first payout on, and then closes every simulated one")
add("Elite Trader Funding", "static", [25, 50], monthly=[277, 497], off=[249.30, 447.30], act=177, target=[2000, 4000], mll=[1000, 2000], lock="static", maxn=[20, 40], qn=8, qn2=10, qshare=0.3,
    qd=[125, 250], buf=[1100, 2100], caps=[(750, 1000, 1250, 1500), (1250, 1500, 1750, 2000)], **ET)
add("Elite Trader Funding", "end of day", [50, 100], monthly=[347, 487], off=[312.30, 438.30], act=[177, 257], target=[3000, 6000], mll=[2000, 3500], dll=[1100, 2200], hard=1, fdll=[1100, 2200], fhard=1,
    dlloff=1, maxn=[80, 140], qn=8, qn2=10, qshare=0.3, qd=250, buf=[2100, 3600], caps=[(1250, 1500, 1750, 2000), (1750, 2000, 2250, 2500)], **ET)
add("Elite Trader Funding", "intraday", [50], monthly=207, off=186.30, act=177, target=3000, mll=2000, intra=1, fintra=1, maxn=50, qn=8, qn2=10, qshare=0.3, qd=250, buf=2100, caps=(1000, 1250, 1500, 1750), **dict(ET, minpay=250))
FF = dict(bots="limits", target=[2000, 3000, 6000, 9000], mqd=[100, 150, 200, 250], fmaxn=[10, 20, 40, 40], fflat=1, minpay=500, npay=4, caps=[(750, 750, 750, 900), (1000, 1000, 1000, 1250), (1500, 1500, 1500, 1750), (1750, 1750, 1750, 2000)],
          note="payout delays are reported on other sites")
add("Funded Futures Network", "STEADY", K4, price=[46.20, 70.20, 93.90, 177], mll=[1200, 2000, 3200, 4700], cons=0.52, share=0.5, mind=2, maxn=[30, 40, 100, 150], qn=5, qd=1, goal=1,
    buf=[1200, 2000, 3200, 4700], **FF)
add("Funded Futures Network", "MAX", K4, price=[45.90, 54.90, 105.90, 123.90], mll=[1500, 2000, 3600, 5000], dll=[1000, 1250, 2500, 3750], fdll=[1000, 1250, 2500, 3750], cons=0.4, mind=5,
    maxn=[30, 40, 100, 150], fcons=0.4, cbase=3, buf=[1500, 2000, 3600, 5000], split=0.8, **FF)
add("FTMO Futures", "Growth", [50, 100, 150], most=3, monthly=[119, 169, 229], off=[23.80, 0, 0], fmaxn=[20, 40, 60], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, cons=0.4, maxn=[50, 100, 150], fdll=[1000, 2000, 3000],
    fcons=0.4, take=0.5, halfnew=1, minpay=100, caps=[2500, 3000, 4000], note="sold since Aug 31 2026 (beta until Sep 17); refuses residents of five US states, California is not one of them")
add("FTMO Futures", "Pro", [50, 100, 150], most=3, monthly=[139, 199, 269], off=[27.80, 0, 0], fmaxn=[20, 40, 60], target=[3000, 6000, 9000], mll=[3000, 4500, 6000], lock=0, dll=[1000, 1500, 2000], hard=1, fdll=[1000, 1500, 2000], fhard=1,
    cons=0.5, maxn=[50, 100, 150], fcons=0.5, halfnew=1, minpay=100, caps=[5000, 6000, 8000], note="sold since Aug 31 2026 (beta until Sep 17); touching the daily limit ends the account; refuses residents of five US states")
add("FundedNext", "Flex", [50, 100, 150], price=[84.99, 159.99, 289.99], target=[2500, 5000, 8000], mll=[1500, 2500, 4000], cons=0.4, mind=3, maxn=[30, 50, 80], qn=5, qd=[200, 200, 250], first=500, goal=500,
    take=0.5, minpay=250, caps=[1500, 2500, 4000], npay=5, split=0.95)
RAP = dict(target=[1500, 3000, 5000], mll=[1000, 2000, 2500], maxn=[20, 40, 60], first=500, goal=500, minpay=250, npay=5,
           caps=[(600, 600, 600, 850, 850), (1000, 1000, 1000, 1250, 1250), (2000, 2000, 2000, 2500, 2500)])
add("FundedNext", "Rapid Pro, daily limit", [25, 50, 100], price=[54.99, 134.99, 239.99], dll=[500, 1000, 1250], fdll=[500, 1000, 1250], fcons=0.4, wait=3, **RAP)
add("FundedNext", "Rapid Pro", [25, 50, 100], price=[74.99, 174.99, 289.99], fcons=0.4, wait=3, **RAP)
add("FundedNext", "Rapid Daily", [25, 50, 100], price=[74.99, 179.99, 289.99], dll=[500, 1000, 1250], fdll=[500, 1000, 1250], buf=[1100, 2100, 2600], **RAP)
GOAT = "3% of every payout is a processing fee; own bots, but no server in the cloud"
add("Goat Funded Futures", "end of day", [50, 100, 150], note=GOAT, price=[55, 106, 148], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, cons=0.5, maxn=[50, 90, 120], fdll=[1250, 2500, 3750], qn=7,
    qd=[100, 200, 300], fcons=0.3, take=0.5, halfnew=1, minpay=500, window=1, caps=[(1500, 2000, 2500, 2750), (2000, 2750, 3250, 3750), (2500, 3250, 3750, 4250)], split=0.776)
GF = dict(target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, cons=0.4, maxn=[30, 50, 80], fmaxn=[20, 30, 40], qn=5, qd=[250, 400, 450], take=0.5, halfnew=1, minpay=500, window=1, caps=[2000, 2500, 3000],
          split=0.776, note=GOAT)
add("Goat Funded Futures", "Flex, daily limit", [50, 100, 150], price=[63, 119, 175], dll=[1000, 1500, 2500], hard=1, fdll=[1000, 1500, 2500], fhard=1, **GF)
add("Goat Funded Futures", "Flex", [50, 100, 150], price=[95, 159, 231], **GF)
add("Goat Funded Futures", "GOAT Daily", K4, bots="no", price=[60, 80, 128, 184], target=T4, mll=D4, lock=100, dll=[500, 1000, 1500, 2250], hard=1, fdll=[500, 1000, 1500, 2250], fhard=1, fintra=1,
    cons=0.4, maxn=[20, 40, 60, 80], buf=[1100, 2100, 3100, 4600], halfnew=1, minpay=500, caps=[650, 1000, 1500, 2500], split=0.776, note="3% of every payout is a processing fee")
add("Goat Funded Futures", "Static", [5, 10, 25], most=1, price=[39, 60, 140], target=[500, 1000, 2500], mll=[250, 500, 1000], lock="static", dll=[150, 300, 625], fdll=[150, 300, 500], maxn=[5, 10, 20], qn=1,
    qd=1, minpay=100, caps=[(2000, 5000), (2500, 5000), (3500, 5000)], fdcap=[3000, 5000, 10000], split=0.873, note=GOAT + "; closed after 14 days without a trade")
add("IQ Capital", "Core", [50, 100], most=10, price=[49, 95], act=[129, 149], target=[3000, 6000], mll=[2000, 3000], lock=0, dll=[1000, 1500], fdll=[1000, 1500], maxn=[50, 100], qn=10, fcons=0.3,
    take=0.5, halfnew=1, minpay=250, caps=[(1500, 1500, 2000, 2000, 2500), (2000, 2000, 2500, 2500, 3000)], life=25000)
add("IQ Capital", "Rapid, every 3 days", [25, 50, 100], most=10, price=[79, 135, 225], target=[1500, 3000, 6000], mll=[1000, 2000, 3000], lock=0, cons=0.4, mind=3, maxn=[10, 20, 50], wait=3, fcons=0.4,
    take=0.5, halfnew=1, minpay=250, caps=[(1000, 1500, 1500, 2000, 2000), 2000, (2000, 2000, 3000)], npay=5, split=0.8)
add("IQ Capital", "Rapid, daily", [25, 50, 100], most=10, price=[79, 135, 225], target=[1500, 3000, 6000], mll=[1000, 2000, 3000], lock=0, cons=0.4, mind=3, maxn=[10, 20, 50], fdll=[500, 1000, 1500],
    take=0.5, halfnew=1, minpay=250, caps=[(500, 750, 750, 1000, 1000), (1000, 1000, 1500), (1500, 1500, 2000)], npay=5, split=0.8)
add("IQ Capital", "Flex", [25, 50, 100], most=10, price=[95, 139, 225], target=[1500, 3000, 6000], mll=[1000, 2000, 3000], lock=0, cons=0.5, dll=[650, 1300, 1800], fdll=[650, 1300, 1800], maxn=[10, 20, 50],
    qn=5, qd=[150, 250, 500], take=0.5, minpay=250, caps=[(500, 1000), (1000, 2000), (1500, 2500)], npay=5)
LE = dict(bots="?", target=[3000, 6000, 9000], mll=[2000, 3000, 4500], npay=3,
          note="live after the third payout (its home page says the second); no word on bots, but no server and no remote desktop")
add("Legends", "Elite 40%", [50, 100, 150], price=[90, 150, 202.50], dll=[1200, 2000, 3000], fdll=[1200, 2000, 3000], cons=0.4, mind=3, maxn=[40, 80, 120], fmaxn=[20, 30, 30], qn=5, qd=[150, 200, 250],
    fcons=0.4, take=0.5, goal=1, minpay=500, caps=[1700, 2800, 3300], **LE)
add("Legends", "Elite 50%", [50, 100, 150], price=[120, 195, 270], dll=[1200, 2000, 3000], fdll=[1200, 2000, 3000], cons=0.5, mind=2, maxn=[40, 80, 120], fmaxn=[20, 30, 30], qn=3, qd=[150, 200, 250],
    fcons=0.5, take=0.5, goal=1, minpay=500, caps=[1700, 2800, 3300], **LE)
add("Legends", "Apprentice", [50, 100, 150], monthly=[59, 107, 138], off=[17.70, 32.10, 41.40], act=[99, 129, 149], maxn=[20, 40, 60], qn=7, qd=200, first=[3000, 5000, 7500], goal=[2000, 3000, 4500],
    fflat=1, fcons=0.35, minpay=1000, caps=[1200, 2000, 2500], **LE)
MF = dict(minpay=500, npay=3, note="reviewed for a live account after three payouts")
add("MyFundedFutures", "Builder", K4, most=[2, 1, 1, 1], price=[63, 92, 169, 239], target=T4, mll=D4, dll=[600, 1000, 1750, 2500], fdll=[600, 1000, 1750, 2500], maxn=[20, 40, 60, 90],
    buf=[1100, 2100, 3100, 4600], qn=2, fcons=0.5, minpay=[250, 500, 1000, 1500], caps=[1000, 2000, 3000, 3500], npay=5, split=0.8)
add("MyFundedFutures", "Rapid", K4, price=[87, 125, 214, 278], target=T4, mll=D4, cons=0.5, mind=2, maxn=[30, 40, 80, 100], fintra=1, buf=[1100, 2100, 3100, 4600], fflat=1, **MF)
add("MyFundedFutures", "Rapid end of day, daily limit", [25, 50], most=3, price=[87, 120], target=[1500, 3000], mll=[1000, 2000], dll=[500, 1000], fdll=[500, 1000], cons=0.3, mind=4, maxn=[20, 30],
    buf=[1100, 2100], goal=[250, 500], fflat=1, **MF)
add("MyFundedFutures", "Rapid end of day", [25, 50], most=3, price=[97, 165], target=[1500, 3000], mll=[1000, 2000], cons=0.3, mind=4, maxn=[20, 30], buf=[1100, 2100], goal=[250, 500], fflat=1, **MF)
add("MyFundedFutures", "Pro", [50, 100, 150], most=1, price=[159, 241, 334], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], cons=0.5, mind=2, maxn=[30, 60, 90], buf=[2100, 3100, 4600], wait=14,
    minpay=1000, npay=3, split=0.8, fflat=1)
add("MyFundedFutures", "Signature static", [5, 10, 20], most=1, price=[62.50, 116.50, 233.50], target=[500, 1000, 2000], mll=[250, 500, 1000], lock="static", fdcap=[2500, 5000, 10000], maxn=[5, 10, 20],
    minpay=[100, 250, 250], split=0.8)
add("Phidias", "Express to Live", K4, bots="no", price=[69.25, 144.60, 180, 225], target=[1500, 2500, 3500, 4500], mll=[500, 650, 800, 1000], lock="static", maxn=[20, 50, 70, 90], mode=9,
    fixed=[1000, 2000, 3000, 4500], split=0.8, note="the target twice, then one fixed payout; the live credit after it is not counted")
PH = dict(bots="no", target=[4000, 6000, 9000], mll=[2500, 3000, 4500], lock="never", flock=100, maxn=[100, 140, 170], qd=[150, 200, 250], buf=[2600, 3700, 4500], fcons=0.3, minpay=500, caps=[2000, 2500, 2750], npay=5)
add("Phidias", "Fundamental", [50, 100, 150], price=[116, 144.60, 172.60], mind=3, qn=10, split=0.8, **PH)
add("Phidias", "Premium", [50, 100, 150], price=[144.60, 180, 224.60], qn=5, split=(0.75, 0.8, 0.85, 0.9, 1.0), **PH)
TP = dict(bots="limits", target=[1500, 3000, 9000], mll=[1000, 2000, 4500], lock=0, cons=0.5, mind=3, maxn=[30, 60, 120], buf=[1000, 2000, 4500], minpay=250, split=0.8, fflat=1)
add("Take Profit Trader", "end of day", [25, 50, 150], monthly=[96, 125.40, 299.40], dll=[500, 1000, 2500], hard=1, fdll=[500, 1000, 2500], fhard=1, **TP)
add("Take Profit Trader", "Classic", [25, 50, 150], monthly=[90, 102, 279], fintra=1, **TP)
add("Take Profit Trader", "intraday", [25, 50, 150], monthly=[66, 90, 216], intra=1, fintra=1, **TP)
add("The Trading Pit", "Prime", [50, 100, 150], bots="limits", days=30, price=[99, 189, 289], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, dll=[1000, 2000, 3000], cons=0.4, mind=3,
    maxn=[50, 100, 150], fmaxn=[20, 30, 50], qn=5, qd=150, wait=7, take=0.5, goal=1, minpay=250, caps=[2000, 2500, 3000], split=0.8,
    note="German and Liechtenstein group; a payout may be refused when more than 40% of the profit comes from one day and tiny trades follow")
add("Top One Futures", "Elite ACCESS", K4, bots="no", most=10, fflat=1, price=39, act=[139, 189, 259, 359], target=T4, mll=[1000, 2000, 3000, 4000], days=30, maxn=[10, 30, 50, 70],
    fmll=[1000, 2000, 3000, 3500], fdll=[500, 1000, 1250, 1750], qn=5, qd=[200, 250, 300, 350], fcons=0.4, buf=[1500, 2000, 3000, 4500], halfnew=1, minpay=500, caps=[1000, 1500, 2000, 2500], npay=3)
add("Top One Futures", "Elite Daily", K4, bots="no", monthly=[178, 218, 398, 549], off=[98, 120, 219, 302], target=T4, mll=D4, dll=[500, 1000, 1250, 1750], cons=0.4, maxn=[10, 30, 50, 70], fmll=[1000, 2000, 2500, 3500],
    fdll=[500, 1000, 1250, 1750], buf=[1500, 2500, 3500, 4500], minpay=250, caps=[750, 1000, 1500, 2250], npay=5)
add("TradeDay", "Quick Pay intraday", K4, most=5, bots="limits", price=[39, 49, 99, 159], target=T4, mll=D4, intra=1, fintra=1, lock=0, cons=0.3, mind=5, maxn=[20, 50, 50, 50], buf=D4, minpay=250, split=0.8,
    split0=0.5, splitat=4000, life=10000, eflat=1, fflat=1)
add("TradeDay", "Quick Pay end of day", K4, most=5, bots="limits", price=[49, 69, 119, 176], target=T4, mll=D4, fintra=1, lock=0, cons=0.3, mind=5, maxn=[20, 50, 50, 50], buf=D4, minpay=250, split=0.8,
    split0=0.5, splitat=4000, life=10000, eflat=1, fflat=1)
add("TradeDay", "Fast Pass", K4, most=5, bots="limits", price=[69, 99, 199, 290], target=T4, mll=D4, lock=0, cons=0.45, mind=3, maxn=[20, 50, 50, 50], fmaxn=[10, 20, 30, 40], qn=5, qd=[100, 150, 200, 250],
    fcons=0.45, take=0.5, minpay=250, caps=[750, 1500, 1875, 2250], npay=5, split=0.8, eflat=1, fflat=1)
TL = dict(bots="limits", days=60, minpay=200)
add("TradersLaunch", "Premium", [100, 200, 300], price=[111.30, 209.30, 419.30], target=[2000, 4000, 6000], mll=[1000, 2000, 3000], lock=0, cons=0.4, maxn=[20, 40, 60], buf=[1000, 2000, 3000],
    split=0.8, note="young firm; own bots only while you sit at the screen; closed after 7 days without a trade", **TL)
add("TradersLaunch", "Premium, 60% split", [100, 200, 300], price=[69.30, 139.30, 279.30], target=[2000, 4000, 6000], mll=[1000, 2000, 3000], lock=0, cons=0.4, maxn=[20, 40, 60],
    buf=[1000, 2000, 3000], split=0.6, **TL)
add("TradersLaunch", "Static", [25, 50], price=[104.30, 209.30], target=[1500, 3000], mll=[500, 1000], lock="static", cons=0.5, maxn=[10, 20], dcap=[1000, 2000], fdcap=[1000, 2000], buf=[250, 500],
    split=0.8, **TL)
add("TradersLaunch", "Rapid", [25], price=77.88, target=1250, mll=500, lock=0, flock=100, cons=0.4, maxn=10, dcap=1000, fdcap=1000, buf=250, split=0.8, **dict(TL, minpay=250))
add("TradersLaunch", "Drop 4", [25], price=169.40, target=2000, mll=1000, lock="static", flock=100, cons=0.5, maxn=20, dcap=2000, fdcap=2000, buf=1000, split=0.8,
    note="sold for a limited time; its own page confirms the target, the loss limit and the 60% version's price, the rest is from a comparison site", **dict(TL, minpay=250))
TS = dict(target=T4, mll=D4, maxn=[10, 40, 80, 120], minpay=250, npay=5)
FLEXPAY = dict(fmaxn=[10, 20, 30, 30], qn=5, qd=[100, 150, 200, 250], take=0.5)
add("Tradeify", "Select 40%, Flex payouts", K4, bots="limits", price=[76, 122, 186, 258], cons=0.4, mind=3, caps=[1250, 2500, 3500, 4500], **TS, **FLEXPAY)
add("Tradeify", "Select 30%, Flex payouts", K4, bots="limits", price=[69, 102, 160, 223], cons=0.3, mind=4, caps=[1250, 2500, 3500, 4500], **TS, **FLEXPAY)
add("Tradeify", "Select 50%, Flex payouts", [50, 100, 150], bots="limits", price=[151, 230, 321], cons=0.5, mind=2, caps=[2000, 3000, 4000], target=T4[1:], mll=D4[1:], maxn=[40, 80, 120], minpay=250, npay=5,
    fmaxn=[20, 30, 30], qn=5, qd=[150, 200, 250], take=0.5)
add("Tradeify", "Select 40%, daily payouts", K4, bots="limits", price=[76, 122, 186, 258], cons=0.4, mind=3, fmll=[1000, 2000, 2500, 3500], fdll=[500, 1000, 1250, 1750], buf=[1100, 2100, 2600, 3600],
    halfnew=1, caps=[600, 1250, 1750, 2500], **TS)
add("Tradeify", "Growth Gauntlet", [10, 25, 50, 100, 150], bots="limits", price=[32, 62, 95, 170, 269], target=[1000, 1500, 3000, 6000, 9000], mll=[600, 1000, 2000, 3500, 5000], dll=[300, 600, 1250, 2500, 3750],
    fdll=[300, 600, 1250, 2500, 3750], maxn=[5, 10, 40, 80, 120], fcons=0.4, req=[1000, 1500, 3000, 4500, 6500], minpay=[100, 250, 500, 1000, 1500], wait=3, npay=5, caps=[500, 1000, 1500, 2000, 2500])
MI = dict(target=[600, 1500, 3500], mll=[500, 1000, 1500], lock="static", maxn=[10, 20, 30], minpay=[200, 400, 600], split=0.8, life=12000, most=[5, 3, 2])
add("Tradeify", "Miami static, daily limit", [10, 25, 50], bots="limits", price=[80, 154, 248], dll=[300, 600, 900], fdll=[300, 600, 900], **MI)
add("Tradeify", "Miami static", [10, 25, 50], bots="limits", price=[134, 258, 414], **MI)
add("Tradeify", "Select 300K", [300], bots="limits", price=368, target=14000, mll=8000, cons=0.4, mind=3, dll=4000, fdll=4000, maxn=160, qn=5, qd=750, take=0.5, minpay=250, caps=10000, npay=5)

# ---- added after the first table (addendum of PREREG_R65.md): firms whose rules stand on their own pages
add("Blueberry", "Ascent", K4, bots="limits", most=3, price=[55.60, 98, 147.21, 242.80], target=[1500, 3000, 6000, 10000], mll=D4, lock="never", cons=[0.867, 0.933, 0.967, 0.98], mind=2, days=30,
    maxn=[10, 20, 60, 90], qn=5, qd=200, fcons=0.35, buf=[1100, 2100, 3100, 4600], minpay=[250, 500, 750, 1000], caps=[1500, 2500, 3500, 4500], note="payouts take 7-14 business days")
add("Blueberry", "Accelerated", K4, bots="limits", most=3, price=[51.60, 73.61, 110.40, 181.61], target=[1500, 3000, 6000, 10000], mll=D4, intra=1, fintra=1, lock="never", days=30, maxn=[10, 20, 60, 90],
    qn=5, qd=200, fcons=0.2, buf=[1100, 2100, 3100, 4600], minpay=[250, 500, 750, 1000], caps=[1500, 2500, 3500, 4500], note="payouts take 7-14 business days")
F1 = dict(bots="no", note="the first five accounts of a plan cost half")
add("Funded Family One", "Velocity", K4, monthly=[179, 265, 475, 675], off=[143.20, 212, 380, 540], target=[2500, 4000, 7000, 10000], mll=[1250, 2250, 3250, 4750], intra=1, fintra=1, lock="never", cons=0.4, mind=3, maxn=[30, 50, 100, 150],
    qn=3, qd=200, fcons=0.4, cbase=1, first=[1500, 3000, 6000, 9000], goal=[1500, 3000, 6000, 9000], caps=[750, 1250, 2250, 3250], **F1)
add("Funded Family One", "Prime", [50, 100], monthly=[179, 279], off=[62.65, 97.65], target=[3000, 6000], mll=[2000, 3000], lock=0, maxn=[40, 60], qn=3, qd=200, fcons=0.4, buf=[2100, 3100],
    first=[500, 750], goal=[500, 750], caps=[(2000, 2500), (3000, 3500)], **F1)
add("Funded Family One", "Premier+", [50, 100], monthly=[159, 249], off=[55.65, 87.15], target=[3000, 6000], mll=[1500, 2500], lock=0, cons=0.5, mind=2, maxn=[40, 60], fmll=[2000, 3000], qn=5, qd=200, fcons=0.4,
    goal=1, take=0.5, caps=[2000, 2500], **F1)
add("Funded Family One", "RAW", [50], price=119.20, target=4000, mll=2000, lock="static", fpaylock=0, dll=1000, fdll=1000, cons=0.5, mind=2, maxn=50, qn=5, qd=250, take=0.5, newonly=1, minpay=500, caps=3000, bots="no",
    note="the first payout request lifts the floor to the start; three days in a row at the daily limit close a funded account")
HH = dict(bots="no", lock="never", newonly=1, cap30=2500, hold=0.65, npay=3, note="live after three payouts; 5% fee on payouts; a payout may be refused after giving back 35% of the profit")
H1 = dict(target=[1500, 3000, 4500, 6000, 9000], mll=[1250, 2000, 2250, 3000, 4500], maxn=[20, 50, 70, 100, 150], fcons=0.5, fdll=[900, 1500, 1700, 2250, 3500], fhard=1, qn=4, qd=[75, 150, 225, 300, 450],
          first=[1500, 3000, 3750, 4500, 6500], goal=[1500, 3000, 3750, 4500, 6500], caps=[800, 2000, 2500, 3000, 4500], split=(0.76, 0.8075, 0.855))
H2 = dict(target=[2800, 4000, 5500, 8250, 10000], mll=[2300, 2600, 3400, 6900, 7500], maxn=[90, 100, 150, 150, 170], fdll=[1700, 1950, 2600, 5200, 6000], fhard=1, qn=3, qd=[150, 225, 300, 450, 600],
          first=[1500, 3000, 3500, 5000, 6500], goal=[1500, 3000, 3500, 5000, 6500], minpay=[200, 300, 400, 600, 1000], caps=[2500, 3000, 3500, 4000, 5000], split=(0.8075, 0.855, 0.9025),
          second=dict(target=[2100, 3000, 4125, 6200, 7500], mll=[1725, 1950, 2550, 5175, 5625], dll=[1275, 1450, 1950, 3900, 4500], hard=1, lock="never"))
add("FundedHero", "ONE, 1 step", [25, 50, 75, 100, 150], price=[32.55, 51.10, 91.35, 109.90, 157.50], act=149, cons=0.5, **H1, **HH)
add("FundedHero", "ZERO, 1 step", [25, 50, 75, 100, 150], price=[73.15, 109.90, 139.30, 183.40, 238.35], **H1, **HH)
add("FundedHero", "ONE, 2 steps", [50, 75, 100, 150, 200], price=[32.55, 47.25, 61.95, 98.70, 120.75], act=99, fcons=0.5, **H2, **HH)
add("FundedHero", "ZERO, 2 steps", [50, 75, 100, 150, 200], price=[69.30, 80.50, 98.70, 135.45, 157.50], **H2, **HH)
add("FundedHero", "X", K4, price=[77.35, 135.80, 260.05, 388.50], target=[1250, 3000, 5800, 8500], mll=[1000, 2000, 3300, 4500], cons=0.5, maxn=[20, 40, 60, 100], fmll=[1000, 2000, 3000, 4500], qn=5,
    qd=[100, 150, 200, 250], take=0.6, caps=[1000, 2000, 3000, 5000], split=0.855, **HH)
FP = dict(lock=0, cons=0.4, fcons=0.5, target=[3000, 6000, 9000, 12000], mll=[2000, 3000, 4500, 6000], maxn=[50, 100, 150, 200], fmaxn=[20, 30, 40, 50], fdll=[1000, 2000, 3000, 4000])
add("FunderPro", "Beginner", [50, 100, 150], monthly=[79, 149, 219], qn=5, qd=100, minpay=[250, 500, 750], caps=[1000, 2000, 3000], split=0.8, fflat=1, **FP)
add("FunderPro", "Mid-Level", [50, 100, 150, 200], monthly=[89, 149, 229, 339], act=129, qn=5, qd=200, minpay=200, split=(0.8, 0.85, 0.9),
    caps=[(1500, 1750, 2000, 2500, 3500), (3000, 3500, 4000, 4500, 5000), (4500, 5250, 6000, 6750, 7500), (6000, 7000, 8000, 9000, 10000)], **FP)
add("FunderPro", "Professional", [50, 100, 150, 200], monthly=[219, 329, 449, 559], act=119, wait=14, first=[1500, 3000, 4500, 6000], minpay=[1500, 3000, 4500, 6000], caps=10000, split=0.8, **FP)
add("Futureify", "Flex", [50, 100, 150], price=[116.35, 194.35, 291.85], target=[3000, 6000, 9000], mll=[1750, 3250, 4500], lock="never", fpaylock=0, dll=[1000, 2000, 3000], fdll=[1000, 2000, 3000], cons=0.5,
    mind=2, days=30, maxn=[30, 60, 100], qn=5, qd=[150, 200, 250], fcons=0.4, take=0.5, minpay=[500, 1000, 1500], caps=[2000, 2500, 3000], note="the futures arm of FXIFY")
FE = dict(bots="no", target=[1250, 3000, 6000, 9000], mll=D4)
add("FuturesElite", "Elite", K4, price=[69.30, 112, 214.20, 257.60], lock=[0, 100, 100, 100], dll=[600, 1200, 1800, 2700], fdll=[600, 1200, 1800, 2700], cons=0.4, mind=3, maxn=[20, 40, 80, 120], qn=6,
    qd=[100, 150, 250, 350], take=0.5, minpay=500, caps=[1000, 2000, (2500, 2900), (3000, 3900)], npay=4, **FE)
add("FuturesElite", "Prime", K4, most=10, price=[62.40, 116.35, 181.35, 239.85], lock=[0, 100, 100, 100], dll=[600, 1200, 1800, 2700], fdll=[600, 1200, 1800, 2700], maxn=[20, 40, 60, 100], qn=[3, 0, 0, 0],
    fcons=0.4, cbase=2, buf=[1100, 2100, 3100, 4600], first=[250, 500, 900, 1350], goal=[250, 500, 900, 1350], minpay=[500, 500, 900, 1100],
    caps=[(1000, 1500), (2000, 2500, 2800), (2500, 3000, 3500), (3000, 3500, 3800)], npay=4, note="how many payouts is not stated for this plan; four as at its Elite", **FE)
add("FuturesElite", "Nitro", K4, most=3, price=[109.60, 121.60, 192, 262.40], cons=0.5, mind=2, lock=[0, 100, 100, 100], maxn=[20, 50, 80, 100], fintra=1, flock=100, fflat=1, buf=[1100, 2100, 3100, 4600],
    first=[1600, 2600, 3600, 5100], minpay=500, caps=[1000, 2000, 2500, 2800], npay=4, note="how many payouts is not stated for this plan; four as at its Elite", **FE)
LV = dict(target=[1500, 3000, 7000, 12000], cons=0.4, mind=5, maxn=[10, 30, 60, 90], fcons=0.4)
add("Lvlup", "Starter", K4, price=[77.40, 116.40, 155.40, 194.40], mll=D4, lock="never", days=30, qn=5, qd=1, take=0.5, minpay=500, caps=[1000, 2000, 2500, 3000], npay=5, split=1.0,
    note="no trading while a payout is being approved", **LV)
add("Lvlup", "Account, monthly", K4, monthly=[117, 201, 345, 476], off=[46.80, 80.40, 138, 190.40], act=[129, 225, 369, 476], mll=[1250, 2500, 5000, 7500], lock=0, wait=14, caps=[2500, 5000, 10000, 15000], split=0.8, **LV)
add("Lvlup", "Account, one-time", K4, price=[116.40, 202.80, 332.40, 428.40], act=[194, 338, 554, 714], mll=[1250, 2500, 5000, 7500], lock=0, wait=14, caps=[2500, 5000, 10000, 15000], split=0.8, **LV)
OU = dict(bots="?", most=3, target=T4, mll=[1500, 2500, 3500, 5000], intra=1, fintra=1, lock=0, cons=0.5, maxn=[30, 60, 120, 150], fflat=1, buf=[1500, 2500, 3500, 5000], wait=7, minpay=1000, split=0.9,
          split0=1.0, splitat=10000, note="in the first 90 days the balance must be above the start every 15 days; a minimum of trades a week")
add("OneUp", "10 days", K4, monthly=[65, 75, 150, 175], act=[65, 75, 150, 175], mind=10, **OU)
add("OneUp", "Pro, 5 days", K4, monthly=[100, 115, 225, 265], act=[100, 115, 225, 265], mind=5, **OU)
PA = dict(target=T4, lock="never", cons=0.4, maxn=[10, 30, 90, 120], fcons=0.4, qn=5, minpay=100, caps=[1250, 2500, 4000, 6000], npay=5, eflat=1, fflat=1, note="young firm; nothing opened or closed 3 minutes around big news")
add("Papaya", "One", K4, monthly=[169.40, 202.40, 378.40, 422.40], off=[67.76, 80.96, 151.36, 168.96], mll=D4, qd=[100, 150, 250, 300], **PA)
add("Papaya", "Signature", K4, monthly=[129, 149, 309, 349], off=[51.60, 59.60, 123.60, 139.60], mll=[750, 1500, 3000, 4500], buf=[750, 1500, 3000, 4500], qd=ANY, **PA)
add("Phoenix", "Classic", [25, 50, 100], bots="no", most=3, price=[62.30, 89.60, 188.30], target=[1500, 3000, 6000], mll=[1000, 2000, 3000], lock="never", cons=0.5, mind=2, maxn=[15, 20, 30], qn=5,
    qd=[100, 200, 300], buf=[1000, 2000, 3000], minpay=75, caps=[(600, 700, 800, 900), 1000, 2000], npay=4)
add("PropEd", "Standard", K4, bots="no", price=[109, 175, 285, 365], target=T4, mll=[1000, 2000, 4000, 6000], lock="never", cons=0.4, maxn=[30, 50, 100, 150], fcons=0.4, wait=14, minpay=500,
    caps=[1000, 2000, 2650, 3300], split=0.8, npay=4, note="reviewed for a live account after four payouts")
add("Rev One", "Flex", K4, price=[90, 125, 205, 390], target=[1250, 2500, 5000, 7500], mll=[1000, 2000, 4000, 6000], lock="never", cons=0.5, mind=2, days=30, maxn=[20, 40, 60, 100],
    fmll=[2000, 4000, 8000, 12000], qn=5, qd=[100, 150, 200, 250], take=0.5, minpay=500, caps=[1000, 2000, 2500, 3000], npay=5, split=0.7,
    note="the share (up to 90%) follows an unpublished score: 70% is assumed here; about 1.8 of 5 on Trustpilot")
SV = dict(lock="static", cons=[0.30, 0.25])
add("Savius", "Static", [150, 300], bots="no", price=[179, 329], target=[6000, 16000], mll=[1500, 4000], days=30, maxn=[30, 50], fmll=[1500, 2000], flock="static", fmaxn=[10, 30], minpay=250,
    caps=[1250, 1750], life=[4500, 6000], split=0.784, second=dict(target=[2500, 5000], mll=[1000, 2000], days=10, maxn=[10, 30], **SV), note="2% of every payout is a fee", **SV)
SH = dict(bots="limits", target=T4, lock=100, days=30, fmaxn=[10, 20, 30, 40], take=0.5, minpay=500, note="one trade may make at most half of the profit needed to pass or to get paid; closed after 7 days without a trade; if chosen for a live account the others close and unpaid profit is lost")
SHP = dict(mll=D4, maxn=[20, 50, 100, 150], qn=5, qd=[100, 150, 200, 250], goal=[500, 750, 1000, 1250], caps=[750, 1500, 2000, 2500], ftcap=[750, 1500, 2000, 2500], fcons=0.5, **SH)
SHF = dict(mll=D4, maxn=[20, 40, 60, 100], share=0.5, ftcap=[550, 1050, 1550, 2300], wait=3, fcons=0.4, cbase=1, first=[250, 500, 750, 1000], goal=[250, 500, 750, 1000], caps=[750, 1500, 2000, 2500],
           keepc=1.0, **SH)
fee = lambda *p: [round(1.05 * x, 2) for x in p]                                                                  # noqa: E731  (its terms add 5% at the checkout)
add("Shark", "PACE 3 days, daily limit", K4, price=fee(69, 107, 159, 317), cons=0.4, mind=3, dll=[600, 1200, 1700, 3000], fdll=[600, 1200, 1700, 3000], **SHP)
add("Shark", "PACE 3 days", K4, price=fee(103, 163, 257, 420), cons=0.4, mind=3, **SHP)
add("Shark", "PACE 2 days, daily limit", K4, price=fee(77, 124, 197, 373), cons=0.5, mind=2, dll=[600, 1200, 1700, 3000], fdll=[600, 1200, 1700, 3000], **SHP)
add("Shark", "PACE 2 days", K4, price=fee(120, 193, 304, 493), cons=0.5, mind=2, **SHP)
add("Shark", "FLASH, daily limit", K4, price=fee(94, 158, 251, 344), dll=[600, 1200, 1800, 2700], fdll=[600, 1200, 1800, 2700], **SHF)
add("Shark", "FLASH", K4, price=fee(122, 193, 315, 422), **SHF)
add("Shark", "LITE", K4, price=fee(53, 53, 53, 53), act=fee(79, 117, 169, 244), mll=[1000, 2000, 3000, 4000], share=0.5, ftcap=[750, 1250, 1750, 2250], maxn=[10, 30, 50, 70], fdll=[500, 1000, 1250, 1750], fcons=0.4, cbase=1, fflat=1, qn=5,
    qd=[200, 250, 300, 350], buf=[1000, 2000, 3000, 4000], req=[1500, 2500, 3500, 4500], halfnew=1, caps=[1000, 1500, 2000, 2500], **SH)
add("TX3", "Core", [50, 100, 150], bots="no", most=6, price=[107, 177, 257], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=100, dll=[1000, 1500, 2000], fdll=[1250, 2500, 3750], mind=5,
    maxn=[50, 100, 150], qn=3, qd=250, fcons=0.4, cbase=1, take=0.5, minpay=100, caps=[2500, 3500, 4000])
add("TX3", "Prestige", [50, 100, 150], bots="no", most=6, price=[127, 217, 297], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=100, fdll=[1000, 2000, 3000], cons=0.5, mind=3,
    maxn=[40, 80, 120], qn=5, qd=250, fcons=0.5, cbase=1, take=0.5, minpay=100, caps=[2500, 3500, 4000], note="may hold overnight; one line of its help center names an activation fee of $149, its plan pages none")
add("UProfit", "Day Soft", [50, 100], bots="no", most=1, monthly=[130, 193], off=[52, 77], target=[3000, 6000], mll=[2000, 3000], lock=0, dll=[1100, 2200], fdll=[1100, 2200], cons=0.5, mind=2, maxn=[30, 60], qn=3, qd=1,
    fcons=0.4, buf=[2500, 4500], caps=[1500, 3000], npay=6)
add("Winbance", "Flex", [15], bots="no", most=8, price=57, act=47, target=900, mll=600, intra=1, fintra=1, lock="never", mind=3, maxn=20, fcons=0.5, buf=600, minpay=250, wait=30, caps=1200, split=0.8,
    note="the only size whose rules can be read in full")

# ---- the other reading of what is unclear, and list prices: (plan, what, changes)
ALT = (("Bulenox | Momentum, end of day", "no payout limit", dict(npay=A.NONE)), ("Bulenox | Qualification, end of day", "no payout limit", dict(npay=A.NONE)),
       ("Bulenox | Momentum, intraday", "no payout limit", dict(npay=A.NONE)), ("Bulenox | Qualification, intraday", "no payout limit", dict(npay=A.NONE)),
       ("MyFundedFutures | Rapid", "no payout limit", dict(npay=A.NONE)), ("MyFundedFutures | Rapid end of day", "no payout limit", dict(npay=A.NONE)),
       ("MyFundedFutures | Rapid end of day, daily limit", "no payout limit", dict(npay=A.NONE)),
       ("Phidias | Fundamental", "no payout limit", dict(npay=A.NONE)), ("Phidias | Premium", "no payout limit", dict(npay=A.NONE)),
       ("Phidias | Fundamental", "paid down to the floor", dict(req=[2600, 3700, 4500], buf=100)), ("Phidias | Premium", "paid down to the floor", dict(req=[2600, 3700, 4500], buf=100)),
       ("Alpha Futures | Zero", "no payout limit", dict(npay=A.NONE, life=A.NONE)), ("Alpha Futures | Standard", "no payout limit", dict(npay=A.NONE, life=A.NONE)),
       ("Alpha Futures | Advanced", "no payout limit", dict(npay=A.NONE, life=A.NONE)), ("IQ Capital | Core", "no payout limit", dict(life=A.NONE)),
       ("IQ Capital | Core", "no best-day rule", dict(fcons=0.0)),
       ("FTMO Futures | Growth", "without the overnight trade", dict(noon=1)), ("FTMO Futures | Pro", "without the overnight trade", dict(noon=1)),
       ("Elite Trader Funding | static", "$25,000 in all", dict(npay=A.NONE, life=25000)), ("Elite Trader Funding | end of day", "$25,000 in all", dict(npay=A.NONE, life=25000)),
       ("Elite Trader Funding | intraday", "$25,000 in all", dict(npay=A.NONE, life=25000)),
       ("FTMO Futures | Growth", "and the older 4 days", dict(qn=4, qd=[150, 300, 450])), ("FTMO Futures | Pro", "and the older 5 days", dict(qn=5, qd=[200, 300, 500])),
       ("FTMO Futures | Growth", "older rules: 4 days, no best-day rule", dict(qn=4, qd=[150, 300, 450], fcons=0.0)),
       ("FTMO Futures | Pro", "older rules: 5 days, no best-day rule", dict(qn=5, qd=[200, 300, 500], fcons=0.0)),
       ("Aqua Futures | Flex 50%", "5 payouts", dict(npay=5)), ("Aqua Futures | Flex 40%", "5 payouts", dict(npay=5)), ("Aqua Futures | Bolt", "5 payouts", dict(npay=5)),
       ("The Trading Pit | Prime", "5 payouts", dict(npay=5)), ("Goat Funded Futures | Flex, daily limit", "5 payouts", dict(npay=5)), ("Goat Funded Futures | Flex", "5 payouts", dict(npay=5)),
       ("Goat Funded Futures | end of day", "5 payouts", dict(npay=5)), ("FTMO Futures | Growth", "5 payouts", dict(npay=5)), ("FTMO Futures | Pro", "5 payouts", dict(npay=5)),
       ("Take Profit Trader | end of day", "5 payouts", dict(npay=5)), ("Topstep | static (Labs)", "5 payouts", dict(npay=5)), ("Topstep | monthly", "5 payouts", dict(npay=5)),
       ("DayTraders | end of day", "5 payouts", dict(npay=5)),
       ("Apex | end of day", "list price", dict(price=[490, 599, 1190, 2190], act=149)), ("Apex | intraday", "list price", dict(price=[197, 249, 790, 1190], act=[109, 119, 139, 149])),
       ("Aqua Futures | Flex 50%", "soft daily limit", dict(hard=0, fhard=0)), ("Aqua Futures | Flex 40%", "soft daily limit", dict(hard=0, fhard=0)), ("Aqua Futures | Bolt", "soft daily limit", dict(hard=0, fhard=0)),
       ("Blue Guardian | Reserve, daily limit", "list price", dict(price=[98, 165, 298, 415])), ("Blue Guardian | Elite", "caps of its payout page", dict(caps=[750, 1350, 2000, 2500])),
       ("Earn2Trade | Access", "full caps", dict(minpay=250, caps=[(1000, 1000, 1250), (2000, 2000, 2500), (2500, 2500, 3500), (3000, 3000, 4500)])),
       ("Funded Futures Network | STEADY", "other platforms' price", dict(price=[77, 117, 156.50, 295])),
       ("Funded Futures Network | MAX", "the best day starts again after a payout", dict(cbase=0)), ("Funded Futures Network | MAX", "any day of trading counts", dict(mqd=-A.NONE)),
       ("Funded Futures Network | STEADY", "any day of trading counts", dict(mqd=-A.NONE)),
       ("FundedNext | Rapid Pro, daily limit", "40% of all profit", dict(cbase=1)), ("FundedNext | Rapid Pro, daily limit", "list price", dict(price=[105.99, 259.99, 433.99])),
       ("FundedNext | Rapid Pro", "40% of all profit", dict(cbase=1)), ("FundedNext | Flex", "list price", dict(price=[141.99, 273.99, 490.99])), ("FundedNext | Flex", "price of the first two", dict(price=[74.99, 144.99, 259.99])),
       ("FundedNext | Rapid Pro, daily limit", "price of the first", dict(price=[44.99, 109.99, 199.99])), ("FundedNext | Rapid Pro", "price of the first", dict(price=[64.99, 149.99, 249.99])),
       ("FundedNext | Rapid Daily", "price of the first", dict(price=[64.99, 149.99, 249.99])),
       ("MyFundedFutures | Builder", "list price", dict(price=[105, 153, 282, 398])), ("MyFundedFutures | Builder", "150K cap 4,500", dict(caps=[1000, 2000, 3000, 4500])),
       ("The Trading Pit | Prime", "higher caps", dict(caps=[2500, 3500, 5000])), ("The Trading Pit | Prime", "no time limit", dict(days=1e9)),
       ("The Trading Pit | Prime", "flat around big news", dict(eflat=1, fflat=1)), ("The Trading Pit | Prime", "activation $129", dict(act=129)), ("Tradeify | Miami static, daily limit", "25K target 2,000", dict(target=[600, 2000, 3500])),
       ("Tradeify | Select 40%, Flex payouts", "list price", dict(price=[109, 174, 265, 369])), ("Tradeify | Select 30%, Flex payouts", "list price", dict(price=[99, 145, 229, 319])),
       ("Tradeify | Growth Gauntlet", "list price", dict(price=[46, 89, 136, 243, 384])), ("TradeDay | Fast Pass", "list price", dict(price=[173, 248, 498, 725])),
       ("Lucid | Flex", "list price", dict(price=[76, 127, 215, 323])), ("Lucid | Pro", "list price", dict(price=[116, 180, 272, 365])),
       ("Boxcar | Flex 40%", "list price", dict(price=[76, 127, 215, 323])), ("Boxcar | Prime", "list price", dict(price=[116, 180, 272, 365])), ("Boxcar | Flex 40%", "4 payouts, as in the plan at Lucid", dict(npay=4)),
       ("Bulenox | Momentum, end of day", "list price", dict(price=[94, 143, 248, 358])),
       ("Elite Trader Funding | static", "the code covers every month", dict(off=0.0, monthly=[27.70, 49.70])), ("Elite Trader Funding | end of day", "the code covers every month", dict(off=0.0, monthly=[34.70, 48.70])),
       ("Elite Trader Funding | intraday", "the code covers every month", dict(off=0.0, monthly=20.70)), ("Elite Trader Funding | end of day", "list price", dict(off=0.0)),
       ("Goat Funded Futures | GOAT Daily", "5 payouts", dict(npay=5)), ("Goat Funded Futures | Static", "5 payouts", dict(npay=5)), ("Goat Funded Futures | GOAT Daily", "list price", dict(price=[148, 198, 318, 458])),
       ("Goat Funded Futures | Static", "list price", dict(price=[98, 150, 350])), ("Alpha Futures | Static", "list price", dict(price=[70, 110, 190])), ("Alpha Futures | Daily", "list price", dict(price=329)),
       ("Earn2Trade | Gauntlet Mini", "list price", dict(price=170)), ("TradersLaunch | Premium", "list price", dict(price=[159, 299, 599])), ("TradersLaunch | Rapid", "no best-day rule", dict(cons=None)),
       ("TradersLaunch | Premium", "5 payouts", dict(npay=5)), ("TradersLaunch | Premium, 60% split", "5 payouts", dict(npay=5)), ("Legends | Elite 40%", "list price", dict(price=[120, 200, 270])),
       ("Goat Funded Futures | end of day", "list price", dict(price=[138, 264, 370])), ("Goat Funded Futures | Flex, daily limit", "list price", dict(price=[158, 298, 438])),
       ("DayTraders | static", "list price x 10", dict(price=[400, 500, 750, 900])), ("Take Profit Trader | end of day", "list price", dict(monthly=[160, 209, 499], act=130)),
       ("BluSky | Launch", "half price (a new customer's first account)", dict(monthly=[29.50, 34.50])), ("BluSky | Launch", "all profit is paid at the call-up", dict(rest=1)),
       ("BluSky | Launch", "caps of accounts bought before Dec 18", dict(caps=[2500, 3000])), ("BluSky | Launch", "no call-up", dict(total=A.NONE)),
       ("BluSky | Propel", "all profit is paid at the call-up", dict(rest=1)), ("BluSky | Orbit", "all profit is paid at the call-up", dict(rest=1)),
       ("Lvlup | Account, monthly", "list price", dict(off=0.0)),
       ("Lvlup | Account, monthly", "the code covers every month", dict(off=0.0, monthly=[70.20, 120.60, 207, 285.60])), ("Lvlup | Account, one-time", "list price", dict(price=[194, 338, 554, 714])),
       ("FTMO Futures | Growth", "list price", dict(off=0.0)), ("FTMO Futures | Growth", "the code covers every month", dict(off=0.0, monthly=[95.20, 169, 229])), ("FTMO Futures | Pro", "list price", dict(off=0.0)), ("FTMO Futures | Pro", "the code covers every month", dict(off=0.0, monthly=[111.20, 199, 269])),
       ("Aqua Futures | Flex 40%", "list price", dict(price=[85, 127, 215, 327])), ("Aqua Futures | Flex 50%", "list price", dict(price=[93, 141, 249, 364])),
       ("Aqua Futures | Bolt", "list price", dict(price=[98, 155, 270, 384])), ("Funded Family One | RAW", "list price", dict(price=149)),
       ("Goat Funded Futures | Flex", "list price", dict(price=[238, 398, 578])),
       ("Legends | Elite 40%", "2 payouts", dict(npay=2)), ("Legends | Elite 50%", "2 payouts", dict(npay=2)), ("Legends | Elite 40%", "35% off", dict(price=[78, 130, 175.50])),
       ("Legends | Elite 50%", "35% off", dict(price=[104, 169, 234])), ("Legends | Elite 50%", "list price", dict(price=[160, 260, 360])),
       ("Legends | Apprentice", "list price", dict(off=0.0)), ("Legends | Apprentice", "the code covers every month", dict(off=0.0, monthly=[41.30, 74.90, 96.60])),
       ("Legends | Apprentice", "renewals 25% off", dict(monthly=[44.25, 80.25, 103.50], off=[2.95, 5.35, 6.90])), ("Legends | Apprentice", "activation before Dec 23", dict(act=[69, 90, 104])),
       ("Legends | Apprentice", "held through news", dict(fflat=0)), ("Legends | Apprentice", "2 payouts", dict(npay=2)),
       ("Top One Futures | Elite Daily", "one-time price of another list", dict(monthly=0.0, off=0.0, price=[97.90, 119.90, 218.90, 301.95])),
       ("Top One Futures | Elite Daily", "list price", dict(off=0.0)), ("Top One Futures | Elite Daily", "the code covers every month", dict(off=0.0, monthly=[80, 98, 179, 247])),
       ("Blueberry | Ascent", "floor stops at +100", dict(lock=100)), ("Blueberry | Accelerated", "floor stops at +100", dict(lock=100)), ("Blueberry | Ascent", "list price", dict(price=[139, 245, 368, 607])),
       ("Blueberry | Ascent", "5 payouts", dict(npay=5)),
       ("Funded Family One | Velocity", "floor stops at the start", dict(lock=0)), ("Funded Family One | RAW", "floor stays after a payout", dict(fpaylock="lock")),
       ("Funded Family One | Premier+", "no best-day rule when funded", dict(fcons=0.0)), ("Funded Family One | Premier+", "funded: the floor follows the open profit", dict(fintra=1)),
       ("Funded Family One | Velocity", "price of the first five", dict(off=[161.10, 238.50, 427.50, 607.50])),
       ("Funded Family One | Prime", "price of the first five", dict(off=[98.45, 153.45])), ("Funded Family One | Premier+", "price of the first five", dict(off=[87.45, 136.95])),
       ("Funded Family One | Velocity", "the code covers every month", dict(off=0.0, monthly=[35.80, 53, 95, 135])), ("Funded Family One | Prime", "the code covers every month", dict(off=0.0, monthly=[116.35, 181.35])),
       ("Funded Family One | Premier+", "the code covers every month", dict(off=0.0, monthly=[103.35, 161.85])),
       ("Funded Family One | RAW", "5 payouts", dict(npay=5)),
       ("FundedHero | ONE, 1 step", "no payout limit, no fee", dict(npay=A.NONE, split=(0.8, 0.85, 0.9))), ("FundedHero | ZERO, 1 step", "no payout limit, no fee", dict(npay=A.NONE, split=(0.8, 0.85, 0.9))),
       ("FundedHero | ONE, 2 steps", "no payout limit, no fee", dict(npay=A.NONE, split=(0.85, 0.9, 0.95))), ("FundedHero | ZERO, 2 steps", "no payout limit, no fee", dict(npay=A.NONE, split=(0.85, 0.9, 0.95))),
       ("FundedHero | X", "no payout limit, no fee", dict(npay=A.NONE, split=0.9)), ("FundedHero | ZERO, 2 steps", "list price", dict(price=[198, 230, 282, 387, 450])),
       ("FundedHero | ONE, 2 steps", "list price", dict(price=[93, 135, 177, 282, 345])), ("FundedHero | X", "list price", dict(price=[221, 388, 743, 1110])),
       ("FunderPro | Beginner", "5 payouts", dict(npay=5)), ("FunderPro | Mid-Level", "5 payouts", dict(npay=5)), ("FunderPro | Professional", "5 payouts", dict(npay=5)),
       ("FunderPro | Mid-Level", "50% of all profit", dict(cbase=1)), ("FunderPro | Beginner", "held through news", dict(fflat=0)),
       ("Futureify | Flex", "floor stops at the start", dict(lock=0)), ("Futureify | Flex", "list price", dict(price=[179, 299, 449])), ("Futureify | Flex", "5 payouts", dict(npay=5)),
       ("FuturesElite | Elite", "no daily limit, 50%", dict(dll=None, fdll=None, cons=0.5, mind=2)), ("FuturesElite | Elite", "list price", dict(price=[99, 160, 306, 368])),
       ("FuturesElite | Prime", "40% of the profit", dict(cbase=0)), ("FuturesElite | Prime", "no payout limit", dict(npay=A.NONE)), ("FuturesElite | Nitro", "no payout limit", dict(npay=A.NONE)),
       ("Lvlup | Starter", "floor stops at the start", dict(lock=0)), ("Lvlup | Starter", "list price", dict(price=[129, 194, 259, 324])), ("Lvlup | Account, monthly", "5 payouts", dict(npay=5)),
       ("OneUp | 10 days", "end of day", dict(intra=0, fintra=0)), ("OneUp | 10 days", "nothing more on passing", dict(act=0.0)), ("OneUp | Pro, 5 days", "end of day", dict(intra=0, fintra=0)),
       ("Papaya | One", "held through news", dict(eflat=0, fflat=0)), ("Papaya | Signature", "held through news", dict(eflat=0, fflat=0)), ("Papaya | One", "floor stops at the start", dict(lock=0)),
       ("Papaya | Signature", "floor stops at the start", dict(lock=0)), ("Papaya | One", "list price", dict(off=0.0)), ("Papaya | One", "the code covers every month", dict(off=0.0, monthly=[101.64, 121.44, 227.04, 253.44])),
       ("Papaya | Signature", "list price", dict(off=0.0)), ("Papaya | Signature", "the code covers every month", dict(off=0.0, monthly=[77.40, 89.40, 185.40, 209.40])),
       ("Phoenix | Classic", "floor stops at +100", dict(lock=100)), ("Phoenix | Classic", "list price", dict(price=[89, 128, 269])), ("PropEd | Standard", "floor stops at +100", dict(lock=100)),
       ("Rev One | Flex", "90% to you", dict(split=0.9)), ("Rev One | Flex", "floor stops at +100", dict(lock=100)), ("Rev One | Flex", "90% to you, floor stops at +100", dict(split=0.9, lock=100)),
       ("Shark | FLASH", "5 payouts", dict(npay=5)), ("Shark | FLASH, daily limit", "5 payouts", dict(npay=5)), ("Shark | PACE 3 days", "5 payouts", dict(npay=5)),
       ("Shark | PACE 3 days, daily limit", "5 payouts", dict(npay=5)), ("Shark | PACE 2 days", "5 payouts", dict(npay=5)), ("Shark | PACE 2 days, daily limit", "5 payouts", dict(npay=5)),
       ("Shark | LITE", "activation of another table", dict(act=[67, 92, 127, 177])), ("Shark | LITE", "5 payouts", dict(npay=5)),
       ("Shark | LITE", "without the lucky-shot rule", dict(share=None, ftcap=A.NONE)), ("Shark | FLASH", "without the lucky-shot rule", dict(share=None, ftcap=A.NONE)),
       ("Shark | FLASH, daily limit", "without the lucky-shot rule", dict(share=None, ftcap=A.NONE)), ("Shark | PACE 3 days", "without the lucky-shot rule", dict(ftcap=A.NONE, fcons=0.0)),
       ("Shark | PACE 3 days, daily limit", "without the lucky-shot rule", dict(ftcap=A.NONE, fcons=0.0)), ("Shark | PACE 2 days", "without the lucky-shot rule", dict(ftcap=A.NONE, fcons=0.0)),
       ("Shark | PACE 2 days, daily limit", "without the lucky-shot rule", dict(ftcap=A.NONE, fcons=0.0)),
       ("TX3 | Core", "3 days of $150", dict(qd=150)), ("TX3 | Core", "list price", dict(price=[214, 354, 514])), ("TX3 | Core", "5 payouts", dict(npay=5)),
       ("TX3 | Core", "no daily limit in the evaluation", dict(dll=None)), ("TX3 | Core", "without the overnight trade", dict(noon=1)), ("TX3 | Prestige", "5 days of $150", dict(qd=150)),
       ("TX3 | Prestige", "list price", dict(price=[254, 434, 594])), ("TX3 | Prestige", "activation $149", dict(act=149)), ("TX3 | Prestige", "5 payouts", dict(npay=5)),
       ("UProfit | Day Soft", "list price", dict(off=0.0)), ("UProfit | Day Soft", "the code covers every month", dict(off=0.0, monthly=[78, 116])), ("Winbance | Flex", "no activation, no best-day rule", dict(act=0.0, fcons=0.0)), ("Winbance | Flex", "list price", dict(price=143)))

# ---- may someone living in the United States trade there (the firms' own pages, Dec 19-23 2026)
US = {k: "yes" for k in ("Topstep", "Apex", "Tradeify", "Lucid", "MyFundedFutures", "Take Profit Trader", "Bulenox", "Earn2Trade", "Alpha Futures", "TradeDay", "Phidias", "Top One Futures", "Aqua Futures",
                         "DayTraders", "Papaya", "Futureify", "E8 Futures", "FTMO Futures", "Funded Family One", "TradersLaunch", "Phoenix", "TX3", "Blue Guardian", "Winbance", "Shark", "FuturesElite", "BluSky",
                         "Blueberry", "FunderPro", "Rev One", "Lvlup", "PropEd", "The Trading Pit", "Legends", "Boxcar")}
US.update({k: "not refused" for k in ("Goat Funded Futures", "FundedNext", "UProfit", "OneUp", "Funded Futures Network", "IQ Capital")})      # the US is not on the list of refused countries
US.update({k: "?" for k in ("Elite Trader Funding", "Savius", "FundedHero")})                                         # not stated


def alternatives():
    """{name: (type it belongs to, what, arguments)}"""
    out = {}
    for plan, what, ch in ALT:
        own = [n for n in TYPES if n.rsplit(" | ", 1)[0] == plan]
        assert own, plan
        for i, n in enumerate(own):
            out[f"{n} | {what}"] = (n, what, dict(TYPES[n], **{a: b[i] if isinstance(b, list) else b for a, b in ch.items()}))
    for n, k in TYPES.items():                                  # every account whose firm states no limit to its payouts, with five of them
        if min(k.get(x, A.NONE) for x in ("npay", "life", "total")) >= A.NONE and k.get("mode") != 9:
            out.setdefault(f"{n} | 5 payouts", (n, "5 payouts", dict(k, npay=5)))
    return out


if __name__ == "__main__":
    firms = sorted({v["firm"] for v in INFO.values()})
    print(f"{len(firms)} firms, {len({(v['firm'], v['plan']) for v in INFO.values()})} plans, {len(TYPES)} account types; {len(alternatives())} other readings")
    for n, k in TYPES.items():
        make(k)
    print(", ".join(firms))
    assert set(US) == set(firms), set(US) ^ set(firms)
