# Zippto Night Owl — are late-night orders making or losing money?

**India AI Open, Round 2 · Data Analyst (Gen AI) · Build**

16 weeks of order data (3 Aug – 22 Nov 2026), 4 cities, 340,249 raw rows, a free-night-delivery
experiment on 42,000 customers — cleaned, cross-checked and settled.

## Verdict in one line

Night demand is real and the operation runs it better than the day shift (80.3% vs 66.6%
on-time), **but at current volume and a waived fee every night order loses INR 24 in
contribution** (INR -24.36/order vs +INR 94.88 for day; INR -0.71M over 8 weeks). The fixed
INR 2,300-per-store-night cost over only 32.7 orders per store-night is what sinks it;
without it a night order earns +INR 45.9. Recommendation: keep the window, end the blanket
fee waiver (its +14.9% frequency lift decays to zero by week 16 and moves no other metric),
concentrate capacity on Bengaluru + Mumbai, pause Hyderabad and Gurugram nights (−INR 54/order).

## Deliverables

| Requirement | Where |
|---|---|
| **Report (public link target)** | [report/zippto_night_owl_report.pdf](report/zippto_night_owl_report.pdf) (13 pages, all sections M1–M7 + bonus) |
| **CFO memo (1 page)** | [report/zippto_cfo_memo.pdf](report/zippto_cfo_memo.pdf) |
| **Live dashboard (Streamlit)** | [streamlit_app.py](streamlit_app.py) — Power BI-style layout: KPI cards, slicer sidebar (city / hour band / week / experiment group), three report pages (Overview · Unit economics · Experiment) with 10 interactive Plotly visuals (band donut, weekly combo with CM/order line, combined on-time gauges, margin waterfall, novelty-decay combo) plus the city→hour drill-down bar chart and an ask-the-data panel. Charts resize with the sidebar and window; the light theme is pinned (`.streamlit/config.toml` + in-app CSS) so it never follows a dark OS setting. Runs from the committed `work/dashboard_cube.parquet` (the same cube the pipeline writes), so numbers match the registry exactly. Deploy free on Streamlit Community Cloud (repo → New app → main file `streamlit_app.py`) or run locally with `streamlit run streamlit_app.py`. |
| **Static dashboard twin** | [dashboard/index.html](dashboard/index.html) — self-contained (one file, no build, works offline). Served via GitHub Pages: `https://<user>.github.io/zippto-night-owl/dashboard/` (enable Pages → main branch, `/root`). Every interactive element (city / hour band / week / experiment filters, city→hour drill-down, weekly-bar click, ask-the-data panel) is verified in a headless browser. |
| **Dashboard guide (hosted)** | [dashboard/guide.html](dashboard/guide.html) — one responsive page: what every KPI means, how to use the slicers/pages/drill-down/ask-the-data, how the numbers stay honest, and step-by-step hosting for both the Streamlit app and the Pages twin. Live at `https://<user>.github.io/zippto-night-owl/dashboard/guide.html` once Pages is on; linked from the dashboard header. |
| **SQL** | [sql/queries.sql](sql/queries.sql) — all 12 questions + margin layer in DuckDB SQL; [sql/run_sql.py](sql/run_sql.py) executes them and cross-checks every answer against the Python pipeline (`15/15 checks pass`). |
| **Notebook** | [zippto_analysis.ipynb](zippto_analysis.ipynb) — executed end-to-end: cleaning, margin build-up, 12 answers, experiment, bonus. |
| **Pipeline & registry** | [scripts/pipeline.py](scripts/pipeline.py) → `work/metrics.json` is the single source of truth every deliverable reads from. |

### Viewing the PDFs on GitHub

GitHub's built-in PDF viewer **renders pages lazily** — it draws only the
pages near your scroll position and asks you to click "more pages" as you go.
That is GitHub's viewer, not a problem with the files. To page through the
whole document at once, any of these works:

