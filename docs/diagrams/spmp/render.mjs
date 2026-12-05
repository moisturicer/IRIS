// Render the SPMP v1.0 figures (IR-1357): src/*.mjs -> png/*.png
//
//   cd docs/diagrams/section-d/tools && npm ci
//   cd ../../spmp && node render.mjs            (or name some: node render.mjs SPMP-4)
//   DIAGRAM_SRC=../spmp-v2/src DIAGRAM_OUT=../spmp-v2/png node render.mjs   (SPMP v2.0, IR-1368)
//
// The sources hold only data. Colours, sizes and the typeface come from Section D's style.mjs,
// and its installed packages are reused, so these figures match the other documents'.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { PAGE, COLOR, TONE, FONT, STROKE } from '../section-d/tools/style.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TOOLS = path.join(HERE, '..', 'section-d', 'tools');
const SRC = globalThis.process.env.DIAGRAM_SRC ? path.resolve(globalThis.process.env.DIAGRAM_SRC) : path.join(HERE, 'src');
const OUT = globalThis.process.env.DIAGRAM_OUT ? path.resolve(globalThis.process.env.DIAGRAM_OUT) : path.join(HERE, 'png');
const req = createRequire(path.join(TOOLS, 'package.json'));
const opentype = req('opentype.js');
const { Resvg } = req('@resvg/resvg-js');
const FONTS = ['Inter_400Regular.ttf', 'Inter_600SemiBold.ttf']
  .map((f) => path.join(TOOLS, 'node_modules', '@expo-google-fonts', 'inter', f));
const ab = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);
const [REG, BOLD] = FONTS.map((f) => opentype.parse(ab(fs.readFileSync(f))));
const tw = (s, size, bold) => (bold ? BOLD : REG).getAdvanceWidth(String(s), size);
const lh = (size) => size * FONT.lineHeight;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function wrap(text, size, w, bold) {
  const out = [];
  for (const para of String(text).split('\n')) {
    let line = '';
    for (const word of para.split(' ')) {
      const t = line ? `${line} ${word}` : word;
      if (line && tw(t, size, bold) > w) { out.push(line); line = word; } else line = t;
    }
    out.push(line);
  }
  const wide = out.find((l) => tw(l, size, bold) > w + 0.5);
  if (wide) throw new Error(`text does not fit ${w}: "${wide}"`);
  return out;
}
const text = (lines, x, y, size, { bold = false, fill = COLOR.ink, anchor = 'start' } = {}) => lines.map((l, i) =>
  `<text x="${x}" y="${y + size * 0.82 + i * lh(size)}" font-size="${size}" font-weight="${bold ? 600 : 400}" fill="${fill}" text-anchor="${anchor}">${esc(l)}</text>`).join('');
const PX = 7, PY = 7;

