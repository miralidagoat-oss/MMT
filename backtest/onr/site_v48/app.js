(function () {
var money = function (v) { var a = Math.abs(v); return (v < 0 ? '-' : '') + '$' + d3.format(Math.round(a * 100) % 100 ? ',.2f' : ',.0f')(a); };
var units = {
usd: money,
usdc: function (v) { var a = Math.abs(v); return (v < 0 ? '-' : '') + '$' + d3.format(',.2f')(a); },
pct: function (v) { return d3.format('.1~f')(v) + '%'; },
pctf: function (v) { return d3.format('.1f')(v) + '%'; },
days: function (v) { return d3.format(',.2~f')(v) + ' days'; },
months: function (v) { return d3.format('.1f')(v) + ' months'; },
sessions: function (v) { return d3.format(',.2~f')(v) + ' sessions'; },
count: function (v) { return d3.format(',.2~f')(v); },
ratio: function (v) { return d3.format('.2~f')(v); }
};
var fmt = function (v, unit) { return (units[unit] || units.count)(v); };
var notReady = function (el, d) { el.replaceChildren(); el.textContent = d.status === 'error' ? 'Failed to load' : '—'; };
var pd = d3.utcParse('%Y-%m-%d');
var fday = d3.utcFormat('%b %-d, %Y');
var fshort = d3.utcFormat('%b %-d');
document.querySelectorAll('[data-series-swatch]').forEach(function (el) {
el.style.background = dash.colors[+el.getAttribute('data-series-swatch')] || dash.colors[0];
});
dash.draw('kpi', function (el) {
var src = el.getAttribute('data-source') || 'kpis';
var d = dash.data(src);
if (d.status !== 'ok') { el.textContent = '—'; return; }
var conds = (el.getAttribute('data-where') || '').split('&').map(function (c) { return c.split('='); });
var r = d.data.find(function (x) { return conds.every(function (c) { return x[c[0]] === c[1]; }); });
if (!r) { el.textContent = '—'; return; }
var field = el.getAttribute('data-field') || 'value';
var unit = el.getAttribute('data-unit') || r.unit || 'usd';
el.textContent = unit === 'raw' ? String(r[field]) : unit === 'date' ? fday(pd(String(r[field]))) : fmt(+r[field], unit);
});
function rowsInto(tb, rows, cells) {
tb.replaceChildren.apply(tb, rows.map(function (r) {
var tr = document.createElement('tr');
tr.setAttribute('data-key', cells.key(r));
if (cells.cls) tr.className = cells.cls(r) || '';
cells.values(r).forEach(function (c) {
var td = document.createElement('td');
td.textContent = c.text;
if (c.cls) td.className = c.cls;
tr.appendChild(td);
});
return tr;
}));
}
var signed = function (v) { return { text: money(v), cls: v < 0 ? 'onr-neg' : '' }; };
var cnt = function (v) { return { text: d3.format(',')(+v) }; };
dash.draw('costs-rows', function (tb) {
var d = dash.data('ts_costs');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var out = [], last = null;
d.data.forEach(function (r) {
if (r.setup !== last) {
var g = document.createElement('tr');
g.className = 'onr-group';
var td = document.createElement('td');
td.colSpan = 3;
td.textContent = r.setup;
g.appendChild(td);
out.push(g);
last = r.setup;
}
var tr = document.createElement('tr');
tr.setAttribute('data-key', r.item_id);
if (/_net$/.test(r.item_id)) tr.className = 'onr-strong';
[{ text: r.item, cls: 'onr-left' }, signed(+r.last_5y_usd), signed(+r.all_years_usd)].forEach(function (c) {
var td = document.createElement('td');
td.textContent = c.text;
if (c.cls) td.className = c.cls;
tr.appendChild(td);
});
out.push(tr);
});
tb.replaceChildren.apply(tb, out);
});
var ODDS = ['eval_pass', 'funded_with_payout', 'slot_within_30', 'slot_within_60', 'slot_within_90', 'slot_within_180', 'slot_within_365', 'pool_months_with_payout', 'pool_months_positive', 'pool_years_positive'];
dash.draw('odds-rows', function (tb) {
var d = dash.data('ts_kpis');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var rows = ODDS.map(function (m) { return d.data.find(function (x) { return x.metric === m; }); }).filter(Boolean);
rowsInto(tb, rows, {
key: function (r) { return r.metric; },
values: function (r) { return [{ text: r.label, cls: 'onr-left' }, { text: fmt(+r.value, r.unit) }, { text: r.note || '', cls: 'onr-left' }]; }
});
});
dash.draw('legs-rows', function (tb) {
var d = dash.data('legs');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data, {
key: function (r) { return r.leg; },
values: function (r) {
return [{ text: r.leg, cls: 'onr-left' }, { text: d3.format('.1f')(+r.trades_per_year) }, { text: d3.format('.1f')(+r.win_pct) + '%' },
signed(+r.avg_win_usd), signed(+r.avg_loss_usd), { text: d3.format('.2f')(+r.profit_factor) }, signed(+r.avg_trade_usd),
signed(+r.net_usd_per_year), { text: d3.format('.2f')(+r.t_stat) }];
}
});
});
dash.draw('alarm-rows', function (tb) {
var d = dash.data('alarm_bands');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data, {
key: function (r) { return r.trading_days; },
values: function (r) { return [{ text: r.trading_days }, signed(+r.median_usd), signed(+r.p5_yellow_usd), signed(+r.p1_red_usd)]; }
});
});
var tradeCells = {
key: function (r) { return r.trade; },
values: function (r) {
return [{ text: r.trade }, { text: r.date }, { text: r.trade_type, cls: 'onr-left' }, { text: r.side }, cnt(r.mnq_traded),
{ text: r.exit, cls: 'onr-left' }, signed(+r.gross_usd), signed(+r.commission_usd), signed(+r.net_usd), signed(+r.running_net_usd)];
}
};
function frame(el, label, h) {
el.replaceChildren();
var w = Math.max(260, el.clientWidth || 600);
h = h || 230;
var svg = d3.select(el).append('svg').attr('width', '100%').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', label);
var tip = d3.select(el).append('div').attr('class', 'onr-tip');
return { svg: svg, tip: tip, w: w, h: h };
}
function widest(svg, labels) {
var g = svg.append('g'), mx = 0;
labels.forEach(function (s) { mx = Math.max(mx, g.append('text').text(s).node().getComputedTextLength()); });
g.remove();
return mx;
}
function showTip(el, f, ev, text) {
var p = d3.pointer(ev, el);
f.tip.text(text).style('opacity', 1);
var tw = f.tip.node().offsetWidth;
f.tip.style('left', Math.max(0, Math.min(p[0] + 12, f.w - tw - 4)) + 'px').style('top', Math.max(0, p[1] - 34) + 'px');
}
function yAxis(f, y, ticks, fy, ml, mr) {
f.svg.append('g').selectAll('line').data(ticks).join('line')
.attr('x1', ml).attr('x2', f.w - mr).attr('y1', y).attr('y2', y).style('stroke', 'var(--cds-chart-grid)');
f.svg.append('g').selectAll('text').data(ticks).join('text')
.attr('x', ml - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').text(fy);
}
function bars(el, rows, o) {
var f = frame(el, o.label);
var lo = Math.min(0, d3.min(rows, function (r) { return r.y; })), hi = Math.max(0, d3.max(rows, function (r) { return r.y; }));
var y = d3.scaleLinear().domain([lo, hi]).nice();
var ticks = y.ticks(4);
var ml = widest(f.svg, ticks.map(o.fy)) + 10, mr = 8, mt = o.values ? 18 : 10, mb = o.values && lo < 0 ? 40 : 24;
y.range([f.h - mb, mt]);
var x = d3.scaleBand().domain(rows.map(function (r) { return r.x; })).range([ml, f.w - mr]).padding(0.18);
yAxis(f, y, ticks, o.fy, ml, mr);
var labelled = rows;
if (!o.allLabels) {
var labW = d3.max(rows, function (r) { return widest(f.svg, [o.fx ? o.fx(r.x) : r.x]); }) + 8;
var every = Math.max(1, Math.ceil(labW / Math.max(1, x.step())));
labelled = rows.filter(function (r, i) { return i % every === 0; });
}
f.svg.append('g').selectAll('text').data(labelled).join('text')
.attr('x', function (r) { return x(r.x) + x.bandwidth() / 2; }).attr('y', f.h - 6).attr('text-anchor', o.allLabels ? 'start' : 'middle')
.text(function (r) { return o.fx ? o.fx(r.x) : r.x; });
f.svg.append('g').selectAll('rect').data(rows).join('rect')
.attr('x', function (r) { return x(r.x); }).attr('width', x.bandwidth())
.attr('y', function (r) { return y(Math.max(0, r.y)); }).attr('height', function (r) { return Math.max(1, Math.abs(y(r.y) - y(0))); })
.style('fill', function (r) { return r.y < 0 ? 'var(--color-bad)' : o.fill ? o.fill(r) : dash.colors[0]; })
.on('pointermove', function (ev, r) { showTip(el, f, ev, r.tip); })
.on('pointerleave', function () { f.tip.style('opacity', 0); });
f.svg.append('line').attr('x1', ml).attr('x2', f.w - mr).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--cds-chart-axis)');
if (o.values && x.bandwidth() > 34) {
f.svg.append('g').selectAll('text').data(rows).join('text')
.attr('x', function (r) { return x(r.x) + x.bandwidth() / 2; })
.attr('y', function (r) { return r.y >= 0 ? y(r.y) - 5 : y(r.y) + 13; }).attr('text-anchor', 'middle')
.style('fill', 'var(--color-fg)').text(function (r) { return o.fv(r.y); });
}
}
var kfmt = function (v) { return (v < 0 ? '-' : '') + '$' + d3.format('~s')(Math.abs(v)).replace('G', 'B'); };
var kval = function (v) { return (v < 0 ? '-' : '') + '$' + d3.format('.3~s')(Math.abs(v)).replace('G', 'B'); };
function lineChart(el, o) {
var f = frame(el, o.label, 250);
var xs = o.series[0].rows.map(function (r) { return r.x; });
var all = [].concat.apply([], o.series.map(function (s) { return s.rows; }));
(o.areas || []).forEach(function (a) { a.rows.forEach(function (r) { all.push({ y: r.lo }, { y: r.hi }); }); });
var y = d3.scaleLinear().domain([Math.min(0, d3.min(all, function (r) { return r.y; })), Math.max(0, d3.max(all, function (r) { return r.y; }))]).nice();
var ticks = y.ticks(4);
var ends = o.series.map(function (s) { return s.rows[s.rows.length - 1]; });
var ml = widest(f.svg, ticks.map(kfmt)) + 10;
var mr = o.ends === false ? 24 : d3.max(ends, function (r) { return widest(f.svg, [kval(r.y)]); }) + 14;
var mt = 12, mb = 24;
y.range([f.h - mb, mt]);
var x = d3.scaleUtc().domain(d3.extent(xs)).range([ml, f.w - mr]);
(o.bands || []).forEach(function (b) {
f.svg.append('rect').attr('x', x(b[0])).attr('y', mt).attr('width', Math.max(1, x(b[1]) - x(b[0]))).attr('height', Math.max(1, f.h - mt - mb))
.style('fill', 'var(--color-panel)').style('stroke', 'var(--color-border-line)').style('stroke-width', 1);
});
yAxis(f, y, ticks, kfmt, ml, mr);
var xt = o.xticks || x.ticks(Math.max(2, Math.floor((f.w - ml - mr) / 80)));  // o.xticks: one tick per row
var spanDays = (xs[xs.length - 1] - xs[0]) / 864e5;
var fx = o.fx || (spanDays > 1100 ? d3.utcFormat('%Y') : spanDays > 400 ? d3.utcFormat('%b %Y') : fshort);
f.svg.append('g').selectAll('text').data(xt).join('text')
.attr('x', function (t) { return x(t); }).attr('y', f.h - 6).attr('text-anchor', 'middle').text(fx);
f.svg.append('line').attr('x1', ml).attr('x2', f.w - mr).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--cds-chart-axis)');
(o.areas || []).forEach(function (a) {
f.svg.append('path').datum(a.rows).attr('d', d3.area().x(function (r) { return x(r.x); }).y0(function (r) { return y(r.lo); }).y1(function (r) { return y(r.hi); }))
.style('fill', a.color).style('fill-opacity', 0.2).style('stroke', 'none');
});
o.series.forEach(function (s) {
var line = d3.line().x(function (r) { return x(r.x); }).y(function (r) { return y(r.y); });
if (s.step) line.curve(d3.curveStepAfter);
f.svg.append('path').datum(s.rows).attr('d', line)
.style('fill', 'none').style('stroke', s.color).style('stroke-width', 2).style('stroke-linejoin', 'round').style('stroke-linecap', 'round');
});
(o.markers || []).forEach(function (m) {
f.svg.append('circle').attr('cx', x(m.x)).attr('cy', y(m.y)).attr('r', 4)
.style('fill', m.color).style('stroke', 'var(--color-bg)').style('stroke-width', 2);
});
var placed = [];
if (o.ends !== false) ends.forEach(function (r, i) {
var yy = y(r.y);
placed.forEach(function (p) { if (Math.abs(p - yy) < 13) yy = p + (yy >= p ? 13 : -13); });
placed.push(yy);
f.svg.append('circle').attr('cx', x(r.x)).attr('cy', y(r.y)).attr('r', 4)
.style('fill', o.series[i].color).style('stroke', 'var(--color-bg)').style('stroke-width', 2);
f.svg.append('text').attr('x', x(r.x) + 8).attr('y', yy).attr('dy', '0.32em').style('fill', 'var(--color-fg)').text(kval(r.y));
});
var hair = f.svg.append('line').attr('y1', mt).attr('y2', f.h - mb).style('stroke', 'var(--cds-chart-axis)').style('opacity', 0);
var dots = o.series.map(function (s) {
return f.svg.append('circle').attr('r', 4).style('fill', s.color).style('stroke', 'var(--color-bg)').style('stroke-width', 2).style('opacity', 0);
});
var near = d3.bisector(function (d) { return d; }).center;
f.svg.append('rect').attr('x', ml).attr('y', mt).attr('width', Math.max(1, f.w - ml - mr)).attr('height', Math.max(1, f.h - mt - mb))
.style('fill', 'transparent')
.on('pointermove', function (ev) {
var i = Math.max(0, Math.min(xs.length - 1, near(xs, x.invert(d3.pointer(ev)[0]))));
hair.attr('x1', x(xs[i])).attr('x2', x(xs[i])).style('opacity', 1);
dots.forEach(function (dt, j) { var r = o.series[j].rows[i]; dt.attr('cx', x(r.x)).attr('cy', y(r.y)).style('opacity', 1); });
showTip(el, f, ev, o.tip(i));
})
.on('pointerleave', function () { hair.style('opacity', 0); dots.forEach(function (dt) { dt.style('opacity', 0); }); f.tip.style('opacity', 0); });
}
dash.draw('chart-book-days', function (el) {
var d = dash.data('book_days');
if (d.status !== 'ok') return notReady(el, d);
var rows = d.data.map(function (r) { return { x: pd(r.date), y: +r.running_net_usd }; });
lineChart(el, {
label: 'Running total of one funded 50K account\'s trades after commission, Nov 2021 to Nov 2026',
series: [{ rows: rows, color: dash.colors[0] }],
tip: function (i) {
var r = d.data[i];
return fday(rows[i].x) + ': running ' + money(+r.running_net_usd) + ' · day ' + money(+r.net_usd) + ' (' + r.trades + ' trades, commission ' + money(+r.commission_usd) + ')';
}
});
});
function dist(name) {
var d = dash.data('ts_distributions');
if (d.status !== 'ok') return null;
return d.data.filter(function (r) { return r.chart === name; }).sort(function (a, b) { return +a.order - +b.order; });
}
dash.draw('chart-payouts', function (el) {
var rows = dist('payouts_per_funded_account');
if (!rows) return notReady(el, dash.data('ts_distributions'));
bars(el, rows.map(function (r) { return { x: r.bucket, y: +r.value, tip: r.bucket + ' payouts: ' + d3.format('.1f')(+r.value) + '% of XFAs' }; }),
{ label: 'Share of Topstep 50K XFAs by number of payouts before the XFA ends', fy: function (v) { return v + '%'; }, values: true, fv: function (v) { return d3.format('.0f')(v) + '%'; } });
});
dash.draw('chart-sessions', function (el) {
var rows = dist('sessions_to_pass');
if (!rows) return notReady(el, dash.data('ts_distributions'));
bars(el, rows.map(function (r) { return { x: r.bucket, y: +r.value, tip: r.bucket + ' sessions: ' + r.value + ' passed Combines' }; }),
{ label: 'Number of passed Topstep 50K Combines by sessions taken to pass', fy: d3.format('~s'), values: true, fv: d3.format('d') });
});
var pct1 = function (v) { return { text: d3.format('.1f')(+v) + '%' }; };
var numf = function (v, f) { return { text: d3.format(f || ',')(+v) }; };
var allCls = function (r) { return r.year === 'All' ? 'onr-strong' : ''; };
var yearRows = function (d) { return d.data.filter(function (r) { return r.year !== 'All'; }); };
dash.draw('years-all-trades-rows', function (tb) {
var d = dash.data('ts_years_all');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data, { key: function (r) { return r.year; }, cls: allCls,
values: function (r) {
return [{ text: r.year }, { text: r.period, cls: 'onr-left' }, numf(r.trades), pct1(r.win_pct), signed(+r.gross_usd), signed(+r.commission_usd),
signed(+r.net_usd), signed(+r.overnight_usd), signed(+r.pyramid_usd), signed(+r.ib_usd)];
} });
});
dash.draw('years-all-risk-rows', function (tb) {
var d = dash.data('ts_years_all');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data, { key: function (r) { return r.year; }, cls: allCls,
values: function (r) {
return [{ text: r.year }, numf(r.avg_range_points, ',.1f'), numf(r.avg_mnq_per_leg, '.2f'), numf(r.days_traded), pct1(r.days_positive_pct),
pct1(r.days_qualifying_pct), signed(+r.best_day_usd), signed(+r.worst_day_usd), signed(+r.deepest_drop_usd)];
} });
});
dash.draw('years-all-income-rows', function (tb) {
var d = dash.data('ts_years_all');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data, { key: function (r) { return r.year; }, cls: allCls,
values: function (r) {
return [{ text: r.year }, pct1(r.eval_pass_pct), numf(r.eval_median_sessions, '.1~f'), pct1(r.funded_paid_pct), numf(r.funded_avg_payouts, '.2f'),
numf(r.pool_payouts), signed(+r.pool_payouts_usd), signed(+r.pool_topstep_usd), numf(r.pool_evals), signed(+r.pool_fees_usd),
signed(+r.pool_net_usd), pct1(r.pool_months_paid_pct), signed(+r.slot_net_usd)];
} });
});
dash.draw('months-all-rows', function (tb) {
var d = dash.data('ts_months_all');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data, { key: function (r) { return r.month; },
values: function (r) {
return [{ text: r.month }, numf(r.sessions), numf(r.trades), signed(+r.net_usd), signed(+r.running_net_usd), numf(r.pool_payouts),
signed(+r.pool_payouts_usd), numf(r.pool_evals), signed(+r.pool_net_usd), signed(+r.pool_running_usd), signed(+r.slot_cash_usd)];
} });
});
dash.draw('chart-all-days', function (el) {
var d = dash.data('ts_all_days');
if (d.status !== 'ok') return notReady(el, d);
var rows = d.data.map(function (r) { return { x: pd(r.date), y: +r.running_net_usd }; });
lineChart(el, {
label: 'Running total of one Topstep 50K XFA\'s trades (at most 6 micros a leg) after commission, Dec 2019 to Nov 2026',
series: [{ rows: rows, color: dash.colors[0] }],
tip: function (i) {
var r = d.data[i];
return fday(rows[i].x) + ': running ' + money(+r.running_net_usd) + ' · day ' + money(+r.net_usd) + ' (' + r.trades + ' trades, ' + r.mnq_per_leg + ' MNQ a leg)';
}
});
});
function yearBars(el, field, o) {
var d = dash.data('ts_years_all');
if (d.status !== 'ok') return notReady(el, d);
bars(el, yearRows(d).map(function (r) { return { x: r.year, y: +r[field], tip: o.tip(r) }; }), o);
}
dash.draw('chart-years-pool', function (el) {
var t = dash.data('ts_years_all'), l = dash.data('years_all');
if (t.status !== 'ok') return notReady(el, t);
if (l.status !== 'ok') return notReady(el, l);
var lu = {};
l.data.forEach(function (r) { lu[r.year] = r; });
pairBars(el, yearRows(t).filter(function (r) { return lu[r.year]; }).map(function (r) {
var b = lu[r.year];
return { x: r.year, a: +r.pool_net_usd, b: +b.pool_net_usd,
tip: r.year + ' (' + r.period + '): Topstep ' + money(+r.pool_net_usd) + ' (' + r.pool_payouts + ' payouts, ' + r.pool_evals + ' Combines bought) · Lucid ' + money(+b.pool_net_usd) + ' (' + b.pool_payouts + ' payouts, ' + b.pool_evals + ' evals bought)' };
}), { label: 'Net to you by year, 2019 (from Dec 20) to 2026 (to Nov 20), one continuous run from Dec 20 2019: Topstep 50K, 5 XFAs + 5 Combines, against Lucid 50K, 5 funded + 5 evals with the add-on', fy: kfmt });
});
dash.draw('chart-years-eval', function (el) {
yearBars(el, 'eval_pass_pct', { label: 'Topstep 50K Combine pass rate by year the Combine started, Dec 2019 to Nov 2026', fy: function (v) { return v + '%'; }, values: true,
fv: function (v) { return d3.format('.0f')(v) + '%'; },
tip: function (r) { return r.year + ': ' + d3.format('.1f')(+r.eval_pass_pct) + '% of ' + r.evals_started + ' Combines passed, median ' + r.eval_median_sessions + ' sessions'; } });
});
dash.draw('chart-years-funded', function (el) {
yearBars(el, 'funded_paid_pct', { label: 'Share of Topstep 50K XFAs that reached a payout, by year started, Dec 2019 to Nov 2026', fy: function (v) { return v + '%'; }, values: true,
fv: function (v) { return d3.format('.0f')(v) + '%'; },
tip: function (r) { return r.year + ': ' + d3.format('.1f')(+r.funded_paid_pct) + '% of ' + r.funded_started + ' XFAs paid out, ' + r.funded_avg_payouts + ' payouts each on average'; } });
});
dash.draw('chart-heatmap', function (el) {
var d = dash.data('ts_months_all');
if (d.status !== 'ok') return notReady(el, d);
var byMonth = {};
d.data.forEach(function (r) { byMonth[r.month] = r; });
var years = Array.from(new Set(d.data.map(function (r) { return r.month.slice(0, 4); })));
var cellH = 22, gap = 2, top = 18;
var f = frame(el, 'One Topstep 50K XFA: net after commission for every month, Dec 2019 to Nov 2026', top + years.length * (cellH + gap) + 2);
var ml = widest(f.svg, ['2026']) + 10;
var cw = (f.w - ml - 2) / 12;
var mags = d.data.map(function (r) { return Math.abs(+r.net_usd); }).sort(d3.ascending);
var vmax = d3.quantile(mags, 0.95) || 1;
var mname = d3.utcFormat('%b'), mlong = d3.utcFormat('%B %Y');
f.svg.append('g').selectAll('text').data(d3.range(12)).join('text')
.attr('x', function (i) { return ml + cw * i + cw / 2; }).attr('y', 12).attr('text-anchor', 'middle')
.text(function (i) { return cw >= 30 ? mname(new Date(Date.UTC(2020, i, 1))) : mname(new Date(Date.UTC(2020, i, 1))).slice(0, 1); });
var cells = [];
years.forEach(function (y, yi) {
for (var m = 0; m < 12; m++) {
var key = y + '-' + (m < 9 ? '0' : '') + (m + 1);
if (byMonth[key]) cells.push({ r: byMonth[key], yi: yi, m: m });
}
});
f.svg.append('g').selectAll('text').data(years).join('text')
.attr('x', ml - 8).attr('y', function (y, i) { return top + i * (cellH + gap) + cellH / 2; }).attr('dy', '0.32em').attr('text-anchor', 'end').text(function (y) { return y; });
var strength = function (v) { return Math.min(1, Math.abs(v) / vmax); };
f.svg.append('g').selectAll('rect').data(cells).join('rect')
.attr('x', function (c) { return ml + c.m * cw + 1; }).attr('y', function (c) { return top + c.yi * (cellH + gap); })
.attr('width', Math.max(1, cw - 2)).attr('height', cellH).attr('rx', 3)
.style('fill', function (c) { return +c.r.net_usd >= 0 ? dash.colors[0] : 'var(--color-bad)'; })
.style('fill-opacity', function (c) { return 0.12 + 0.88 * strength(+c.r.net_usd); })
.on('pointermove', function (ev, c) {
var r = c.r;
showTip(el, f, ev, mlong(pd(r.month + '-01')) + ': ' + money(+r.net_usd) + ' after commission, ' + r.trades + ' trades · 5 XFAs + 5 Combines ' + money(+r.pool_net_usd) + ' (' + r.pool_payouts + ' payouts)');
})
.on('pointerleave', function () { f.tip.style('opacity', 0); });
if (cw >= 46) {
f.svg.append('g').selectAll('text').data(cells).join('text')
.attr('x', function (c) { return ml + c.m * cw + cw / 2; }).attr('y', function (c) { return top + c.yi * (cellH + gap) + cellH / 2; })
.attr('dy', '0.32em').attr('text-anchor', 'middle').style('pointer-events', 'none')
.style('fill', function (c) { return strength(+c.r.net_usd) > 0.55 ? '#fff' : 'var(--color-fg)'; })
.text(function (c) { var v = +c.r.net_usd; return (v < 0 ? '-' : '') + '$' + d3.format('.2~s')(Math.abs(v)); });
}
});
dash.draw('chart-all-pool', function (el) {
var d = dash.data('ts_months_all');
if (d.status !== 'ok') return notReady(el, d);
var rows = d.data.map(function (r) { return { x: pd(r.month + '-01'), y: +r.pool_running_usd }; });
lineChart(el, {
label: 'Net to you from 5 Topstep 50K XFAs with 5 Combines behind them, running total by month, Dec 2019 to Nov 2026',
series: [{ rows: rows, color: dash.colors[0] }],
tip: function (i) {
var r = d.data[i];
return d3.utcFormat('%B %Y')(rows[i].x) + ': running ' + money(+r.pool_running_usd) + ' · month ' + money(+r.pool_net_usd) + ' (' + r.pool_payouts + ' payouts, ' + r.pool_evals + ' Combines bought)';
}
});
});
dash.draw('chart-all-slot', function (el) {
var d = dash.data('ts_slot_all');
if (d.status !== 'ok') return notReady(el, d);
var rows = d.data.map(function (r) { return { x: pd(r.date), y: +r.your_cash_usd }; });
lineChart(el, {
label: 'One Topstep account slot since Dec 2019: cash after Topstep\'s share and Combine fees',
series: [{ rows: rows, color: dash.colors[0], step: true }],
tip: function (i) {
var r = d.data[i];
var what = r.event || (+r.eval_bought ? 'Combine bought' : '');
return fday(rows[i].x) + ': cash ' + money(+r.your_cash_usd) + ' · ' + r.phase + (what ? ' · ' + what : '') + (+r.payout_usd > 0 ? ' (' + money(+r.payout_usd) + ')' : '');
}
});
});
function yearList() {
var d = dash.data('ts_years_all');
return d.status === 'ok' ? yearRows(d).map(function (r) { return r.year; }) : [];
}
function pickedYear() {
var ys = yearList();
var p = (dash.params() || {}).year;
return ys.indexOf(p) >= 0 ? p : ys[ys.length - 1];
}
dash.draw('year-pick', function (sel) {
var ys = yearList();
sel.replaceChildren.apply(sel, ys.slice().reverse().map(function (y) { return new Option(y, y); }));
if (ys.length) sel.value = pickedYear();
sel.onchange = function () { dash.setParams({ year: sel.value }); };
});
dash.draw('year-label', function (el) { el.textContent = pickedYear() || '—'; });
dash.draw('year-glance-rows', function (tb) {
var d = dash.data('ts_years_all');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var y = pickedYear();
rowsInto(tb, d.data.filter(function (r) { return r.year === y; }), { key: function (r) { return r.year; },
values: function (r) {
return [{ text: r.year }, numf(r.trades), pct1(r.win_pct), signed(+r.commission_usd), signed(+r.net_usd), signed(+r.best_day_usd), signed(+r.worst_day_usd),
signed(+r.deepest_drop_usd), pct1(r.eval_pass_pct), signed(+r.pool_net_usd), signed(+r.slot_net_usd)];
} });
});
dash.draw('chart-year-days', function (el) {
var d = dash.data('ts_all_days');
if (d.status !== 'ok') return notReady(el, d);
var y = pickedYear();
var sel = d.data.filter(function (r) { return r.date.slice(0, 4) === y; });
if (sel.length < 2) { el.replaceChildren(); el.textContent = '—'; return; }
var base = +sel[0].running_net_usd - +sel[0].net_usd;
var rows = sel.map(function (r) { return { x: pd(r.date), y: +r.running_net_usd - base }; });
lineChart(el, {
label: 'Running total of one Topstep 50K XFA\'s trades during ' + y + ', after commission',
series: [{ rows: rows, color: dash.colors[0] }],
tip: function (i) {
var r = sel[i];
return fday(rows[i].x) + ': ' + money(rows[i].y) + ' so far this year · day ' + money(+r.net_usd) + ' (' + r.trades + ' trades, ' + r.mnq_per_leg + ' MNQ a leg)';
}
});
});
dash.draw('chart-year-months', function (el) {
var d = dash.data('ts_months_all');
if (d.status !== 'ok') return notReady(el, d);
var y = pickedYear();
var mname = d3.utcFormat('%b');
bars(el, d.data.filter(function (r) { return r.month.slice(0, 4) === y; }).map(function (r) {
return { x: mname(pd(r.month + '-01')), y: +r.net_usd,
tip: d3.utcFormat('%B %Y')(pd(r.month + '-01')) + ': ' + money(+r.net_usd) + ' after commission, ' + r.trades + ' trades · 5 XFAs + 5 Combines ' + money(+r.pool_net_usd) };
}), { label: 'One Topstep 50K XFA by month in ' + y + ', after commission', fy: kfmt, values: true, fv: kval });
});
dash.draw('year-trade-rows', function (tb) {
var d = dash.data('ts_all_trades');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var y = pickedYear();
rowsInto(tb, d.data.filter(function (r) { return r.date.slice(0, 4) === y; }), tradeCells);
});
dash.draw('fut-data-rows', function (tb) {
var d = dash.data('fut_data');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data, { key: function (r) { return r.id; },
values: function (r) {
return [{ text: r.source.trim(), cls: 'onr-left' }, { text: r.from }, { text: r.to }, r.count === '' ? { text: '' } : cnt(r.count), { text: r.note, cls: 'onr-left' }];
} });
});
var l5Label = function (r) {
var n = r.accounts;
return r.id.charAt(0) === 'B' ? n + ' funded + ' + n + (n === '1' ? ' eval' : ' evals') : n + (n === '1' ? ' account' : ' accounts');
};
dash.draw('chart-l5-years', function (el) {
var d = dash.data('lucid_5y_years');
if (d.status !== 'ok') return notReady(el, d);
bars(el, d.data.map(function (r) {
return { x: r.year.slice(0, 4), y: +r.b5_addon_stop4_usd, tip: r.year + ': ' + money(+r.b5_addon_stop4_usd) + ' with the 50% add-on, each account closed after its 4th payout; ' +
money(+r.b5_stop4_usd) + ' with the 40% rule; ' + money(+r.b5_addon_live_usd) + ' with the add-on, taking 5th payouts and going live' };
}), { label: 'Net to you by year, 5 funded 50K accounts + 5 evals with the 50% add-on, each closed after its 4th payout, Nov 15 2021 to Nov 20 2026, your MNQ file', fy: kfmt, values: true, fv: kval });
});
var fullYearRows = function (d) { return d.data.filter(function (r) { return /^[0-9]{4}$/.test(r.year); }); };
function yearPick(el, better, withMoney) {
var d = dash.data('lucid_5y_years');
if (d.status !== 'ok') { el.textContent = '—'; return; }
var rows = fullYearRows(d);
if (!rows.length) { el.textContent = '—'; return; }
var r = rows.reduce(function (a, b) { return better(+b.b5_addon_stop4_usd, +a.b5_addon_stop4_usd) ? b : a; });
el.textContent = withMoney ? money(+r.b5_addon_stop4_usd) + ' in ' + r.year : r.year;
}
var lower = function (x, y) { return x < y; }, higher = function (x, y) { return x > y; };
dash.draw('l5-worst-year', function (el) { yearPick(el, lower, false); });
dash.draw('l5-year-min', function (el) { yearPick(el, lower, true); });
dash.draw('l5-year-max', function (el) { yearPick(el, higher, true); });
dash.draw('ov-size-rows', function (tb) {
var d = dash.data('lucid_5y');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
rowsInto(tb, d.data.filter(function (r) { return /^B[1-5]-addon-stop4$/.test(r.id); }), { key: function (r) { return r.id; },
cls: function (r) { return r.id === 'B5-addon-stop4' ? 'onr-strong' : ''; },
values: function (r) {
return [{ text: l5Label(r) }, signed(+r.net_per_year_usd), signed(+r.worst_full_year_usd), signed(+r.total_net_5y_usd),
pct1(r.eval_pass_pct), signed(+r.most_cash_out_usd)];
} });
});
dash.draw('chart-history', function (el) {
var d = dash.data('ts_history');
if (d.status !== 'ok') return notReady(el, d);
pairBars(el, d.data.map(function (r) {
return { x: r.year, a: +r.book_net_usd, b: +r.lucid_book_net_usd, tip: r.year + ': Topstep XFA ' + money(+r.book_net_usd) + ' · Lucid funded account ' + money(+r.lucid_book_net_usd) };
}), { label: 'One funded 50K account trading every session, net after commission by year, 2019 (from Dec 20) to 2026 (to Nov 20): a Topstep XFA (at most 6 micros a leg) against a Lucid funded account (at most 20)', fy: kfmt });
});
var TS_SIZES = ['50', '100', '150'];
var TS_CFGS = ['standard-standard', 'standard-noact', 'consistency-standard', 'consistency-noact'];
  // payout path - fee path
