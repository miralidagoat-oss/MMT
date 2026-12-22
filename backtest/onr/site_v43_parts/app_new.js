// v43: the calculator on Today. Each account: max loss, the day's money, the most contracts; its evaluation's target, best-day rule,
// largest stop and most contracts. The same sizing, order and budget as the indicator (account.funded_size, account.eval_bracket).
var FIT = {
L25: { mll: 1000, cap: 600, fmax: 10, target: 1250, cons: 0.4, ecap: 600, emax: 20 },
L50: { mll: 2000, cap: 1200, fmax: 20, target: 3000, cons: 0.4, ecap: 1200, emax: 40 },
L100: { mll: 3000, cap: 1800, fmax: 30, target: 6000, cons: 0.4, ecap: 1800, emax: 60 },
L150: { mll: 4500, cap: 2700, fmax: 40, target: 9000, cons: 0.4, ecap: 2700, emax: 100 },
T25: { mll: 1000, cap: 500, fmax: 6, target: 2000, cons: 0.5, ecap: 500, emax: 20 },
T50: { mll: 2000, cap: 1200, fmax: 6, target: 3000, cons: 0.5, ecap: 1200, emax: 50 },
T50D: { mll: 2000, cap: 1000, fmax: 6, target: 3000, cons: 0.5, ecap: 1000, emax: 50 },
T100: { mll: 3000, cap: 1800, fmax: 10, target: 6000, cons: 0.5, ecap: 1800, emax: 100 },
T150: { mll: 4500, cap: 2700, fmax: 10, target: 9000, cons: 0.5, ecap: 2700, emax: 150 }
};
function fitNow() {
var d = dash.data('dec22_numbers');
if (d.status !== 'ok') return null;
var pick = document.getElementById('fit-account'), a = FIT[pick && pick.value] || FIT.L25;
var typed = function (id) { var e = document.getElementById(id); return e && e.value !== '' && isFinite(+e.value) ? +e.value : null; };
var adr = typed('fit-range'), cushion = typed('fit-cushion'), m = a.mll / 1000;
if (adr === null || adr <= 0) adr = +d.data.find(function (r) { return r.id === 't_adr_exact'; }).value;
if (cushion === null || cushion < 0) cushion = a.mll;
var n = Math.max(1, Math.min(a.fmax, Math.floor(350 * m / adr + 0.5)));
var room = cushion < 200 * m ? 0 : Math.min(a.cap, cushion - 10 * m);
var tp = a.target * a.cons, en = Math.max(1, Math.min(a.emax, Math.floor((a.ecap + tp) / (adr * 2) + 0.5)));
return { adr: adr, m: m, n: n, room: room, en: en, es: (a.ecap - en) / (2 * en), et: tp / (2 * en) };
}
dash.draw('fit', function (el) {
var f = fitNow();
if (!f) { el.textContent = '—'; return; }
el.textContent = {
n: function () { return f.room ? d3.format('d')(f.n) : 'none'; },
room: function () { return f.room ? money(Math.round(f.room)) : 'none, the cushion is under ' + money(200 * f.m); },
en: function () { return d3.format('d')(f.en); },
es: function () { return d3.format(',.1~f')(f.es); },
et: function () { return d3.format(',.1~f')(f.et); }
}[el.getAttribute('data-fit')]();
});
dash.draw('fit-rows', function (tb) {
var f = fitNow();
if (!f) { tb.replaceChildren(); return; }
var legs = [['Overnight', 0.5], ['Drive', 0.35], ['First hour', 0.25]].map(function (g) { return { name: g[0], pts: g[1] * f.adr, risk: g[1] * f.adr * 2 * f.n }; });
var day = function (signal, drive) {   // what is taken on a day of this kind, in the indicator's order
var used = 0;
return legs.map(function (g, i) {
if (i === 0 && !signal || i === 1 && !drive) return '–';
if (used + g.risk > f.room) return 'no room';
used += g.risk;
return i < 2 ? 'trade' : drive ? "the drive's side" : 'both sides';
});
};
var days = [day(true, true), day(true, false), day(false, true), day(false, false)];
rowsInto(tb, legs.map(function (g, i) { return { g: g, i: i }; }), {
key: function (r) { return r.g.name; },
values: function (r) {
return [{ text: r.g.name, cls: 'onr-left' }].concat(days.map(function (c) {
return { text: c[r.i], cls: 'onr-left' + (/^(no room|–)$/.test(c[r.i]) ? ' onr-dim' : '') };
}));
}
});
legs.forEach(function (g, i) {   // under each trade's name its stop and risk
var s = document.createElement('span');
s.className = 'onr-range';
s.textContent = d3.format(',.0f')(g.pts) + ' points, ' + money(Math.round(g.risk));
tb.rows[i].cells[0].appendChild(s);
});
});
document.querySelectorAll('#fit-account, #fit-range, #fit-cushion').forEach(function (el) {
['input', 'change'].forEach(function (ev) { el.addEventListener(ev, function () { dash.draw('fit'); dash.draw('fit-rows'); }); });
});
// v43: the Scaling page: what each buying pace makes with the chosen limit on your own money
dash.draw('limit-rows', function (tb) {
var d = dash.data('scale_limit');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var pick = document.getElementById('limit-pick'), lim = pick ? pick.value : '1000', by = {};
d.data.forEach(function (r) { by[r.id] = r; });
var pc = function (v) { return { text: d3.format('.1f')(+v) + '%' }; }, us = function (v) { return signed(+v); };
rowsInto(tb, [
['Year 1, typically', 'full', 'year1_usd', us], ['3 years, typically', 'full', 'three_years_usd', us], ['1 in 10 makes less than', 'full', 'worst_tenth_usd', us],
['Ends with a loss', 'full', 'loses_pct', pc], ['Never gets a payout', 'full', 'never_paid_pct', pc],
['3 years, a quarter of the edge gone', 'c25', 'three_years_usd', us], ['Ends with a loss then', 'c25', 'loses_pct', pc],
['3 years, half of the edge gone', 'c50', 'three_years_usd', us], ['Ends with a loss, half gone', 'c50', 'loses_pct', pc]], {
key: function (r) { return r[1] + '-' + r[2]; },
cls: function (r) { return r[2] === 'three_years_usd' && r[1] === 'full' ? 'onr-strong' : ''; },
values: function (r) { return [{ text: r[0], cls: 'onr-left onr-name' }].concat(['3', '5', '7'].map(function (p) { return r[3](by[r[1] + '-' + p + '-' + lim][r[2]]); })); }
});
});
document.querySelectorAll('#limit-pick').forEach(function (el) { el.addEventListener('change', function () { dash.draw('limit-rows'); }); });
// v43: the Scaling page's charts
dash.draw('chart-pace', function (el) {
var d = dash.data('scale_pace');
if (d.status !== 'ok') return notReady(el, d);
var field = el.getAttribute('data-field'), when = field === 'year1_usd' ? 'in year 1' : 'in 3 years';
bars(el, d.data.map(function (r) {
return { x: r.id, y: +r[field], tip: (r.id === '1' ? 'Every trading day: ' : 'Every ' + r.id + ' trading days: ') + money(+r[field]) + ' ' + when + ' · from your pocket ' + money(+r.pocket_usd) + ' in all, ' + money(+r.dearest_month_usd) + ' in the dearest month' };
}), { label: 'Money typically made ' + when + ', by trading days between purchases of a Lucid 25K evaluation: 1, 2, 3, 4, 5, 7 and 10', fy: kfmt, values: true, fv: kval,
fill: function (r) { return r.x === '3' ? dash.colors[0] : 'var(--cds-chart-muted)'; } });
});
dash.draw('chart-scale-months', function (el) {
var d = dash.data('scale_months');
if (d.status !== 'ok') return notReady(el, d);
var at = function (month) { return new Date(Date.UTC(2000, month, 1)); };
var of = function (t) { return (t.getUTCFullYear() - 2000) * 12 + t.getUTCMonth(); };
var line = function (k, i) { return { rows: d.data.map(function (r) { return { x: at(+r.month), y: +r[k] }; }), color: dash.colors[i] || dash.colors[0] }; };
lineChart(el, {
label: 'Money typically made after each of 36 months with an evaluation every 3 trading days and Topstep\'s daily limit: the full edge with the range of 8 in 10 histories, a quarter of the edge gone, half of it gone',
series: [line('full_usd', 0), line('quarter_usd', 1), line('half_usd', 2)],
areas: [{ rows: d.data.map(function (r) { return { x: at(+r.month), lo: +r.full_low_usd, hi: +r.full_high_usd }; }), color: dash.colors[0] }],
xticks: d3.range(0, 37, (el.clientWidth || 600) < 520 ? 12 : 6).map(at), fx: function (t) { return of(t) ? 'Month ' + of(t) : 'Now'; },
tip: function (i) {
var r = d.data[i];
return +r.month === 0 ? 'Now' : 'After month ' + r.month + ': full edge ' + money(+r.full_usd) + ' (8 in 10 between ' + money(+r.full_low_usd) + ' and ' + money(+r.full_high_usd) + ') · a quarter gone ' + money(+r.quarter_usd) + ' · half gone ' + money(+r.half_usd);
}
});
});
dash.draw('chart-scale-firms', function (el) {
var d = dash.data('scale_firms');
if (d.status !== 'ok') return notReady(el, d);
var at = function (year) { return new Date(Date.UTC(2000 + year, 0, 1)); };
var keys = [['full_usd', 'full edge'], ['quarter_usd', 'a quarter gone'], ['half_usd', 'half gone'], ['none_usd', 'all gone']];
lineChart(el, {
label: 'What the firms\' accounts typically bring in all after 1 to 10 years: the full edge, a quarter of it gone, half of it gone, all of it gone',
series: keys.map(function (k, i) { return { rows: d.data.map(function (r) { return { x: at(+r.year), y: +r[k[0]] }; }), color: dash.colors[i] || dash.colors[0] }; }),
xticks: ((el.clientWidth || 600) < 520 ? [1, 4, 7, 10] : d3.range(1, 11)).map(at), fx: function (t) { return 'Year ' + (t.getUTCFullYear() - 2000); },
tip: function (i) { var r = d.data[i]; return 'After year ' + r.year + ': ' + keys.map(function (k) { return k[1] + ' ' + money(+r[k[0]]); }).join(' · '); }
});
});
