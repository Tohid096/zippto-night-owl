#!/usr/bin/env python3
"""CFO memo - exactly 1 page, no cover (memo exclusion per report.md), cold palette."""
import sys, os
sys.path.insert(0, '/home/z/my-project/skills/pdf/scripts')
from pdf import install_font_fallback
import json
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                KeepTogether, HRFlowable)

# fonts
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
FONT_DIR = '/usr/share/fonts'
pdfmetrics.registerFont(TTFont('FreeSerif', f'{FONT_DIR}/truetype/freefont/FreeSerif.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-Bold', f'{FONT_DIR}/truetype/freefont/FreeSerifBold.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-Italic', f'{FONT_DIR}/truetype/freefont/FreeSerifItalic.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-BoldItalic', f'{FONT_DIR}/truetype/freefont/FreeSerifBoldItalic.ttf'))
pdfmetrics.registerFont(TTFont('DejaVuSans', f'{FONT_DIR}/truetype/dejavu/DejaVuSansMono.ttf'))
registerFontFamily('FreeSerif', normal='FreeSerif', bold='FreeSerif-Bold',
                   italic='FreeSerif-Italic', boldItalic='FreeSerif-BoldItalic')
install_font_fallback()

# ━━ Cascade Palette (design_engine.py palette-cascade --intent cold --mode minimal --seed 7) ━━
PAGE_BG       = colors.HexColor('#eff0f1')
SECTION_BG    = colors.HexColor('#f0f1f2')
CARD_BG       = colors.HexColor('#e4e7e8')
TABLE_STRIPE  = colors.HexColor('#ebedee')
HEADER_FILL   = colors.HexColor('#334650')
COVER_BLOCK   = colors.HexColor('#5a7886')
BORDER        = colors.HexColor('#b8c8cf')
ICON          = colors.HexColor('#52798c')
ACCENT        = colors.HexColor('#3681a6')
ACCENT_2      = colors.HexColor('#b43a4e')
TEXT_PRIMARY  = colors.HexColor('#1a1b1c')
TEXT_MUTED    = colors.HexColor('#6f7578')
SEM_ERROR     = colors.HexColor('#92453e')
SEM_SUCCESS   = colors.HexColor('#46875c')

M = json.load(open('work/metrics.json'))
nb, db = M['margin_by_band']['night'], M['margin_by_band']['day']

doc = SimpleDocTemplate('download/zippto_cfo_memo.pdf', pagesize=A4,
    leftMargin=0.85*inch, rightMargin=0.85*inch, topMargin=0.62*inch, bottomMargin=0.62*inch,
    title='Zippto Night Owl - CFO memo', author='Z.ai', creator='Z.ai',
    subject='One-page decision memo on the midnight-to-4AM delivery pilot')

h1 = ParagraphStyle('H1', fontName='FreeSerif-Bold', fontSize=17, leading=21,
                    textColor=TEXT_PRIMARY, spaceAfter=2)
meta = ParagraphStyle('Meta', fontName='FreeSerif', fontSize=8.5, leading=12,
                      textColor=TEXT_MUTED)
h2 = ParagraphStyle('H2', fontName='FreeSerif-Bold', fontSize=11.5, leading=15,
                    textColor=HEADER_FILL, spaceBefore=10, spaceAfter=3)
body = ParagraphStyle('Body', fontName='FreeSerif', fontSize=9.6, leading=13.6,
                      textColor=TEXT_PRIMARY, alignment=TA_LEFT, spaceAfter=5)
bullet = ParagraphStyle('Bullet', fontName='FreeSerif', fontSize=9.6, leading=13.4,
                        textColor=TEXT_PRIMARY, leftIndent=14, spaceAfter=3.5)
cell = ParagraphStyle('Cell', fontName='FreeSerif', fontSize=8.8, leading=11.6,
                      textColor=TEXT_PRIMARY)
cellb = ParagraphStyle('CellB', fontName='FreeSerif-Bold', fontSize=8.8, leading=11.6,
                       textColor=TEXT_PRIMARY)
cellh = ParagraphStyle('CellH', fontName='FreeSerif-Bold', fontSize=8.6, leading=11,
                       textColor=colors.white)
cellr = ParagraphStyle('CellR', fontName='FreeSerif', fontSize=8.8, leading=11.6,
                       textColor=SEM_ERROR)
cellg = ParagraphStyle('CellG', fontName='FreeSerif', fontSize=8.8, leading=11.6,
                       textColor=SEM_SUCCESS)
cap = ParagraphStyle('Cap', fontName='FreeSerif-Italic', fontSize=8, leading=11,
                     textColor=TEXT_MUTED)

story = []

story.append(Paragraph('MEMORANDUM - stop-the-bleed decision on the night pilot', h1))
story.append(Paragraph('To: CFO · From: Analytics (Night Owl working stream) · '
                       'Date: 23 November 2026 · Re: midnight-to-4AM delivery, 4 cities, 8 weeks in '
                       '(28 Sep - 22 Nov 2026, cleaned delivered orders only)', meta))
story.append(HRFlowable(width='100%', thickness=1.1, color=ACCENT, spaceBefore=4, spaceAfter=8))

story.append(Paragraph(
    '<b>The decision:</b> keep the night window, but <b>stop the free-delivery experiment and '
    'pause Hyderabad and Gurugram nights</b>. Night delivery itself is operationally sound; the '
    'current configuration - four thin cities, a waived fee, and INR 2,300 store-nights - '
    'loses INR 24 on every night order (INR 0.71M over 8 weeks). The evidence below shows the '
    'loss is structural (fixed costs over thin volume), the fee waiver bought frequency that '
    'is already decaying, and nothing else moved. Restructured, the same window can run near '
    'break-even; as is, it cannot.', body))

