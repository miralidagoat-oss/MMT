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