var TS_PAY = { standard: 'Standard payouts', consistency: 'Consistency payouts' };
var TS_FEE = { standard: 'Standard fees', noact: 'No Activation Fee' };
var tsName = function (c) { var p = c.split('-'); return 'Topstep: ' + TS_PAY[p[0]] + ', ' + TS_FEE[p[1]]; };
var lucidName = function (s, t) {
return s === '50' && t === 'addon' ? 'Lucid: your plan (50% add-on)' : 'Lucid: ' + (t === 'addon' ? '50% add-on' : '40% rule');
};
var tsFind = function (rows, id) { return rows.find(function (x) { return x.id === id; }); };
var tsCols = function (tb) { return tb.closest('table').tHead.rows[0].cells.length; };
function tsGroup(text, ncol) {
var tr = document.createElement('tr');
tr.className = 'onr-group';
var td = document.createElement('td');
td.colSpan = ncol;
td.textContent = text;
tr.appendChild(td);
return tr;
}
function tsRow(key, cls, cells) {
var tr = document.createElement('tr');
tr.setAttribute('data-key', key);
if (cls) tr.className = cls;
cells.forEach(function (c) {
var td = document.createElement('td');
td.textContent = c.text;
if (c.sub) {
var s = document.createElement('span');
s.className = 'onr-range';
s.textContent = c.sub;
td.appendChild(s);
}
if (c.cls) td.className = c.cls;
tr.appendChild(td);
});
return tr;
}
var tsCells = function (r, name) {
return [{ text: name, cls: 'onr-left onr-name' }, signed(+r.net_per_year_usd), signed(+r.worst_full_year_usd), numf(r.losing_full_years, '.2~f'),
signed(+r.deepest_drop_usd), signed(+r.worst_12_months_usd), numf(r.longest_gap_months, '.1f'), pct1(r.months_with_payout_pct),
numf(r.evals_per_year, ',.1f'), signed(+r.most_cash_out_usd), pct1(r.eval_pass_pct), pct1(r.funded_with_payout_pct),
numf(r.payouts, ',.1~f'), signed(+r.average_payout_usd)];
};
dash.draw('ts-rows', function (tb) {
var d = dash.data('topstep'), l = dash.data('lucid_sizes');
if (d.status !== 'ok' || l.status !== 'ok') { tb.replaceChildren(); return; }
var w = tb.getAttribute('data-window'), ncol = tsCols(tb), out = [];
TS_SIZES.forEach(function (s) {
out.push(tsGroup(s + 'K', ncol));
TS_CFGS.forEach(function (c) {
var r = tsFind(d.data, w + '-' + s + '-' + c);
if (r) out.push(tsRow('topstep:' + r.id, '', tsCells(r, tsName(c))));
});
['addon', '40'].forEach(function (t) {
var r = tsFind(l.data, w + '-' + s + '-' + t);
if (r) out.push(tsRow('lucid:' + r.id, '', tsCells(r, lucidName(s, t))));
});
});
tb.replaceChildren.apply(tb, out);
});
function tsYears(rows) {  // the window's years, sorted: the columns of the table's header
var years = [];
rows.forEach(function (r) { if (years.indexOf(r.year) < 0) years.push(r.year); });
years.sort();
return years;
}
function tsYearRow(key, name, rows, years) {
var by = {};
rows.forEach(function (r) { by[r.year] = r; });
return tsRow(key, '', [{ text: name, cls: 'onr-left onr-name' }].concat(years.map(function (y) {
var r = by[y];
if (!r) return { text: '–' };
var lo = +r.net_low_usd, hi = +r.net_high_usd;
return { text: money(+r.net_median_usd), cls: +r.net_median_usd < 0 ? 'onr-neg' : '', sub: lo === hi ? '' : money(lo) + ' to ' + money(hi) };
})));
}
dash.draw('ts-years-rows', function (tb) {
var d = dash.data('topstep_years'), l = dash.data('lucid_sizes_years');
if (d.status !== 'ok' || l.status !== 'ok') { tb.replaceChildren(); return; }
var w = tb.getAttribute('data-window');
var mine = d.data.filter(function (r) { return r.window_id === w; });
var years = tsYears(mine);
var row = function (key, name, rows) { return tsYearRow(key, name, rows, years); };
var out = [];
TS_SIZES.forEach(function (s) {
out.push(tsGroup(s + 'K', years.length + 1));
TS_CFGS.forEach(function (c) {
out.push(row('topstep:' + w + '-' + s + '-' + c, tsName(c), mine.filter(function (r) { return r.config === s + '-' + c; })));
});
['addon', '40'].forEach(function (t) {
out.push(row('lucid:' + w + '-' + s + '-' + t, lucidName(s, t),
l.data.filter(function (r) { return r.window_id === w && r.config === s + '-' + t; })));
});
});
tb.replaceChildren.apply(tb, out);
});
dash.draw('ts-rules-rows', function (tb) {
var d = dash.data('topstep_rules');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var f = function (v, u) { return { text: u === 'usd' ? money(+v) : u === 'pct' ? d3.format('~f')(+v) + '%' : d3.format(',')(+v) }; };
rowsInto(tb, d.data, { key: function (r) { return r.id; },
values: function (r) { return [{ text: r.item, cls: 'onr-left' }, f(r.k50, r.unit), f(r.k100, r.unit), f(r.k150, r.unit), { text: r.note, cls: 'onr-left' }]; } });
});
dash.draw('ts-cap-rows', function (tb) {
var d = dash.data('topstep_cap');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var ncol = tsCols(tb), out = [], last = null;
d.data.forEach(function (r) {
if (r.data !== last) {
out.push(tsGroup(r.data === 'futures' ? 'Your MNQ file, by year from Dec 20 2019' : r.data, ncol));
last = r.data;
}
out.push(tsRow(r.id, r.id === 'fut-last5y' ? 'onr-strong' : '', [{ text: r.period, cls: 'onr-left' }, cnt(r.sessions),
numf(r.median_adr_points, ',.1f'), cnt(r.capped_50k), cnt(r.capped_100k), cnt(r.capped_150k)]));
});
tb.replaceChildren.apply(tb, out);
});
var TS_LINES = [['t', '50-standard-noact', 'Topstep 50K'], ['t', '100-standard-noact', 'Topstep 100K'],
['t', '150-standard-noact', 'Topstep 150K'], ['l', '50-addon', 'Lucid 50K, add-on']];
function tsYearsChart(el, w, from, label) {
var t = dash.data('topstep_years'), l = dash.data('lucid_sizes_years');
if (t.status !== 'ok') return notReady(el, t);
if (l.status !== 'ok') return notReady(el, l);
var maps = TS_LINES.map(function (s) {
var by = {};
(s[0] === 't' ? t.data : l.data).forEach(function (r) { if (r.window_id === w && r.config === s[1]) by[r.year] = r; });
return by;
});
var years = Object.keys(maps[0]).filter(function (y) { return +y >= from && maps.every(function (m) { return m[y]; }); }).sort();
if (years.length < 2) { el.replaceChildren(); el.textContent = '—'; return; }
var xs = years.map(function (y) { return pd(y + '-01-01'); });
var step = Math.max(1, Math.ceil(years.length * 40 / Math.max(1, (el.clientWidth || 600) - 90)));
lineChart(el, { label: label,
series: maps.map(function (m, i) {
return { rows: years.map(function (y, j) { return { x: xs[j], y: +m[y].net_median_usd }; }), color: dash.colors[i] || dash.colors[0] };
}),
ends: false, fx: d3.utcFormat('%Y'), xticks: xs.filter(function (x, j) { return j % step === 0; }),
tip: function (i) {
return maps[0][years[i]].year_label + ': ' + TS_LINES.map(function (s, j) { return s[2] + ' ' + money(+maps[j][years[i]].net_median_usd); }).join(' · ');
} });
}
dash.draw('chart-ts-years', function (el) {
tsYearsChart(el, '5y', 2022, 'Net to you by year, 2022 to 2026 (to Nov 20), your MNQ file: Topstep 50K, 100K and 150K with Standard payouts and the No Activation Fee path, and Lucid 50K, 5 funded accounts and 5 evals with the add-on');
});
function pairBars(el, rows, o) {
var f = frame(el, o.label);
var all = [].concat.apply([], rows.map(function (r) { return [r.a, r.b]; }));
var y = d3.scaleLinear().domain([Math.min(0, d3.min(all)), Math.max(0, d3.max(all))]).nice();
var ticks = y.ticks(4);
var ml = widest(f.svg, ticks.map(o.fy)) + 10, mr = 8, mt = 10, mb = 24;
y.range([f.h - mb, mt]);
var x = d3.scaleBand().domain(rows.map(function (r) { return r.x; })).range([ml, f.w - mr]).padding(0.18);
var x2 = d3.scaleBand().domain(['a', 'b']).range([0, x.bandwidth()]).padding(0.06);
yAxis(f, y, ticks, o.fy, ml, mr);
var labW = d3.max(rows, function (r) { return widest(f.svg, [r.x]); }) + 8;
var every = Math.max(1, Math.ceil(labW / Math.max(1, x.step())));
f.svg.append('g').selectAll('text').data(rows.filter(function (r, i) { return i % every === 0; })).join('text')
.attr('x', function (r) { return x(r.x) + x.bandwidth() / 2; }).attr('y', f.h - 6).attr('text-anchor', 'middle').text(function (r) { return r.x; });
var cells = [].concat.apply([], rows.map(function (r) { return [{ r: r, k: 'a', v: r.a }, { r: r, k: 'b', v: r.b }]; }));
f.svg.append('g').selectAll('rect').data(cells).join('rect')
.attr('x', function (c) { return x(c.r.x) + x2(c.k); }).attr('width', x2.bandwidth())
.attr('y', function (c) { return y(Math.max(0, c.v)); }).attr('height', function (c) { return Math.max(1, Math.abs(y(c.v) - y(0))); })
.style('fill', function (c) { return dash.colors[c.k === 'a' ? 0 : 1]; })
.on('pointermove', function (ev, c) { showTip(el, f, ev, c.r.tip); })
.on('pointerleave', function () { f.tip.style('opacity', 0); });
f.svg.append('line').attr('x1', ml).attr('x2', f.w - mr).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--cds-chart-axis)');
}
function tsPlanYears() {
var d = dash.data('topstep_years');
if (d.status !== 'ok') return null;
return d.data.filter(function (r) { return r.window_id === '5y' && r.config === '50-standard-noact'; });
}
function tsFullYears() {
var rows = tsPlanYears();
return rows ? rows.filter(function (r) { return r.year_label === r.year; }) : null;
}
dash.draw('ts-ov-worst-year', function (el) {
var rows = tsFullYears();
if (!rows || !rows.length) { el.textContent = '—'; return; }
el.textContent = rows.reduce(function (a, b) { return +b.net_median_usd < +a.net_median_usd ? b : a; }).year;
});
function tsYearPick(el, better) {
var rows = tsFullYears();
if (!rows || !rows.length) { el.textContent = '—'; return; }
var r = rows.reduce(function (a, b) { return better(+b.net_median_usd, +a.net_median_usd) ? b : a; });
el.textContent = money(+r.net_median_usd) + ' in ' + r.year;
}
dash.draw('ts-ov-year-min', function (el) { tsYearPick(el, function (x, y) { return x < y; }); });
dash.draw('ts-ov-year-max', function (el) { tsYearPick(el, function (x, y) { return x > y; }); });
dash.draw('chart-ts-ov-years', function (el) {
var t = tsPlanYears(), l = dash.data('lucid_5y_years');
if (!t) return notReady(el, dash.data('topstep_years'));
if (l.status !== 'ok') return notReady(el, l);
var lu = {};
l.data.forEach(function (r) { lu[r.year.slice(0, 4)] = r; });
var rows = t.filter(function (r) { return lu[r.year]; }).map(function (r) {
var b = lu[r.year];
return { x: r.year, a: +r.net_median_usd, b: +b.b5_addon_stop4_usd,
tip: r.year_label + ': Topstep ' + money(+r.net_median_usd) + ' (12 start dates: ' + money(+r.net_low_usd) + ' to ' + money(+r.net_high_usd) + ') · Lucid ' + money(+b.b5_addon_stop4_usd) };
});
pairBars(el, rows, { label: 'Net to you by year, Nov 15 2021 to Nov 20 2026, your MNQ file: Topstep 50K, 5 XFAs + 5 Combines (No Activation Fee path, Standard payouts), against Lucid 50K, 5 funded + 5 evals with the add-on, each closed after its 4th payout', fy: kfmt });
});
var PLAN_START = Date.UTC(2026, 11, 1);
var planMonths = function (m) {
if (m === '' || m === undefined || isNaN(+m)) return '—';
return d3.format('.1f')(+m) + ' months (' + d3.utcFormat('%b %Y')(new Date(PLAN_START + (+m) * 30.44 * 864e5)) + ')';
};
// v30: one drawer for the tables of the research tab and the plan's ORB comparison. Each <th> names its column
// (data-field) and how to show it (data-fmt); the <tbody> may filter rows (data-filter="col=value"), group them under
// a column's value (data-group) and bold one row (data-strong, a row key).
var RT = {
usd: function (v) { return v === '' || v == null ? { text: '—' } : signed(+v); },
usdc: function (v) { return v === '' || v == null ? { text: '—' } : { text: (+v < 0 ? '-' : '') + '$' + d3.format(',.2f')(Math.abs(+v)), cls: +v < 0 ? 'onr-neg' : '' }; },
pct: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.1f')(+v) + '%' }; },
pct2: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.2f')(+v) + '%' }; },
dec1: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.1f')(+v) }; },
pct0: function (v) { return { text: v === '' || v == null ? '—' : d3.format('d')(+v) + '%' }; },
dec2: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.2f')(+v) }; },
num: function (v) { return { text: v === '' || v == null ? '—' : d3.format(',')(+v) }; },
mdate: function (v) { return { text: planMonths(v) }; },
text: function (v) { return { text: v === '' || v == null ? '—' : String(v) }; }
};
dash.draw('rtab', function (tb) {
var table = tb.closest('table');
var d = dash.data(table.getAttribute('data-source'));
var ths = Array.prototype.slice.call(table.querySelectorAll('thead th'));
if (d.status !== 'ok') {
if (d.status === 'error') {
var er = document.createElement('tr'), ec = document.createElement('td');
ec.colSpan = ths.length; ec.className = 'onr-left'; ec.textContent = 'This table failed to load.';
er.appendChild(ec); tb.replaceChildren(er);
} else tb.replaceChildren();
return;
}
var key = table.getAttribute('data-row-key');
var flt = (tb.getAttribute('data-filter') || '').split('=');
var grp = tb.getAttribute('data-group');
var strong = tb.getAttribute('data-strong');
var out = [], last = null;
d.data.forEach(function (r) {
if (flt.length === 2 && String(r[flt[0]]) !== flt[1]) return;
if (grp && r[grp] !== last) {
var g = document.createElement('tr'), gc = document.createElement('td');
g.className = 'onr-group'; gc.colSpan = ths.length; gc.textContent = r[grp];
g.appendChild(gc); out.push(g); last = r[grp];
}
var tr = document.createElement('tr');
tr.setAttribute('data-key', r[key]);
if (strong && strong.split(' ').indexOf(String(r[key])) > -1) tr.className = 'onr-strong';
ths.forEach(function (th) {
var c = (RT[th.getAttribute('data-fmt')] || RT.text)(r[th.getAttribute('data-field')]);
var td = document.createElement('td');
td.textContent = c.text;
var cls = ((th.getAttribute('data-cls') || '') + ' ' + (c.cls || '')).trim();
if (cls) td.className = cls;
if (table.classList.contains('onr-pairs')) td.setAttribute('data-l', th.textContent);
tr.appendChild(td);
});
out.push(tr);
});
tb.replaceChildren.apply(tb, out);
});
// v43: the calculator on Today. Each account: max loss, the day's money, the most contracts; its evaluation's target, best-day rule,
// largest stop and most contracts. The same sizing, order and budget as the indicator (account.funded_size, account.eval_bracket).
var FIT = {
L25: { mll: 1000, cap: 600, fmax: 10, target: 1250, cons: 0.4, ecap: 600, emax: 20, skip: 1, closer: 1 },
L50: { mll: 2000, cap: 1200, fmax: 20, target: 3000, cons: 0.4, ecap: 1200, emax: 40 },
L100: { mll: 3000, cap: 1800, fmax: 30, target: 6000, cons: 0.4, ecap: 1800, emax: 60 },
L150: { mll: 4500, cap: 2700, fmax: 40, target: 9000, cons: 0.4, ecap: 2700, emax: 100 },
T25: { mll: 1000, cap: 500, fmax: 6, target: 2000, cons: 0.5, ecap: 500, emax: 20, skip: 1 },
T50S: { mll: 2000, cap: 1000, fmax: 6, target: 4000, cons: 0.5, ecap: 1000, emax: 40 },
T100S: { mll: 4000, cap: 2000, fmax: 10, target: 8000, cons: 0.5, ecap: 2000, emax: 100 },
T150S: { mll: 6000, cap: 3000, fmax: 10, target: 12000, cons: 0.5, ecap: 3000, emax: 150 },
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
var least = (a.closer ? 50 : 200) * m, room = cushion < least ? 0 : Math.min(a.cap, cushion - 10 * m);
var tp = a.target * a.cons, en = Math.max(1, Math.min(a.emax, Math.floor((a.ecap + tp) / (adr * 2) + 0.5)));
return { adr: adr, m: m, n: n, room: room, least: least, skip: a.skip, closer: a.closer, en: en, es: (a.ecap - en) / (2 * en), et: tp / (2 * en) };
}
dash.draw('fit', function (el) {
var f = fitNow();
if (!f) { el.textContent = '—'; return; }
el.textContent = {
n: function () { return f.room ? d3.format('d')(f.n) : 'none'; },
room: function () { return f.room ? money(Math.round(f.room)) : 'none, the cushion is under ' + money(f.least); },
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
if (i === 0 && f.skip) return 'skipped';
var what = i < 2 ? 'trade' : drive ? "the drive's side" : 'both sides', pts = (f.room - used - f.n) / (2 * f.n);
if (used + g.risk <= f.room) { used += g.risk; return what; }
if (!f.closer || !(pts >= 19)) return 'no room';
used += pts * 2 * f.n;
return what + ', stop ' + d3.format(',.0f')(pts);
});
};
var days = [day(true, true), day(true, false), day(false, true), day(false, false)];
rowsInto(tb, legs.map(function (g, i) { return { g: g, i: i }; }), {
key: function (r) { return r.g.name; },
values: function (r) {
return [{ text: r.g.name, cls: 'onr-left' }].concat(days.map(function (c) {
return { text: c[r.i], cls: 'onr-left' + (/^(no room|skipped|–)$/.test(c[r.i]) ? ' onr-dim' : '') };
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
var d = dash.data('go_limit');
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
dash.draw('chart-go-months', function (el) {
var d = dash.data('go_months');
if (d.status !== 'ok') return notReady(el, d);
var at = function (month) { return new Date(Date.UTC(2000, month, 1)); };
var of = function (t) { return (t.getUTCFullYear() - 2000) * 12 + t.getUTCMonth(); };
var line = function (k, i) { return { rows: d.data.map(function (r) { return { x: at(+r.month), y: +r[k] }; }), color: dash.colors[i] || dash.colors[0] }; };
lineChart(el, {
label: 'Money typically made after each of 36 months with $1,000 of your own money and an evaluation every 7 trading days: the full edge with the range of 8 in 10 histories, a quarter of the edge gone, half of it gone',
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
var keys = [['full_usd', 'full edge'], ['quarter_usd', 'a quarter gone'], ['half_usd', 'half gone'], ['none_usd', 'all gone']];   // the last two lie on each other: one line, both in the tip
lineChart(el, {
label: 'What the firms\' accounts typically bring in all after 1 to 10 years with $1,000 of your own money: the full edge, a quarter of it gone, half of it gone or more',
series: keys.slice(0, 3).map(function (k, i) { return { rows: d.data.map(function (r) { return { x: at(+r.year), y: +r[k[0]] }; }), color: dash.colors[i] || dash.colors[0] }; }),
xticks: ((el.clientWidth || 600) < 520 ? [1, 4, 7, 10] : d3.range(1, 11)).map(at), fx: function (t) { return 'Year ' + (t.getUTCFullYear() - 2000); },
tip: function (i) { var r = d.data[i]; return 'After year ' + r.year + ': ' + keys.map(function (k) { return k[1] + ' ' + money(+r[k[0]]); }).join(' · '); }
});
});
// v43: the Pictures page: every page as pictures, small ones first; a click shows one large
var bigShot = '';
var shotsNow = function () {   // the chosen view's pictures, in the order of the pages
var d = dash.data('pictures'), pick = document.querySelector('#shots-view'), view = pick ? pick.value : 'computer';
return d.status === 'ok' ? d.data.filter(function (r) { return r.view === view && /^\/_blob\/[0-9a-f]{32}$/.test(r.picture) && /^\/_blob\/[0-9a-f]{32}$/.test(r.small); }) : [];
};
var shotAt = function (rows) { return Math.max(0, rows.findIndex(function (r) { return r.id === bigShot; })); };
var shotWords = function (r) { return r.name + ', picture ' + r.part + ' of ' + r.parts; };
var shotImg = function (src, r, scale) {
var i = document.createElement('img');
i.loading = src === r.small ? 'eager' : 'lazy';   // the large one waits until it is opened
i.decoding = 'async';
i.alt = shotWords(r);
i.width = Math.round(+r.width_px * scale);
i.height = Math.round(+r.height_px * scale);
i.src = src;
return i;
};
dash.draw('shots', function (el) {
var d = dash.data('pictures'), rows = shotsNow();
if (d.status !== 'ok') return notReady(el, d);
var made = rows.map(function (r) { return r.picture; }).join(' ');
if (el.firstElementChild && el.getAttribute('data-made') === made) return;   // only the width changed
el.setAttribute('data-made', made);
el.replaceChildren.apply(el, Array.from(d3.group(rows, function (r) { return r.page; }), function (g) {
var box = document.createElement('div'), h = document.createElement('h3'), a = document.createElement('a'), row = document.createElement('div');
box.className = 'onr-block';
a.href = '#' + encodeURIComponent(g[0]);
a.textContent = g[1][0].name;
h.appendChild(a);
row.className = 'onr-shots' + (g[1][0].view === 'phone' ? ' onr-shots-phone' : '');
g[1].forEach(function (r) {
var b = document.createElement('button');
b.type = 'button';
b.className = 'onr-shot';
b.setAttribute('data-id', r.id);
b.appendChild(shotImg(r.small, r, 0.2));
row.appendChild(b);
});
box.append(h, row);
return box;
}));
});
dash.draw('shot-name', function (el) {
var rows = shotsNow(), r = rows[shotAt(rows)];
el.textContent = r ? shotWords(r) : '—';
});
dash.draw('shot-big', function (el) {
var rows = shotsNow(), r = rows[shotAt(rows)];
if (!r) { el.replaceChildren(); return; }
if (el.firstElementChild && el.getAttribute('data-made') === r.picture) return;
el.setAttribute('data-made', r.picture);
el.replaceChildren(shotImg(r.picture, r, 0.5));   // two picture dots for each dot of the page
el.scrollTop = 0;
});
var bigNow = function (id) { bigShot = id; dash.draw('shot-big'); dash.draw('shot-name'); };
var bigStep = function (by) { var rows = shotsNow(), n = rows.length; if (n) bigNow(rows[(shotAt(rows) + by + n) % n].id); };
document.querySelectorAll('#shots-view').forEach(function (el) { el.addEventListener('change', function () { bigShot = ''; dash.draw('shots'); dash.draw('shot-big'); dash.draw('shot-name'); }); });
document.querySelectorAll('#shot-big').forEach(function (box) {
var real = box.querySelector('#shot-real');
document.querySelectorAll('#shots').forEach(function (el) {
el.addEventListener('click', function (ev) {
var b = ev.target.closest('.onr-shot');
if (!b) return;
bigNow(b.getAttribute('data-id'));
if (!box.open) box.showModal();
});
});
box.addEventListener('click', function (ev) {
var b = ev.target.closest('button');
if (ev.target === box || (b && b.id === 'shot-close')) return box.close();
if (b && b.id === 'shot-prev') bigStep(-1);
if (b && b.id === 'shot-next') bigStep(1);
if (b && b === real) { var on = box.classList.toggle('onr-real'); real.setAttribute('aria-pressed', on ? 'true' : 'false'); }
});
box.addEventListener('keydown', function (ev) {
if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
if (box.classList.contains('onr-real') && ev.target.id === 'shot-box') return;   // there the arrows move the picture
ev.preventDefault();
bigStep(ev.key === 'ArrowRight' ? 1 : -1);
});
});
// v48: the ONR Morning page: this indicator (first colour) next to your plan (second)
var whole = function (v) { return money(Math.round(+v)); };
dash.draw('chart-am-years', function (el) {
var d = dash.data('am_years');
if (d.status !== 'ok') return notReady(el, d);
pairBars(el, yearRows(d).map(function (r) {
return { x: r.year, a: +r.funded_usd, b: +r.book_usd, tip: r.year + ': ONR Morning ' + whole(r.funded_usd) + ' (' + r.won + ' trades won, ' + r.even + ' even, ' + r.lost + ' lost) · your plan ' + whole(r.book_usd) };
}), { label: 'What one funded account\'s trades made in each year from 2011 to 2026, at today\'s prices: ONR Morning v1 against your plan', fy: kfmt });
});
function amPercent(el, a, b, words) {
var d = dash.data('am_accounts');
if (d.status !== 'ok') return notReady(el, d);
pairBars(el, yearRows(d).map(function (r) {
return { x: r.year, a: +r[a], b: +r[b], tip: r.year + ': ONR Morning ' + d3.format('.1f')(+r[a]) + '% · your plan ' + d3.format('.1f')(+r[b]) + '%' };
}), { label: words + ', by the year they started, 2011 to 2026: ONR Morning v1 against your plan', fy: function (v) { return v + '%'; } });
}
dash.draw('chart-am-pass', function (el) { amPercent(el, 'pass_pct', 'book_pass_pct', 'Share of evaluations that pass'); });
dash.draw('chart-am-paid', function (el) { amPercent(el, 'paid_pct', 'book_paid_pct', 'Share of funded accounts that pay at least once'); });
function amLines(el, rows, label, fromZero) {
if (rows.length < 2) { el.replaceChildren(); el.textContent = '—'; return; }
var at = rows.map(function (r) { return pd(r.date); });
var base = [fromZero ? +rows[0].running_usd - +rows[0].funded_usd : 0, fromZero ? +rows[0].book_running_usd - +rows[0].book_usd : 0];
var line = function (k, i) { return { rows: rows.map(function (r, j) { return { x: at[j], y: +r[k] - base[i] }; }), color: dash.colors[i] || dash.colors[0] }; };
var s = [line('running_usd', 0), line('book_running_usd', 1)];
lineChart(el, { label: label, series: s, tip: function (i) {
var r = rows[i];
return fday(at[i]) + ': ONR Morning ' + whole(s[0].rows[i].y) + ' (that day ' + whole(r.funded_usd) + ') · your plan ' + whole(s[1].rows[i].y) + ' (that day ' + whole(r.book_usd) + ')';
} });
}
dash.draw('chart-am-run', function (el) {
var d = dash.data('am_days');
if (d.status !== 'ok') return notReady(el, d);
amLines(el, d.data, 'Running total of one funded account\'s trades since January 2011, at today\'s prices: ONR Morning v1 against your plan', false);
});
dash.draw('chart-am-heat', function (el) {
var d = dash.data('am_months');
if (d.status !== 'ok') return notReady(el, d);
var years = Array.from(new Set(d.data.map(function (r) { return r.month.slice(0, 4); }))), cellH = 22, gap = 2, top = 18;
var f = frame(el, 'What one funded account\'s trades with ONR Morning v1 made in every month from January 2011 to December 2026, at today\'s prices', top + years.length * (cellH + gap) + 2);
var ml = widest(f.svg, ['2026']) + 10, cw = (f.w - ml - 2) / 12;
var vmax = d3.quantile(d.data.map(function (r) { return Math.abs(+r.funded_usd); }).sort(d3.ascending), 0.95) || 1;
var mname = d3.utcFormat('%b'), mlong = d3.utcFormat('%B %Y');
var strength = function (r) { return Math.min(1, Math.abs(+r.funded_usd) / vmax); };
var left = function (r) { return ml + (+r.month.slice(5) - 1) * cw; }, high = function (r) { return top + years.indexOf(r.month.slice(0, 4)) * (cellH + gap); };
f.svg.append('g').selectAll('text').data(d3.range(12)).join('text')
.attr('x', function (i) { return ml + cw * i + cw / 2; }).attr('y', 12).attr('text-anchor', 'middle')
.text(function (i) { var s = mname(new Date(Date.UTC(2020, i, 1))); return cw >= 30 ? s : s.slice(0, 1); });
f.svg.append('g').selectAll('text').data(years).join('text')
.attr('x', ml - 8).attr('y', function (y, i) { return top + i * (cellH + gap) + cellH / 2; }).attr('dy', '0.32em').attr('text-anchor', 'end').text(function (y) { return y; });
f.svg.append('g').selectAll('rect').data(d.data).join('rect')
.attr('x', function (r) { return left(r) + 1; }).attr('y', high).attr('width', Math.max(1, cw - 2)).attr('height', cellH).attr('rx', 3)
.style('fill', function (r) { return +r.funded_usd >= 0 ? dash.colors[0] : 'var(--color-bad)'; })
.style('fill-opacity', function (r) { return 0.12 + 0.88 * strength(r); })
.on('pointermove', function (ev, r) { showTip(el, f, ev, mlong(pd(r.month + '-01')) + ': ' + whole(r.funded_usd) + ', ' + r.trades + ' trades · your plan ' + whole(r.book_usd)); })
.on('pointerleave', function () { f.tip.style('opacity', 0); });
if (cw >= 46) {
f.svg.append('g').selectAll('text').data(d.data).join('text')
.attr('x', function (r) { return left(r) + cw / 2; }).attr('y', function (r) { return high(r) + cellH / 2; })
.attr('dy', '0.32em').attr('text-anchor', 'middle').style('pointer-events', 'none')
.style('fill', function (r) { return strength(r) > 0.55 ? '#fff' : 'var(--color-fg)'; })
.text(function (r) { var v = +r.funded_usd; return (v < 0 ? '-' : '') + '$' + d3.format('.2~s')(Math.abs(v)); });
}
});
var amYear = function () { var s = document.querySelector('#am-pick'); return s ? s.value : '2026'; };
var ofYear = function (rows, k) { var y = amYear(); return rows.filter(function (r) { return r[k].slice(0, 4) === y; }); };
dash.draw('am-year', function (el) { el.textContent = amYear(); });
dash.draw('chart-am-pick-days', function (el) {
var d = dash.data('am_days');
if (d.status !== 'ok') return notReady(el, d);
amLines(el, ofYear(d.data, 'date'), 'Running total of one funded account\'s trades during ' + amYear() + ', at today\'s prices: ONR Morning v1 against your plan', true);
});
dash.draw('chart-am-pick-months', function (el) {
var d = dash.data('am_months');
if (d.status !== 'ok') return notReady(el, d);
var mname = d3.utcFormat('%b'), mlong = d3.utcFormat('%B %Y');
pairBars(el, ofYear(d.data, 'month').map(function (r) {
var t = pd(r.month + '-01');
return { x: mname(t), a: +r.funded_usd, b: +r.book_usd, tip: mlong(t) + ': ONR Morning ' + whole(r.funded_usd) + ' (' + r.trades + ' trades) · your plan ' + whole(r.book_usd) };
}), { label: 'What one funded account\'s trades made in each month of ' + amYear() + ', at today\'s prices: ONR Morning v1 against your plan', fy: kfmt });
});
dash.draw('am-pick-rows', function (tb) {
var d = dash.data('am_trades');
if (d.status !== 'ok') { tb.replaceChildren(); return; }
var usd = function (v) { return v ? signed(+v) : { text: '–' }; };
rowsInto(tb, ofYear(d.data, 'date'), { key: function (r) { return r.id; }, values: function (r) {
return [{ text: fshort(pd(r.date)) }, { text: r.trade }, { text: r.side }, usd(r.funded_usd), { text: r.ended, cls: 'onr-left onr-kind' }, { text: r.time_in }, { text: r.time_out || '–' },
usd(r.eval_usd), { text: r.eval_mnq || '–' }, { text: r.eval_ended, cls: 'onr-left onr-kind' }];
} });
});
document.querySelectorAll('#am-pick').forEach(function (el) {
el.addEventListener('change', function () { ['am-year', 'chart-am-pick-days', 'chart-am-pick-months', 'am-pick-rows'].forEach(function (n) { dash.draw(n); }); });
});
})();
// the tabs, links into other pages and the opening hash (inline in the page until v36)
(function () {
var tabs = Array.prototype.slice.call(document.querySelectorAll('.onr-tabs [role="tab"]'));
var pages = tabs.map(function (t) { return document.getElementById(t.getAttribute('aria-controls')); });
function show(id, focusTab) {
var ok = false;
tabs.forEach(function (t, i) {
var on = t.getAttribute('aria-controls') === id;
ok = ok || on;
t.setAttribute('aria-selected', on ? 'true' : 'false');
t.tabIndex = on ? 0 : -1;
if (pages[i]) pages[i].hidden = !on;
if (on && focusTab) t.focus();
});
return ok;
}
function fold(d) {   // what is folded away is drawn when it is opened: its hundreds of rows would slow the tab down
Array.prototype.forEach.call(d.children, function (c) { if (c.tagName !== 'SUMMARY') c.hidden = !d.open; });
}
document.querySelectorAll('details.onr-details').forEach(function (d) {
fold(d);
d.addEventListener('toggle', function () { fold(d); });
});
function go(id) {
var el = id ? document.getElementById(id) : null;
if (!el) return false;
var page = el.closest('.onr-page');
if (!page) return false;
show(page.id);
dash.setLink(id);
var d = el.closest('details');
if (d && d !== el) { d.open = true; fold(d); }
if (el !== page) requestAnimationFrame(function () { el.scrollIntoView({ block: 'start' }); });
return true;
}
tabs.forEach(function (t, i) {
t.addEventListener('click', function () { go(t.getAttribute('aria-controls')); });
t.addEventListener('keydown', function (ev) {
var j = ev.key === 'ArrowRight' ? (i + 1) % tabs.length : ev.key === 'ArrowLeft' ? (i - 1 + tabs.length) % tabs.length
: ev.key === 'Home' ? 0 : ev.key === 'End' ? tabs.length - 1 : -1;
if (j < 0) return;
ev.preventDefault();
var id = tabs[j].getAttribute('aria-controls');
show(id, true);
dash.setLink(id);
});
});
document.addEventListener('click', function (ev) {
var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
if (a && go(decodeURIComponent(a.getAttribute('href').slice(1)))) ev.preventDefault();
});
var start = '';
try { start = decodeURIComponent((location.hash || '').slice(1)); } catch (e) { start = ''; }
if (!go(start)) show('today');
var before = null;
window.addEventListener('beforeprint', function () {
if (!before) before = pages.map(function (p) { return p.hidden; });
pages.forEach(function (p) { p.hidden = false; });
});
window.addEventListener('afterprint', function () {
if (before) pages.forEach(function (p, i) { p.hidden = before[i]; });
before = null;
});
// an indicator's code: shown, and copied only if every character is there. Yours, and the fixed copy of your friend's
[['code', 'indicator_code', 'dec23_numbers'], ['am-code', 'am_code', 'am_numbers']].forEach(function (c) {
var name = c[0], codeSaid = '';
function codeText() {
var d = dash.data(c[1]);
return d.status === 'ok' ? d.data.map(function (r) { return String(r.code).slice(1); }).join('\n') + '\n' : '';
}
function codeWhole(s) {   // the number of characters and a sum over all of them, as the file has them
var d = dash.data(c[2]), want = {}, sum = 0;
if (d.status !== 'ok') return false;
d.data.forEach(function (r) { want[r.id] = +r.value; });
for (var i = 0; i < s.length; i++) sum = (sum * 31 + s.charCodeAt(i)) % 4294967296;
return s.length > 0 && s.length === want.code_chars && sum === want.code_check;
}
dash.draw(name, function (el) { var s = codeText(); if (el.textContent !== s) el.textContent = s; });
dash.draw(name + '-said', function (el) {
var s = codeText();
el.textContent = codeSaid || (!s ? '—' : codeWhole(s) ? 'All lines are here.' : 'The code did not load completely. Reload the page before you copy it.');
});
document.querySelectorAll('#' + name + '-copy').forEach(function (b) {
b.addEventListener('click', function () {
var s = codeText(), say = function (t) { codeSaid = t; dash.draw(name + '-said'); };
if (!codeWhole(s)) return say('The code did not load completely. Reload the page before you copy it.');
var byHand = function () {
window.getSelection().selectAllChildren(document.getElementById(name + '-box'));
say('Your browser blocked the copy. The code is selected now: press Cmd+C (Ctrl+C on Windows).');
};
try { navigator.clipboard.writeText(s).then(function () { say('Copied. Paste it into the Pine Editor.'); }, byHand); } catch (e) { byHand(); }
});
});
});
})();
