#!/usr/bin/env python3
"""Main report builder: TOC (multiBuild), then HTML cover rendered via html2poster.js,
merged with pypdf. Follows pdf skill report.md rules."""
import sys, os, subprocess, hashlib
sys.path.insert(0, '/home/z/my-project/skills/pdf/scripts')
from pdf import install_font_fallback

import report_content as RC
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, PageBreak, Spacer,
                                CondPageBreak, HRFlowable)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

FONT_DIR = '/usr/share/fonts'
pdfmetrics.registerFont(TTFont('FreeSerif', f'{FONT_DIR}/truetype/freefont/FreeSerif.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-Bold', f'{FONT_DIR}/truetype/freefont/FreeSerifBold.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-Italic', f'{FONT_DIR}/truetype/freefont/FreeSerifItalic.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-BoldItalic', f'{FONT_DIR}/truetype/freefont/FreeSerifBoldItalic.ttf'))
pdfmetrics.registerFont(TTFont('NotoSerifSC', f'{FONT_DIR}/truetype/noto-serif-sc/NotoSerifSC-Regular.ttf'))
pdfmetrics.registerFont(TTFont('NotoSerifSC-Bold', f'{FONT_DIR}/truetype/noto-serif-sc/NotoSerifSC-Bold.ttf'))
pdfmetrics.registerFont(TTFont('DejaVuSans', f'{FONT_DIR}/truetype/dejavu/DejaVuSansMono.ttf'))
registerFontFamily('FreeSerif', normal='FreeSerif', bold='FreeSerif-Bold',
                   italic='FreeSerif-Italic', boldItalic='FreeSerif-BoldItalic')
registerFontFamily('NotoSerifSC', normal='NotoSerifSC', bold='NotoSerifSC-Bold')
install_font_fallback()

from report_content import (TEXT_MUTED, HEADER_FILL, ACCENT, BORDER, TEXT_PRIMARY, PAGE_BG)

# ---------------- document ----------------
BODY_PDF = 'work/report_body.pdf'
doc = SimpleDocTemplate(BODY_PDF, pagesize=A4,
                        leftMargin=0.7*inch, rightMargin=0.7*inch,
                        topMargin=0.78*inch, bottomMargin=0.78*inch,
                        title='Zippto Night Owl - are late-night orders making or losing money?',
                        author='Z.ai', creator='Z.ai',
                        subject='Data analysis report: midnight-to-4AM delivery pilot, 4 cities, 16 weeks')

