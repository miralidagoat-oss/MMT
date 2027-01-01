// node site_v48_same.js PAGE_DIR: a browser builds the same page from index_packed.html as from index.html (line breaks between two blocks aside, where nothing is shown)
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
(async () => {
  const dir = path.resolve(process.argv[2]), a = fs.readFileSync(dir + '/index.html', 'utf8'), b = fs.readFileSync(dir + '/index_packed.html', 'utf8');
  const br = await chromium.launch(), page = await br.newPage();
  const r = await page.evaluate(([a, b]) => {
    const block = new Set('SECTION DIV H2 H3 H4 P UL OL LI TABLE THEAD TBODY TR FIGURE DETAILS SUMMARY'.split(' ')), dom = (s) => {
      const d = new DOMParser().parseFromString(s, 'text/html'), w = d.createTreeWalker(d, NodeFilter.SHOW_TEXT), out = [];
      while (w.nextNode()) out.push(w.currentNode);
      const isBlock = (n) => !n || (n.nodeType === 1 && block.has(n.tagName));
      out.forEach((n) => { if (/^\n$/.test(n.data) && (block.has(n.parentNode.tagName || '') || n.parentNode.tagName === 'DIALOG') && isBlock(n.previousSibling) && isBlock(n.nextSibling)) n.remove(); });
      return d;
    };
    const x = dom(a), y = dom(b), s = x.documentElement.outerHTML, t = y.documentElement.outerHTML;
    let i = 0; while (i < s.length && s[i] === t[i]) i++;
    return { same: s === t, letters: [s.length, t.length], elements: [x.querySelectorAll('*').length, y.querySelectorAll('*').length], at: s === t ? '' : [s.slice(i - 80, i + 80), t.slice(i - 80, i + 80)] };
  }, [a, b]);
  console.log(JSON.stringify(r)); await br.close(); process.exit(r.same ? 0 : 1);
})();