// A box is measured first, so a row can share one height, then drawn.
function measure(b, w) {
  const head = wrap(b.label, FONT.node, w - 2 * PX, true);
  const sub = b.sub ? wrap(b.sub, FONT.body, w - 2 * PX) : [];
  return { head, sub, h: 2 * PY + head.length * lh(FONT.node) + (sub.length ? 3 + sub.length * lh(FONT.body) : 0) };
}
function drawBox(b, x, y, w, h, { left = false } = {}) {
  const m = measure(b, w);
  const t = TONE[b.tone || 'core'];
  const ax = left ? x + PX : x + w / 2;
  const anchor = left ? 'start' : 'middle';
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="3" fill="${t.fill}" stroke="${t.stroke}" stroke-width="${STROKE.node}"${b.dash ? ' stroke-dasharray="4 3"' : ''}/>`
    + text(m.head, ax, y + PY, FONT.node, { bold: true, anchor })
    + text(m.sub, ax, y + PY + m.head.length * lh(FONT.node) + 3, FONT.body, { anchor });
}
const line = (pts, { dash = false, arrow = false } = {}) =>
  `<polyline points="${pts.map((p) => p.join(',')).join(' ')}" fill="none" stroke="${COLOR.line}" stroke-width="${STROKE.edge}"${dash ? ' stroke-dasharray="4 3"' : ''}${arrow ? ' marker-end="url(#a)"' : ''}/>`;

function rowOf(boxes, x0, width, gap) {
  const units = boxes.reduce((s, b) => s + (b.span || 1), 0);
  const u = (width - gap * (boxes.length - 1)) / units;
  let x = x0;
  const cells = boxes.map((b) => { const c = { b, x, w: u * (b.span || 1) }; x += c.w + gap; return c; });
  return { cells, h: Math.max(...cells.map((c) => measure(c.b, c.w).h)) };
}

// Rows of boxes. Each link leaves the bottom of one box and enters the top of another.
function tiers(d, W, y) {
  let s = '';
  const at = {};
  for (const t of d.tiers) {
    if (t.label) { s += text([t.label], PAGE.margin, y, FONT.body, { bold: true, fill: COLOR.muted }); y += lh(FONT.body) + 4; }
    const inset = t.inset || 0;
    const { cells, h } = rowOf(t.boxes, PAGE.margin + inset, W - 2 * PAGE.margin - 2 * inset, t.gap || 10);
    for (const c of cells) { s += drawBox(c.b, c.x, y, c.w, h); at[c.b.id] = { x: c.x, y, w: c.w, h, cx: c.x + c.w / 2 }; }
    y += h + (t.after ?? 30);
  }
  for (const l of d.links || []) {
    const a = at[l.from], b = at[l.to];
    if (l.side) { const yy = a.y + a.h / 2; s += line([[a.x + a.w, yy], [b.x, yy]], { arrow: true }); continue; }
    if (l.straight) { s += line([[a.cx, a.y + a.h], [a.cx, b.y]], l); continue; }
    const midY = b.y - (l.drop ?? 13);
    const bx = l.at === undefined ? b.cx : b.x + b.w * l.at;
    const ax = l.leave === undefined ? a.cx : a.x + a.w * l.leave;
    s += line([[ax, a.y + a.h], [ax, midY], [bx, midY], [bx, b.y]], { dash: l.dash, arrow: l.arrow });
  }
  return { s, y: y - 18 };
}

function wbs(d, W, y) {
  let s = '';
  const M = PAGE.margin, gap = 8;
  const cw = (W - 2 * M - gap * (d.phases.length - 1)) / d.phases.length;
  const root = { label: d.root, tone: 'plain' };
  const rw = 280, rh = measure(root, rw).h;
  s += drawBox(root, W / 2 - rw / 2, y, rw, rh);
  const bus = y + rh + 12, hy = bus + 12;
  const hh = Math.max(...d.phases.map((p) => measure(p, cw).h));
  const xs = d.phases.map((_, i) => M + i * (cw + gap));
  s += line([[W / 2, y + rh], [W / 2, bus]]) + line([[xs[0] + cw / 2, bus], [xs.at(-1) + cw / 2, bus]]);
  let maxY = 0;
  d.phases.forEach((p, i) => {
    s += line([[xs[i] + cw / 2, bus], [xs[i] + cw / 2, hy]]) + drawBox(p, xs[i], hy, cw, hh);
    let yy = hy + hh + 8, prev = hy + hh;
    for (const [id, name] of p.items) {
      const b = { label: id, sub: name, tone: 'plain' };
      const h = measure(b, cw - 8).h;
      s += line([[xs[i] + 3, prev], [xs[i] + 3, yy + h / 2], [xs[i] + 8, yy + h / 2]]) + drawBox(b, xs[i] + 8, yy, cw - 8, h, { left: true });
      prev = yy + h / 2;
      yy += h + 6;
    }
    maxY = Math.max(maxY, yy);
  });
  return { s, y: maxY + 4 };
}

function gantt(d, W, y) {
  let s = '';
  const M = PAGE.margin, nameW = 168, keyW = 250, n = d.weeks / d.step;
  const x0 = M + nameW + keyW, cw = (W - M - x0) / n, hh = 18;
  const head = (x, w, label, size = FONT.body, bold = true) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${hh}" fill="${COLOR.panel}" stroke="${COLOR.panelBorder}" stroke-width="0.6"/>`
    + text([label], x + w / 2, y + (hh - size) / 2, size, { bold, anchor: 'middle' });
  s += head(M, nameW, 'Phase') + head(M + nameW, keyW, 'Key tasks');
  for (let i = 0; i < n / 2; i++) s += head(x0 + i * 2 * cw, 2 * cw, `Wk ${i * 4 + 1}–${i * 4 + 4}`);
  y += hh;
  s += head(M, nameW + keyW, '');
  for (let i = 0; i < n; i++) s += head(x0 + i * cw, cw, `${i * 2 + 1}–${i * 2 + 2}`, FONT.edge, false);
  y += hh;
  for (const p of d.phases) {
    const nm = wrap(p.name, FONT.node, nameW - 2 * PX, true), k = wrap(p.tasks, FONT.body, keyW - 2 * PX);
    const h = Math.max(nm.length * lh(FONT.node), k.length * lh(FONT.body)) + 2 * PY;
    const cell = (x, w) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#FFFFFF" stroke="${COLOR.panelBorder}" stroke-width="0.6"/>`;
    s += cell(M, nameW) + cell(M + nameW, keyW)
      + text(nm, M + PX, y + (h - nm.length * lh(FONT.node)) / 2 + 1, FONT.node, { bold: true })
      + text(k, M + nameW + PX, y + (h - k.length * lh(FONT.body)) / 2 + 1, FONT.body);
    for (let i = 0; i < n; i++) s += cell(x0 + i * cw, cw);
    const [a, b] = p.span, bx = x0 + ((a - 1) / d.step) * cw, bw = ((b - a + 1) / d.step) * cw;
    s += `<rect x="${bx + 2}" y="${y + 6}" width="${bw - 4}" height="${h - 12}" rx="3" fill="${TONE.core.stroke}"/>`
      + text([`wk ${a}–${b}`], bx + bw / 2, y + (h - FONT.body) / 2, FONT.body, { bold: true, fill: '#FFFFFF', anchor: 'middle' });
    y += h;
  }
  return { s, y: y + 8 };
}

