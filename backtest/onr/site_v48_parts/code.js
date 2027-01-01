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
