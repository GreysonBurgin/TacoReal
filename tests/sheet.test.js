// Runs src/js/sheet.js (the part that turns the owner's sheet into facts for the page) with stand-ins for the browser.
//   node tests/sheet.test.js
const fs = require('fs'), vm = require('vm'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, '..', 'src', 'js', 'sheet.js'), 'utf8');
const site = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'src', 'data', 'site.json'), 'utf8'));
const H = { Menu: ['Status', 'Section', 'Item', 'Description', 'Price', 'Starts at', 'Note'], Sections: ['Section', 'Heading on the site', 'Price for every item', 'In the quick links', 'Layout', 'Note under the section'], Hours: ['Day', 'Opens', 'Closes', 'Closed all day'], Info: ['Setting', 'Value', 'Where it shows'] };
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
function tabs(change) {
  const t = { Menu: [H.Menu, ['Live', 'Tacos', 'Carnitas', 'Pork', '$5.95', '', ''], ['Live', 'Fork & knife', 'Quesadilla', '', '11.75', '', '']],
    Sections: [H.Sections, ['Tacos', 'Tacos', '', 'Yes', 'Standard', ''], ['Fork & knife', 'Fork & knife', '', 'Yes', 'Standard', '']],
    Hours: [H.Hours].concat(DAYS.map(d => [d, '11:00 AM', '9:00 PM', ''])), Info: [H.Info, ['Phone', '(303) 443-9468', '']] };
  if (change) change(t); return t;
}
function run(t) {   // as a preview opened from the editor: the tabs are handed over in the browser's storage
  let shown = null; const store = { 'taco-draft': JSON.stringify(t) }, sess = {};
  const el = () => ({ setAttribute() {}, appendChild() {}, style: {} });
  const win = { TACO_SITE: site, TACO_APPLY: d => { shown = d; }, console: { warn() {} } }; win.top = win;
  const ctx = { window: win, location: { search: '?preview=draft', pathname: '/menu.html' }, document: { getElementById: () => null, createElement: el, body: el() },
    sessionStorage: { getItem: k => sess[k] || null, setItem: (k, v) => { sess[k] = v; } }, localStorage: { getItem: k => store[k] || null, setItem() {} }, fetch: () => { throw new Error('no network in tests'); }, Promise, JSON, Date };
  vm.createContext(ctx); vm.runInContext(src, ctx); return shown;
}
let failed = 0; const ok = (n, c) => { if (!c) { failed++; console.log('FAIL  ' + n); } else console.log('ok    ' + n); };

let d = run(tabs());
ok('a plain sheet gives a menu and seven days', d && d.menu.groups.length === 2 && d.hours.length === 7);
ok('section ids come from section names', d.menu.groups[0].id === 'tacos' && d.menu.groups[1].id === 'fork-knife');
ok('no price reaches the page, whatever the sheet holds', JSON.stringify(d.menu).indexOf('price') < 0 && JSON.stringify(d.menu).indexOf('5.95') < 0);

d = run(tabs(t => { t.Menu[1][0] = 'Hidden'; t.Menu[2][0] = 'Hidden'; }));
ok('every item hidden: the menu is shown as empty, not left as it was', d && d.menu && d.menu.groups.length === 0);
d = run(tabs(t => { t.Menu = [H.Menu]; }));
ok('a Menu tab with no rows changes nothing on the page', d && d.menu === undefined);

d = run(tabs(t => { t.Menu[1][4] = ''; }));
ok('an item with no price is on the menu: Live or Hidden decides, not the price', d.menu.groups[0].items[0].name === 'Carnitas');

d = run(tabs());
ok('a sheet without the newer tabs or settings keeps the built-in wording, lists and secret menu', d.texts.hhTime === site.texts.hhTime && JSON.stringify(d.lists) === JSON.stringify(site.lists) && JSON.stringify(d.secret) === JSON.stringify(site.secret));
d = run(tabs(t => { t.Info.push(['Happy hour time', '3 – 5 pm', ''], ['Late happy hour', '', ''], ['Tuesday special', '$3 tacos', '']); }));
ok('wording set in the sheet is used', d.texts.hhTime === '3 – 5 pm' && d.texts.tuesday === '$3 tacos' && d.texts.monday === site.texts.monday);
ok('wording emptied in the sheet is empty on the page, not put back', d.texts.hhLate === '');
d = run(tabs(t => { t.Lists = [['List', 'Label', 'Figure'], ['Catering add-ons', 'Rice', '$3 a head'], ['Event details', 'Patio', '30 guests'], ['Event details', '', '']]; }));
ok('the figure lists come from the sheet, in order, without empty rows', JSON.stringify(d.lists) === JSON.stringify({ catering: [['Rice', '$3 a head']], events: [['Patio', '30 guests']] }));
d = run(tabs(t => { t.Secret = [['Status', 'Group', 'Item', 'Description', 'Note'], ['Live', 'Tacos', 'Philly', 'Steak', ''], ['Hidden', 'Tacos', 'Gone', '', ''], ['Draft', 'Sides', 'Soon', '', ''], ['Live', 'Tacos', 'Matcha', 'Add it', 'No charge']]; }));
ok('the secret menu: Hidden items stay out, groups keep their order, a note is kept', d.secret[0].name === 'Tacos' && d.secret[0].items.length === 2 && d.secret[0].items[1].note === 'No charge' && !JSON.stringify(d.secret).includes('Gone'));
ok('a Draft secret item shows in a preview (this test runs as one)', d.secret[1] && d.secret[1].items[0].name === 'Soon');

d = run(tabs(t => { t.Hours[6][2] = '12:00 AM'; t.Hours[5][2] = '1:00 AM'; }));
ok('midnight closing is kept as the end of the day', d.hours[5].close === '24:00');
ok('closing after midnight is kept', d.hours[4].close === '01:00');
d = run(tabs(t => { t.Hours[2][2] = ''; }));
ok('a half-filled Hours tab never reaches the page', JSON.stringify(d.hours) === JSON.stringify(site.hours));
d = run(tabs(t => { t.Info.push(['Order online link', 'javascript:alert(1)', '']); }));
ok('a link that is not a web address is not used', d.links.order === site.links.order);
d = run(tabs(t => { t.Sections.push(['Tacos!', 'Tacos again', '', 'No', 'Standard', '']); t.Menu.push(['Live', 'Tacos!', 'Duck', '', '6.50', '', '']); }));
ok('two sections never share an id', new Set(d.menu.groups.map(g => g.id)).size === d.menu.groups.length);

console.log(failed ? failed + ' failed' : 'all passed'); process.exit(failed ? 1 : 0);
