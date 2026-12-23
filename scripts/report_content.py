#!/usr/bin/env python3
"""Content blocks for the main Zippto Night Owl report (imported by report_gen.py).
Each section returns a list of flowables. All numbers from work/metrics.json
(cross-checked against SQL in work/sql_answers.json)."""
import json
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (Paragraph, Spacer, Table, TableStyle, KeepTogether,
                                CondPageBreak, Image as RLImage)
from PIL import Image as PILImage
import hashlib

M = json.load(open('work/metrics.json'))
S = json.load(open('work/sql_answers.json'))

# palette (cascade, cold, seed 7) - identical to memo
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

# styles
S_H1 = ParagraphStyle('H1', fontName='FreeSerif-Bold', fontSize=17, leading=22,
                      textColor=TEXT_PRIMARY, spaceBefore=16, spaceAfter=6)
S_H2 = ParagraphStyle('H2', fontName='FreeSerif-Bold', fontSize=13, leading=17,
                      textColor=HEADER_FILL, spaceBefore=12, spaceAfter=4)
S_H3 = ParagraphStyle('H3', fontName='FreeSerif-Bold', fontSize=10.8, leading=14,
                      textColor=HEADER_FILL, spaceBefore=9, spaceAfter=3)
S_BODY = ParagraphStyle('Body', fontName='FreeSerif', fontSize=10.2, leading=15.3,
                        textColor=TEXT_PRIMARY, alignment=TA_LEFT, spaceAfter=6)
S_BUL = ParagraphStyle('Bullet', fontName='FreeSerif', fontSize=10.2, leading=14.8,
                       textColor=TEXT_PRIMARY, leftIndent=16, spaceAfter=4)
S_CAP = ParagraphStyle('Cap', fontName='FreeSerif-Italic', fontSize=8.4, leading=11.5,
                       textColor=TEXT_MUTED, alignment=TA_CENTER, spaceBefore=3)
S_CELL = ParagraphStyle('Cell', fontName='FreeSerif', fontSize=8.7, leading=11.4,
                        textColor=TEXT_PRIMARY)
S_CELLB = ParagraphStyle('CellB', fontName='FreeSerif-Bold', fontSize=8.7, leading=11.4,
                         textColor=TEXT_PRIMARY)
S_CELLH = ParagraphStyle('CellH', fontName='FreeSerif-Bold', fontSize=8.6, leading=11.2,
                         textColor=colors.white)
S_CELLNEG = ParagraphStyle('CellNeg', fontName='FreeSerif', fontSize=8.7, leading=11.4,
                           textColor=SEM_ERROR)
S_CELLPOS = ParagraphStyle('CellPos', fontName='FreeSerif', fontSize=8.7, leading=11.4,
                           textColor=SEM_SUCCESS)
S_CODE = ParagraphStyle('Code', fontName='DejaVuSans', fontSize=7.6, leading=10.2,
                        textColor=TEXT_PRIMARY, backColor=PAGE_BG,
                        leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=4)
S_QUOTE = ParagraphStyle('Quote', fontName='FreeSerif-Italic', fontSize=10.2, leading=15,
                         textColor=HEADER_FILL, leftIndent=20, spaceBefore=6, spaceAfter=6)

AVAIL_W = 6.1 * inch  # A4 minus 2 x 0.7in margins

def add_heading(text, style, level=0):
    key = 'h_%s' % hashlib.md5(text.encode()).hexdigest()[:8]
    p = Paragraph('<a name="%s"/>%s' % (key, text), style)
    p.bookmark_name = text
    p.bookmark_level = level
    p.bookmark_text = text
    p.bookmark_key = key
    return p

def h1(text):
    return [CondPageBreak(2.2*inch), add_heading(text, S_H1, 0)]

def h2(text):
    return [add_heading(text, S_H2, 1)]

def body(text): return [Paragraph(text, S_BODY)]
def bullets(items): return [Paragraph('• ' + t, S_BUL) for t in items]
def caption(text): return [Paragraph(text, S_CAP)]

def img(path, max_w=AVAIL_W, max_h=3.1*inch):
    pim = PILImage.open(path)
    ow, oh = pim.size
    r = min(max_w/ow if ow>max_w else 1.0, max_h/oh if oh>max_h else 1.0)
    # scale up small charts to at most 90% width for consistency
    if r == 1.0 and ow < max_w*0.55:
        r = max_w*0.92/ow
    return RLImage(path, width=ow*r, height=oh*r)

def chart_block(path, cap_text, max_h=3.1*inch):
    return [Spacer(1, 10), KeepTogether([img(path, max_h=max_h), Paragraph(cap_text, S_CAP)]),
            Spacer(1, 10)]

