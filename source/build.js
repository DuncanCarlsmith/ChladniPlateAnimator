// Build the single-file page ../ChladniPlateAnimator.html.
// Inputs, beside this file: template.html (markup, styles and page script), solver.js (plate solver),
// info.md (text of the information pane, in a small subset of Markdown).
// The solver replaces the marker /*SOLVER*/ and the converted text replaces the marker <!--INFO-->.
const fs = require('fs'), path = require('path');
const here = __dirname;

// Markup of the section that the page fills in for the present plate.
const PRESENT = '<h3>Present plate</h3>\n<p id="plateLine"></p>\n<p id="edgeNote" hidden></p>\n<p id="timing"></p>';

// Convert the subset of Markdown used in info.md: "## " headings, paragraphs, "- " list items,
// [text](url) links, and lines indented by four spaces (equations).
function convert(md) {
  const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const inline = t => esc(t).replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  const out = [];
  let list = false;
  const endList = () => { if (list) { out.push('</ul>'); list = false; } };
  for (const line of md.split('\n')) {
    if (line.startsWith('## ')) {
      endList();
      // The section on the present plate comes just before the acknowledgments, which end the pane.
      if (line.slice(3).trim() === 'Acknowledgments') out.push(PRESENT);
      out.push(`<h3>${inline(line.slice(3).trim())}</h3>`);
    } else if (line.startsWith('- ')) {
      if (!list) { out.push('<ul>'); list = true; }
      out.push(`<li>${inline(line.slice(2))}</li>`);
    } else if (line.startsWith('    ')) {
      endList(); out.push(`<div class="eq">${esc(line.trim())}</div>`);
    } else if (line.trim() !== '') {
      endList(); out.push(`<p>${inline(line.trim())}</p>`);
    }
  }
  endList();
  return out.join('\n');
}

const solver = fs.readFileSync(path.join(here, 'solver.js'), 'utf8');
const info = convert(fs.readFileSync(path.join(here, 'info.md'), 'utf8'));
let page = fs.readFileSync(path.join(here, 'template.html'), 'utf8');
for (const marker of ['/*SOLVER*/', '<!--INFO-->']) if (!page.includes(marker)) throw new Error('marker missing: ' + marker);
page = page.replace('/*SOLVER*/', () => solver).replace('<!--INFO-->', () => info);
const target = path.join(here, '..', 'ChladniPlateAnimator.html');
fs.writeFileSync(target, page);
console.log('wrote', path.basename(target), page.length, 'bytes');
