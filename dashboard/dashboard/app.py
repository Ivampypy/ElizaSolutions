"""Cashback planner: analyst dashboard (Streamlit + custom CSS + Plotly).

Run from the repo root:  streamlit run dashboard/app.py

Data contract (data/dashboard/*):
  offers.csv      user_id, month, category_id, category_name, rate_pct, segment,
                  base_monthly_rub, expected_uplift_rub, cost_rub, expected_profit_rub, reason
  users.csv       user_id, bank_segment, age, home_city, segment, income_rub_year
  history.csv     user_id, month, category_id, category_name, spend_rub
  validation.csv  method, simulated_profit_rub, budget_used_pct, roi, notes
  qini.csv        share_targeted + one column per method
  meta.json       budget_total_rub, base_rub
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "dashboard"

from theme import THEME_NAMES, get_theme

# The theme comes from the switcher in the header (session_state), so colors change live.
theme_name = st.session_state.get("theme", THEME_NAMES[0])
T = get_theme(theme_name)
INK, PAPER, SURFACE, LINE, MUTED = T["ink"], T["bg"], T["surface"], T["line"], T["muted"]
BLUE, ACCENT, YELLOW, CORAL, TINT = T["primary"], T["accent"], T["free"], T["danger"], T["tint"]
MONTH_COLORS = dict(zip(["2025-10", "2025-11", "2025-12"], T["months"]))
MONTH_LABEL = {"2025-10": "Oct 2025", "2025-11": "Nov 2025", "2025-12": "Dec 2025"}
RATE_SCALE, GROUP_COLORS, HEAT = T["rates"], T["groups"], T["heat"]

st.set_page_config(page_title="Cashback planner", page_icon="◐", layout="wide")


# ----------------------------------------------------------------------------- styling
SHADOW = "0 1px 2px rgba(16,24,40,.05), 0 14px 28px -18px rgba(16,24,40,.22)"
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, .stApp, .stApp p, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp button, .stApp input, .stApp textarea, [data-baseweb="tab"],
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{
  font-family: 'Inter', sans-serif;
  color: {INK};
  font-feature-settings: "tnum" 1, "cv11" 1;
}}
.stApp {{ background: radial-gradient(900px 360px at 92% -8%, {TINT} 0%, transparent 70%), {PAPER}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], .stAppDeployButton {{ display: none; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 4rem; max-width: 1320px; }}

h1.page-title {{ font-size: 1.75rem; font-weight: 700; letter-spacing: -0.025em; margin: 0 0 .25rem 0; padding: 0; }}
p.page-sub {{ font-size: .92rem; color: {MUTED}; margin: 0 0 1.2rem 0; max-width: 64ch; }}
h2.section {{ font-size: 1.02rem; font-weight: 600; letter-spacing: -0.01em; margin: 1.6rem 0 .2rem 0; }}
p.hint {{ font-size: .82rem; color: {MUTED}; margin: 0 0 .8rem 0; max-width: 70ch; }}
.stTabs [data-testid="stColumn"] h2.section, .stTabs [data-testid="column"] h2.section {{ margin-top: 0; }}

/* filter chips (popover buttons) and the theme picker */
[data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
  background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px; box-shadow: 0 1px 2px rgba(16,24,40,.05); }}
[data-testid="stPopover"] > button, [data-testid="stPopoverButton"] {{
  background: {SURFACE}; border: 1px solid {LINE}; border-radius: 999px; min-height: 2.3rem;
  font-size: .85rem; font-weight: 500; box-shadow: 0 1px 2px rgba(16,24,40,.05); }}
[data-testid="stPopover"] > button:hover, [data-testid="stPopoverButton"]:hover {{ border-color: {BLUE}; color: {BLUE}; }}
[data-testid="stPopoverBody"] {{ border-radius: 12px; border: 1px solid {LINE}; box-shadow: 0 18px 40px -14px rgba(16,24,40,.28); }}
.stMultiSelect [data-baseweb="tag"] {{ background: {BLUE}; border-radius: 6px; }}
.stMultiSelect [data-baseweb="tag"] span {{ color: #fff; }}

/* budget strip */
.budget {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; padding: 1.15rem 1.35rem 1.05rem;
  margin-bottom: 1.2rem; box-shadow: {SHADOW}; }}
.budget-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; flex-wrap: wrap; }}
.budget-head .big {{ font-size: 1.35rem; font-weight: 700; letter-spacing: -0.02em; }}
.budget-head .note {{ font-size: .82rem; color: {MUTED}; }}
.track {{ display: flex; gap: 2px; height: 24px; margin: .85rem 0 .75rem; border-radius: 999px; overflow: hidden; background: {LINE}; }}
.track .seg {{ height: 100%; }}
.track .free {{ height: 100%; background-color: {YELLOW};
  background-image: repeating-linear-gradient(135deg, rgba(255,255,255,.45) 0 6px, transparent 6px 12px); }}
.track .over {{ height: 100%; background: {CORAL}; }}
.legend {{ display: flex; gap: 1.4rem; flex-wrap: wrap; font-size: .8rem; color: {MUTED}; }}
.legend span.sw {{ display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: .4rem; }}

/* KPI cards */
.kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: .8rem; margin: .4rem 0 1.2rem; }}
.kpi {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; padding: 1rem 1.1rem; box-shadow: {SHADOW}; }}
.kpi .v {{ font-size: 1.55rem; font-weight: 700; letter-spacing: -0.02em; }}
.kpi .l {{ font-size: .8rem; color: {MUTED}; margin-top: .15rem; }}
@media (max-width: 900px) {{ .kpis {{ grid-template-columns: repeat(2, 1fr); }} }}

/* tabs as a pill nav */
.stTabs [data-baseweb="tab-list"] {{ gap: .3rem; border-bottom: none; margin-bottom: .6rem; }}
.stTabs [data-baseweb="tab"] {{ height: 38px; padding: 0 1rem; border-radius: 10px; font-weight: 500; background: transparent; }}
.stTabs [data-baseweb="tab"] p {{ color: {MUTED}; }}
.stTabs [aria-selected="true"] {{ background: {TINT}; }}
.stTabs [aria-selected="true"] p {{ color: {INK}; font-weight: 600; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* every column inside a tab becomes a card; tables get the same frame */
.stTabs [data-testid="stColumn"], .stTabs [data-testid="column"] {{
  background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; padding: 1.1rem 1.25rem 1rem; box-shadow: {SHADOW}; }}
[data-testid="stDataFrame"] {{ border: 1px solid {LINE}; border-radius: 12px; overflow: hidden; box-shadow: {SHADOW}; }}

.reason {{ border-left: 3px solid {BLUE}; padding: .15rem 0 .15rem .8rem; margin: .5rem 0; font-size: .9rem; }}
.reason b {{ font-weight: 700; }}
*:focus-visible {{ outline: 2px solid {BLUE}; outline-offset: 2px; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------- helpers
def rub(x: float) -> str:
    a = abs(x)
    if a >= 1e6:
        return f"{x / 1e6:,.2f} M ₽"
    if a >= 1e3:
        return f"{x / 1e3:,.0f} K ₽"
    return f"{x:,.0f} ₽"


def show(fig: go.Figure) -> None:
    """Render a Plotly figure; works on old and new Streamlit versions."""
    cfg = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=cfg)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=cfg)


def style(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif", color=INK, size=12),
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=LINE, font=dict(family="Inter, sans-serif", color=INK, size=12)),
        showlegend=legend, legend=dict(orientation="h", y=-0.2, title_text=""),
        xaxis=dict(gridcolor=LINE, zeroline=False, title_text="", linecolor=LINE),
        yaxis=dict(gridcolor=LINE, zeroline=False, title_text="", linecolor=LINE),
    )
    try:  # rounded bars need a recent Plotly; older versions just skip this
        fig.update_traces(marker_cornerradius=6, selector=dict(type="bar"))
    except Exception:
        pass
    # smooth, slightly thicker lines
    fig.for_each_trace(lambda t: t.update(line_shape="spline", line_width=2.5)
                       if t.type == "scatter" and t.mode and "lines" in t.mode else None)
    return fig


def section(title: str, hint: str = "") -> None:
    st.markdown(f'<h2 class="section">{title}</h2>', unsafe_allow_html=True)
    if hint:
        st.markdown(f'<p class="hint">{hint}</p>', unsafe_allow_html=True)


def summarize(df: pd.DataFrame, by: str) -> pd.DataFrame:
    g = df.groupby(by).agg(
        clients=("user_id", "nunique"), offers=("user_id", "size"), avg_rate=("rate_pct", "mean"),
        cost=("cost_rub", "sum"), profit=("expected_profit_rub", "sum"),
        uplift=("expected_uplift_rub", "sum"),
    ).reset_index()
    g["roi"] = g["profit"] / g["cost"].where(g["cost"] > 0)
    return g


@st.cache_data(show_spinner=False)
def load_data() -> dict:
    if not (DATA_DIR / "offers.csv").exists():
        from make_dummy_data import generate
        generate()
    d = {name: pd.read_csv(DATA_DIR / f"{name}.csv") for name in ["offers", "users", "history", "validation", "qini"]}
    d["meta"] = json.loads((DATA_DIR / "meta.json").read_text())
    extra = d["users"][["user_id", "bank_segment", "age", "home_city", "income_rub_year"]]
    d["offers"] = d["offers"].merge(extra, on="user_id", how="left")
    d["offers"]["age_band"] = pd.cut(d["offers"]["age"], [17, 24, 34, 44, 54, 64, 120],
                                      labels=["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]).astype(str)
    return d


def budget_strip(cost_by_month: dict, budget: float, filtered: bool) -> None:
    used = sum(cost_by_month.values())
    pct = used / budget * 100
    segs = "".join(
        f'<div class="seg" style="width:{v / budget * 100:.3f}%;background:{MONTH_COLORS[m]}" '
        f'title="{MONTH_LABEL[m]}: {rub(v)}"></div>' for m, v in cost_by_month.items() if v > 0)
    if used <= budget:
        tail = f'<div class="free" style="width:{(budget - used) / budget * 100:.3f}%"></div>'
        status = f"{rub(budget - used)} of the budget is still free"
    else:
        tail = ""
        status = f"Over the limit by {rub(used - budget)}"
    legend = "".join(
        f'<span><span class="sw" style="background:{MONTH_COLORS[m]}"></span>{MONTH_LABEL[m]} {rub(v)}</span>'
        for m, v in cost_by_month.items())
    legend += f'<span><span class="sw" style="background:{YELLOW}"></span>Free budget</span>'
    scope = "Selected offers use" if filtered else "The plan uses"
    st.markdown(
        f'<div class="budget"><div class="budget-head">'
        f'<div class="big">{scope} {pct:.1f}% of the quarter budget</div>'
        f'<div class="note">{status}. Limit: {rub(budget)}, which is 0.4% of 2024 turnover × 3 months.</div></div>'
        f'<div class="track">{segs}{tail}</div><div class="legend">{legend}</div></div>',
        unsafe_allow_html=True)


def kpi_strip(df: pd.DataFrame) -> None:
    cost, profit = df["cost_rub"].sum(), df["expected_profit_rub"].sum()
    items = [
        (f"{len(df):,}", "Offers in selection"),
        (f"{df['user_id'].nunique():,}", "Clients with an offer"),
        (rub(profit), "Expected profit"),
        (rub(cost), "Reward cost"),
        (f"{profit / cost:.2f}" if cost else "n/a", "Profit per ruble of reward"),
    ]
    html = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in items)
    st.markdown(f'<div class="kpis">{html}</div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------------- data + filters
data = load_data()
offers_all: pd.DataFrame = data["offers"]
budget_total: float = data["meta"]["budget_total_rub"]

head_l, head_r = st.columns([5, 1.3])
with head_l:
    st.markdown('<h1 class="page-title">Cashback plan for Oct to Dec 2025</h1>'
                '<p class="page-sub">Which categories and rates the algorithm chose for each client group, '
                'what it expects to earn, and how much of the budget it spends.</p>', unsafe_allow_html=True)
with head_r:
    st.selectbox("Theme", THEME_NAMES, key="theme")


def chip_filter(col, label: str, key: str, options: list, fmt=str) -> list:
    """A pill button that opens a multiselect. The pill shows how many options are switched on."""
    now = st.session_state.get(key, options)
    caption = f"{label}: all" if len(now) == len(options) else f"{label}: {len(now)} of {len(options)}"
    try:
        pop = col.popover(caption, width="stretch")
    except TypeError:
        pop = col.popover(caption, use_container_width=True)
    with pop:
        return st.multiselect(label, options, default=options, key=key, format_func=fmt)


f_month, f_seg, f_tier, f_cat, f_rate = st.columns(5)
months = chip_filter(f_month, "Month", "f_month", list(MONTH_LABEL), MONTH_LABEL.get)
segments = chip_filter(f_seg, "Segment", "f_seg", sorted(offers_all["segment"].unique()))
tiers = chip_filter(f_tier, "Bank tier", "f_tier", ["mass", "affluent", "premium"])
cats = chip_filter(f_cat, "Category", "f_cat", sorted(offers_all["category_name"].unique()))
rates = chip_filter(f_rate, "Rate", "f_rate", sorted(offers_all["rate_pct"].unique()), lambda r: f"{r}%")

df = offers_all[
    offers_all["month"].isin(months) & offers_all["segment"].isin(segments) & offers_all["bank_segment"].isin(tiers)
    & offers_all["category_name"].isin(cats) & offers_all["rate_pct"].isin(rates)
]
is_filtered = len(df) != len(offers_all)

if df.empty:
    st.info("No offers match these filters. Select more months, segments, categories or rates in the filters above.")
    st.stop()

cost_by_month = {m: float(df.loc[df["month"] == m, "cost_rub"].sum()) for m in MONTH_LABEL}
budget_strip(cost_by_month, budget_total, is_filtered)

tab_over, tab_seg, tab_cat, tab_client, tab_model = st.tabs(
    ["Overview", "Client groups", "Categories and rates", "Client view", "Model check"])

# ----------------------------------------------------------------------------- overview
with tab_over:
    kpi_strip(df)
    left, right = st.columns(2)
    with left:
        section("Reward cost by month", "Stacked by client segment. Shows where the budget goes over time.")
        g = df.groupby(["month", "segment"], as_index=False)["cost_rub"].sum()
        g["month"] = g["month"].map(MONTH_LABEL)
        fig = px.bar(g, x="month", y="cost_rub", color="segment", color_discrete_sequence=GROUP_COLORS,
                     labels={"cost_rub": "Cost, ₽"})
        show(style(fig))
    with right:
        section("Profit and cost by category", "Categories where the blue bar towers over the grey one earn the most per ruble paid out.")
        c = df.groupby("category_name", as_index=False).agg(profit=("expected_profit_rub", "sum"), cost=("cost_rub", "sum"))
        c = c.sort_values("profit", ascending=False)
        fig = go.Figure([
            go.Bar(name="Expected profit", x=c["category_name"], y=c["profit"], marker_color=BLUE),
            go.Bar(name="Reward cost", x=c["category_name"], y=c["cost"], marker_color=MUTED),
        ])
        fig.update_layout(barmode="group")
        show(style(fig))

# ----------------------------------------------------------------------------- client groups
with tab_seg:
    group_label = st.radio("Group clients by", ["Behaviour segment", "Bank tier", "Age band"], horizontal=True)
    by = {"Behaviour segment": "segment", "Bank tier": "bank_segment", "Age band": "age_band"}[group_label]
    s = summarize(df, by).sort_values("profit", ascending=False)

    section("Group comparison", "One row per group. Sort by any column to see which groups earn the most per ruble.")
    table = s.rename(columns={by: "Group", "clients": "Clients", "offers": "Offers", "avg_rate": "Avg rate, %",
                              "cost": "Cost, ₽", "profit": "Profit, ₽", "uplift": "Extra spend, ₽", "roi": "Profit per ₽"})
    st.dataframe(table, hide_index=True, column_config={
        "Avg rate, %": st.column_config.NumberColumn(format="%.1f"),
        "Cost, ₽": st.column_config.NumberColumn(format="%,.0f"),
        "Profit, ₽": st.column_config.NumberColumn(format="%,.0f"),
        "Extra spend, ₽": st.column_config.NumberColumn(format="%,.0f"),
        "Profit per ₽": st.column_config.NumberColumn(format="%.2f"),
    })

    m1, m2 = st.columns(2)
    with m1:
        metric = st.selectbox("Compare groups by", ["Profit, ₽", "Cost, ₽", "Profit per ₽", "Avg rate, %", "Offers", "Clients"])
        fig = px.bar(table.sort_values(metric), x=metric, y="Group", orientation="h", color_discrete_sequence=[BLUE])
        show(style(fig, 320, legend=False))
    with m2:
        heat_metric = st.selectbox("Heatmap shows", ["Share of the group's offers", "Average rate, %"])
        if heat_metric.startswith("Share"):
            pv = df.pivot_table(index=by, columns="category_name", values="user_id", aggfunc="size", fill_value=0)
            pv = pv.div(pv.sum(axis=1), axis=0) * 100
            fmt = ".0f"
        else:
            pv = df.pivot_table(index=by, columns="category_name", values="rate_pct", aggfunc="mean")
            fmt = ".1f"
        fig = px.imshow(pv, text_auto=fmt, aspect="auto", color_continuous_scale=HEAT)
        fig.update_layout(coloraxis_showscale=False)
        show(style(fig, 320, legend=False))

    section("Put two groups side by side", "Pick any two groups to see how their category mix differs.")
    groups = list(s[by])
    a_col, b_col = st.columns(2)
    ga = a_col.selectbox("Group A", groups, index=0)
    gb = b_col.selectbox("Group B", groups, index=min(1, len(groups) - 1))
    mix = df[df[by].isin([ga, gb])].groupby([by, "category_name"]).size().reset_index(name="n")
    mix["share"] = mix["n"] / mix.groupby(by)["n"].transform("sum") * 100
    fig = px.bar(mix, x="category_name", y="share", color=by, barmode="group",
                 color_discrete_sequence=[BLUE, ACCENT], labels={"share": "Share of offers, %"})
    show(style(fig, 320))

# ----------------------------------------------------------------------------- categories and rates
with tab_cat:
    l, r = st.columns(2)
    with l:
        section("Rate mix per category", "How often each cashback rate was chosen. Darker means a higher rate.")
        rm = df.groupby(["category_name", "rate_pct"]).size().reset_index(name="n")
        rm["share"] = rm["n"] / rm.groupby("category_name")["n"].transform("sum") * 100
        rm["rate_pct"] = rm["rate_pct"].astype(str) + "%"
        order = [f"{x}%" for x in sorted(offers_all["rate_pct"].unique())]
        fig = px.bar(rm, y="category_name", x="share", color="rate_pct", orientation="h",
                     category_orders={"rate_pct": order}, color_discrete_sequence=RATE_SCALE,
                     labels={"share": "Share of offers, %", "category_name": ""})
        show(style(fig, 420))
    with r:
        section("Budget by category", "Reward cost split by month. Use the filters at the top to focus on one category.")
        bc = df.groupby(["category_name", "month"], as_index=False)["cost_rub"].sum()
        bc["month"] = bc["month"].map(MONTH_LABEL)
        fig = px.bar(bc, y="category_name", x="cost_rub", color="month", orientation="h",
                     color_discrete_map={MONTH_LABEL[k]: v for k, v in MONTH_COLORS.items()},
                     labels={"cost_rub": "Cost, ₽", "category_name": ""})
        fig.update_yaxes(categoryorder="total ascending")
        show(style(fig, 420))

    section("Does a higher rate buy more spend?", "Each dot is a category and rate. Higher means more extra spend per client; further right means a higher cost.")
    sc = df.groupby(["category_name", "rate_pct"], as_index=False).agg(
        uplift=("expected_uplift_rub", "mean"), cost=("cost_rub", "mean"), offers=("user_id", "size"))
    fig = px.scatter(sc, x="cost", y="uplift", size="offers", color="category_name",
                     labels={"cost": "Average cost per offer, ₽", "uplift": "Average extra spend, ₽"},
                     color_discrete_sequence=GROUP_COLORS)
    show(style(fig, 380))

# ----------------------------------------------------------------------------- client view
with tab_client:
    uid = st.selectbox("Client", sorted(df["user_id"].unique()))
    c_offers = df[df["user_id"] == uid].sort_values(["month", "category_name"])
    prof = data["users"][data["users"]["user_id"] == uid].iloc[0]
    st.markdown(
        f'<p class="hint">Client {uid}: {prof["home_city"]}, age {prof["age"]}, {prof["bank_segment"]} tier, '
        f'segment "{prof["segment"]}", income about {rub(prof["income_rub_year"])} a year.</p>', unsafe_allow_html=True)

    section("Spending before the plan", "Monthly spend in this client's top categories, Jan to Sep 2025.")
    h = data["history"][data["history"]["user_id"] == uid]
    fig = px.line(h, x="month", y="spend_rub", color="category_name", markers=True,
                  color_discrete_sequence=[BLUE, ACCENT, MUTED], labels={"spend_rub": "Spend, ₽"})
    show(style(fig, 300))

    section("Offers chosen", "")
    t = c_offers.assign(month=c_offers["month"].map(MONTH_LABEL))[
        ["month", "category_name", "rate_pct", "expected_uplift_rub", "cost_rub", "expected_profit_rub"]]
    t.columns = ["Month", "Category", "Rate, %", "Extra spend, ₽", "Cost, ₽", "Profit, ₽"]
    st.dataframe(t, hide_index=True, column_config={
        c: st.column_config.NumberColumn(format="%,.0f") for c in ["Extra spend, ₽", "Cost, ₽", "Profit, ₽"]})

    section("Why these offers")
    for _, row in c_offers.iterrows():
        st.markdown(f'<div class="reason"><b>{MONTH_LABEL[row["month"]]}, {row["category_name"]} at {row["rate_pct"]}%.</b> '
                    f'{row["reason"]}</div>', unsafe_allow_html=True)

# ----------------------------------------------------------------------------- model check
with tab_model:
    section("Methods compared on Jul to Sep 2025", "Each method was trained on data before July and scored on the months it did not see. "
            "All methods respect the same budget rules.")
    v = data["validation"]
    st.dataframe(
        v.rename(columns={"method": "Method", "simulated_profit_rub": "Simulated profit, ₽", "budget_used_pct": "Budget used, %",
                          "roi": "Profit per ₽", "notes": "Notes"}),
        hide_index=True, column_config={
            "Simulated profit, ₽": st.column_config.NumberColumn(format="%,.0f"),
            "Budget used, %": st.column_config.NumberColumn(format="%.0f"),
            "Profit per ₽": st.column_config.NumberColumn(format="%.2f"),
        })
    l, r = st.columns(2)
    with l:
        section("Simulated profit by method")
        fig = px.bar(v, x="simulated_profit_rub", y="method", orientation="h", color_discrete_sequence=[BLUE],
                     labels={"simulated_profit_rub": "Simulated profit, ₽", "method": ""})
        show(style(fig, 320, legend=False))
    with r:
        section("Qini curve", "The further a curve sits above the grey diagonal, the better the method finds clients who respond.")
        q = data["qini"].melt("share_targeted", var_name="Method", value_name="gain")
        fig = px.line(q, x="share_targeted", y="gain", color="Method",
                      color_discrete_map={"Uplift model": BLUE, "Segment average": ACCENT, "Random": MUTED},
                      labels={"share_targeted": "Share of clients targeted", "gain": "Share of total uplift captured"})
        show(style(fig, 320))