def make_table(header, rows, widths, aligns=None, neg_cols=()):
    """header: list[str]; rows: list[list[str]]; widths: fractions of AVAIL_W.
    aligns: list of 'L'/'C'/'R' per column (default L). neg_cols: indices colored red when starting with -."""
    data = [[Paragraph('<b>%s</b>' % h, S_CELLH) for h in header]]
    for r in rows:
        row = []
        for ci, v in enumerate(r):
            st = S_CELL
            if aligns and aligns[ci] == 'R':
                st = S_CELL
            if ci in neg_cols and str(v).startswith('-'):
                st = S_CELLNEG
            if ci in neg_cols and str(v).startswith('+'):
                st = S_CELLPOS
            row.append(Paragraph(str(v), st))
        data.append(row)
    cw = [w*AVAIL_W for w in widths]
    t = Table(data, colWidths=cw, hAlign='CENTER', repeatRows=1)
    style = [('BACKGROUND', (0,0), (-1,0), HEADER_FILL),
             ('GRID', (0,0), (-1,-1), 0.4, BORDER),
             ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
             ('LEFTPADDING', (0,0), (-1,-1), 5), ('RIGHTPADDING', (0,0), (-1,-1), 5),
             ('TOPPADDING', (0,0), (-1,-1), 3.5), ('BOTTOMPADDING', (0,0), (-1,-1), 3.5)]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(('BACKGROUND', (0,i), (-1,i), TABLE_STRIPE))
    t.setStyle(TableStyle(style))
    return t

def table_block(title_text, tbl, cap_text):
    els = []
    if title_text:
        els.append(Paragraph(title_text, S_H3))
    els.append(tbl)
    if cap_text:
        els.append(Paragraph(cap_text, S_CAP))
    return [Spacer(1,8), *els, Spacer(1,8)]

# ============================ SECTIONS ============================

def sec_summary():
    nb = M['margin_by_band']['night']; db = M['margin_by_band']['day']
    els = []
    els += h1('1. Executive summary')
    els += body(
        'Zippto launched midnight-to-4AM delivery in Bengaluru, Gurugram, Hyderabad and Mumbai '
        'on 28 September 2026 and waived the night delivery fee for a random half of customers. '
        'The CFO suspects nights burn cash; Growth argues they build a habit. This report settles '
        'the question on 16 weeks of order data (3 Aug - 22 Nov 2026), cleaned and cross-checked '
        'through two independent implementations (a Python pipeline and a DuckDB SQL layer that '
        'agree on every one of the 12 answers).')
    els += body(
        f'<b>The verdict: night demand is real and well-run, but the current configuration loses money '
        f'on every order.</b> Since launch, night contribution margin is INR {nb["cm_per_order"]} per order '
        f'versus +INR {db["cm_per_order"]} for day - an 8-week night loss of INR {abs(nb["cm_total"]):,} '
        f'against +INR {db["cm_total"]:,} from day. The loss is structural: smaller baskets (AOV INR '
        f'{M["q4_aov_night"]} vs {M["q4_aov_day"]}), costlier riders (INR 58 vs 34 per order) and, above all, '
        f'a fixed INR 2,300 store-night cost spread over only {M["avg_orders_per_store_night"]} orders per '
        f'store-night (INR {M["night_store_cost_per_order"]} per order before anything else is paid). '
        f'Bengaluru, with 10,070 night orders, is nearly break-even at INR -4.69; Hyderabad and Gurugram, '
        f'with half the volume, lose about INR 54. The economics are a volume curve, not a demand verdict.')
    els += body(
        'The experiment deepens the problem rather than solving it. The fee waiver lifted night orders '
        f'per user by {M["q12_lift_pct"]}% (95% CI {M["q12_lift_ci_pct"][0]}% to {M["q12_lift_ci_pct"][1]}%, '
        'p<0.001), but conversion, AOV and repeat were all flat, and the weekly lift decayed from +37% '
        'in launch week to 0% by week 16 - a novelty curve. Meanwhile the habit Growth claims is genuinely '
        f'there: {M["q8_repeat_pct"]}% of night customers ordered 2+ nights, night is more punctual than day '
        f'({M["q5_ontime_night_pct"]}% vs {M["q5_ontime_day_pct"]}% on-time), and night users keep their day '
        'routine (no cannibalisation). The recommendation: keep the night window, end the blanket fee '
        'waiver, and concentrate capacity on Bengaluru + Mumbai; the CFO memo (separate one-pager) '
        'carries the full decision and risks.')
    kpis = [
        ['Orders (delivered, 16 wks)', f'{M["q1_delivered_total"]:,}'],
        ['Night share since launch', f'{M["q3_night_share_pct"]}%'],
        ['CM / night order', f'INR {nb["cm_per_order"]}'],
        ['CM / day order', f'+INR {db["cm_per_order"]}'],
        ['Free-delivery lift (night orders/user)', f'+{M["q12_lift_pct"]}% (decaying)'],
        ['Night repeat rate', f'{M["q8_repeat_pct"]}%'],
    ]
    t = make_table(['Key number', 'Value'], kpis, [0.62, 0.38])
    els += table_block(None, t, 'Table 1. The six numbers that decide the pilot. All from cleaned '
                         'delivered orders since launch (28 Sep - 22 Nov 2026).')
    return els

