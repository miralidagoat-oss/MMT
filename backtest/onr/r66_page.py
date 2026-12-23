#!/usr/bin/env python3
"""Round 66: one page with the new plan, its months, the firms that can be trusted and the months at all 44 firms, from the saved result files (no result is typed by hand).

usage: python3 -I r66_page.py results_mnq_dec2/results_r66     -> plan_and_firms.html in that folder"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r65_firms as F  # noqa: E402
import r65_page as P5  # noqa: E402  (links and warnings of the firms; it reads its folder from sys.argv too)
import r66_run  # noqa: E402, F401  (puts this round's corrected rules and prices into r65_firms)
import r66_trust as W  # noqa: E402

D = sys.argv[1]
FULL, QUARTER, HALF = "the full edge", "a quarter of the edge gone", "half of the edge gone"
NEW, NOW = "the new plan", "the plan as it is"
STEP = ("first funded account", "first payout", "own money back", "$1,000", "$5,000", "$10,000", "$30,000", "$50,000", "$100,000")


def read(name):
    return list(csv.DictReader(open(os.path.join(D, name))))


def cell(r, step):
    """[share in %, average month, typical month or None]"""
    a, b, c = (r[f"{step}: {w}"] for w in ("share", "average month", "typical month"))
    n = lambda x: None if x in ("", "nan") else round(float(x), 1)                                                        # noqa: E731
    return [round(100 * float(a)), n(b), n(c)]


def money(x):
    return ("−" if x < 0 else "") + f"${abs(round(x)):,}"


def size(n):
    p = n.split(" | ")
    return p[1] if p[1].endswith(" " + p[2]) else " ".join(p[1:])


def firms():
    M, out = {(r["firm"], r["pick"], r["part"]): r for r in read("months.csv")}, []
    weak = {r["firm"]: r for r in read("weaker.csv") if (r["pick"], r["part"], r["edge"]) == ("safest", "confirmation", QUARTER)}
    for g in W.FACTS:
        a, b, h = M[g, "safest", "confirmation"], M[g, "safest", "design"], M[g, "highest average", "confirmation"]
        since, year, place, paid, bad, score, n, hidden, us, way, note = W.FACTS[g]
        out.append(dict(g=g, u=P5.LINK[g], t=W.group(g), yes=sum(W.answers(g)), acc=size(a["start"]), price=P5.price(F.TYPES[a["start"]]), avg=round(float(a["average"])), mo=round(float(a["average"]) / 36), typ=round(float(a["typical"])),
                        loss=round(100 * float(a["loses"]), 1), old=[round(float(b["average"])), round(100 * float(b["loses"]), 1)],
                        weak=[round(float(weak[g]["average"])), round(100 * float(weak[g]["loses"]), 1)] if g in weak else None, m=[cell(a, s) for s in STEP],
                        hi=[size(h["start"]), round(float(h["average"])), round(100 * float(h["loses"]), 1)] if h["start"] != a["start"] else None,
                        since=since, paid=max((x or 0) for x in paid) or None, bad=bad, score="hidden" if hidden else score, n=n, note=note))
    return out


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>New plan and firm months</title>
<style>
@CSS@
.road{margin:14px 0 0;display:grid;gap:12px}
.road div{display:grid;grid-template-columns:minmax(0,15em) minmax(0,1fr);gap:4px 18px;align-items:center}
.road p{margin:0;line-height:1.3}.road p small{display:block;color:var(--soft)}
.lane{position:relative;height:30px;background:var(--tint);border-radius:0 4px 4px 0}
.lane i{position:absolute;inset:0 auto 0 0;background:var(--mark);opacity:.9;border-radius:0 4px 4px 0}
.lane.k i{background:var(--key)}
.lane span{position:absolute;top:4px;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}
.big b{font-variant-numeric:tabular-nums}
.yes{font-weight:650}.no{color:var(--soft)}
td.y{text-align:center}th.y{text-align:center}
.tag{display:inline-block;font-size:13px;padding:1px 8px;border-radius:99px;border:1px solid var(--line)}
.tag.trusted{background:var(--key);color:#101418;border-color:var(--key)}
table.w7{table-layout:auto}
@media(max-width:860px){.road div{grid-template-columns:minmax(0,1fr)}td.y{text-align:start}}
</style></head><body><main>
<h1>Lucid first, Topstep second</h1>
<p class="soft">The ONR Book at the prop firms you can trust, and the month of every step. December 23, 2026.</p>
<div class="facts">
<div class="key"><b>@AVG@</b>after three years on average with the new plan, after 30% tax and your own money subtracted. The plan so far: @AVG0@.</div>
<div><b>@TYP@</b>in the middle run: half do better, half do worse. The plan so far: @TYP0@.</div>
<div><b>@LOSS@%</b>of the three-year runs end with a loss, @WORST@ at most. The plan so far: @LOSS0@%.</div>
</div>
<h2>When each step comes, on average</h2>
<p class="soft">Month 0 is now. The bar ends at the average month of the runs that get there; the number behind it says how many of 100 get there within three years. Dec 2019 to Nov 2026, the full edge.</p>
<div class="road" id="road"></div>
<p class="soft" style="margin-top:14px"><small>If a quarter of the edge is gone: first payout month @Q1@ (@Q1S@ of 100), $10,000 month @Q2@ (@Q2S@ of 100), $100,000 month @Q3@ (@Q3S@ of 100), and @QL@% end with a loss.</small></p>
<h2>What an average month makes</h2>
<p class="soft">With the new plan, after 30% tax and all evaluations paid. The middle run in brackets.</p>
<table class="w7"><thead><tr><th>Edge</th><th class="n">Year 1</th><th class="n">Year 2</th><th class="n">Year 3</th></tr></thead><tbody>
@MONTHS@
</tbody></table>
<h2>The plan, step by step</h2>
<table class="w7"><thead><tr><th>Step</th><th>What to buy</th><th>When</th></tr></thead><tbody id="steps"></tbody></table>
<p class="soft" style="margin-top:12px"><small>Once five Topstep accounts are open, up to ten may be open at each firm: five funded ones and five evaluations. New are steps 4 and 6: Topstep's static 100K and 150K instead of its monthly 50K and 150K. They cost one payment instead of one every month, their loss limit never follows your profit, and the opening-range trade stays off for good. Nothing changes until step 4. Step 7 is new too, and optional: with a quarter of the edge gone it makes the middle run worse (@Q7@ instead of @Q6@). So take it only if the strategy still does what it should by then.</small></p>
<h2>The firms you can trust</h2>
<p class="soft">Five questions, answered from the web on December 23. Trusted means: it pays at least $5 million a month by an outside count, it has at most 3 payout complaints per 1,000 payouts, and at least four of the five answers are yes. The last two columns: your $1,000 at that firm alone for three years, Dec 2022 to Nov 2026; "weaker" is with a quarter of the edge gone.</p>
<table><colgroup><col style="width:21%"><col style="width:10%"><col style="width:12%"><col style="width:13%"><col style="width:10%"><col style="width:7%"><col style="width:14%"><col style="width:13%"></colgroup><thead><tr><th>Firm</th><th class="n">Since</th><th class="n">Paid out a month</th><th class="n">Complaints per 1,000 payouts</th><th class="n">Trustpilot</th><th class="n">Yes</th><th class="n">$1,000 there alone</th><th class="n">Ends with a loss</th></tr></thead><tbody id="trust"></tbody></table>
<h2>All 44 firms, month by month</h2>
<p class="soft">Your $1,000 at that firm alone, nothing funded at the start, with the firm's safest account for this strategy. From "First funded" on every column is the average month of the runs that get there; in brackets how many of 100 do. Dec 2022 to Nov 2026.</p>
<div class="sort" role="group" aria-label="Sort the table"><button data-s="trust">Most trusted</button><button data-s="loss">Fewest losses</button><button data-s="avg">Best average</button><button data-s="pay">Most often paid</button></div>
<table><colgroup><col class="f"><col span="9"></colgroup><thead><tr><th>Firm and account</th><th class="n">Three years, average</th><th class="n">A month, on average</th><th class="n">Ends with a loss</th><th class="n">First funded</th><th class="n">First payout</th><th class="n">Own money back</th><th class="n">$10,000</th><th class="n">$30,000</th><th class="n">$100,000</th></tr></thead><tbody id="rows"></tbody></table>
<h2>What can go wrong</h2>
<ul>
@WRONG@
</ul>
</main>
<script>{
const D=@DATA@,ROAD=@ROAD@,STEPS=@STEPS@;
const $=s=>document.querySelector(s),usd=x=>(x<0?"\u2212":"")+"$"+Math.abs(x).toLocaleString("en-US");
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const link=d=>{const a=el("a","",d.g);a.href=d.u;const b=el("b");b.append(a);return b};
const put=(B,L,cells,me)=>{const tr=el("tr",me?"me":"");cells.forEach((x,j)=>x.dataset.l=L[j]);tr.append(...cells);B.append(tr)};
for(const r of ROAD){const w=el("div"),p=el("p","",r.n),l=el("div","lane"+(r.k?" k":"")),i=el("i"),s=el("span");if(r.s)p.append(el("small","",r.s));i.style.width=(100*r.m/36)+"%";
s.textContent="month "+r.m.toFixed(1)+", "+r.p+" of 100";const right=r.m>20;if(right){s.style.right=(100-100*r.m/36)+"%";s.style.paddingRight="8px";s.style.color=r.k?"#101418":"var(--bg)"}else{s.style.left=(100*r.m/36)+"%";s.style.paddingLeft="8px"}
l.append(i,s);w.append(p,l);$("#road").append(w)}
for(const s of STEPS)put($("#steps"),["Step","What to buy","When"],[el("td","",s[0]),el("td","",s[1]),el("td","",s[2])],0);
const LT=["Firm","Since","Paid out a month","Complaints per 1,000 payouts","Trustpilot","Yes","$1,000 there alone","Ends with a loss"];
for(const d of D.filter(d=>d.t=="trusted").sort((a,b)=>b.avg-a.avg)){const f=el("td");f.append(link(d),el("small","soft",d.acc+", "+d.price));const c=[f,el("td","n",d.since),el("td","n","$"+d.paid+" million"),el("td","n",d.bad.toFixed(2)),el("td","n",d.score.toFixed(1)),el("td","n",d.yes+" of 5"),el("td","n",usd(d.avg)),el("td","n",d.loss.toFixed(1)+"%")];
c[4].append(el("small","soft","from "+d.n.toLocaleString("en-US")));[["2019-22: ",d.old],["weaker: ",d.weak]].forEach(([w,x])=>{c[6].append(el("small","soft",w+usd(x[0])));c[7].append(el("small","soft",w+x[1].toFixed(1)+"%"))});put($("#trust"),LT,c,d.g=="Lucid");
const n=el("tr","note"),t=el("td","soft",d.note);t.colSpan=8;n.append(t);$("#trust").append(n)}
const L=["Firm and account","Three years, average","A month, on average","Ends with a loss","First funded","First payout","Own money back","$10,000","$30,000","$100,000"],K={trusted:0,second:1,other:2},IX=[0,1,2,5,6,8];
const by={trust:(a,b)=>K[a.t]-K[b.t]||b.yes-a.yes||(a.bad??99)-(b.bad??99)||a.loss-b.loss,loss:(a,b)=>a.loss-b.loss,avg:(a,b)=>b.avg-a.avg,pay:(a,b)=>b.m[1][0]-a.m[1][0]};
const show=k=>{const B=$("#rows");B.textContent="";[...D].sort(by[k]).forEach(d=>{const f=el("td");f.append(link(d)," ");if(d.t!="other")f.append(el("span","tag "+d.t,d.t=="trusted"?"trusted":"second group"));f.append(el("small","soft",d.acc+", "+d.price));if(d.note&&d.t!="trusted")f.append(el("small","soft",d.note));
const c=[f,el("td","n",usd(d.avg)),el("td","n",usd(d.mo)),el("td","n",d.loss.toFixed(1)+"%"),...IX.map(i=>{const [p,m]=d.m[i],t=el("td","n",m==null||p<1?"never":m.toFixed(1));if(m!=null&&p>=1)t.append(el("small","soft","("+p+")"));return t})];put(B,L,c,d.g=="Lucid")});
document.querySelectorAll(".sort button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.s==k))};
document.querySelectorAll(".sort button").forEach(b=>b.onclick=()=>show(b.dataset.s));show("trust");
}</script></body></html>
"""