function process(d, W, y) {
  let s = '';
  const M = PAGE.margin, gap = 18, n = d.phases.length;
  const cw = (W - 2 * M - gap * (n - 1)) / n, xs = d.phases.map((_, i) => M + i * (cw + gap));
  const [ra, rb] = d.repeat.span;
  const gx = xs[ra] - gap / 2 + 1, gw = xs[rb] + cw + gap / 2 - 1 - gx;
  const top = y;
  y += 24;
  const rowH = (k) => Math.max(...d.phases.map((p) => measure(p[k], cw).h));
  const y1 = y, h1 = rowH('act'), y2 = y1 + h1 + 18, h2 = rowH('art'), y3 = y2 + h2 + 18, h3 = rowH('gate');
  const lb = y3 + h3 + 18, bottom = lb + 14, fb = bottom + 16;
  s += `<rect x="${gx}" y="${top}" width="${gw}" height="${bottom - top}" rx="4" fill="${COLOR.panel}" stroke="${COLOR.panelBorder}" stroke-width="${STROKE.group}" stroke-dasharray="5 3"/>`
    + text([d.repeat.label], gx + 8, top + 7, FONT.body, { bold: true, fill: COLOR.muted });
  d.phases.forEach((p, i) => {
    const cx = xs[i] + cw / 2;
    s += drawBox(p.act, xs[i], y1, cw, h1) + drawBox({ ...p.art, tone: 'plain' }, xs[i], y2, cw, h2) + drawBox({ ...p.gate, tone: 'ext' }, xs[i], y3, cw, h3);
    s += line([[cx, y1 + h1], [cx, y2]], { arrow: true }) + line([[cx, y2 + h2], [cx, y3]], { arrow: true });
    if (i < n - 1) s += line([[xs[i] + cw, y1 + h1 / 2], [xs[i + 1], y1 + h1 / 2]], { arrow: true });
  });
  const back = (a, b, yy, label, fill, opts) => {
    const w = tw(label, FONT.edge) + 10;
    return line([[a, y3 + h3], [a, yy], [b, yy], [b, y3 + h3]], { arrow: true, ...opts })
      + `<rect x="${(a + b) / 2 - w / 2}" y="${yy - 7}" width="${w}" height="14" fill="${fill}"/>`
      + text([label], (a + b) / 2, yy - 4.5, FONT.edge, { anchor: 'middle', fill: COLOR.muted });
  };
  s += back(xs[rb] + cw / 2, xs[ra] + cw / 2, lb, d.repeat.back, COLOR.panel, {});
  s += back(xs[n - 1] + cw / 2, xs[ra] + cw / 4, fb, d.feedback, COLOR.paper, { dash: true });
  return { s, y: fb + 18 };
}

function legend(items, W, y) {
  let s = '', x = PAGE.margin;
  for (const it of items) {
    if (it.line) { s += line([[x, y + 5], [x + 22, y + 5]], { dash: it.line === 'dash', arrow: it.arrow }); x += 27; } else {
      const t = TONE[it.tone];
      s += `<rect x="${x}" y="${y}" width="14" height="10" fill="${t.fill}" stroke="${t.stroke}" stroke-width="0.8"/>`;
      x += 19;
    }
    s += text([it.text], x, y + 0.5, FONT.caption, { fill: COLOR.muted });
    x += tw(it.text, FONT.caption) + 16;
  }
  if (x > W) throw new Error('legend does not fit');
  return { s, y: y + 18 };
}