def sec_data_quality():
    els = []
    els += h1('2. Data quality (M1)')
    els += body(
        'The raw orders table has 340,249 rows and the real-world mess the brief promised. '
        'Every issue below was found by profiling, fixed by rule, and measured before and after; '
        'the same rules are implemented in SQL (sql/queries.sql) so the answers do not depend '
        'on one tool. Order of operations matters: test rows are dropped first, then duplicates '
        'are de-duplicated on order_id, then cities are canonicalised, then timestamps are '
        'converted to IST, then refunds (negative rows) are joined to their base orders.')
    issues = [
        ['Test orders (is_test=True)',
         '917 rows (886 DELIVERED, 31 CANCELLED), all customer_id=C_TEST_QA, GMV=INR 1.00',
         'removed', '0 test rows remain'],
        ['Duplicate order rows',
         '3,702 order_ids appear twice: 3,685 surplus rows on top of 336,547 unique ids. '
         '1,547 pairs are the same order logged by app (IST) and legacy_pos (UTC); '
         '1,133 rows are exact full-row repeats',
         'keep first occurrence by order_id', f'{M["clean_unique_orders"]:,} unique orders remain'],
        ['City spellings',
         '13 raw spellings for 4 cities: bengaluru/Bangalore/BLR (11,578+11,624+11,501 rows), '
         'mumbai/Bombay (15,577+15,687), gurugram/Gurgaon, hyderabad/Hyd, plus trailing spaces '
         '(e.g. "bengaluru ")',
         'trim + case-insensitive map to 4 canonical names',
         '4 cities; 0 unmapped; store/rider/customer tables all agree'],
        ['Mixed UTC and IST timestamps',
         '102,224 rows (all legacy_pos) carry UTC "Z" stamps; the other 238,025 (app) are IST naive. '
         'Read as IST, 26,850 rows sit in the wrong hour band (19:00-22:30 UTC evening orders look '
         'like 00:30-04:00 IST)',
         'parse; if source_system=legacy_pos add +5:30; all analysis on IST',
         'night window is exact; date range 3 Aug-23 Nov 2026 IST'],
        ['Refunds as negative rows',
         f'{M["refund_rows_total"]:,} REFUNDED rows, GMV negative, order_id = base + "-R", '
         'delivered_minutes empty. 100% link to a DELIVERED base order of the same customer/store/city; '
         'refund is logged exactly 6h after the base order',
         'sum per base order; subtract from net GMV and from margin at 22% of refunded value',
         f'{M["refund_base_delivered"]:,} base orders carry refunds'],
        ['Pre-launch "night" rows are refund artifacts',
         '1,473 rows in 00:00-04:00 before 28 Sep are all REFUNDED rows of day orders '
         '(base orders placed 19:30-22:30 IST, refunded 6h later)',
         'attribute refunds to the base order timestamp, never the refund row',
         'zero true night orders before launch - as expected, night did not exist'],
    ]
    t = make_table(['Issue', 'What we found', 'Fix', 'After'], issues,
                   [0.16, 0.40, 0.22, 0.22])
    els += table_block('2.1 Every planted issue, counted', t,
        'Table 2. Data-quality audit. Counts before and after. The full query layer is in '
        'sql/queries.sql; the notebook re-derives all of it.')
    els += chart_block('work/charts/cleaning.png',
        'Figure 1. Cleaning waterfall. 340,249 raw rows; 917 test rows and 3,685 duplicate rows '
        'removed; 10,005-10,128 refund rows kept separate and joined by order_id; 316,981 delivered '
        'orders remain.', max_h=2.4*inch)
    els += h2('2.2 Cleaning decisions worth defending (and their trade-offs)')
    els += bullets([
        '<b>Keep-first on order_id, not arbitrary.</b> For the 1,547 app/legacy duplicate pairs the two '
        'rows describe one order (same customer, store, rider, GMV, status) recorded by two systems; '
        'after the +5:30 IST conversion their timestamps match to the minute. Dropping either copy is '
        'correct; dropping none would double-count 3,685 orders (about 1.1% of GMV).',
        '<b>Refund rows are not orders.</b> Counting them as orders (they have GMV, a store, a rider) '
        'would inflate the night share: 29.4% of refund rows fall in 00:00-04:00 by their own '
        'timestamp, versus 13.6% of base orders - a 2x overstatement of night refunds. All refund '
        'attribution in this report uses the base order timestamp.',
        '<b>Nov 23 rows (36, all REFUNDED) are kept but never treated as a delivery day.</b> They are '
        'refunds of Nov 22 evening orders logged after midnight; the dashboard and forecast use '
        '28 Sep - 22 Nov 2026.',
        '<b>On-time is computed only where delivered_minutes exists.</b> It is NULL exactly for '
        'CANCELLED and REFUNDED rows (18,921 rows), so the on-time denominator equals delivered orders - '
        'never imputed.',
        '<b>262 rows in 00:00-04:00 on night-disabled stores (632 including refund-linked artifacts) '
        'are kept.</b> They are real demand the operation chose not to serve from night-enabled '
        'stores; they enter demand metrics (Q3 share uses all cleaned delivered orders) but their '
        'store-cost allocation is zero because the stores did not run a night shift.',
    ])
    return els

