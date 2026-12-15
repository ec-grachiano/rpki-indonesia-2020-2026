// Membangun naskah .docx bergaya JTIK dari berkas konten (content.json).
// Pemakaian: node paper.js content.json figdir out.docx
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  ShadingType, BorderStyle, ImageRun, SectionType, LevelFormat, Footer, PageNumber,
} = require('docx');

const [, , contentPath, figDir, out] = process.argv;
const C = JSON.parse(fs.readFileSync(contentPath, 'utf8'));
const FONT = 'Garamond';
const PAGE = { width: 11910, height: 15880 };
const MARGIN = { top: 680, right: 839, bottom: 941, left: 993 };
const FULLW = PAGE.width - MARGIN.left - MARGIN.right; // 10078
const COLW = 4876;

// markup: *italic*, **bold**, ^{sup}, _{sub}, [[placeholder]]
function runs(text, o = {}) {
  const parts = String(text).split(/(\*\*[^*]+\*\*|\*[^*]+\*|\^\{[^}]+\}|_\{[^}]+\}|\[\[.+?\]\])/).filter(Boolean);
  const size = o.size || 24;
  return parts.map((p) => {
    const base = { font: FONT, size, bold: o.bold, italics: o.italics, color: o.color };
    if (p.startsWith('[[')) return new TextRun({ ...base, text: '[' + p.slice(2, -2) + ']', highlight: 'yellow' });
    if (p.startsWith('**')) return new TextRun({ ...base, text: p.slice(2, -2), bold: true });
    if (p.startsWith('*') && p.length > 2) return new TextRun({ ...base, text: p.slice(1, -1), italics: !o.italics });
    if (p.startsWith('^{')) return new TextRun({ ...base, text: p.slice(2, -1), superScript: true });
    if (p.startsWith('_{')) return new TextRun({ ...base, text: p.slice(2, -1), subScript: true });
    return new TextRun({ ...base, text: p });
  });
}
const para = (text, o = {}) => new Paragraph({
  children: runs(text, o),
  alignment: o.align || AlignmentType.JUSTIFIED,
  indent: o.indent === false ? undefined : (o.firstLine ? { firstLine: 284 } : undefined),
  spacing: { before: o.before || 0, after: o.after === undefined ? 0 : o.after, line: o.line || 252 },
  keepNext: !!o.keepNext,
  keepLines: !!o.keepLines,
});

const thin = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };

function table(t, width) {
  // gaya tabel tiga garis (booktabs): garis atas, bawah kepala, bawah
  const n = t.header.length;
  const weights = t.widths || Array(n).fill(1);
  const sum = weights.reduce((a, b) => a + b, 0);
  const cols = weights.map((w) => Math.floor(width * w / sum));
  cols[cols.length - 1] += width - cols.reduce((a, b) => a + b, 0);
  const sz = t.size || 18;
  // keepNext pada setiap baris kecuali baris terakhir menjaga tabel tetap utuh dalam satu halaman
  const mk = (txt, i, head, last) => new TableCell({
    width: { size: cols[i], type: WidthType.DXA },
    borders: { top: head ? thin : none, bottom: head || last ? thin : none, left: none, right: none },
    margins: { top: 30, bottom: 30, left: 60, right: 60 },
    children: String(txt).split('\n').map((l) => new Paragraph({
      children: runs(l, { size: sz, bold: head }),
      alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER,
      spacing: { before: 0, after: 0, line: 228 },
      keepNext: !last,
    })),
  });
  const rows = [new TableRow({ tableHeader: true, children: t.header.map((h, i) => mk(h, i, true, false)) })];
  t.rows.forEach((r, k) => rows.push(new TableRow({ cantSplit: true, children: r.map((c, i) => mk(c, i, false, k === t.rows.length - 1)) })));
  return new Table({ width: { size: width, type: WidthType.DXA }, columnWidths: cols, rows });
}

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function figure(f, width) {
  const file = path.join(figDir, f.file);
  const { w, h } = pngSize(file);
  const wpx = Math.round(width / 15 * (f.scale || 1)); // 15 DXA per px at 96 dpi
  const hpx = Math.round(wpx * h / w);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
      children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: wpx, height: hpx },
        altText: { title: f.caption.slice(0, 60), description: f.alt || f.caption, name: f.file } })] }),
    para(f.caption, { size: 20, align: AlignmentType.CENTER, after: 160 }),
  ];
}