// Dated rows on a month axis: bars (from, to) and milestones (at), ISO dates.
function timeline(d, W, y) {
  let s = '';
  const M = PAGE.margin, nameW = 250, x0 = M + nameW, hh = 18;
  const t0 = Date.parse(d.start), t1 = Date.parse(d.end), X = (iso) => x0 + ((Date.parse(iso) - t0) / (t1 - t0)) * (W - M - x0);
  s += `<rect x="${M}" y="${y}" width="${nameW}" height="${hh}" fill="${COLOR.panel}" stroke="${COLOR.panelBorder}" stroke-width="0.6"/>` + text(['Activity or event'], M + PX, y + (hh - FONT.body) / 2, FONT.body, { bold: true });
  for (let m = 0; m < d.months.length; m++) {
    const a = X(d.months[m][0]), b = m + 1 < d.months.length ? X(d.months[m + 1][0]) : W - M;
    s += `<rect x="${a}" y="${y}" width="${b - a}" height="${hh}" fill="${COLOR.panel}" stroke="${COLOR.panelBorder}" stroke-width="0.6"/>` + text([d.months[m][1]], (a + b) / 2, y + (hh - FONT.body) / 2, FONT.body, { bold: true, anchor: 'middle' });
  }
  y += hh;
  for (const r of d.rows) {
    const nm = wrap(r.name, FONT.body, nameW - 2 * PX, !!r.bold), h = Math.max(22, nm.length * lh(FONT.body) + 10);
    s += `<rect x="${M}" y="${y}" width="${W - 2 * M}" height="${h}" fill="#FFFFFF" stroke="${COLOR.panelBorder}" stroke-width="0.6"/>` + text(nm, M + PX, y + (h - nm.length * lh(FONT.body)) / 2 + 1, FONT.body, { bold: !!r.bold });
    if (r.at) {
      const x = X(r.at), cy = y + h / 2;
      s += `<path d="M${x} ${cy - 6} L${x + 6} ${cy} L${x} ${cy + 6} L${x - 6} ${cy} Z" fill="${TONE[r.tone || 'ext'].stroke}"/>` + text([r.label], x + 10, cy - FONT.edge / 2 - 1, FONT.edge, { fill: COLOR.ink });
    } else {
      const a = X(r.from), b = Math.max(X(r.to), a + 3);
      s += `<rect x="${a}" y="${y + 5}" width="${b - a}" height="${h - 10}" rx="2" fill="${TONE[r.tone || 'core'].stroke}"/>`;
      const right = b + 6 + tw(r.label || '', FONT.edge) <= W - M;
      if (r.label) s += text([r.label], right ? b + 6 : a - 6, y + (h - FONT.edge) / 2, FONT.edge, { fill: COLOR.ink, anchor: right ? 'start' : 'end' });
    }
    y += h;
  }
  return { s, y: y + 8 };
}

const KIND = { tiers, wbs, gantt, process, timeline };
const only = globalThis.process.argv.slice(2);
for (const f of fs.readdirSync(SRC).sort()) {
  const id = f.replace('.mjs', '');
  if (only.length && !only.some((o) => id.startsWith(o))) continue;
  const d = (await import(pathToFileURL(path.join(SRC, f)))).default;
  const W = PAGE[d.format];
  let y = PAGE.margin;
  let s = text([d.title], PAGE.margin, y, FONT.title, { bold: true });
  y += lh(FONT.title) + 8;
  let o = KIND[d.kind](d, W, y);
  s += o.s; y = o.y;
  if (d.legend) { o = legend(d.legend, W, y); s += o.s; y = o.y; }
  const cap = wrap(d.caption, FONT.caption, W - 2 * PAGE.margin);
  s += text(cap, PAGE.margin, y + 2, FONT.caption, { fill: COLOR.muted });
  y += 2 + cap.length * lh(FONT.caption) + PAGE.margin;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${y}" viewBox="0 0 ${W} ${y}" font-family="${FONT.family}"><defs><marker id="a" viewBox="0 0 8 8" refX="7.4" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0.6 0.8 L7.4 4 L0.6 7.2 Z" fill="${COLOR.line}"/></marker></defs><rect width="${W}" height="${y}" fill="${COLOR.paper}"/>${s}</svg>`;
  const png = new Resvg(svg, { fitTo: { mode: 'zoom', value: PAGE.scale }, font: { fontFiles: FONTS, loadSystemFonts: false, defaultFontFamily: FONT.family } }).render().asPng();
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, `${id}.png`), png);
  console.log(id, W, Math.round(y));
}