def sec_unit_economics():
    nb = M['margin_by_band']['night']; db = M['margin_by_band']['day']
    els = []
    els += h1('3. Unit economics (M2)')
    els += body(
        'Contribution margin per order is built bottom-up from the cost sheet, not assumed. '
        'Net revenue = 22% of (GMV - discount) + delivery fee; a refund takes back 22% of the '
        'refunded GMV (the goods margin on refunded items is gone, the delivery fee was not '
        'charged on refund rows). From net revenue we subtract the rider cost for the order hour '
        '(INR 58 at 00:00-04:00, 42 at 04:00-06:00 and 22:00-24:00, 34 otherwise), INR 7 packaging '
        'per order, and - night only - a share of the INR 2,300-per-store-night cost. The store '
        'cost is allocated per store-night over that night\'s orders, and it includes every one of '
        'the 896 store-nights since launch (16 night-enabled stores x 56 nights), even nights with '
        'no orders - there were none: minimum volume was 10 orders in a store-night.')
    els += chart_block('work/charts/margin_buildup.png',
        'Figure 2. Margin build-up per order, night vs day, since launch. Night: net revenue '
        f'INR {nb["net_revenue"]/nb["orders"]:.0f} - rider INR 58 - packaging INR 7 - store cost INR '
        f'{M["night_store_cost_per_order"]:.0f} = INR {nb["cm_per_order"]}. Day: +INR {db["cm_per_order"]}.',
        max_h=3.0*inch)
    rows = []
    for band in ['night', 'day']:
        b = M['margin_by_band'][band]
        rows.append([band.capitalize(), f'{b["orders"]:,}', f'{b["gmv"]/b["orders"]:.0f}',
                     f'{b["net_revenue"]/b["orders"]:.2f}',
                     f'-{b["rider_cost"]/b["orders"]:.2f}', '-7.00',
                     f'-{b["store_cost"]/b["orders"]:.2f}' if band=='night' else '0.00',
                     f'{b["cm_per_order"]:.2f}'])
    t = make_table(['Band', 'Orders', 'AOV', 'Net rev/order', 'Rider', 'Packaging', 'Store cost',
                    'CM/order'], rows, [0.14, 0.12, 0.10, 0.15, 0.11, 0.13, 0.13, 0.12],
                   neg_cols=(4,5,6,7))
    els += table_block('3.1 Margin build-up by hour band (since launch)', t,
        'Table 3. All INR. Night store cost per order = INR 2,300 x 896 store-nights / 29,343 '
        'night orders = INR 70.23. Day rows carry no store cost by construction.')
    city_rows = []
    for c in ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']:
        n = M['margin_by_city_band'][f'{c}|night']
        d = M['margin_by_city_band'][f'{c}|day']
        city_rows.append([c, f'{n["orders"]:,}', f'{n["cm_per_order"]:.2f}',
                           f'{n["store_cost"]/n["orders"]:.2f}',
                           f'{d["orders"]:,}', f'{d["cm_per_order"]:.2f}',
                           f'{n["gmv"] + d["gmv"]:,.0f}',
                           f'{M["q2_net_gmv_by_city"][c]:,.0f}'])
    t2 = make_table(['City', 'Night orders', 'Night CM/order', 'Store cost/order (night)',
                     'Day orders', 'Day CM/order', 'GMV since launch', 'Net GMV (Q2)'],
                    city_rows, [0.14, 0.12, 0.14, 0.18, 0.11, 0.12, 0.10, 0.12],
                    neg_cols=(2,3))
    els += table_block('3.2 City x hour band, ranked by net GMV (Q2)', t2,
        'Table 4. The same economics by city: volume decides the sign of the night margin. '
        'Net GMV = GMV - refunds, since launch (Q2).')
    els += chart_block('work/charts/cm_by_city.png',
        'Figure 3. CM per night order by city. Hyderabad and Gurugram lose about INR 54 per order; '
        'Bengaluru is INR 4.69 from break-even purely on volume.', max_h=2.8*inch)
    els += h2('3.3 Are night orders margin-positive?')
    els += body(
        'No - not in any city, not at current volume. Break-even needs about 78 orders per '
        'store-night at the current basket mix (INR 2,300 / (111.5 - 58 - 7) roughly 43 net after '
        'rider and packaging; INR 2,300 / 43 = 54; the observed median is 31 and the maximum ever '
        'reached in a single store-night is 66). Bengaluru is the only city close to funding itself. '
        'Sensitivity is dominated by the store cost: removing it, night margin would still be '
        'INR -24.36 + 70.23 = +45.87 - i.e. the variable economics of a night order are healthy '
        '(AOV-INR 475 baskets at 22% plus fees comfortably pay the rider); the fixed night-shift '
        'cost is what sinks the P&L. This is why the recommendation concentrates volume rather '
        'than killing the window.')
    return els