function body(blocks, width) {
  const outp = [];
  for (const b of blocks) {
    if (typeof b === 'string') { outp.push(para(b, { firstLine: true })); continue; }
    if (b.h1) outp.push(para(b.h1, { size: 28, bold: true, align: AlignmentType.LEFT, before: 200, after: 100, keepNext: true }));
    else if (b.h2) outp.push(para(b.h2, { size: 24, bold: true, align: AlignmentType.LEFT, before: 120, after: 60, keepNext: true }));
    else if (b.p) outp.push(para(b.p, { firstLine: b.indent !== false, align: b.left ? AlignmentType.LEFT : undefined }));
    else if (b.eq) outp.push(para(b.eq, { align: AlignmentType.CENTER, before: 60, after: 60 }));
    else if (b.bullets) b.bullets.forEach((t) => outp.push(new Paragraph({ numbering: { reference: 'bul', level: 0 }, children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 0, line: 252 } })));
    else if (b.table) {
      outp.push(para(b.table.caption, { size: 20, align: AlignmentType.CENTER, before: 120, after: 60, keepNext: true }));
      outp.push(table(b.table, b.table.full ? FULLW : COLW));
      if (b.table.note) outp.push(para(b.table.note, { size: 16, align: AlignmentType.LEFT, before: 40, after: 120 }));
      else outp.push(para('', { after: 120 }));
    } else if (b.fig) outp.push(...figure(b.fig, b.fig.full ? FULLW : COLW));
    else if (b.ref) outp.push(new Paragraph({ children: runs(b.ref, { size: 20 }), alignment: AlignmentType.LEFT, indent: { left: 284, hanging: 284 }, spacing: { after: 40, line: 240 } }));
  }
  return outp;
}

// Bagian depan (satu kolom)
const front = [];
front.push(para(C.title, { size: 32, bold: true, align: AlignmentType.CENTER, after: 160, line: 276 }));
front.push(para(C.authors, { size: 24, align: AlignmentType.CENTER, after: 60 }));
C.affiliations.forEach((a) => front.push(para(a, { size: 18, align: AlignmentType.CENTER })));
front.push(para(C.corresponding, { size: 18, align: AlignmentType.CENTER, after: 200 }));
const absCell = (blocks) => new TableCell({
  width: { size: FULLW, type: WidthType.DXA },
  borders: { top: thin, bottom: thin, left: none, right: none },
  margins: { top: 80, bottom: 80, left: 60, right: 60 },
  children: blocks,
});
const absBlocks = [];
for (const a of C.abstracts) {
  absBlocks.push(para(a.label, { size: 20, bold: true, align: AlignmentType.LEFT, after: 40 }));
  absBlocks.push(para(a.text, { size: 20, after: 60, italics: a.italic }));
  absBlocks.push(para(`**${a.kwlabel}:** ${a.keywords}`, { size: 20, after: 160, italics: a.italic }));
}
front.push(new Table({ width: { size: FULLW, type: WidthType.DXA }, columnWidths: [FULLW], rows: [new TableRow({ children: [absCell(absBlocks)] })] }));
front.push(para('', { after: 120 }));

const sectionProps = (cols) => ({
  page: { size: PAGE, margin: MARGIN },
  ...(cols ? { column: { count: 2, space: 246, equalWidth: true } } : {}),
});
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 18 })] })] });

const sections = [{ properties: sectionProps(false), footers: { default: footer }, children: front }];
// Blok dengan full=true (tabel/gambar lebar) memecah naskah menjadi bagian satu kolom tersendiri.
let buf = [];
const flush = () => {
  if (buf.length) sections.push({ properties: { ...sectionProps(true), type: SectionType.CONTINUOUS }, footers: { default: footer }, children: body(buf, COLW) });
  buf = [];
};
for (const b of C.body) {
  const isFull = b && typeof b === 'object' && ((b.table && b.table.full) || (b.fig && b.fig.full));
  if (isFull) {
    flush();
    sections.push({ properties: { ...sectionProps(false), type: SectionType.CONTINUOUS }, footers: { default: footer }, children: body([b], FULLW) });
  } else buf.push(b);
}
flush();

const doc = new Document({
  creator: 'Penulis', title: C.title.replace(/\*/g, ''),
  styles: { default: { document: { run: { font: FONT, size: 24 } } } },
  numbering: { config: [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 284, hanging: 200 } } } }] }] },
  sections,
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(out, b); console.log('wrote', out); });