story.append(Paragraph('Three pieces of evidence', h2))
story.append(Paragraph(
    '<b>1. Every city is margin-negative at night, and it is a volume problem, not a demand problem.</b> '
    f'Contribution margin is INR {nb["cm_per_order"]:.2f} per night order versus +INR {db["cm_per_order"]:.2f} per day order. '
    'The build-up: night baskets are smaller (AOV INR 475 vs 575), riders cost INR 58 vs 34, and the '
    'INR 2,300-per-store-night cost lands on only 32.7 orders per store-night - INR 70 per order before '
    'anything else is paid. Bengaluru, with 10,070 night orders, absorbs its fixed cost and is nearly '
    'break-even (INR -4.69); Hyderabad and Gurugram, with roughly half the volume, lose INR 54 per order. '
    'Same window, same costs: scale decides the sign.', bullet))
story.append(Paragraph(
    '<b>2. The fee waiver moved frequency only, and that lift is decaying to zero.</b> '
    'Free-delivery users placed 0.747 night orders per assigned user vs 0.650 for control '
    '(+14.9%, 95% CI +12.3% to +17.5%, p<0.001), but conversion (21.5% vs 21.2%), AOV '
    '(INR 475.5 vs 474.5) and repeat rate were flat, and the weekly lift fell from +37% in '
    'launch week to 0% by week 16 - a novelty curve, not a habit curve. The waiver costs '
    'INR 24.6 per order in contribution; retention-wise it buys nothing the control group '
    'does not keep for free.', bullet))
story.append(Paragraph(
    '<b>3. Night users are loyal and add-on, so the window is worth saving.</b> '
    '85.7% of night customers placed 2+ night orders; night users order in the day at the '
    'same rate as everyone else (3.99 vs 3.97 orders) with no drop after their first night '
    'order - night is an extra basket, not a shifted one. Operationally the night window is '
    'better run than the day: 80.3% on-time vs 66.6%, refunds only 2.7% of night GMV. '
    'The habit Growth claims exists; it just cannot pay for itself in this shape.', bullet))

# evidence table
tbl_data = [[
    Paragraph('<b>Metric (since launch)</b>', cellh), Paragraph('<b>Night</b>', cellh),
    Paragraph('<b>Day</b>', cellh), Paragraph('<b>Read</b>', cellh)],
    [Paragraph('Contribution margin / order', cell), Paragraph('INR -24.36', cellr),
     Paragraph('+INR 94.88', cellg), Paragraph('structural, city-wide', cell)],
    [Paragraph('Night orders / user (free-delivery vs control)', cell), Paragraph('0.747', cell),
     Paragraph('0.650', cell), Paragraph('+14.9%, decaying to 0%', cell)],
    [Paragraph('On-time %', cell), Paragraph('80.3%', cellg),
     Paragraph('66.6%', cell), Paragraph('ops run it well', cell)],
    [Paragraph('8-week night contribution', cell), Paragraph('-INR 714,893', cellr),
     Paragraph('+INR 13.70M', cellg), Paragraph('day carries the P&L', cell)]]
avail = A4[0] - 1.7*inch
cw = [0.38*avail, 0.17*avail, 0.17*avail, 0.28*avail]
tbl = Table(tbl_data, colWidths=cw, hAlign='CENTER')
tbl.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), HEADER_FILL),
    ('BACKGROUND', (0,1), (-1,1), colors.white), ('BACKGROUND', (0,2), (-1,2), TABLE_STRIPE),
    ('BACKGROUND', (0,3), (-1,3), colors.white), ('BACKGROUND', (0,4), (-1,4), TABLE_STRIPE),
    ('GRID', (0,0), (-1,-1), 0.4, BORDER),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ('LEFTPADDING', (0,0), (-1,-1), 6), ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ('TOPPADDING', (0,0), (-1,-1), 4), ('BOTTOMPADDING', (0,0), (-1,-1), 4)]))
story.append(Spacer(1, 6))
story.append(tbl)
story.append(Spacer(1, 3))
story.append(Paragraph('All figures: cleaned delivered orders, 28 Sep - 22 Nov 2026. '
                       'Method and 12-question answer table in the full report.', cap))

story.append(Paragraph('Risks', h2))
story.append(Paragraph(
    '<b>Reputational/behavioural:</b> withdrawing the fee after 8 weeks may read as a price rise; '
    'frame it as a trial that ended, or keep a partial waiver (INR 10) for Bengaluru + Mumbai only.', bullet))
story.append(Paragraph(
    '<b>Forecast risk:</b> night volume is gently declining (about -1 order per store per week); '
    'the 4-week forecast of 13,433 orders carries a 95% band of roughly +/-250 per week. '
    'Do not justify fixed costs on growth assumptions.', bullet))
story.append(Paragraph(
    '<b>Confounding:</b> the experiment is one fee change on one window in its novelty period; '
    'it cannot price a permanent policy. The 12-question table and significance tests are in the '
    'report; the walkthrough covers how margin is computed and where the experiment could mislead.', bullet))
story.append(Paragraph(
    '<b>Execution:</b> pausing stores at night needs rider shift changes; on-time (80.3%) is the '
    'asset to protect. Re-check after 4 weeks: if Bengaluru + Mumbai hold above 55 orders per '
    'store-night, the window is self-funding there.', bullet))

doc.build(story)
print('memo built')