if __name__ == "__main__":
    css = P5.PAGE.split("<style>")[1].split("</style>")[0].strip()
    R = {(r["plan"], r["histories"], r["edge"]): r for r in read("road.csv")}
    new, now, q = R[NEW, "all", FULL], R[NOW, "all", FULL], R[NEW, "all", QUARTER]
    X = {(r["setup"], r["part"], r["edge"]): r for r in read("extra.csv")}
    G = {(r["plan"], r["who"], r["when"], r["part"], r["edge"]): r for r in read("gone.csv")}
    choice = json.load(open(os.path.join(D, "topstep_choice.json")))["choice"]
    passes = json.load(open(os.path.join(D, "third_passes.json")))
    assert passes["choice"][0] == "Tradeify | Select 300K" and passes["choice"][2] == 30000
    assert choice == "static 25K, then static 100K, static 150K" and W.TRUSTED == ("Topstep", "Lucid", "Tradeify", "MyFundedFutures"), "the words of the page must change"
    pct = lambda r: 100 * float(r["loses"])                                                                               # noqa: E731
    price = lambda n: P5.price(F.TYPES[n])                                                                                # noqa: E731
    road = []
    for name, col, sub, key in (("First payout", "first payout", "from here on payouts buy the evaluations", 0), ("Topstep static 25K", "Topstep joins", "five Lucid accounts are open", 0), ("Lucid 50K", "Lucid 50K", "five Topstep accounts are open, $3,000 spare", 0),
                                ("Topstep static 100K", "Topstep's middle account", "five Lucid 50K are open, $3,000 spare", 0), ("Lucid 150K", "Lucid 150K", "five Topstep 100K are open, $5,400 spare", 0),
                                ("Topstep static 150K", "Topstep's top account", "five Lucid 150K are open, $5,400 spare", 0),
                                ("$1,000 made", "$1,000", "", 1), ("$5,000 made", "$5,000", "", 1), ("$10,000 made", "$10,000", "", 1), ("$30,000 made", "$30,000", "", 1), ("$50,000 made", "$50,000", "", 1), ("$100,000 made", "$100,000", "", 1)):
        p, m, _ = cell(new, col)
        road.append(dict(n=name, s=sub, m=m, p=p, k=key))
    steps = [("1. Now", f"Lucid Flex 25K, {price('Lucid | Flex | 25K')}", "One every 7 trading days from your own money, at most 19 ($1,000) and at most five open at once. After the first payout: from your payouts, whenever the business has $90 or more after 30% is set aside for tax."),
             ("2. Topstep joins", f"Topstep static 25K, {price('Topstep | static (Labs) | 25K')}", "When five Lucid accounts are open. Evaluations count as open."),
             ("3. Bigger at Lucid", f"Lucid Flex 50K, {price('Lucid | Flex | 50K')}", "When five Topstep accounts are open and $3,000 is spare."),
             ("4. Bigger at Topstep", f"Topstep static 100K, {price('Topstep | static (Labs) | 100K')}. New.", "When five Lucid 50K accounts are open and $3,000 is spare."),
             ("5. Biggest at Lucid", f"Lucid Flex 150K, {price('Lucid | Flex | 150K')}", "When five Topstep 100K accounts are open and $5,400 is spare."),
             ("6. Biggest at Topstep", f"Topstep static 150K, {price('Topstep | static (Labs) | 150K')}. New.", "When five Lucid 150K accounts are open and $5,400 is spare."),
             ("7. Later, if you want", f"Tradeify Select 300K, {price('Tradeify | Select 300K | 300K')}, three at most. New.",
              "Not before month 14, and only with $30,000 spare. Ask its support first, in writing: is a trade from 6:10 PM to 9:30 AM New York time allowed, and a bot that also trades at other firms? "
              f"It takes the average to {money(float(R[NEW + ' and Tradeify, careful', 'all', FULL]['average']))} if Tradeify closes your accounts after ten payouts, which it may do.")]
    cash = lambda r, y: f'<td class="n" data-l="Year {y}">{money(float(r[f"a month in year {y}: average"]))} <small class="soft">({money(float(r[f"a month in year {y}: typical"]))})</small></td>'      # noqa: E731
    per_month = "\n".join(f'<tr><td data-l="Edge">{w}</td>' + "".join(cash(R[NEW, "all", e], y) for y in (1, 2, 3)) + "</tr>" for w, e in (("The full edge", FULL), ("A quarter gone", QUARTER), ("Half gone", HALF)))
    g = lambda who, when: pct(G[NEW, who, when, "confirmation", FULL])                                                    # noqa: E731
    ten = R[NEW, "10% missed", FULL]
    early = X["the new plan, Topstep calls you up after $10,000 paid", "all", FULL]
    dl = [pct(X["your own money buys Topstep's daily-limit 50K, Lucid second, no offer", p, FULL]) for p in ("design", "confirmation")]
    base = [pct(X[NOW, p, FULL]) for p in ("design", "confirmation")]
    wrong = [f"<b>The edge fades.</b> With a quarter of it gone {pct(q):.0f}% of the runs end with a loss, and the middle run makes {money(float(q['typical']))}. With half gone it is {pct(R[NEW, 'all', HALF]):.0f}%, and the middle run loses {money(abs(float(R[NEW, 'all', HALF]['typical'])))}.",
             f"<b>Lucid closes, or bans you.</b> In month 3: {g('Lucid', 'month 3'):.0f}% end with a loss instead of {pct(G[NEW, '', 'never', 'confirmation', FULL]):.0f}%. In month 12: {g('Lucid', 'month 12'):.0f}%, and the average falls to {money(float(G[NEW, 'Lucid', 'month 12', 'confirmation', FULL]['average']))}. Take every payout as soon as it is allowed.",
             f"<b>You miss trades.</b> One in ten missed takes {100 - 100 * float(ten['average']) / float(new['average']):.0f}% off the average.",
             f"<b>Topstep moves you to a live account early.</b> The plan assumes after $40,000 of payouts. After $10,000 the average is {money(float(early['average']))}. Topstep's team decides that by itself.",
             f"<b>A faster start is a trap.</b> Buying Topstep's 50K with the daily limit first made more on 2019-22, and there {dl[0]:.0f}% ended with a loss instead of {base[0]:.0f}%. On 2022-26 it was {dl[1]:.0f}% instead of {base[1]:.0f}%.",
             "<b>These are backtests.</b> Real Nasdaq sessions, each firm's own rules and prices from December 19 to 23, and the assumption that a firm pays by its rules. A trust score is about the past: every firm can change its rules or stop paying."]
    s = PAGE
    for k, x in dict(CSS=css, AVG=money(float(new["average"])), AVG0=money(float(now["average"])), TYP=money(float(new["typical"])), TYP0=money(float(now["typical"])), LOSS=f"{pct(new):.1f}", LOSS0=f"{pct(now):.1f}", WORST="$1,000",
                     Q1=cell(q, "first payout")[1], Q1S=cell(q, "first payout")[0], Q2=cell(q, "$10,000")[1], Q2S=cell(q, "$10,000")[0], Q3=cell(q, "$100,000")[1], Q3S=cell(q, "$100,000")[0], QL=f"{pct(q):.0f}",
                     Q6=money(float(q["typical"])), Q7=money(float(R[NEW + " and Tradeify, careful", "all", QUARTER]["typical"])), MONTHS=per_month, WRONG="\n".join(f"<li>{x}</li>" for x in wrong)).items():
        s = s.replace(f"@{k}@", str(x))
    dump = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")                                            # noqa: E731
    s = s.replace("@DATA@", dump(firms())).replace("@ROAD@", dump(road)).replace("@STEPS@", dump(steps))
    import re
    assert not re.findall(r"@[A-Z0-9]+@", s), re.findall(r"@[A-Z0-9]+@", s)
    open(os.path.join(D, "plan_and_firms.html"), "w").write(s)
    print(len(s), "bytes;", passes["trusted"], passes["choice"])
