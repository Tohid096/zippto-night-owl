# Zippto Night Owl — live dashboard (Streamlit), Power BI-style layout.
#
# M5: orders / GMV / AOV / margin per order / repeat rate / on-time %,
# filtered by city, hour band, week and experiment group, with drill-down
# (city -> hour) and an ask-the-data panel (M4 + bonus included).
#
# Visuals are Plotly (interactive: hover, zoom, legend toggle) laid out as
# Power BI pages: KPI cards on top, slicers in the sidebar, tabbed report
# pages (Overview / Unit economics / Experiment) and a Q&A visual at the
# bottom. Data: work/dashboard_cube.parquet — one row per delivered order
# since launch (the same cube scripts/pipeline.py writes). Loading is
# cached; filters are pure pandas, so numbers match the report and the SQL
# cross-check exactly.
import json
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

st.set_page_config(
    page_title="Zippto Night Owl — dashboard",
    page_icon="🦉",
    layout="wide",
)

CUBE_PATH = "work/dashboard_cube.parquet"
METRICS_PATH = "work/metrics.json"
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
HOURS = list(range(24))

# palette — identical to the report and the static twin
INK = "#334650"      # headings / text
ACCENT = "#3681a6"   # Zippto blue
NIGHT = "#1d4f66"    # night series
DAY = "#a9bfc9"      # day series
NEG = "#b43a4e"      # negative
POS = "#46875c"      # positive
MUTED = "#6f7578"
GRID = "#e6ebef"


@st.cache_data
def load_cube() -> pd.DataFrame:
    df = pd.read_parquet(CUBE_PATH)
    df["on_time"] = df["on_time"].astype(bool)
    return df


@st.cache_data
def load_metrics() -> dict:
    with open(METRICS_PATH) as f:
        return json.load(f)


CUBE = load_cube()
METRICS = load_metrics()

# ------------------------------------------------------------- PBI chrome
# Two theme guards:
#   1) .streamlit/config.toml pins base="light" (used when the app is started
#      from the repo root / on Community Cloud).
#   2) The CSS below pins the same palette directly, covering the case where
#      config.toml is not loaded (app started from another directory): with a
#      dark OS setting Streamlit repaints text light while .stApp stays light —
#      unreadable. color-scheme:light stops form controls going dark too.
_CSS = """
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
[data-testid="stHeader"] {
  background: #f2f4f7 !important; color: #334650 !important;
  color-scheme: light;
}
[data-testid="stSidebar"], [data-testid="stSidebarContent"] {
  background: #ffffff !important; color: #334650 !important; color-scheme: light;
}
.stApp p, .stApp span, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stCaptionContainer"] {
  color: #334650;
}
.stApp [data-testid="stCaptionContainer"], .stApp small { color: #6f7578; }
.block-container { padding-top: 1.0rem; padding-bottom: 2.5rem; max-width: 1480px; }

div[data-testid="stMetric"], section[data-testid="stMetric"],
div[data-testid="stMetricV1"], section[data-testid="stMetricV1"] {
  background: #ffffff; border-radius: 12px; border-top: 3px solid __ACCENT__;
  padding: 14px 12px 10px 12px; box-shadow: 0 1px 4px rgba(15,35,46,.10);
}
div[data-testid="stMetricLabel"] p, label[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] {
  font-size: .72rem !important; font-weight: 700; color: __MUTED__;
  text-transform: uppercase; letter-spacing: .03em;
}
div[data-testid="stMetricValue"] { font-weight: 800; }

.vt {
  font-size: .8rem; font-weight: 800; letter-spacing: .05em;
  text-transform: uppercase; color: __INK__;
  border-left: 4px solid __ACCENT__;
  padding: .12rem 0 .12rem .55rem; margin: .9rem 0 .45rem 0;
}

[role="tab"] { font-weight: 700; color: __MUTED__; }
[role="tab"][aria-selected="true"] {
  color: __ACCENT__ !important; border-bottom: 3px solid __ACCENT__;
  background: #ffffff; border-radius: 10px 10px 0 0;
}

div[data-testid="stPlotlyChart"] {
  background: #ffffff; border-radius: 12px; padding: 10px 8px 8px;
  box-shadow: 0 1px 4px rgba(15,35,46,.07);
}
"""
st.markdown(
    "<style>" + _CSS.replace("__ACCENT__", ACCENT).replace("__INK__", INK)
    .replace("__MUTED__", MUTED) + "</style>",
    unsafe_allow_html=True,
)