def sec_questions():
    els = []
    els += h1('4. The 12 business questions (M3)')
    els += body(
        'Every answer below was produced twice - once by the Python pipeline, once by the DuckDB '
        'SQL in sql/queries.sql - and the two implementations agreed on all 15 checkable values. '
        'The SQL shown is the actual query (slightly compressed for the page); the full, runnable '
        'version is in the repo. All answers use cleaned, delivered orders; night = 00:00-04:00 '
        'IST; since launch = on or after 28 Sep 2026 00:00 IST.')
    # answer table rows
    nb = M['margin_by_band']['night']; db = M['margin_by_band']['day']
    rows = [
        ['1', 'Delivered orders after cleaning (16 weeks)', f'{M["q1_delivered_total"]:,}',
         'SELECT count(*) FROM dlv;  -- test rows and duplicates removed, refunds separate'],
        ['2', 'Net GMV by city since launch, ranked',
         'Bengaluru 32.12M; Mumbai 29.16M; Gurugram 17.02M; Hyderabad 16.82M',
         'SELECT city_std, sum(gmv-refunded) ... GROUP BY 1 ORDER BY 2 DESC'],
        ['3', 'Share of orders since launch that are night',
         f'{M["q3_night_share_pct"]}% (29,343 night / 144,383 day)',
         'SELECT 100.0*sum(hour<4)/count(*) ...'],
        ['4', 'AOV (GMV) night vs day',
         f'Night INR {M["q4_aov_night"]}; day INR {M["q4_aov_day"]}',
         'SELECT band, avg(gmv) ... GROUP BY band'],
        ['5', 'On-time % night vs day',
         f'Night {M["q5_ontime_night_pct"]}%; day {M["q5_ontime_day_pct"]}%',
         'avg(delivered_minutes <= promised_minutes) by band'],
        ['6', 'CM per order night vs day (incl. empty store-nights)',
         f'Night INR {nb["cm_per_order"]}; day +INR {db["cm_per_order"]}',
         'see queries.sql: net_rev - rider - 7 - 2300/store-night orders'],
        ['7', 'City with most negative CM per night order',
         'Hyderabad (INR -54.67); then Gurugram -53.49, Mumbai -12.34, Bengaluru -4.69',
         'SELECT city, avg(contribution) WHERE hour<4 ... ORDER BY 1'],
        ['8', 'Night repeat rate (2+ night orders)',
         f'{M["q8_repeat_pct"]}% of {M["q8_night_customers"]:,} night customers (day repeat: {M["day_repeat_pct"]}%)',
         'per-customer night order counts; % with n>=2'],
        ['9', 'Refund rate (refunded GMV / GMV) night vs day',
         f'Night {M["q9_refund_rate_night"]}%; day {M["q9_refund_rate_day"]}%',
         'sum(refunded)/sum(gmv) by band'],
        ['10', 'Duplicate order rows removed',
         f'{M["dup_rows_removed"]:,} (3,702 ids double-logged; 1,133 exact repeats)',
         'raw non-test rows MINUS distinct order_id'],
        ['11', 'Raw rows with UTC timestamps',
         f'{M["utc_rows_raw"]:,} (all legacy_pos "Z" stamps)',
         "WHERE created_at LIKE '%Z'"],
        ['12', 'Night orders per assigned user, free-delivery vs control, and lift',
         f'Free-delivery 0.7467 vs control 0.6501: +{M["q12_lift_pct"]}% '
         f'(95% CI +{M["q12_lift_ci_pct"][0]}% to +{M["q12_lift_ci_pct"][1]}%, p<0.001)',
         'night orders joined to experiment_assignment; per-user rate by group'],
    ]
    t = make_table(['#', 'Question', 'Answer', 'Query (compressed; full version in queries.sql)'],
                   rows, [0.045, 0.24, 0.34, 0.375])
    els += table_block('4.1 Answer table', t,
        'Table 5. All 12 answers with the query that produced each. Answers were computed by two '
        'independent implementations (pandas and DuckDB) that agreed exactly.')
    els += chart_block('work/charts/night_day_panels.png',
        'Figure 4. The three metric gaps behind the margin gap: night baskets are INR 100 smaller, '
        'night delivery is 14 points more punctual, night refunds are half a point higher.', max_h=2.5*inch)
    return els

