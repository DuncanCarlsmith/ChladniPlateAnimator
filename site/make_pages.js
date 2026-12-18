// Make the short pages of the display page (index.html) and the caption file of the movie page.
//
// Inputs, relative to this file:
//   overview.md                              text of the first page
//   ../ChladniPlateAnimator_readme.md        the readme; each of its sections becomes one page
//   ../movie/narration_script.md             the narration script
//   ../Chladni Plate Animator walkthrough.srt   captions of the movie
// Outputs: pages/*.html and pages/walkthrough.vtt (the captions in WebVTT form, which browsers read).
// The pages are written from the readme so that the site and the readme cannot differ.
// Usage, in the folder above this one: node site/make_pages.js
const fs = require('fs'), path = require('path');
const here = __dirname, root = path.join(here, '..');

// Name of the movie file, and the sections of the readme with the page made from each.
const MOVIE = 'Chladni Plate Animator walkthrough';
const SECTIONS = [
  { heading: 'Contents of the folder', file: 'contents.html' },
  { heading: 'Programs and versions', file: 'requirements.html' },
  { heading: 'The page', file: 'page.html', title: 'How the page was made' },
  { heading: 'The movie', file: 'movie-making.html', title: 'How the movie was made' },
  { heading: 'History', file: 'history.html', also: 'Acknowledgments' },
];

const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
// Inline markup: code spans first, then links.
const inline = t => esc(t)
  .replace(/`([^`]+)`/g, '<code>$1</code>')
  .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');

// Convert the subset of Markdown used in the readme: headings, paragraphs, bulleted lists with one
// nested level, numbered lists, fenced code blocks, and tables. `shift` lowers every heading level.
function convert(md, shift) {
  const out = [], lines = md.split('\n');
  let stack = [];                      // open lists, innermost last: 'ul' or 'ol'
  const close = depth => { while (stack.length > depth) out.push(`</li></${stack.pop()}>`); };
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.startsWith('```')) {
      // A fenced block is kept as written. Inside a list item it stays inside the item.
      const body = [];
      for (i++; i < lines.length && !lines[i].startsWith('```'); i++) body.push(lines[i]);
      out.push(`<pre><code>${esc(body.join('\n'))}</code></pre>`);
      continue;
    }
    const h = line.match(/^(#{1,4}) (.*)$/);
    if (h) { close(0); const n = Math.min(6, h[1].length + shift); out.push(`<h${n}>${inline(h[2])}</h${n}>`); continue; }
    const item = line.match(/^(\s*)(-|\d+\.) (.*)$/);
    if (item) {
      const depth = item[1].length >= 2 ? 2 : 1, kind = item[2] === '-' ? 'ul' : 'ol';
      if (stack.length > depth) close(depth);
      if (stack.length === depth) out.push('</li>'); else { out.push(`<${kind}>`); stack.push(kind); }
      out.push(`<li>${inline(item[3])}`);
      continue;
    }
    if (line.startsWith('|')) {
      close(0);
      const rows = [];
      for (; i < lines.length && lines[i].startsWith('|'); i++) rows.push(lines[i].split('|').slice(1, -1).map(c => c.trim()));
      i--;
      const head = rows[0], body = rows.slice(2);
      out.push('<table><thead><tr>' + head.map(c => `<th scope="col">${inline(c)}</th>`).join('') + '</tr></thead><tbody>');
      for (const r of body) out.push('<tr>' + r.map(c => `<td>${inline(c)}</td>`).join('') + '</tr>');
      out.push('</tbody></table>');
      continue;
    }
    if (line.trim() === '') continue;
    // A paragraph ends any list, unless it is indented under a list item.
    if (!/^\s/.test(line)) close(0);
    out.push(`<p>${inline(line.trim())}</p>`);
  }
  close(0);
  return out.join('\n');
}

// Wrap converted text as one short page.
function page(title, body, wide) {
  return `<!DOCTYPE html>
<!-- A short page of the Chladni Plate Animator display page, shown in the viewer of index.html.
     Written by site/make_pages.js; change the source text, not this file. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)} | Chladni Plate Animator</title>
<link rel="stylesheet" href="../site.css">
</head>
<body class="page${wide ? ' wide' : ''}">
<main>
${body}
</main>
</body>
</html>
`;
}

fs.mkdirSync(path.join(here, 'pages'), { recursive: true });
const write = (file, text) => { fs.writeFileSync(path.join(here, 'pages', file), text); console.log('wrote pages/' + file); };

// Overview page.
write('overview.html', page('What it is', convert(fs.readFileSync(path.join(here, 'overview.md'), 'utf8'), 0)));

// One page for each listed section of the readme.
const readme = fs.readFileSync(path.join(root, 'ChladniPlateAnimator_readme.md'), 'utf8');
const parts = {};
readme.split(/^## /m).slice(1).forEach(block => { const nl = block.indexOf('\n'); parts[block.slice(0, nl).trim()] = block.slice(nl + 1); });
for (const s of SECTIONS) {
  if (!(s.heading in parts)) throw new Error('section missing from the readme: ' + s.heading);
  let md = `# ${s.title || s.heading}\n` + parts[s.heading];
  if (s.also) md += `\n## ${s.also}\n` + parts[s.also];
  // Headings of the section keep their levels: "###" in the readme is the second level of the page.
  write(s.file, page(s.title || s.heading, convert(md.replace(/^### /gm, '## '), 0)));
}

// Narration script page.
const script = fs.readFileSync(path.join(root, 'movie', 'narration_script.md'), 'utf8');
write('narration.html', page('Narration script', convert(script, 0)));

// Captions in WebVTT form: the header line, and a period in place of the comma in each time.
const srt = fs.readFileSync(path.join(root, MOVIE + '.srt'), 'utf8');
write('walkthrough.vtt', 'WEBVTT\n\n' + srt.replace(/(\d\d:\d\d:\d\d),(\d\d\d)/g, '$1.$2'));

// Movie page.
const movieFile = encodeURIComponent(MOVIE + '.mp4');
write('movie.html', page('The walkthrough movie', `<h1>The walkthrough movie</h1>
<p>The movie has a short account of the physics and then a demonstration of every control of the page. The voice is synthetic. Captions can be switched on in the player.</p>
<video controls preload="metadata">
<source src="../../${movieFile}" type="video/mp4">
<track kind="captions" src="walkthrough.vtt" srclang="en" label="English" default>
</video>
<p><a href="../../${movieFile}" target="_blank" rel="noopener">Open the movie file</a>. The text that is spoken is on the page Narration script.</p>`, true));
