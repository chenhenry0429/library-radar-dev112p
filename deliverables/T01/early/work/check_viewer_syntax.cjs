const fs = require('fs');
const path = require('path');
const vm = require('vm');
const base = path.join(__dirname, '..', 'outputs', 'github-release', 'library-radar-dev112p', 'A_stone140_应用与业务', 'offline_viewer');
const html = fs.readFileSync(path.join(base, 'index.html'), 'utf8');
let count = 0;
for (const match of html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)) {
  if (match[1].trim()) { new vm.Script(match[1]); count++; }
}
const state = {window:{}};
vm.runInNewContext(fs.readFileSync(path.join(base, 'demo-data.js'), 'utf8'), state, {timeout:1000});
if (!count || !state.window.DEMO_DATA || !state.window.DEMO_DATA.timeline.length) throw new Error('Viewer demo unavailable');
console.log('VIEWER_ASSETS_OK:', count, 'inline script; demo timeline frames:', state.window.DEMO_DATA.timeline.length);