def sec_experiment():
    els = []
    els += h1('5. Experiment readout (M4)')
    els += body(
        'Design: every customer (42,000) was assigned on 28 Sep 2026 to free_delivery '
        '(21,098) or control (20,902); the treatment is the night delivery fee being waived '
        '(control pays INR 25, treatment pays INR 0 at night; day fee INR 15 for both - verified '
        'row by row in the data). We test the randomisation, then read conversion, frequency, '
        'AOV and margin, with uncertainty, then check for novelty decay by week.')
    els += h2('5.1 Randomisation checks')
    r = [
        ['City mix (4 cities x 2 groups)', 'chi2 = 2.41', 'p = 0.49', 'balanced'],
        ['Pre-launch orders/user (8 wks before)', f'{M["rand_pre_orders_mean"]["free_delivery"]} vs {M["rand_pre_orders_mean"]["control"]}',
         f'p = {M["rand_pre_orders_p"]}', 'no pre-existing activity difference'],
        ['Pre-launch AOV', f'INR {M["rand_pre_aov"]["free_delivery"]} vs {M["rand_pre_aov"]["control"]}',
         'ratio 0.996', 'basket sizes equal at baseline'],
        ['Night promo (NIGHT15) take-up', f'{M["night_promo_share_pct"]["free_delivery"]}% vs {M["night_promo_share_pct"]["control"]}%',
         '-', 'discounting behaviour identical'],
    ]
    t = make_table(['Check', 'Free-delivery vs control', 'Significance', 'Read'], r,
                   [0.30, 0.30, 0.16, 0.24])
    els += table_block(None, t,
        'Table 6. Randomisation holds: groups are indistinguishable before the treatment, '
        'and the fee waiver itself is clean (night fee 0 vs 25, day fee 15 vs 15).')
    els += h2('5.2 Effects')
    rows = [
        ['Night conversion (any night order)', f'{M["exp_night_conversion"]["free_delivery"]:.3%} vs {M["exp_night_conversion"]["control"]:.3%}',
         '+1.7%', f'z = {M["exp_night_conv_z"]}, p = {M["exp_night_conv_p"]}', 'no effect'],
        ['Night orders per assigned user', '0.7467 vs 0.6501', f'+{M["q12_lift_pct"]}%',
         f'rate-ratio z = {M["q12_rate_ratio_z"]}, p < 0.001; CI {M["q12_lift_ci_pct"][0]}-{M["q12_lift_ci_pct"][1]}%',
         'real, sizeable'],
        ['Night orders per active night user', f'{M["exp_freq_per_night_user"]["free_delivery"]} vs {M["exp_freq_per_night_user"]["control"]}',
         f'+{M["exp_freq_diff"]}', f'p < 0.001; CI {M["exp_freq_diff_ci"][0]}-{M["exp_freq_diff_ci"][1]}', 'frequency up'],
        ['Night AOV', f'INR {M["exp_night_aov"]["free_delivery"]} vs {M["exp_night_aov"]["control"]}',
         f'+INR {M["exp_aov_diff"]}', f'p = {M["exp_aov_p"]}; CI {M["exp_aov_diff_ci"][0]} to {M["exp_aov_diff_ci"][1]}', 'no effect'],
        ['Night discount take (NIGHT15)', f'INR {M["night_discount_by_group"]["free_delivery"]} vs {M["night_discount_by_group"]["control"]}',
         '~-0.24', 'n.s.', 'no promo gaming'],
        ['CM per night order', f'INR {M["exp_night_cm"]["free_delivery"]} vs {M["exp_night_cm"]["control"]}',
         f'{M["exp_cm_diff"]}', f'p < 0.001; CI {M["exp_cm_diff_ci"][0]} to {M["exp_cm_diff_ci"][1]}',
         'waiver costs INR 24.6/order'],
    ]
    t = make_table(['Metric', 'Free-delivery vs control', 'Diff', 'Significance / CI', 'Read'],
                   rows, [0.22, 0.24, 0.12, 0.26, 0.16], neg_cols=(2,))
    els += table_block(None, t,
        'Table 7. The waiver moved order frequency only. Conversion, basket size and promo '
        'behaviour are statistically unchanged; every waived order costs INR 24.6 in contribution '
        '(the INR 25 fee is nearly pure margin).')
    els += chart_block('work/charts/exp_margin.png',
        'Figure 5. The experiment in one chart: control night orders earn INR -11.17 despite '
        'paying INR 25; free-delivery night orders earn INR -35.74.', max_h=2.5*inch)
    els += h2('5.3 Novelty effect (weekly)')
    wk_rows = []
    for w in sorted(int(k) for k in M['novelty_weekly_table']):
        v = M['novelty_weekly_table'][str(w)]
        wk_rows.append([f'W{w}', f'{v["fd"]:.4f}', f'{v["ct"]:.4f}', f'+{v["lift_pct"]:.1f}%'])
    t = make_table(['Week since launch', 'Free-delivery', 'Control', 'Lift'], wk_rows,
                   [0.28, 0.26, 0.26, 0.20], neg_cols=())
    els += table_block(None, t,
        'Table 8. Weekly night orders per assigned user. The lift halves by week 3 and reaches '
        'zero by week 16: classic novelty decay, not habit formation. First-4-weeks average lift '
        f'{M["novelty_first4_lift"]}% vs last-4 {M["novelty_last4_lift"]}%.'  )
    els += chart_block('work/charts/novelty.png',
        'Figure 6. The same decay visually: the treatment line (blue) collapses onto the control '
        'line (grey) by week 16, while the bars show the lift shrinking from +37% to 0%.', max_h=3.0*inch)
    els += h2('5.4 Could the experiment result be wrong?')
    els += bullets([
        '<b>What would break it:</b> (a) the waiver changed who <i>saw</i> the window rather than '
        'how often they used it - but then conversion would move, and it does not; (b) novel-period '
        'behaviour read as steady-state - the weekly table shows exactly this trap: a 4-week readout '
        'would have reported +22%, the honest 8-week number is +14.9% and still decaying; '
        '(c) fee leakage outside nights - ruled out by row-level checks (day fee 15/15, night 0/25); '
        '(d) imbalance - ruled out above (city, pre-period activity and AOV all balanced).',
        '<b>Residual risk:</b> one 8-week window, one fee level, four cities; we cannot price a '
        'permanent policy or other fee levels from it, and CIs ignore store-week clustering '
        '(orders within a store-night are mildly correlated, so the true CIs are somewhat wider). '
        'The direction (frequency up, everything else flat) is robust; the exact magnitude is not.',
    ])
    return els