class TocDocTemplate(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if hasattr(flowable, 'bookmark_name'):
            level = getattr(flowable, 'bookmark_level', 0)
            text = getattr(flowable, 'bookmark_text', '')
            key = getattr(flowable, 'bookmark_key', '')
            self.notify('TOCEntry', (level, text, self.page, key))

def footer(canvas, doc_):
    canvas.saveState()
    canvas.setFont('FreeSerif', 8)
    canvas.setFillColor(TEXT_MUTED)
    canvas.drawString(0.7*inch, 0.5*inch, 'Zippto Night Owl · unit economics and experiment report')
    canvas.drawRightString(A4[0]-0.7*inch, 0.5*inch, str(doc_.page))
    canvas.restoreState()

story = []
# TOC page
story.append(Paragraph('<b>Contents</b>', ParagraphStyle('TOCT', fontName='FreeSerif-Bold',
             fontSize=16, leading=20, textColor=TEXT_PRIMARY, spaceAfter=10)))
toc = TableOfContents()
toc.levelStyles = [
    ParagraphStyle('TOC0', fontName='FreeSerif-Bold', fontSize=11, leading=16,
                   leftIndent=6, textColor=TEXT_PRIMARY),
    ParagraphStyle('TOC1', fontName='FreeSerif', fontSize=9.5, leading=14,
                   leftIndent=24, textColor=colors.HexColor('#6f7578')),
]
story.append(toc)
story.append(Spacer(1, 18))
story.append(Paragraph('Report scope: 16 weeks of Zippto order data (3 Aug - 22 Nov 2026, '
    '340,249 raw rows), 4 cities, 42,000 customers, a free-night-delivery experiment on all '
    'customers, and the full cost sheet. Sections 2-4 satisfy the data-quality, unit-economics '
    'and 12-question requirements; section 5 is the experiment readout; section 6 carries the '
    'three bonus analyses; section 7 documents where AI helped, how it was checked, and where '
    'it was wrong. A one-page CFO memo is delivered separately.',
    ParagraphStyle('IntroBox', fontName='FreeSerif', fontSize=9.5, leading=14,
                   textColor=TEXT_MUTED, leftIndent=10,
                   borderColor=ACCENT, borderWidth=0.8, borderPadding=8)))
story.append(PageBreak())

for fn in RC.ALL_SECTIONS:
    story.extend(fn())

doc2 = TocDocTemplate(BODY_PDF, pagesize=A4,
                      leftMargin=0.7*inch, rightMargin=0.7*inch,
                      topMargin=0.78*inch, bottomMargin=0.78*inch,
                      title='Zippto Night Owl', author='Z.ai', creator='Z.ai')
doc2.multiBuild(story, onFirstPage=footer, onLaterPages=footer)
print('body built:', BODY_PDF)

# ---------------- cover ----------------
COVER_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;900&family=Playfair+Display:wght@400;700;900&display=swap" rel="stylesheet">
<style>
@page { size: 794px 1123px; margin: 0; }
:root {
  --c-bg: #eff0f1; --c-accent: #3681a6; --c-text: #1a1b1c;
  --c-muted: #6f7578; --c-mid: #334650; --c-surface: #e4e7e8;
}
html, body { margin: 0; padding: 0; width: 794px; height: 1123px;
  background: var(--c-bg); font-family: 'Inter', sans-serif; }
@media screen {
  html { height: auto; display: flex; justify-content: center; min-height: 100vh; background: var(--c-bg); }
  body { transform-origin: top center; scale: min(1, calc(100vw / 794)); margin: 0 auto; }
}
.cover { position: relative; width: 794px; height: 1123px; }
.l1 { position: absolute; inset: 0; overflow: hidden; z-index: 1; }
.l2 { position: absolute; inset: 0; z-index: 2; }
.l3 { position: absolute; inset: 0; z-index: 3; }
.anchor { position: absolute; left: 95px; top: 118px; bottom: 118px; width: 6px;
  background: var(--c-mid); }
.content { position: absolute; left: 143px; right: 76px; top: 0; bottom: 0; }
.kicker { position: absolute; top: 168px; font-size: 15px; font-weight: 300;
  letter-spacing: 3.5px; color: var(--c-accent); text-transform: uppercase; }
.title { position: absolute; top: 226px; font-family: 'Playfair Display', serif;
  font-weight: 900; font-size: 58px; line-height: 1.13; color: var(--c-text); max-width: 560px; }
.title .night { color: var(--c-mid); }
.summary { position: absolute; top: 490px; font-size: 15px; line-height: 1.65;
  color: var(--c-muted); max-width: 470px; }
.meta { position: absolute; top: 792px; font-size: 14px; line-height: 1.9; color: var(--c-text); }
.meta b { color: var(--c-mid); }
.footer { position: absolute; bottom: 64px; left: 143px; right: 76px; font-size: 11px;
  letter-spacing: 2.5px; color: var(--c-muted); text-transform: uppercase; display: flex;
  justify-content: space-between; }
/* The stat sits BELOW the summary as a left-aligned flex row. It must not be
   placed beside it: .stat is a child of .content (which already ends 76px from
   the page edge), so right:76px resolved against .content pushed the block
   ~77px further left than intended, straight onto the summary text. */
.stat { position: absolute; top: 694px; left: 0; display: flex;
  align-items: center; gap: 14px; border-left: 4px solid #92453e; padding-left: 16px; }
.stat .v { font-size: 30px; font-weight: 900; color: var(--c-accent); }
.stat .v.neg { color: #92453e; }
.stat .l { font-size: 11px; color: var(--c-muted); line-height: 1.5; max-width: 300px; }
</style>
</head>
<body>
<div class="cover">
  <div class="l1">
    <div style="position:absolute; right:-3%; top:-12%; width:420px; height:420px;
         border-radius:50%; background: rgba(51,70,80,0.035);"></div>
    <div style="position:absolute; right:-8%; bottom:-16%; width:520px; height:520px;
         border-radius:50%; background: rgba(54,129,166,0.045);"></div>
  </div>
  <div class="l2"><div class="anchor"></div></div>
  <div class="l3">
    <div class="content">
      <div class="kicker">Unit economics · experiment readout · 12 questions</div>
      <div class="title">Are late-night orders<br><span class="night">making or losing</span><br>money?</div>
      <div class="summary">Sixteen weeks of Zippto order data, cleaned and cross-checked by two
        independent implementations, settle the CFO-versus-Growth debate: the night habit is real
        and well-run, but at current volume and a waived fee every night order loses INR 24.
        The report shows why, what the free-delivery experiment really bought, and how to
        restructure the window so it funds itself.</div>
      <div class="meta">
        <b>Dataset</b> zippto_night_owl_v1.1 · 340,249 raw rows · 4 cities · 16 weeks<br>
        <b>Prepared by</b> Analytics - Night Owl working stream<br>
        <b>For</b> CFO and Growth · India AI Open, Round 2 (Data Analyst, Gen AI)
      </div>
      <div class="stat">
        <div class="v neg">-INR 24</div>
        <div class="l">contribution per night order (day: +INR 95)</div>
      </div>
    </div>
    <div class="footer">
      <span>Zippto Night Owl</span>
      <span>23 November 2026</span>
    </div>
  </div>
</div>
</body>
</html>"""
with open('work/cover.html', 'w') as f:
    f.write(COVER_HTML)
subprocess.run(['node', '/home/z/my-project/skills/pdf/scripts/html2poster.js',
                'work/cover.html', '--output', 'work/cover.pdf', '--width', '794px'],
               check=True, capture_output=True)
print('cover built')

# validate cover
r = subprocess.run(['node', '/home/z/my-project/skills/pdf/scripts/cover_validate.js',
                    'work/cover.html'], capture_output=True, text=True)
print('cover_validate:', r.stdout[-200:], r.returncode)

# ---------------- merge ----------------
from pypdf import PdfReader, PdfWriter
A4_W, A4_H = 595.28, 841.89
def norm(page):
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    if abs(w-A4_W) > 0.05 or abs(h-A4_H) > 0.05:
        page.scale_to(A4_W, A4_H)
    return page
writer = PdfWriter()
writer.add_page(norm(PdfReader('work/cover.pdf').pages[0]))
for p in PdfReader(BODY_PDF).pages:
    writer.add_page(norm(p))
writer.add_metadata({'/Title': 'Zippto Night Owl - are late-night orders making or losing money?',
                     '/Author': 'Z.ai', '/Creator': 'Z.ai',
                     '/Subject': 'Unit economics and experiment report, midnight-to-4AM delivery pilot'})
OUT = 'download/zippto_night_owl_report.pdf'
with open(OUT, 'wb') as f:
    writer.write(f)
print('report written:', OUT, os.path.getsize(OUT), 'bytes,',
      len(PdfReader(OUT).pages), 'pages')

# ---------------- QA gate: no text may overlap text on any page ----------------
# Regression guard for the cover bug (stat block colliding with the summary).
# Best-effort: skips silently if PyMuPDF is not installed.
try:
    import fitz
except ImportError:
    fitz = None
if fitz:
    bad = []
    doc = fitz.open(OUT)
    for pno, page in enumerate(doc, 1):
        lines = []
        for b in page.get_text('dict')['blocks']:
            if b['type'] != 0:
                continue
            for ln in b['lines']:
                txt = ''.join(s['text'] for s in ln['spans']).strip()
                if txt:
                    lines.append((fitz.Rect(ln['bbox']), txt))
        for i in range(len(lines)):
            for j in range(i + 1, len(lines)):
                r1, r2 = lines[i][0], lines[j][0]
                if r1.y1 - r2.y0 > 2.5 and r2.y1 - r1.y0 > 2.5:
                    xov = min(r1.x1, r2.x1) - max(r1.x0, r2.x0)
                    if xov > 2:
                        bad.append((pno, lines[i][1][:34], lines[j][1][:34],
                                    round(xov, 1)))
    doc.close()
    if bad:
        raise SystemExit('TEXT OVERLAP DETECTED: ' + repr(bad[:6]))
    print('overlap gate: clean (', len(PdfReader(OUT).pages), 'pages )')