- open the raw file — `https://raw.githubusercontent.com/<user>/zippto-night-owl/main/report/zippto_night_owl_report.pdf` (your browser's own PDF viewer shows every page immediately);
- or press **Download raw file** on the PDF's GitHub page;
- or serve it from GitHub Pages (Pages → main branch, `/root`) at `https://<user>.github.io/zippto-night-owl/report/zippto_night_owl_report.pdf`.

## Repo layout

```
├── README.md                     this file
├── streamlit_app.py              live Streamlit dashboard (deploy target for the public link)
├── .streamlit/config.toml        pins the light theme for the Streamlit app
├── zippto_analysis.ipynb         executed analysis notebook (all 12 answers reproduced)
├── data/                         dataset v1.1 (orders, customers, stores, riders, experiment, costs)
├── sql/
│   ├── queries.sql               the 12 questions + margin layer in SQL (DuckDB)
│   └── run_sql.py                executes + cross-checks vs the pipeline (15/15 pass)
├── scripts/                      pipeline.py (→ work/metrics.json) + report/dashboard generators
├── dashboard/
│   ├── index.html                self-contained static twin of the Streamlit app
│   └── guide.html                dashboard guide: how to read, use and host (Pages)
├── report/
│   ├── zippto_night_owl_report.pdf   main report (cover, TOC, M1–M7, bonus, method)
│   └── zippto_cfo_memo.pdf           one-page CFO memo
└── work/                         metrics.json (single source of truth), dashboard_cube.parquet,
                                   sql_answers.json, charts/*.png
```

## The 12 answers (summary — full table with queries is in the report, section 4, and in `sql/queries.sql`)

1. **316,981** delivered orders after cleaning
2. Net GMV since launch, ranked: **Bengaluru ₹32.12M** · Mumbai ₹29.16M · Gurugram ₹17.02M · Hyderabad ₹16.82M
3. Night share since launch: **16.89%** (29,343 night / 144,383 day)
4. AOV: night **₹475.08** · day **₹575.30**
5. On-time: night **80.31%** · day **66.58%**
6. CM per order: night **₹-24.36** · day **₹+94.88** (incl. all 896 store-nights, none empty)
7. Worst city: **Hyderabad** (₹-54.67), then Gurugram -53.49, Mumbai −12.34, Bengaluru −4.69
8. Night repeat rate: **85.72%** (of 8,968 night customers)
9. Refund rate: night **2.72%** · day **1.81%**
10. **3,685** duplicate rows removed (3,702 ids double-logged)
11. **102,224** raw rows in UTC (all `legacy_pos`)
12. Night orders per user: free-delivery **0.7467** vs control **0.6501** → **+14.85%** lift
    (95% CI +12.3% to +17.5%, p<0.001; decays from +37% in W9 to 0% in W16)

Every value is computed twice — once in pandas (`scripts/pipeline.py`), once in DuckDB
(`sql/run_sql.py`) — and the two implementations must agree before any deliverable is built.

## Data-quality issues found and fixed (M1)

917 test rows (`C_TEST_QA`, GMV=1.00) · 3,685 duplicate rows (1,547 app/legacy_pos pairs of
the same order across two systems + 1,133 exact repeats) · 13 city spellings → 4 canonical ·
102,224 UTC rows vs 238,025 IST rows in one column (read as IST, 26,850 orders sit in the wrong
hour band; **the midnight window is exactly where this bites**) · 10,005 refund rows as negative
`-R` rows logged exactly 6h after the base order — so “1,473 night orders before launch” are
refund artifacts of 19:30–22:30 evening orders, and refunds are attributed to the base order
everywhere · 262 night-demand rows on night-disabled stores (kept as demand, zero store cost).

## Margin method (M2)

`CM = 0.22×(GMV − discount) + delivery fee − 0.22×refunds − rider(hour) − ₹7 packaging
− ₹2,300/store-night ÷ orders-that-night` — including store-nights with no orders (there were
none: min 10 orders/store-night, median 31). Night riders cost ₹58 vs ₹34 by day. The store
cost is ₹70.23 per night order before anything else is paid; that single line is the difference
between -₹24.36 and +₹45.87.

## Experiment (M4)

Randomisation verified (city mix χ² p=0.49; pre-launch orders/user p=0.07; baseline AOV equal;
fee waiver clean: night fee 0 vs 25, day fee 15 vs 15). Effects with 95% CIs: frequency
+14.85% (real, p<0.001); conversion +1.7% (n.s.); AOV +₹1.0 (n.s.); margin −₹24.6/order
(p<0.001). Weekly lift decays +37% → 0% (novelty). Honest-limitation notes in the report §5.4.

## Bonus

Day spillover (no cannibalisation: 0.66 → 1.01 day orders/week around a user’s first night
order) · 4-week night demand forecast (OLS trend + day-of-week, R²=0.39; 13,433 orders,
first-week 95% band 3,303–3,568) · ask-the-data panel in the dashboard (parameterised from
the cleaned aggregates, not free-form generation).

## Reproduce

```bash
pip install -r requirements.txt   # pandas, numpy, scipy, duckdb, matplotlib, streamlit, jupyter
python scripts/pipeline.py         # -> work/metrics.json (single source of truth)
python sql/run_sql.py              # executes queries.sql + 15-point cross-check
jupyter nbconvert --to notebook --execute --inplace zippto_analysis.ipynb
python scripts/charts_gen.py && python scripts/dashboard_gen.py
python scripts/memo_gen.py && python scripts/report_gen.py
streamlit run streamlit_app.py    # live dashboard (local)
```

## AI judgment (M7)

Where AI helped: profiling the raw table to surface planted issues, drafting the two
independent implementations, experiment framing (rate-ratio + weekly novelty + within-user
cannibalisation design), chart/report/dashboard production. How it was checked: single
metrics registry, double implementation with a numeric gate, browser-driven dashboard test.
**Where it was wrong:** the first SQL draft used `+ INTERVAL 5.5 HOUR`; DuckDB silently
truncates that to 5h00m, putting 25,850 orders in the wrong hour band (night share 15.8% vs
16.9%, night CM -29.14 vs -24.36). Caught only by the cross-check gate; fixed with
`INTERVAL 330 MINUTE`. Full story in the report §7.3.
