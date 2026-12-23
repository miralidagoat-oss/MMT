#!/usr/bin/env python3
"""Round 65: one page with every firm, from the saved result files (no number is typed by hand).

usage: python3 -I r65_page.py results_mnq_dec2/results_r65     -> all_firms.html in that folder"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r65_firms as F  # noqa: E402

D = sys.argv[1]
FULL = "the full edge"
LINK = {
    "FTMO Futures": "https://ftmo.com/en/futures/trading-objectives-and-rules/", "Goat Funded Futures": "https://help.goatfundedfutures.com/plans.html",
    "Funded Family One": "https://fundedfamilyone.com/plans/", "FunderPro": "https://support.funderprofutures.com/en/articles/709492-everything-you-need-to-know-about-the-mid-level-challenge",
    "Topstep": "https://help.topstep.com/en/articles/8284233-topstep-payout-policy", "Shark": "https://help.sharkfutures.com/en/articles/17326690-lite-account", "Lvlup": "https://lvlupfutures.com/rules",
    "Aqua Futures": "https://intercom.help/aquafutures-help-center/en/articles/18597529-flex-daily-loss", "The Trading Pit": "https://support.thetradingpit.com/en/articles/836071-futures-prime-rules",
    "IQ Capital": "https://support.iqcapital.io/en/articles/15005697-performance-reward-core-core-dll", "TX3": "https://www.tx3futures.com/en/tx3-prestige", "Apex": "https://pipback.com/firms/apex-trader-funding",
    "Futureify": "https://futureify.com/faqs/general-rules/account-parameters-overview/", "UProfit": "https://uprofit.com/help/uprofit-soft-payout-policy-52063548100500",
    "Blue Guardian": "https://blueguardian.com/faq/articles/18426760-elite-account-rules", "Lucid": "https://support.lucidtrading.com/en/collections/12931279-rules-and-guidelines", "Boxcar": "https://boxcartrading.com/data",
    "MyFundedFutures": "https://myfundedfutures.com/plans/builder", "Phidias": "https://phidiaspropfirm.com/rules", "Alpha Futures": "https://alpha-futures.com/posts/ops-003-static-plan-2026",
    "OneUp": "https://help.oneuptrader.com/article/387-what-are-the-rules-of-the-evaluation", "Tradeify": "https://tradeify.co/select-plan", "Funded Futures Network": "https://fundedfuturesnetwork.com/faq",
    "FundedNext": "https://helpfutures.fundednext.com/en/articles/18732222-fundednext-futures-flex", "TradeDay": "https://tradeday.com", "FuturesElite": "https://faq.futureselite.com/en/articles/17584185-elite-rules-at-a-glance",
    "Legends": "https://bestprops.com/prop-firms/legends-trading/", "Bulenox": "https://bulenox.com/help-center/master", "DayTraders": "https://daytraders.com/help/articles/17684700-trail-payouts",
    "E8 Futures": "https://helpfutures.e8markets.com/en/articles/11755943-e8-signature", "Top One Futures": "https://www.toponefutures.com/", "BluSky": "https://help.blusky.pro/en/articles/12292284-sim-funded-payout-rewards",
    "Take Profit Trader": "https://takeprofittrader.com/", "Earn2Trade": "https://www.earn2trade.com/non-us/gauntlet-mini", "Rev One": "https://revonetrading.com/rules", "FundedHero": "https://fundedherofutures.com/",
    "TradersLaunch": "https://traderslaunch.com/futures/rules", "Phoenix": "https://phoenixtraderfunding.com/classic-accounts", "Elite Trader Funding": "https://elitetraderfunding.app/help/how-do-payouts-work",
    "Papaya": "https://papayafunding.com/futures", "Blueberry": "https://help.blueberryfutures.com/en/articles/12916577-ascent-account-specs-rules-targets", "PropEd": "https://propedcapital.com/plans",
    "Savius": "https://docs.savius.com/faq/what-are-the-rules-of-the-savius-evaluation", "Winbance": "https://www.winbance.com/"}
CATCH = {
    "Lucid": "Your firm today. Its rule pages forbid nothing about this way of trading; its terms of use could not be read.",
    "Topstep": "Your plan's second firm. It names \"excessive purchases of Trading Combines\" as prohibited.",
    "FTMO Futures": "Futures only since August, no payout record yet. It forbids strategies that rely on \"overnight market exposure\".",
    "Goat Funded Futures": "Many reports of refused payouts. All-in bets on one position and account rolling can count as gambling.",
    "Funded Family One": "Repeated all-or-nothing trades close every account, and your evaluation trade would count as one. No bots.",
    "FunderPro": "Only 12 reviews. One customer says three payouts were refused for trading a single market.",
    "Shark": "Trustpilot shows no rating \"due to a breach of our guidelines\". Several customers report refused payouts.",
    "Lvlup": "Only 13 reviews and no payout record. Forbids \"all-in trading\".",
    "Aqua Futures": "No bots. Forbids all-or-nothing trades and buying many accounts.",
    "The Trading Pit": "30 days to pass. One big day followed by small trades counts as account rolling.",
    "IQ Capital": "May close an account for too much size. Closed after 8 days without a trade.",
    "TX3": "No bots. Buying many evaluations and letting some fail counts as churning. 3.0 of 5 from 4,312 reviews.",
    "Apex": "Only worth it with its discount code. No bots.",
    "Boxcar": "Opened on Sep 28, 2026. About six customers report payouts, one says an earned payout was refused because the firm wanted to move that trader to a live account.",
    "OneUp": "In the first 90 days the balance must be above the start every 15 days.",
    "Alpha Futures": "Sold for a limited time. No bots.",
    "Funded Futures Network": "Payout delays are reported on other sites.",
    "BluSky": "At $10,000 of profit every funded account there closes for a review.",
    "Rev One": "About 1.8 of 5 on Trustpilot. Your share follows a score it does not publish.",
    "FundedHero": "5% fee on payouts, and one may be refused after giving back 35% of the profit.",
    "Legends": "Moves you to a live account after the third payout.",
    "Bulenox": "May move you to a live account after three payouts.",
    "Papaya": "A young firm.",
    "Blueberry": "Payouts take 7 to 14 business days.",
    "Winbance": "Loses money with this strategy. Only its 15K size could be read in full.",
    "Savius": "Every account type there loses money with this strategy.", "PropEd": "Every account type there loses money with this strategy.",
    "Elite Trader Funding": "May move you to a live account after the first payout.",
    "Earn2Trade": "Three payouts an account. No trade copiers.", "E8 Futures": "Four payouts an account. Opens at 18:15 ET.", "Take Profit Trader": "Bots only with limits.",
    "Phoenix": "Four payouts an account. No bots.", "TradersLaunch": "60 days to pass.", "FuturesElite": "Four payouts an account. No bots.", "Tradeify": "Five payouts an account. A bot may be used there only if it is used nowhere else.",
    "Futureify": "The futures arm of FXIFY.", "UProfit": "Six payouts an account, one account at a time. No bots.", "Blue Guardian": "Five payouts an account. No bots.", "Phidias": "Five payouts an account. No bots.",
    "MyFundedFutures": "Five payouts an account.", "FundedNext": "Five payouts an account.", "TradeDay": "Five payouts an account.", "DayTraders": "Its loss limit follows the open profit.",
    "Top One Futures": "Three payouts an account. No bots."}


def read(name):
    return list(csv.DictReader(open(os.path.join(D, name))))


def price(k):
    d = lambda x: f"${x:,.0f}" if abs(x - round(x)) < 1e-9 else f"${x:,.2f}"                                             # noqa: E731
    one, month, off = k.get("price", 0), k.get("monthly", 0), k.get("off", 0)
    s = d(one) if not month else f"{d(month)} a month" if not off else f"{d(month - off)}, then {d(month)} a month"
    return s + (f" + {d(k['act'])} when passed" if k.get("act") else "")


def rows():
    T = {(r["name"], r["part"], r["edge"]): r for r in read("accounts.csv")}
    five = {r["name"]: float(r["per_dollar"]) for r in read("readings.csv") if r["reading"] == "5 payouts"}
    every = [r for r in read("plan_every.csv") if r["part"] == "confirmation" and r["shown"] == "yes"]
    alone = {}                                                                                                           # every firm's two starts, picked on the design half
    for r in read("plan_alone.csv"):
        for w in ("safest", "highest average"):
            if r["part"] == "confirmation" and r["reading"] == "as stated" and w in r["pick"]:
                alone[r["plan"].split(" | ")[0], w] = r
    size = lambda n: n.split(" | ")[1] if n.split(" | ")[1].endswith(" " + n.split(" | ")[2]) else " ".join(n.split(" | ")[1:])      # noqa: E731
    v = lambda n, part="confirmation": float(T[n, part, FULL]["per_dollar"])                                             # noqa: E731
    top = lambda g: max((r for r in every if r["plan"].split(" | ")[0] == g), key=lambda r: float(r["average"]), default=None)        # noqa: E731
    avg, lost = (lambda r: round(float(r["average"]))), (lambda r: round(100 * float(r["loses"]), 1))                    # noqa: E731
    out = []
    for g in dict.fromkeys(F.INFO[n]["firm"] for n in F.TYPES):
        n = max((x for x in F.TYPES if F.INFO[x]["firm"] == g), key=v)
        a, b, t = alone[g, "safest"], alone[g, "highest average"], top(g)
        out.append(dict(g=g, u=LINK[g], acc=size(n), price=price(F.TYPES[n]), ever=round(100 * float(T[n, "confirmation", FULL]["ever_when_money_counts"]), 1), per=round(v(n), 2),
                        old=round(v(n, "design"), 2), five=round(five[n], 2) if n in five else None, alone=avg(a), typ=round(float(a["typical"])), loss=lost(a),
                        acc2=size(a["start"]), hi=[avg(b), lost(b), size(b["start"])] if b["start"] != a["start"] else None, more=round(float(t["more_pct"])) if t else None, pts=float(t["loss_points"]) if t else None, acc3=size(t["start"]) if t else "",
                        bots=F.INFO[n]["bots"], us=F.US[g], c=CATCH[g]))
    return out


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>ONR Book at 44 prop firms</title>
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#101418);--ink:light-dark(#101418,#f2f4f6);--soft:light-dark(#5b6570,#a4aeb8);--line:light-dark(#d9dee3,#2b333b);--dot:light-dark(#8a96a3,#7d8995);--key:#ffd84a;--mark:light-dark(#0b5fff,#7fb0ff);--tint:light-dark(#f4f6f8,#171d23)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,BlinkMacSystemFont,"SF Pro Text",Inter,"Segoe UI",Roboto,sans-serif;overflow-x:clip}
main{max-width:1240px;margin:auto;padding:28px max(5vw,16px,env(safe-area-inset-right,0px)) 56px max(5vw,16px,env(safe-area-inset-left,0px))}
h1{font-size:clamp(30px,5vw,46px);line-height:1.06;letter-spacing:-.02em;margin:0 0 10px;max-width:20ch;text-wrap:balance}
h2{font-size:22px;line-height:1.2;margin:44px 0 6px}
p{margin:0 0 12px;max-width:70ch}.soft{color:var(--soft)}small{font-size:13.5px}
a{color:inherit;text-underline-offset:3px;text-decoration-color:var(--dot)}
figure{margin:22px 0 0}figcaption{font-weight:650;margin-bottom:2px}
#plot{width:100%;height:430px;display:block;overflow:visible}
#plot text{fill:var(--ink);font-size:13px}#plot .ax{fill:var(--soft)}
.facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;margin:26px 0 0;border-block:1px solid var(--line)}
.facts div{padding:18px 20px}.facts div+div{border-inline-start:1px solid var(--line)}
.facts b{display:block;font-size:40px;line-height:1.05;letter-spacing:-.02em;margin-bottom:6px;font-variant-numeric:tabular-nums}
.facts .key{background:var(--key);color:#101418}
.sort{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 10px}
button{font:inherit;font-size:15px;min-height:44px;padding:8px 14px;border:1px solid var(--line);background:none;color:var(--ink);border-radius:8px;cursor:pointer}
button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
button:focus-visible,a:focus-visible{outline:3px solid var(--mark);outline-offset:2px}
table{width:100%;border-collapse:collapse;font-size:14.5px;line-height:1.4;table-layout:fixed}
col.f{width:19%}col.w{width:28%}
th{font-weight:600;color:var(--soft);font-size:13.5px;text-align:start;vertical-align:bottom;padding:8px 10px;border-bottom:2px solid var(--ink)}
td{padding:10px;border-bottom:1px solid var(--line);vertical-align:top}
td.n,th.n{text-align:end;font-variant-numeric:tabular-nums}td small{display:block;line-height:1.35}
td b{font-weight:650}tr.me td{background:var(--tint)}
ul{margin:0;padding-inline-start:20px;max-width:74ch}li{margin:6px 0}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);font-size:13.5px;line-height:1.35;padding:8px 10px;border-radius:6px;max-width:260px;z-index:3}
@media(max-width:860px){.facts{grid-template-columns:1fr}.facts div+div{border-inline-start:0;border-top:1px solid var(--line)}#plot{height:380px}
table,tbody{display:block}colgroup,thead{display:none}tr{display:grid;padding-block:14px;border-bottom:1px solid var(--line)}tr.me{background:var(--tint);margin-inline:-10px;padding-inline:10px}
td,td.n{display:flow-root;border:0;padding:3px 0 3px 162px;text-align:start;background:none!important}
td::before{content:attr(data-l);float:inline-start;width:154px;margin-inline-start:-162px;color:var(--soft);font-size:13.5px}
td:first-child{padding-inline-start:0;font-size:17px}td:first-child::before{content:none}}
</style></head><body><main>
<h1>Only Boxcar beats Lucid, if it pays</h1>
<p class="soft">The ONR Book at 44 futures prop firms, with each firm's own rules and prices. December 23, 2026.</p>
<figure><figcaption>$1,000 at one firm only, for three years</figcaption>
<p class="soft"><small>Every dot is a firm with its safest start, every ring its start with the best average where that is another one. Higher is a better average after tax, further left is a smaller chance of ending with a loss.</small></p>
<svg id="plot" role="img" aria-label="Average result against the chance of a loss for 44 firms; the numbers are in the table below"></svg></figure>
<div class="facts">
<div class="key"><b>1 of @PLANS@</b>plans beats Lucid as your first purchase: Boxcar's Flex 25K. The same rules as Lucid's, but $45 instead of $50.30 and five payouts an account instead of four.</div>
<div><b>@PAYS@%</b>of the three-year runs end with a loss if you start there and it pays (2022-26 and 2019-22). With Lucid first it is @NOW@%.</div>
<div><b>@NO@%</b>end with a loss if Boxcar refuses your first payout. It opened in September and has no audited payout record, so stay with Lucid for now. Waiting is cheap: switch at the end of February instead of today, and it is @WAIT@%.</div>
</div>
<h2>All 44 firms</h2>
<p class="soft">Best on paper is not best for you: the first five earn the most per dollar of fees in the backtest, but most of them have rules or a record that speak against them. Read the last column.</p>
<div class="sort" role="group" aria-label="Sort the table"><button data-s="per">Most per $1 of fees</button><button data-s="alone">Best average alone</button><button data-s="loss">Fewest losses</button></div>
<table><colgroup><col class="f"><col span="6"><col class="w"></colgroup><thead><tr><th>Firm and its best account</th><th class="n">It ever pays you</th><th class="n">Made per $1 of fees</th><th class="n">With 5 payouts at most</th><th class="n">$1,000 there alone, average</th><th class="n">Ends with a loss</th><th class="n">As a third firm later</th><th>Watch out</th></tr></thead><tbody id="rows"></tbody></table>
<h2>What the columns mean</h2>
<ul>
<li><b>It ever pays you:</b> the chance that one bought evaluation brings at least one payout.</li>
<li><b>Made per $1 of fees:</b> what is left after the fees, for each dollar of fees. Firms that state no payout limit look very good here, because a few accounts live for years. The next column stops every account after five payouts.</li>
<li><b>$1,000 there alone:</b> your $1,000 buys evaluations at that firm only, payouts pay for more, 36 months, after 30% tax. The first account is the firm's safest start: of those that lose about as rarely as Lucid the one with the best average, else the one that loses most rarely. The small print is its start with the best average. Both were picked on 2019-22 and show what they did in 2022-26, so the second one can turn out safer (@FLIP@).</li>
<li><b>As a third firm later:</b> what the firm changes when it joins your plan (Lucid, then Topstep) once $15,000 is there, about month 14. In brackets the change in the chance of a loss, in points. Of the @THIRDS@ best candidates none passed my test. In a later, weaker test of all plans @LEADS@ did; treat them as leads.</li>
</ul>
<h2>What these numbers cannot tell you</h2>
<ul>
<li>They are backtests on real Nasdaq sessions (these are from Dec 2022 to Nov 2026). With a quarter of the edge gone every firm does clearly worse.</li>
<li>They assume that a firm pays by its rules. Many firms forbid buying one evaluation after another or betting big on one trade, and decide that when you ask for a payout.</li>
<li>Prices and discount codes were read on December 22 and 23, 2026, and change often.</li>
<li>The same eleven firms earn the most per $1 of fees in 2019-22 and in 2022-26, but in another order, and it depends on how many payouts a firm really allows. Don't read much into one place more or less.</li>
</ul>
</main><div id="tip" hidden></div>
<script>{
const D=@DATA@;
const $=s=>document.querySelector(s),usd=x=>(x<0?"\u2212":"")+"$"+Math.abs(x).toLocaleString("en-US"),two=x=>(x<0?"\u2212":"")+"$"+Math.abs(x).toFixed(2);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const L=["Firm","It ever pays you","Made per $1 of fees","With 5 payouts at most","$1,000 there alone","Ends with a loss","As a third firm later","Watch out"];
const show=k=>{const r=[...D].sort((a,b)=>k=="loss"?a.loss-b.loss:b[k]-a[k]),B=$("#rows");B.textContent="";
r.forEach((d,i)=>{const tr=el("tr",d.g=="Lucid"?"me":""),f=el("td"),a=el("a","",d.g);a.href=d.u;const b=el("b");b.append(a);f.append((i+1)+". ",b,el("small","soft",d.acc+", "+d.price));
const c=[f,el("td","n",d.ever.toFixed(1)+"%"),el("td","n",two(d.per)),el("td","n",d.five==null?"own limit":two(d.five)),el("td","n",usd(d.alone)),el("td","n",d.loss.toFixed(1)+"%"),
el("td","n",d.more==null?(d.g=="Lucid"||d.g=="Topstep"?"in your plan":"not tested"):(d.more<0?"\u2212":"+")+Math.abs(d.more)+"% ("+(d.pts<0?"\u2212":"+")+Math.abs(d.pts).toFixed(1)+")"),el("td","",d.c)];
c[4].append(el("small","soft",d.acc2));
if(d.hi){c[4].append(el("small","soft","or "+usd(d.hi[0])+" with "+d.hi[2]));c[5].append(el("small","soft","or "+d.hi[1].toFixed(1)+"%"))}
if(d.acc3&&d.acc3!=d.acc){c[6].append(el("small","soft",d.acc3))}
c.forEach((x,j)=>x.dataset.l=L[j]);tr.append(...c);B.append(tr)});
document.querySelectorAll(".sort button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.s==k))};
document.querySelectorAll(".sort button").forEach(b=>b.onclick=()=>show(b.dataset.s));show("per");
const S=$("#plot"),tip=$("#tip"),NS="http://www.w3.org/2000/svg",mk=(t,a,x)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(x!=null)e.textContent=x;S.append(e);return e};
const NAMES=["Lucid","Goat Funded Futures","Topstep","Boxcar","FTMO Futures","TX3","Tradeify","Funded Family One","Shark","Lvlup","FunderPro","Aqua Futures","The Trading Pit","IQ Capital","Funded Futures Network","Alpha Futures","Apex","OneUp","FundedNext","Blue Guardian","FuturesElite","Take Profit Trader"],SHORT={"Goat Funded Futures":"Goat","FTMO Futures":"FTMO","Aqua Futures":"Aqua","Alpha Futures":"Alpha"};
const draw=()=>{const w=S.clientWidth,h=S.clientHeight;if(!w)return;S.textContent="";S.setAttribute("viewBox",`0 0 ${w} ${h}`);const l=46,r=14,t=16,b=46,X=v=>l+(w-l-r)*v/100,top=Math.max(...D.map(d=>Math.max(d.alone,d.hi?d.hi[0]:0))),Y=v=>t+(h-t-b)*(1-(v+4000)/(top+8000));
for(let v=0;v<=top;v+=20000){mk("line",{x1:l,x2:w-r,y1:Y(v),y2:Y(v),stroke:"var(--line)"});mk("text",{x:l-8,y:Y(v)+4,"text-anchor":"end",class:"ax"},v?"$"+v/1000+"k":"$0")}
for(const v of [0,20,40,60,80,100])mk("text",{x:X(v),y:h-b+22,"text-anchor":v==100?"end":"middle",class:"ax"},v+"%");
mk("text",{x:w-r,y:h-4,"text-anchor":"end",class:"ax"},"chance that it ends with a loss");
const P=D.map(d=>({d,x:X(d.loss),y:Y(d.alone),me:d.g=="Lucid",say:d.acc2+": "+usd(d.alone)+" on average, "+d.loss.toFixed(1)+"% end with a loss"})).sort((a,b)=>a.me-b.me),
O=D.filter(d=>d.hi).map(d=>({d,x:X(d.hi[1]),y:Y(d.hi[0]),say:d.hi[2]+": "+usd(d.hi[0])+" on average, "+d.hi[1].toFixed(1)+"% end with a loss"})),taken=[...P,...O].map(p=>{const q=p.me?11:7;return[p.x-q,p.y-q,p.x+q,p.y+q]});
for(const p of O)mk("circle",{cx:p.x,cy:p.y,r:4.5,fill:"var(--bg)",stroke:"var(--dot)","stroke-width":2});
for(const p of P)mk("circle",{cx:p.x,cy:p.y,r:p.me?9:5.5,fill:p.me?"var(--key)":"var(--dot)",stroke:p.me?"var(--ink)":"var(--bg)","stroke-width":2});
for(const [p,g] of [...NAMES.map(g=>[P.find(p=>p.d.g==g),g]),...O.filter(p=>p.d.hi[1]<p.d.loss||p.d.hi[0]>1e5).map(p=>[p,p.d.g])]){const T=mk("text",{x:0,y:0},SHORT[g]||g);if(p.me)T.setAttribute("font-weight",700);const n=T.getComputedTextLength(),q=p.me?14:10;
const at=[[p.x+q,p.y+4],[p.x-q-n,p.y+4],[p.x-n/2,p.y-q-2],[p.x-n/2,p.y+q+11],[p.x+q-3,p.y-q+1],[p.x+q-3,p.y+q+8],[p.x-q+3-n,p.y-q+1],[p.x-q+3-n,p.y+q+8]].find(([a,c])=>{const z=[a-3,c-12,a+n+3,c+4];return z[0]>l&&z[2]<w&&z[1]>0&&z[3]<h-b+4&&!taken.some(k=>k[0]<z[2]&&k[2]>z[0]&&k[1]<z[3]&&k[3]>z[1]&&!(k[0]==p.x-(p.me?11:7)&&k[1]==p.y-(p.me?11:7)))});
if(!at){T.remove();continue}T.setAttribute("x",at[0]);T.setAttribute("y",at[1]);taken.push([at[0]-3,at[1]-12,at[0]+n+3,at[1]+4])}
for(const {d,x,y,say} of [...P,...O]){const z=mk("circle",{cx:x,cy:y,r:13,fill:"transparent"});
const on=()=>{tip.hidden=false;tip.textContent=d.g+" "+say;const c=z.getBoundingClientRect();tip.style.left=Math.max(8,Math.min(innerWidth-tip.offsetWidth-8,c.x+18))+"px";tip.style.top=Math.max(8,c.y-tip.offsetHeight-6)+"px"};
z.addEventListener("pointerenter",on);z.addEventListener("click",on);z.addEventListener("pointerleave",()=>tip.hidden=true)}};
const ro=new ResizeObserver(draw);ro.observe(S);addEventListener("scroll",()=>tip.hidden=true,{passive:true});
}</script></body></html>
"""