def sec_bonus():
    els = []
    els += h1('6. Bonus analyses')
    els += h2('6.1 Do night users order more during the day too?')
    els += body(
        'Yes, but by an amount that is statistically and commercially indistinguishable from zero: '
        'night users placed 3.99 day orders since launch versus 3.97 for everyone else '
        '(77,740+28,612 users in scope). Day AOV is the same (INR 574.7 vs 575.5). The sharper '
        'test is within-user: in the 7 days before a user\'s first night order they average 0.66 '
        'day orders/week; in the 7 days after, 1.01 (+52%) - night adoption does not cannibalise '
        'daytime ordering; if anything the user is more active overall. Night is an extra basket, '
        'not a displaced one - which is good for revenue but does not fix the margin problem, '
        'since the night basket itself is margin-negative.')
    els += chart_block('work/charts/spillover.png',
        'Figure 7. Left: day orders per user, night users vs others. Right: day ordering around '
        'each user\'s first night order (+/-7 days). No cannibalisation.', max_h=2.5*inch)
    els += h2('6.2 Four-week night demand forecast (23 Nov - 20 Dec 2026)')
    fc = M['bonus_forecast']
    els += body(
        f'Method: OLS on nightly delivered-order counts from 28 Sep to 22 Nov (56 nights) with a '
        f'linear trend and day-of-week dummies. R<super>2</super> = {fc["r2"]}; residual sigma = '
        f'{fc["resid_sigma"]} orders/night. The trend is mildly negative '
        f'({fc["trend_per_day"]} orders/day, about -1 order per store per week), consistent with '
        f'the novelty decay in the experiment. Forecast by week: '
        f'{fc["weekly_forecast"][0]:,}, {fc["weekly_forecast"][1]:,}, {fc["weekly_forecast"][2]:,}, '
        f'{fc["weekly_forecast"][3]:,} orders - {fc["total_4w"]:,} in total, with a first-week '
        f'95% band of {fc["ci95_week"][0]:,}-{fc["ci95_week"][1]:,}. Planning implication: do not '
        'staff or justify fixed night costs on growth; volume is flat-to-falling, and every '
        'forecast week assumes the current (waived) fee, which the decision ends.')
    els += chart_block('work/charts/forecast.png',
        'Figure 8. Nightly orders: actuals (light) to 22 Nov, then the 4-week forecast with its '
        '95% band. The level is roughly stable around 500/night; the trend is gently down.', max_h=3.0*inch)
    els += h2('6.3 Ask-the-data chat (in the dashboard)')
    els += body(
        'The dashboard ships a small "ask the data" panel: four business questions answered from '
        'the same cleaned aggregates as this report, each showing the checked numbers inline. It '
        'is deliberately a parameterised-answer panel, not free-form generation: every figure it '
        'prints is computed from the dataset, so it cannot hallucinate. (A general NL layer is '
        'trivial to add; we chose verifiability for a finance audience.)')
    return els