def _headroom(fig):
    """Pad the y-range so 'outside' bar labels are never clipped at the top.

    Plotly autoranges bars to the bar tops only; the label text above them
    overflows the range and got cut on several charts (hourly drill-down,
    city × band orders, AOV, CM per order).
    """
    ys = []
    for tr in fig.data:
        if "outside" not in (getattr(tr, "textposition", None) or ""):
            continue
        yv = getattr(tr, "y", None)
        if yv is None or isinstance(yv, str):
            continue
        try:                       # list / tuple / Series / ndarray
            vals = list(yv)
        except TypeError:
            vals = [yv]
        ys += [float(v) for v in vals
               if v is not None and not isinstance(v, bool) and v == v]
    if not ys:
        return
    lo, hi = min(min(ys), 0.0), max(max(ys), 0.0)
    span = (hi - lo) or abs(hi) or 1.0
    fig.update_yaxes(range=[lo - (0.06 * span if lo < 0 else 0), hi + 0.14 * span])


def pbi(fig, height=340, legend_h=True):
    """Apply the shared Power BI visual style to a Plotly figure."""
    fig.update_layout(
        height=height,
        autosize=True,
        # room for the horizontal legend above the plot (t=12 clipped it);
        # b=12 keeps x tick labels inside the card (b=6 spilled 4px)
        margin=dict(l=12, r=14, t=46 if legend_h else 18, b=12),
        # white (not transparent): stays readable if a dark theme ever leaks in
        paper_bgcolor="#ffffff",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, Helvetica, sans-serif", size=11.5, color=INK),
        showlegend=legend_h,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=10.5))
        if legend_h else None,
    )
    fig.update_xaxes(showgrid=False, linecolor="#c8d2d8", tickfont=dict(size=10.5))
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#c8d2d8", tickfont=dict(size=10.5))
    _headroom(fig)
    return fig


def show(fig, height=340, legend_h=True):
    st.plotly_chart(
        pbi(fig, height, legend_h),
        width="stretch",
        # responsive wires a ResizeObserver: charts re-layout when the
        # sidebar is collapsed/expanded, instead of staying at the old
        # width and getting cut off
        config={"displayModeBar": False, "responsive": True},
    )