def passed(name):
    """the plans that are better by the rule in everything that counts, on both halves"""
    ok = {}
    for r in read(name):
        if r["counts"] == "yes":
            ok.setdefault((r["plan"], r["start"], r["habit"]), {}).setdefault(r["part"], []).append(r["better"] == "yes")
    return {k[:2] for k, x in ok.items() if all(x["design"]) and all(x.get("confirmation", [False]))}


if __name__ == "__main__":
    R = rows()
    sizes = read("plan_sizes.csv")
    plans = {r["plan"] for r in sizes}
    first, third = passed("plan_first_sizes.csv"), passed("plan_above.csv")
    assert first == {("Boxcar | Flex 40%", "Boxcar | Flex 40% | 25K")} and not third and len(R) == 44, "the words of the page must change"
    a, b = F.TYPES["Lucid | Flex | 25K"], F.TYPES["Boxcar | Flex 40% | 25K"]
    assert {k for k in set(a) | set(b) if a.get(k) != b.get(k)} == {"price", "npay", "dll", "fdll"} and (a["price"], b["price"], a["npay"], b["npay"]) == (50.3, 45, 4, 5)
    X = {(r["setup"], r["part"]): 100 * float(r["loses"]) for r in read("plan_whatif.csv") if r["edge"] == FULL}
    lost = {k: [X[n, part] for part in ("confirmation", "design")] for k, n in (("PAYS", "Boxcar first at $45.00"), ("NOW", "the plan as it is (Lucid at $50.30)"), ("NO", "Boxcar first at $45.00, its first payout is refused, then Lucid"))}
    later = {(r["setup"], r["part"]): 100 * float(r["loses"]) for r in read("plan_later.csv") if r["edge"] == FULL}
    lost["WAIT"] = [later["Lucid first, Boxcar from session 46 on (two months)", part] for part in ("confirmation", "design")]
    assert all(a < w < b < c for a, w, b, c in zip(*(lost[k] for k in ("PAYS", "WAIT", "NOW", "NO")))) and all(a < b for a, b in lost.values())
    thirds = {r["plan"] for r in read("plan_above.csv") if r["part"] == "design" and r["counts"] == "yes"}
    flip = [r["g"] for r in R if r["hi"] and r["hi"][1] < r["loss"]]
    s = PAGE.replace("@DATA@", json.dumps(R, ensure_ascii=False).replace("<", "\\u003c"))
    for k, x in dict(FLIP=" and ".join(filter(None, (", ".join(flip[:-1]), flip[-1]))), PLANS=len(plans), THIRDS=len(thirds), LEADS=len({x[0] for x in passed("plan_every_judged.csv")}), **{k: f"{a:.0f} to {b:.0f}" for k, (a, b) in lost.items()}).items():
        s = s.replace(f"@{k}@", str(x))
    assert "@" not in s.split("const D=")[0].split("</style>")[1], "an open placeholder"
    open(os.path.join(D, "all_firms.html"), "w").write(s)
    print(len(R), "firms,", len(plans), "plans,", len({r["start"] for r in sizes}), "sizes,", len(thirds), "third firms;", lost, len(s), "bytes")