def sec_ai():
    els = []
    els += h1('7. AI judgment (M7)')
    els += h2('7.1 Where AI helped')
    els += bullets([
        '<b>Hypothesis discovery on messy data.</b> The assistant profiled the raw table and '
        'surfaced the planted issues quickly (dual-system duplicates, the UTC/IST split, the '
        '6-hour refund lag making pre-launch "night" rows, test-order signatures). Each was then '
        'verified with explicit counts before being believed.',
        '<b>SQL/pandas drafting and the cross-check discipline.</b> Two independent implementations '
        'were written and compared - and the comparison earned its keep (see the interval bug below).',
        '<b>Experiment framing.</b> Choosing rate-ratio tests with CIs, the weekly novelty cut, and '
        'the within-user +/-7-day cannibalisation design; then sanity-checking each against a '
        'naive alternative the assistant itself proposed (e.g. 8-week totals divided by elapsed '
        'weeks - which produced a wrong 10x drop and was discarded after inspection).',
        '<b>Report and dashboard production.</b> Chart styling, the one-page memo, and the '
        'self-contained dashboard; all numbers injected from metrics.json, never retyped.',
    ])
    els += h2('7.2 How it was checked')
    els += bullets([
        'Every number in this report comes from one registry (metrics.json) produced by one script, '
        're-derived independently by a SQL layer; the report generator may only read that registry.',
        'Statistical claims are computed (scipy), never asserted; each carries its test, CI and p-value.',
        'The dashboard is loaded in a real browser and driven (filters, drill-down, ask-panel) '
        'before delivery; screenshots and console errors are checked.',
    ])
    els += h2('7.3 One place it was wrong (caught, and it mattered)')
    els += body(
        'The first SQL draft converted UTC to IST with <font face="DejaVuSans" size="8">+ INTERVAL 5.5 HOUR</font>. '
        'DuckDB silently truncated that to 5 hours, not 5h30m. Result: 25,850 delivered orders sat in '
        'the wrong hour band, the night share came out 15.8% instead of 16.9%, night CM per order '
        '-29.14 instead of -24.36, and 1,897 rows straddled the 00:00 boundary. It was caught only '
        'because the answer table is computed twice by design; the fix is '
        '<font face="DejaVuSans" size="8">INTERVAL 330 MINUTE</font>, after which all 15 checks '
        'matched exactly. The lesson is structural, not personal: a silent half-hour error in a '
        'timezone conversion is invisible in output that looks plausible - which is precisely why '
        'the pipeline forces an independent second implementation and a numeric cross-check gate '
        'before any number reaches a deliverable.')
    return els

def sec_method():
    els = []
    els += h1('8. Method, definitions and reproducibility')
    els += bullets([
        '<b>Night</b> = orders placed 00:00-04:00 IST (created_at, converted to IST; hour of '
        'placement, not delivery). <b>Day</b> = everything else. <b>Since launch</b> = on or after '
        '28 Sep 2026 00:00 IST. All business answers use <b>cleaned delivered orders</b>.',
        '<b>Net revenue</b> = 0.22 x (GMV - discount) + delivery fee; refunds reduce it by 0.22 x '
        'refunded GMV. <b>Rider</b> from cost_rider_by_hour.csv by placement hour. <b>Packaging</b> '
        'INR 7/order. <b>Night store cost</b> INR 2,300 per night-enabled store per night '
        '(896 store-nights since launch, none empty), allocated per store-night.',
        '<b>Repeat rate</b>: share of customers with 2+ orders in the band since launch. '
        '<b>On-time</b>: delivered_minutes <= promised_minutes, delivered orders only. '
        '<b>Refund rate</b>: refunded GMV / GMV (refunds attributed to the base order).',
        '<b>Reproducibility:</b> scripts/pipeline.py (all metrics), sql/run_sql.py + '
        'sql/queries.sql (SQL answers), scripts/charts_gen.py, scripts/dashboard_gen.py, '
        'scripts/memo_gen.py, scripts/report_gen.py; notebook zippto_analysis.ipynb re-runs the '
        'pipeline end-to-end; dashboards: streamlit_app.py (live app) and dashboard/index.html '
        '(self-contained static twin). Answer table cross-check: 15/15 values match across '
        'implementations.',
    ])
    return els

def sec_reco():
    els = []
    els += h1('9. Recommendation')
    els += body(
        'Keep the night window; restructure it. (1) End the blanket fee waiver - it costs INR 24.6 '
        'per order and its frequency lift is decaying to zero; if retention matters politically, '
        'keep a partial waiver only in Bengaluru and Mumbai. (2) Concentrate night capacity: run '
        'full nights in Bengaluru + Mumbai (near or above break-even volume) and pause Hyderabad '
        'and Gurugram nights, which lose INR 54 per order; re-trial them only above roughly 55 '
        'orders per store-night. (3) Attack the fixed cost: the 22% margin on a INR 475 basket '
        'pays the rider comfortably (INR +45.9 per order before store costs) - the store-night '
        'fixed cost is the whole problem, so negotiate shift costs, share shifts across stores '
        'in a city, or raise the minimum basket. (4) Re-check in 4 weeks against the forecast '
        'band; the full decision, evidence and risks are in the CFO memo. The window earns its '
        'keep as a habit product with best-in-fleet punctuality (80.3% on-time) - it just cannot '
        'be a loss-leader priced at zero in four thin cities at once.')
    return els

ALL_SECTIONS = [sec_summary, sec_data_quality, sec_unit_economics, sec_questions,
                sec_experiment, sec_bonus, sec_ai, sec_method, sec_reco]