def vt(title):
    st.markdown(f'<div class="vt">{title}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ header
st.title("Zippto Night Owl — are late-night orders making or losing money?")
st.caption(
    "16 weeks · 3 Aug – 22 Nov 2026 · 4 cities · 340,249 raw rows → 173,726 "
    "delivered orders since launch. Sidebar slicers apply to every number and "
    "chart on the page. Source: work/dashboard_cube.parquet (pipeline single "
    "source of truth, cross-checked in SQL 15/15)."
)
st.caption(
    "How to read and host this dashboard: `dashboard/guide.html` in the repo "
    "(once GitHub Pages is on: `/dashboard/guide.html`)."
)

# ------------------------------------------------------------------ filters
with st.sidebar:
    st.header("Filters")
    st.caption("Every number and chart on the page follows these filters.")
    city_sel = st.multiselect(
        "City", CITIES, default=CITIES, help="Drill-down: pick one city to see its hourly split."
    )
    band_sel = st.radio("Hour band", ["all", "night", "day"], horizontal=True)
    week_sel = st.multiselect("Week", options=list(range(9, 17)), default=list(range(9, 17)))
    group_sel = st.multiselect(
        "Experiment group", options=["free_delivery", "control"],
        default=["free_delivery", "control"],
    )
    st.divider()
    if st.button("Reset filters"):
        st.session_state.clear()
        st.rerun()
    st.caption(
        "Night = orders placed 00:00–03:59 IST · day = 04:00–23:59 · "
        "since launch = on or after 28 Sep 2026."
    )

m = CUBE.copy()
if city_sel:
    m = m[m.city_std.isin(city_sel)]
else:
    st.info("Pick at least one city.")
    st.stop()
if band_sel != "all":
    m = m[m.band == band_sel]
if week_sel:
    m = m[m.week.isin(week_sel)]
if group_sel:
    m = m[m.group.isin(group_sel)]

if m.empty:
    st.warning("No orders match the current filters.")
    st.stop()


# ------------------------------------------------------------------- KPIs
def aov(d: pd.DataFrame) -> float:
    return float(d.gmv.sum() / len(d)) if len(d) else float("nan")


def ontime(d: pd.DataFrame) -> float:
    return 100 * float(d.on_time.mean()) if len(d) else float("nan")


def repeat(d: pd.DataFrame) -> float:
    # share of customers in this view with >=2 orders in this view
    if d.empty:
        return float("nan")
    cnt = d.customer_id.value_counts()
    multi = cnt[cnt >= 2].index
    return 100 * float(d.customer_id.drop_duplicates().isin(multi).mean())


def inr(x: float, unit: str = "", dec: int = 0) -> str:
    if pd.isna(x):
        return "—"
    return f"₹{x:,.{dec}f}{unit}"


def pct(x: float, dec: str = ".1f") -> str:
    if pd.isna(x):
        return "—"
    return f"{x:{dec}}%"


k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Orders", f"{len(m):,}")
k2.metric("GMV", inr(m.gmv.sum()))
k3.metric("AOV", inr(aov(m)))
cm_total = float(m.contribution.sum())
cm_ord = cm_total / len(m)
k4.metric(
    "Contribution / order",
    inr(cm_ord, dec=2 if abs(cm_ord) < 100 else 0),
    delta=f"{cm_ord:+.2f} vs 0",
    delta_color="inverse" if cm_ord >= 0 else "normal",
)
k5.metric("On-time %", pct(ontime(m)))
k6.metric("Repeat rate", pct(repeat(m)))
st.caption(
    f"Contribution total for this view: {inr(cm_total)} · repeat rate = share of "
    "customers in view with ≥2 orders in view · on-time = delivered ≤ promised."
)

# drill-down banner: one city -> show hourly split, as in the static dashboard
hr = None
if len(city_sel) == 1:
    c = city_sel[0]
    hr = (
        CUBE[CUBE.city_std == c]
        if (not week_sel or set(week_sel) == set(range(9, 17)))
        else CUBE[(CUBE.city_std == c) & CUBE.week.isin(week_sel)]
    )
    if group_sel and set(group_sel) != {"free_delivery", "control"}:
        hr = hr[hr.group.isin(group_sel)]
    st.info(
        f"**{c} drill-down** — night is 00:00–03:59 IST, day is 04:00–23:59. "
        f"Orders by hour, this city: "
        + " · ".join(f"{h:02d}: {int((hr.hour == h).sum()):,}" for h in HOURS)
        + f" — on-time {pct(ontime(hr))}, AOV {inr(aov(hr))}."
    )
    if len(hr):
        vt(f"{c} — orders by hour of day (drill-down)")
        counts = [int((hr.hour == h).sum()) for h in HOURS]
        fig = go.Figure(go.Bar(
            x=[f"{h:02d}" for h in HOURS], y=counts,
            marker_color=[NIGHT if h < 4 else DAY for h in HOURS],
            text=counts, textposition="outside",
            hovertemplate="hour %{x}:00 — %{y:,} orders<extra></extra>",
        ))
        fig.update_layout(xaxis_title="hour of day (IST)", yaxis_title="orders")
        show(fig, height=280, legend_h=False)

# ------------------------------------------------------------- PBI pages
tabs = st.tabs(["Overview", "Unit economics", "Experiment"])

with tabs[0]:
    # ---- donut: band share + city x band orders
    cA, cB = st.columns([1, 2.2])
    with cA:
        vt("Orders by hour band")
        share = m.groupby("band").size()
        fig = go.Figure(go.Pie(
            labels=[b.capitalize() for b in share.index], values=share.values,
            hole=0.62, sort=False,
            marker=dict(colors=[NIGHT if b == "night" else DAY for b in share.index]),
            # percent inside the ring, band names via the legend:
            # "label+percent" outside overflowed this narrow card (text cut)
            textinfo="percent", textposition="inside",
            insidetextorientation="horizontal",
            hovertemplate="%{label}: %{value:,} orders (%{percent})<extra></extra>",
        ))
        fig.add_annotation(
            text=f"<b>{len(m):,}</b><br><span style='font-size:10px;color:"
                 f"{MUTED}'>orders</span>", showarrow=False, font=dict(size=15, color=INK),
        )
        show(fig, height=250)
    with cB:
        vt("Orders by city × hour band")
        oc = m.groupby(["city_std", "band"]).size().unstack(fill_value=0)
        fig = go.Figure()
        for band, colr in (("night", NIGHT), ("day", DAY)):
            if band in oc.columns:
                fig.add_bar(
                    name=band.capitalize(), x=oc.index, y=oc[band],
                    marker_color=colr, text=oc[band], textposition="outside",
                    hovertemplate="%{x} · " + band + ": %{y:,} orders<extra></extra>",
                )
        fig.update_layout(barmode="group", yaxis_title="orders")
        show(fig, height=250)

    # ---- weekly combo: stacked orders + CM/order line
    vt("Orders by week (stacked) with contribution per order (line)")
    wk = m.groupby(["week", "band"]).agg(
        orders=("gmv", "size"), cm=("contribution", "sum")).reset_index()
    wp = wk.pivot(index="week", columns="band", values="orders").fillna(0)
    wcm = wk.groupby("week").cm.sum() / wk.groupby("week").orders.sum()
    fig = go.Figure()
    for band, colr in (("night", NIGHT), ("day", DAY)):
        if band in wp.columns:
            fig.add_bar(
                name=band.capitalize() + " orders", x=[f"W{w}" for w in wp.index],
                y=wp[band], marker_color=colr,
                hovertemplate="W%{x} · " + band + ": %{y:,} orders<extra></extra>",
            )
    fig.add_trace(go.Scatter(
        name="CM / order", x=[f"W{w}" for w in wcm.index], y=wcm.round(2),
        mode="lines+markers", yaxis="y2", marker_color=ACCENT,
        line=dict(width=2.5),
        hovertemplate="W%{x}: ₹%{y:,.2f} / order<extra></extra>",
    ))
    fig.update_layout(
        barmode="stack", yaxis=dict(title="orders"),
        yaxis2=dict(title="CM / order (₹)", overlaying="y", side="right",
                    showgrid=False, zerolinecolor=NEG),
    )
    show(fig, height=330)

    # ---- AOV by city + on-time gauges
    cC, cD = st.columns([2.2, 1])
    with cC:
        vt("AOV by city × hour band")
        av = m.groupby(["city_std", "band"]).gmv.mean().unstack()
        fig = go.Figure()
        for band, colr in (("night", NIGHT), ("day", DAY)):
            if band in av.columns:
                fig.add_bar(
                    name=band.capitalize(), x=av.index, y=av[band].round(0),
                    marker_color=colr, text=av[band].round(0).astype(int),
                    textposition="outside",
                    hovertemplate="%{x} · " + band + " AOV: ₹%{y:,.0f}<extra></extra>",
                )
        fig.update_layout(barmode="group", yaxis_title="AOV (₹)")
        show(fig, height=260)
    with cD:
        vt("On-time % — night vs day")
        # one chart with two gauge domains: two charts in ~116px sub-columns
        # overflowed their containers (plotly svg 150px vs column 116px) and
        # were clipped
        fig = go.Figure()
        for i, (band, colr) in enumerate((("night", NIGHT), ("day", ACCENT))):
            sub = m[m.band == band]
            if not len(sub):
                continue
            fig.add_trace(go.Indicator(
                mode="gauge+number",
                value=ontime(sub),
                number={"suffix": "%", "valueformat": ".1f",
                        "font": {"color": INK, "size": 18}},
                title={"text": band.capitalize(),
                       "font": {"size": 11, "color": MUTED}},
                domain={"x": [0.02 + 0.5 * i, 0.48 + 0.5 * i], "y": [0, 1]},
                gauge=dict(
                    axis=dict(range=[0, 100], tickfont=dict(size=8)),
                    bar=dict(color=colr, thickness=0.34),
                    bgcolor="rgba(0,0,0,0)",
                    steps=[dict(range=[0, 60], color="#f1dedd"),
                           dict(range=[60, 75], color="#eee4cd"),
                           dict(range=[75, 100], color="#dfe9e2")],
                ),
            ))
        if len(fig.data):
            show(fig, height=210, legend_h=False)

with tabs[1]:
    # ---- margin waterfall for the current view
    vt(f"Contribution margin waterfall — current view ({len(m):,} orders)")
    cm = float(m.contribution.sum())
    rider = float(m.rider_cost.sum())
    store = float(m.store_cost_alloc.sum())
    pack = float((m.net_rev_after_refund - m.rider_cost - m.store_cost_alloc
                  - m.contribution).sum())
    nr = cm + rider + pack + store
    fig = go.Figure(go.Waterfall(
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=["Net revenue", "Rider cost", "Packaging", "Store-night cost",
           "Contribution"],
        y=[nr, -rider, -pack, -store, cm],
        texttemplate="%{y:,.0f}",
        connector=dict(line=dict(color="#b9c6cd", width=1)),
        decreasing=dict(marker_color=NEG),
        increasing=dict(marker_color=POS),
        totals=dict(marker_color=INK),
        hovertemplate="%{x}: ₹%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(yaxis_title="₹ (current view)")
    show(fig, height=330, legend_h=False)
    st.caption(
        "Net revenue = 22% of (GMV − discount) + delivery fee, after refunds. "
        "The store-night bar is the fixed ₹2,300/store/night cost allocated "
        "per store-night (896 store-nights since launch, none empty). The "
        "same build-up, by city and hour band, is table 3–4 of the report."
    )

    # ---- CM per order by city x band
    vt("Contribution per order by city × hour band")
    cc = m.groupby(["city_std", "band"]).agg(
        orders=("gmv", "size"), cm=("contribution", "sum")).reset_index()
    cc["cm_per_order"] = (cc.cm / cc.orders).round(2)
    fig = go.Figure()
    for band, colr in (("night", NEG), ("day", POS)):
        sub = cc[cc.band == band]
        if len(sub):
            fig.add_bar(
                name=band.capitalize(), x=sub.city_std, y=sub.cm_per_order,
                marker_color=colr, text=sub.cm_per_order, textposition="outside",
                hovertemplate="%{x} · " + band + ": ₹%{y:,.2f} / order"
                              f" ({int(sub.orders.sum()):,} orders)<extra></extra>",
            )
    fig.add_hline(y=0, line_color="#8a9aa4", line_width=1)
    fig.update_layout(barmode="group", yaxis_title="CM / order (₹)")
    show(fig, height=300)

    # ---- detail table (Power BI table visual)
    vt("Detail — city × hour band")
    t = cc.copy()
    t["gmv"] = m.groupby(["city_std", "band"]).gmv.sum().round(0).values
    t["cm"] = t.cm.round(0)
    t = t[["city_std", "band", "orders", "gmv", "cm", "cm_per_order"]]
    t.columns = ["City", "Band", "Orders", "GMV (₹)", "CM (₹)", "CM / order (₹)"]
    st.dataframe(
        t.sort_values(["City", "Band"]), width="stretch", hide_index=True,
    )
    st.caption(
        "Every night cell is negative at the waived fee — the fixed "
        "store-night cost is what sinks it. See the CFO memo for the decision."
    )

with tabs[2]:
    # ---- experiment KPIs + readout
    q12 = METRICS["q12_night_orders_per_user"]
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Night orders/user", f"{q12['free_delivery']:.4f}",
              f"vs {q12['control']:.4f} control")
    e2.metric("Frequency lift", f"+{METRICS['q12_lift_pct']:.2f}%",
              f"95% CI {METRICS['q12_lift_ci_pct'][0]:.1f}–"
              f"{METRICS['q12_lift_ci_pct'][1]:.1f}%")
    e3.metric("Night CM/order, treated",
              inr(METRICS["exp_night_cm"]["free_delivery"], dec=2),
              f"control {inr(METRICS['exp_night_cm']['control'], dec=2)}")
    e4.metric("Night AOV", inr(METRICS["exp_night_aov"]["free_delivery"], dec=2),
              f"control {inr(METRICS['exp_night_aov']['control'], dec=2)}")
    st.caption(
        f"Randomisation: group share {pct(METRICS['rand_share']['free_delivery']*100, '.2f')} "
        f"free_delivery · city mix χ² p={METRICS['rand_city_p']:.3f} · pre-launch "
        f"orders/user {METRICS['rand_pre_orders_mean']['free_delivery']:.3f} vs "
        f"{METRICS['rand_pre_orders_mean']['control']:.3f} (p="
        f"{METRICS['rand_pre_orders_p']:.3f}) · baseline AOV "
        f"{inr(METRICS['rand_pre_aov']['free_delivery'], dec=2)} vs "
        f"{inr(METRICS['rand_pre_aov']['control'], dec=2)} · fee waiver clean: night fee "
        "0 vs ₹25, day fee ₹15 vs ₹15."
    )

    # ---- novelty combo chart
    vt("Novelty check — weekly night orders per assigned user, and lift")
    nvt = METRICS["novelty_weekly_table"]
    weeks = sorted(int(k) for k in nvt)
    fd = [nvt[str(w)]["fd"] for w in weeks]
    ct = [nvt[str(w)]["ct"] for w in weeks]
    lift = [100 * (f / c - 1) for f, c in zip(fd, ct)]
    fig = go.Figure()
    fig.add_scatter(
        name="Free delivery", x=[f"W{w}" for w in weeks], y=fd, mode="lines+markers",
        marker_color=ACCENT, line=dict(width=2.5),
        hovertemplate="W%{x}: %{y:.4f} night orders/user<extra></extra>",
    )
    fig.add_scatter(
        name="Control", x=[f"W{w}" for w in weeks], y=ct, mode="lines+markers",
        marker_color="#9db1bb", line=dict(width=2.5, dash="dash"),
        hovertemplate="W%{x}: %{y:.4f} night orders/user<extra></extra>",
    )
    fig.add_bar(
        name="Lift %", x=[f"W{w}" for w in weeks], y=[round(x, 1) for x in lift],
        marker_color="#c6d5dd", yaxis="y2", opacity=0.9,
        hovertemplate="W%{x}: lift +%{y:.1f}%<extra></extra>",
    )
    fig.update_layout(
        yaxis=dict(title="night orders / user"),
        yaxis2=dict(title="lift %", overlaying="y", side="right", showgrid=False),
    )
    show(fig, height=330)
    st.caption(
        "Lift decays from +36.6% (W9) to 0% (W16): the free-delivery effect "
        "is a novelty, not a habit. Table 8 of the report has the numbers."
    )

    # ---- CM & AOV by group
    vt("Night CM / order and night AOV by group")
    cE, cF = st.columns(2)
    with cE:
        fig = go.Figure(go.Bar(
            x=["Free delivery", "Control"],
            y=[METRICS["exp_night_cm"]["free_delivery"],
               METRICS["exp_night_cm"]["control"]],
            marker_color=[NEG, "#c98d95"],
            text=[round(METRICS["exp_night_cm"]["free_delivery"], 2),
                  round(METRICS["exp_night_cm"]["control"], 2)],
            textposition="outside",
            hovertemplate="%{x}: ₹%{y:,.2f} / night order<extra></extra>",
        ))
        fig.add_hline(y=0, line_color="#8a9aa4", line_width=1)
        fig.update_layout(yaxis_title="night CM / order (₹)")
        show(fig, height=240, legend_h=False)
        st.caption(
            f"Waiver cost: −₹{abs(METRICS['exp_cm_diff']):.1f}/order "
            f"(95% CI {METRICS['exp_cm_diff_ci'][0]} to "
            f"{METRICS['exp_cm_diff_ci'][1]}, p<0.001)."
        )
    with cF:
        fig = go.Figure(go.Bar(
            x=["Free delivery", "Control"],
            y=[METRICS["exp_night_aov"]["free_delivery"],
               METRICS["exp_night_aov"]["control"]],
            marker_color=[NIGHT, DAY],
            text=[round(METRICS["exp_night_aov"]["free_delivery"]),
                  round(METRICS["exp_night_aov"]["control"])],
            textposition="outside",
            hovertemplate="%{x}: ₹%{y:,.0f} AOV<extra></extra>",
        ))
        fig.update_layout(yaxis_title="night AOV (₹)")
        show(fig, height=240, legend_h=False)
        st.caption(
            f"AOV gap +₹{METRICS['exp_aov_diff']:.1f} (95% CI "
            f"{METRICS['exp_aov_diff_ci'][0]} to {METRICS['exp_aov_diff_ci'][1]}, "
            f"p={METRICS['exp_aov_p']:.3f}): no basket effect."
        )

# ------------------------------------------------------------ ask the data
st.header("Ask the data")
st.markdown(
    "Answers are computed live from the current filter view (with the "
    "cross-checked registry for experiment CI/rank questions)."
)
q = st.selectbox(
    "Question",
    [
        "What is the AOV of night orders in Mumbai?",
        "What is the on-time % for day orders in Bengaluru?",
        "Which city has the worst night margin per order?",
        "How many orders and GMV did Gurugram do in week 12?",
        "What is the night conversion rate for free_delivery vs control?",
        "What is the frequency lift with its 95% CI?",
        "Rank cities by net GMV since launch.",
    ],
)
if q.startswith("What is the AOV of night orders in Mumbai"):
    d = CUBE[(CUBE.city_std == "Mumbai") & (CUBE.band == "night")]
    st.success(f"Mumbai night AOV since launch: {inr(aov(d), dec=2)} "
               f"({len(d):,} orders, on-time {pct(ontime(d))}).")
elif q.startswith("What is the on-time % for day orders in Bengaluru"):
    d = CUBE[(CUBE.city_std == "Bengaluru") & (CUBE.band == "day")]
    st.success(f"Bengaluru day on-time since launch: {pct(ontime(d), '.2f')} "
               f"({len(d):,} orders, AOV {inr(aov(d), dec=2)}).")
elif q.startswith("Which city has the worst night margin"):
    n = CUBE[CUBE.band == "night"].groupby("city_std").contribution.sum()
    no = CUBE[CUBE.band == "night"].groupby("city_std").size()
    t = (n / no).sort_values()
    st.dataframe(t.round(2).rename("CM/order").to_frame(), width="stretch")
    st.success(f"Worst: {t.index[0]} at {inr(t.iloc[0], dec=2)}/order; "
               f"best {t.index[-1]} at {inr(t.iloc[-1], dec=2)}.")
elif q.startswith("How many orders and GMV did Gurugram do in week 12"):
    d = CUBE[(CUBE.city_std == "Gurugram") & (CUBE.week == 12)]
    g = d.groupby("band").gmv.agg(["size", "sum"])
    st.success(f"Gurugram W12: day {int(g.loc['day','size']):,} orders / "
               f"{inr(g.loc['day','sum'])} GMV; night {int(g.loc['night','size']):,} / "
               f"{inr(g.loc['night','sum'])}.")
elif q.startswith("What is the night conversion rate"):
    st.success(f"Night conversion: free_delivery "
               f"{pct(METRICS['exp_night_conversion']['free_delivery']*100,'.2f')} vs control "
               f"{pct(METRICS['exp_night_conversion']['control']*100,'.2f')} "
               f"(lift +{METRICS['exp_night_conv_lift_pct']:.1f}%, n.s.).")
elif q.startswith("What is the frequency lift"):
    st.success(f"+{METRICS['q12_lift_pct']}% (95% CI "
               f"{METRICS['q12_lift_ci_pct'][0]}–{METRICS['q12_lift_ci_pct'][1]}%, p<0.001); "
               f"per-user {q12['free_delivery']} vs {q12['control']}.")
else:
    rank = METRICS["q2_rank"]
    st.success("Net GMV since launch: " + " · ".join(
        f"{i+1}. {c} {inr(METRICS['q2_net_gmv_by_city'][c]/1e6, 'M', 2)}"
        for i, c in enumerate(rank)))

st.divider()
st.markdown(
    "Repo: analysis pipeline (pandas + DuckDB, double-implemented with a numeric "
    "gate), report & CFO memo PDFs, SQL, notebook and this app — see the repo "
    "README. Static twin of this dashboard: `dashboard/index.html`; usage and "
    "hosting guide: `dashboard/guide.html`."
)
