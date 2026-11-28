"""Cashback planning workspace. Run: streamlit run dashboard/dashboard/app.py.

All data reads and trained-model inference go through the validated API client.
Observed outcomes and model-implied forecast contrasts remain distinct.
"""
from __future__ import annotations

import html
import json
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from client import DashboardClient
from theme import BASE_THEME_NAMES, THEME_NAMES, get_theme, contrast_ratio
from i18n import translate, display_frame, month_label
from settings import load_settings
from theme_css import style_theme_widgets
from history_view import history_summary, category_history

settings = load_settings()
# Native row links preserve the current presentation choices across navigation.
link_language = st.query_params.get("lang")
if "language" not in st.session_state:
    st.session_state["language"] = link_language if link_language in {"ru", "en"} else settings.default_language
if not settings.show_language_switcher:
    st.session_state["language"] = settings.default_language
LANG = st.session_state["language"]
if st.query_params.get("customer") is not None:
    st.session_state["linked_customer_navigation"] = True
if "theme" not in st.session_state:
    linked_theme = st.query_params.get("theme")
    st.session_state["theme"] = linked_theme if linked_theme in THEME_NAMES else settings.default_theme
legacy_dark_theme = st.session_state.get("theme") == "T-Bank dark"
if "color_mode" not in st.session_state:
    linked_mode = st.query_params.get("color_mode")
    st.session_state["color_mode"] = linked_mode if linked_mode in {"light", "dark"} else ("dark" if legacy_dark_theme and settings.default_theme != "T-Bank dark" else settings.color_mode)
if legacy_dark_theme:
    st.session_state["theme"] = "T-Bank"

def tr(value):
    return translate(value, LANG)

st.set_page_config(page_title=tr("Cashback planner · Eliza"), page_icon="◐", layout="wide")

theme_name = st.session_state.get("theme", settings.default_theme) if settings.dev_mode else settings.default_theme
if theme_name == "T-Bank dark":
    theme_name = "T-Bank"
color_mode = st.session_state["color_mode"] if settings.dev_mode else settings.color_mode
T = get_theme(theme_name, color_mode=color_mode)
INK, BG, SURFACE, LINE, MUTED = (T[k] for k in ["ink", "bg", "surface", "line", "muted"])
PRIMARY, ACCENT, TINT = T["primary"], T["accent"], T["tint"]
COLORS = T["groups"]

PAPER, BLUE, YELLOW, CORAL = BG, PRIMARY, T["free"], T["danger"]
MONTH_COLORS = dict(zip(["2025-10", "2025-11", "2025-12"], T["months"]))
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
.block-container, [data-testid="stMainBlockContainer"] {{
  width: 100%; max-width: {settings.max_width_px}px !important;
  padding: 2rem clamp(1rem, 3vw, {settings.horizontal_padding_rem}rem) 4rem !important;
}}
@media (max-width: 767px) {{
  .block-container, [data-testid="stMainBlockContainer"] {{ padding: 1rem !important; }}
  h1.page-title {{ font-size: 1.4rem !important; }}
}}

h1.page-title {{ font-size: 1.65rem; line-height: 1.22; font-weight: 700; letter-spacing: -0.025em; margin: 0 0 .4rem 0; padding: 0; }}
p.page-sub {{ font-size: .94rem; line-height: 1.5; color: {MUTED}; margin: 0; max-width: 76ch; }}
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
.stTabs [aria-selected="true"] {{ background: transparent; }}
.stTabs [aria-selected="true"] p {{ color: {INK}; font-weight: 600; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"], .stTabs [role="tablist"]::after {{ display: none; }}

[data-testid="stDataFrame"] {{ border: 1px solid {LINE}; border-radius: 12px; overflow: hidden; box-shadow: {SHADOW}; }}

.reason {{ border-left: 3px solid {BLUE}; padding: .15rem 0 .15rem .8rem; margin: .5rem 0; font-size: .9rem; }}
.reason b {{ font-weight: 700; }}
*:focus-visible {{ outline: 2px solid {BLUE}; outline-offset: 2px; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)



st.markdown(f"""
<style>
h3 {{ font-size: 1.08rem !important; font-weight: 600 !important; }}
[data-testid="stMetric"] {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; padding: 1rem 1.1rem; box-shadow: {SHADOW}; }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; font-size: .88rem; }}
[data-testid="stMetricValue"] {{ color: {INK}; font-size: 1.55rem; font-weight: 700; }}
[data-testid="stMetricValue"] div {{ color: {INK}; }}
[data-testid="stVerticalBlockBorderWrapper"] > div {{ background: {SURFACE}; border-color: {LINE}; border-radius: 14px; box-shadow: {SHADOW}; }}
.stTabs [data-baseweb="tab"] p {{ font-size: .9rem; }}
.status-pill {{ display: inline-block; background: {TINT}; color: {INK}; border: 1px solid {LINE}; padding: .3rem .7rem; border-radius: 999px; font-size: .85rem; margin: .3rem 0 .6rem; }}
.recommendation {{ background: {SURFACE}; border: 1px solid {LINE}; border-left: 3px solid {BLUE}; border-radius: 12px; padding: 1rem 1.2rem; box-shadow: {SHADOW}; }}
.recommendation .rate {{ color: {INK}; font-size: 1.7rem; font-weight: 700; }}
.recommendation .name {{ color: {INK}; font-weight: 600; font-size: 1rem; margin: .2rem 0 .6rem; }}
.recommendation .reason {{ color: {MUTED}; font-size: .9rem; line-height: 1.5; }}
[data-testid="stAlert"] {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; }}
[data-testid="stAlert"] p {{ color: {INK}; }}
[data-baseweb="slider"] [role="slider"] {{ background: {BLUE}; }}
</style>
""", unsafe_allow_html=True)



def escape(value: Any) -> str:
    return html.escape(str(tr(value)))


def number(value: float, decimals: int = 0) -> str:
    rendered = f"{value:,.{decimals}f}"
    return rendered.replace(",", " ").replace(".", ",") if LANG == "ru" else rendered


def rub(value: float | None) -> str:
    if value is None or pd.isna(value):
        return tr("Unavailable")
    if abs(value) >= 1_000_000:
        return f"{number(value / 1_000_000, 2)} {'млн' if LANG == 'ru' else 'M'} ₽"
    if abs(value) >= 10_000:
        return f"{number(value / 1_000, 1)} {'тыс.' if LANG == 'ru' else 'K'} ₽"
    return f"{number(value)} ₽"


def chart(fig: go.Figure, height: int = 350, *, key: str | None = None, legend_top: bool = False) -> None:
    for trace in fig.data:
        if trace.name:
            trace.name = tr(trace.name)
        for attribute in ["labels", "y"]:
            values = getattr(trace, attribute, None)
            if values is not None and len(values) and all(isinstance(value, str) for value in values):
                setattr(trace, attribute, [tr(value) for value in values])
        if getattr(trace, "x", None) is not None:
            values = list(trace.x)
            if values and all(isinstance(value, str) and len(value) == 7 and value[4] == "-" for value in values):
                fig.update_xaxes(tickmode="array", tickvals=values, ticktext=[month_label(value, LANG) for value in values])
    for axis in [fig.layout.xaxis, fig.layout.yaxis]:
        if axis.title.text:
            axis.title.text = tr(axis.title.text)
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=48 if legend_top else 20, b=0),
        template="plotly_dark" if T["is_dark"] else "plotly_white",
        paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
        font=dict(family="Inter, sans-serif", size=14, color=INK),
        legend=dict(orientation="h", y=1.18 if legend_top else -.2, x=0, title_text="", font=dict(color=INK), title_font=dict(color=INK)),
        xaxis=dict(gridcolor=LINE, zeroline=False, title_text="", tickfont=dict(color=INK), title_font=dict(color=INK), color=INK),
        yaxis=dict(gridcolor=LINE, zeroline=False, tickfont=dict(color=INK), title_font=dict(color=INK), color=INK),
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=LINE, font_size=14, font=dict(color=INK)),
    )
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})



def render_customer_history(rows: list[dict], customer_id: int) -> None:
    monthly, categories = history_summary(rows)
    if monthly.empty:
        st.info(tr("No purchasing history is available for this customer."))
        return
    if monthly["spend_rub"].sum() <= 0:
        st.info(tr("There are no purchases in the supplied history."))
        return
    st.caption(tr("Only supplied historical months are shown; no future outcomes are added."))
    view = st.radio(tr("History view"), ["total", "categories"],
                    format_func=lambda value: tr("Total spending") if value == "total" else tr("By category"),
                    horizontal=True, key=f"history_view_{customer_id}")
    if view == "total":
        left, right = st.columns([1.4, 1])
        with left:
            st.markdown(f"**{tr('Total monthly spending')}**")
            red, green, blue = (int(PRIMARY[index:index + 2], 16) for index in (1, 3, 5))
            figure = go.Figure(go.Scatter(x=monthly["month"], y=monthly["spend_rub"],
                                         mode="lines+markers", line=dict(color=PRIMARY, width=3),
                                         fill="tozeroy", fillcolor=f"rgba({red},{green},{blue},.14)",
                                         name=tr("Total spending")))
            figure.update_layout(showlegend=False)
            figure.update_yaxes(title_text=tr("Spending, ₽"))
            chart(figure, 280, key=f"history_total_{customer_id}")
        with right:
            st.markdown(f"**{tr('Top categories')}**")
            top = categories.loc[categories["spend_rub"].gt(0)].head(5).iloc[::-1]
            names = [tr(value) for value in top["category_name"]]
            short_names = [value if len(value) <= 21 else value[:19] + "…" for value in names]
            figure = go.Figure(go.Bar(x=top["spend_rub"], y=short_names, orientation="h",
                                     marker_color=PRIMARY, customdata=names,
                                     hovertemplate="<b>%{customdata}</b><br>%{x:,.0f} ₽<extra></extra>"))
            figure.update_layout(showlegend=False)
            figure.update_yaxes(automargin=True)
            figure.update_xaxes(title_text=tr("Spending, ₽"))
            chart(figure, 280, key=f"history_top_categories_{customer_id}")
    else:
        category_ids = [int(value) for value in categories["category_id"]]
        names = dict(zip(categories["category_id"], categories["category_name"]))
        selected = st.multiselect(tr("Compare up to three categories"), category_ids,
                                 default=category_ids[:3], max_selections=3,
                                 format_func=lambda category_id: tr(names[category_id]),
                                 key=f"history_categories_{customer_id}")
        series = category_history(rows, selected)
        if series.empty:
            st.info(tr("Select up to three categories to compare their history."))
            return
        if series["spend_rub"].sum() <= 0:
            st.info(tr("There are no purchases in the selected categories."))
            return
        figure = go.Figure()
        comparison_colors = list(dict.fromkeys(color for color in COLORS if contrast_ratio(color, SURFACE) >= 3))
        for index, category_id in enumerate(selected[:3]):
            category = series.loc[series["category_id"].eq(category_id)]
            if category.empty:
                continue
            figure.add_trace(go.Scatter(x=category["month"], y=category["spend_rub"], mode="lines+markers",
                                        name=tr(names[category_id]), line=dict(color=comparison_colors[index], width=2.5)))
        figure.update_yaxes(title_text=tr("Spending, ₽"))
        chart(figure, 300, key=f"history_comparison_{customer_id}", legend_top=True)

def slider_colors(key: str, fraction: float) -> None:
    """Replace Streamlit's process-theme gradient, keeping the actual progress."""
    progress = min(100.0, max(0.0, fraction * 100))
    st.markdown(f"""<style>
    .st-key-{key} [data-testid="stSlider"] [role="group"] > [data-rac][data-orientation="horizontal"] > div:first-child {{
        background-image: linear-gradient(to right, {T['interactive']} 0%, {T['interactive']} {progress:.3f}%, {LINE} {progress:.3f}%, {LINE} 100%) !important;
    }}
    </style>""", unsafe_allow_html=True)


def metric_row(items: list[tuple[str, Any]]) -> None:
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(tr(label), tr(value))


def csv_bytes(frame: pd.DataFrame, source: str) -> bytes:
    return frame.assign(estimate_source=source).to_csv(index=False).encode("utf-8-sig")


def readable_table(frame: pd.DataFrame, columns: dict[str, str]) -> pd.DataFrame:
    table = frame[[key for key in columns if key in frame.columns and not (key == "profit_proxy_rub" and frame[key].isna().all())]].copy()
    for key in table.columns:
        if key.endswith("_rub") and pd.api.types.is_numeric_dtype(table[key]):
            table[key] = table[key].round(2)
    return display_frame(table.rename(columns=columns), LANG)


def show_table(frame: pd.DataFrame, **kwargs):
    frame = display_frame(frame, LANG)
    if settings.dev_mode and settings.show_interactive_tables:
        return st.dataframe(frame, **kwargs)
    if frame.empty:
        return None
    formatters = {column: (lambda value: number(value, 2)) for column in frame if "₽" in str(column) and pd.api.types.is_numeric_dtype(frame[column])}
    markup = frame.to_html(index=False, escape=True, border=0, na_rep="—", formatters=formatters)
    st.markdown(f'<div class="native-table">{markup}</div>', unsafe_allow_html=True)
    return None


def choose_customer(customer_id: int) -> None:
    # Widget callbacks run before the next script render, so this safely updates
    # the existing native selector without navigation or lost scenario state.
    st.session_state["customer_selected_id"] = customer_id
    st.session_state["linked_customer_navigation"] = True
    st.session_state.pop("customer_prediction", None)


def show_customer_table(table: pd.DataFrame, selected_customer: int, data_split: str | None = None) -> None:
    page_size = 25
    pages = max(1, (len(table) + page_size - 1) // page_size)
    if st.session_state.get("customer_page", 1) > pages:
        st.session_state["customer_page"] = 1
    if pages > 1:
        page = st.number_input(tr("Customer page"), min_value=1, max_value=pages, value=1, step=1, key="customer_page")
        st.caption(tr("Customers per page") + f": {page_size} · {page}/{pages}")
    else:
        page = 1
    visible = table.iloc[(page - 1) * page_size:page * page_size]
    widths = [.85, 1.35, 1.05, 1.25, .8, 1.4, 1.6]
    headers = ["Action", "Customer", "Group", "City", "Approx. age", "Organic spend / month, ₽", "Training membership"]
    if data_split == "test":
        headers[-1] = "Dataset"
    active_style = f".st-key-customer_row_{selected_customer} {{ background: {TINT} !important; }}"
    st.markdown(f"""<style>
    .st-key-customer_grid {{ gap: 0 !important; padding: 0 !important; }}
    .st-key-customer_grid [data-testid="stVerticalBlock"] {{ gap: 0 !important; }}
    .st-key-customer_grid_heading {{
        min-height: 48px; padding: .45rem .6rem !important; justify-content: center !important;
        background: {SURFACE}; border-bottom: 1px solid {LINE}; box-sizing: border-box;
    }}
    .st-key-customer_grid_heading [data-testid="stMarkdownContainer"] {{ margin: 0 !important; }}
    .st-key-customer_grid [class*="st-key-customer_row_"] {{
        min-height: 48px; max-height: 64px; padding: .25rem .6rem !important;
        justify-content: center !important;
        border-bottom: 1px solid {LINE}; overflow: hidden; box-sizing: border-box;
    }}
    .st-key-customer_grid [data-testid="stHorizontalBlock"] {{ align-items: center; }}
    .st-key-customer_grid [class*="st-key-customer_row_"] [data-testid="stMarkdownContainer"] {{ margin: 0 !important; }}
    .st-key-customer_grid .customer-cell {{
        color: {INK} !important; font-family: Inter, sans-serif; font-size: .88rem;
        line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        margin: 0; padding: 0;
    }}
    .st-key-customer_grid .customer-cell strong {{ color: {INK} !important; font-weight: 600; }}
    .st-key-customer_grid .customer-cell .customer-name {{
        color: {MUTED} !important; display: block; font-size: .78rem; margin-top: .12rem;
        white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }}
    .st-key-customer_grid .customer-heading {{
        color: {MUTED} !important; font-size: .8rem; font-weight: 600; line-height: 1.2;
        overflow-wrap: normal; word-break: normal;
        padding: 0; margin: 0;
    }}
    .st-key-customer_grid [data-testid="stButton"] button {{
        height: 32px !important; min-height: 32px !important; padding: .15rem .4rem !important;
    }}
    .st-key-customer_grid [data-testid="stButton"] button p {{ font-size: .82rem !important; }}
    {active_style}
    </style>""", unsafe_allow_html=True)

    def cell(column, value, secondary=None):
        label = escape(value)
        detail = f'<span class="customer-name">{escape(secondary)}</span>' if secondary is not None else ""
        primary = f"<strong>{label}</strong>" if secondary is not None else label
        title = escape(f"{value} · {secondary}" if secondary is not None else value)
        column.markdown(f'<div class="customer-cell" title="{title}">{primary}{detail}</div>', unsafe_allow_html=True)

    with st.container(height=420, border=True, key="customer_grid"):
        with st.container(key="customer_grid_heading"):
            for column, heading in zip(st.columns(widths, gap="small"), headers):
                column.markdown(f'<div class="customer-heading">{escape(tr(heading))}</div>', unsafe_allow_html=True)
        for row in visible.to_dict(orient="records"):
            customer_id = int(row["user_id"])
            with st.container(key=f"customer_row_{customer_id}"):
                columns = st.columns(widths, gap="small", vertical_alignment="center")
                columns[0].button(tr("Selected") if customer_id == selected_customer else tr("Select"),
                                  key=f"customer_choose_{customer_id}",
                                  type="primary" if customer_id == selected_customer else "secondary",
                                  on_click=choose_customer, args=(customer_id,), width="stretch")
                cell(columns[1], customer_id, tr(row.get("name", "")))
                cell(columns[2], tr(row.get("segment_name") or row.get("bank_segment", "")))
                cell(columns[3], row.get("home_city") or tr("City unavailable"))
                cell(columns[4], row.get("age") if row.get("age") is not None else "—")
                cell(columns[5], rub(row.get("organic_mean_total_spend_rub")))
                membership = tr({"trained": "Trained", "verified_unseen": "Unseen", "unknown": "Not verified"}.get(row.get("membership_status"), "Not verified"))
                cell(columns[6], tr("Test") if data_split == "test" else membership)


st.markdown(f"""
<style>
.native-table {{ overflow: auto; max-height: 420px; background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; margin-bottom: .75rem; box-shadow: {SHADOW}; }}
.native-table table {{ width: 100%; border-collapse: collapse; font-size: .88rem; color: {INK}; }}
.native-table th {{ position: sticky; top: 0; background: {SURFACE}; color: {MUTED}; text-align: left; font-weight: 600; white-space: nowrap; }}
.native-table th, .native-table td {{ padding: .65rem .75rem; border-bottom: 1px solid {LINE}; }}
.native-table tbody tr:hover {{ background: {TINT}; }}
.native-table a {{ color: {INK}; background: {TINT}; border-radius: 6px; padding: .25rem .5rem; text-decoration: none; white-space: nowrap; }}
</style>
""", unsafe_allow_html=True)


# Apply brand and light/dark widget colors after all legacy/custom style rules.
st.markdown(style_theme_widgets(T), unsafe_allow_html=True)

@st.cache_resource
def get_client() -> DashboardClient:
    return DashboardClient()


if settings.dev_mode:
    head_l, head_theme, head_mode, head_language = st.columns([6.4, 1.65, 1.45, 1.2], gap="medium", vertical_alignment="bottom")
else:
    head_l, head_language = st.columns([10, 1.2], gap="medium", vertical_alignment="bottom")
with head_l:
    title = settings.title_ru if LANG == "ru" else settings.title_en
    subtitle = settings.subtitle_ru if LANG == "ru" else settings.subtitle_en
    st.markdown(f'<h1 class="page-title">{escape(title)}</h1><p class="page-sub">{escape(subtitle)}</p>', unsafe_allow_html=True)
if settings.dev_mode:
    with head_theme:
        st.selectbox(tr("Theme"), BASE_THEME_NAMES, key="theme", format_func=tr)
    with head_mode:
        st.selectbox(tr("Appearance"), ["light", "dark"], key="color_mode", format_func=lambda value: tr("Light") if value == "light" else tr("Dark"))
with head_language:
    if settings.show_language_switcher:
        st.selectbox(tr("Language"), ["ru", "en"], key="language", format_func=lambda value: "RU" if value == "ru" else "EN")
st.write("")

budget_pct = settings.scenario_budget_pct
if settings.show_scenario_controls:
    if "scenario_budget" not in st.session_state:
        try:
            st.session_state["scenario_budget"] = min(100, max(0, int(float(st.query_params.get("budget", budget_pct)))))
        except (ValueError, TypeError):
            st.session_state["scenario_budget"] = int(budget_pct)
    budget_control, refresh_control = st.columns([4, 1])
    with budget_control.popover(tr("Scenario budget"), width="stretch"):
        budget_pct = st.slider(tr("Share of nominal budget"), 0, 100, step=5, format="%d%%", key="scenario_budget")
        slider_colors("scenario_budget", budget_pct / 100)
    if refresh_control.button(tr("Refresh data"), key="refresh_data", width="stretch"):
        st.cache_resource.clear()
        st.session_state.pop("customer_prediction", None)
        st.rerun()

try:
    client = get_client()
    data = client.dashboard(budget_pct=budget_pct)
except Exception as exc:
    st.error(tr(f"The planning data could not be loaded. {exc}"))
    if st.button(tr("Try again"), key="retry_dashboard"):
        st.cache_resource.clear()
        st.rerun()
    st.stop()

meta, summary = data["meta"], data["summary"]
observed = data["observed"]
model = data["model"]
if meta.get("mode") != "live" or model.get("status") != "connected":
    st.error(tr("A trained model and source data are required. No generated fallback is enabled."))
    st.stop()
mode_label = tr("Trained model · source data")
model_badge = f' · {escape(model["model_version"])}' if settings.show_technical_details else ""
st.markdown(f'<div class="status-pill">{escape(mode_label)}{model_badge} · {tr("October–December 2025")}</div>', unsafe_allow_html=True)

used, limit = summary["nominal_cost_rub"], summary["budget_limit_rub"]
pct = used / limit * 100 if limit else 0
monthly_costs = {m: sum(row["nominal_cost_rub"] for row in data["offers"] if row["month"] == m) for m in MONTH_COLORS}
segments_html = "".join(f'<div class="seg" style="width:{cost / limit * 100 if limit else 0:.3f}%;background:{MONTH_COLORS[m]}"></div>' for m, cost in monthly_costs.items())
free_html = f'<div class="free" style="width:{100 - min(100, max(0, pct)):.3f}%"></div>'
legend_html = "".join(f'<span><span class="sw" style="background:{MONTH_COLORS[m]}"></span>{month_label(m, LANG)} {rub(cost)}</span>' for m, cost in monthly_costs.items())
legend_html += f'<span><span class="sw" style="background:{YELLOW}"></span>{tr("Free budget")}</span>'
st.markdown(
    f'<div class="budget"><div class="budget-head"><div class="big">{tr(f"The scenario uses {pct:.1f}% of the quarter budget")}</div>'
    f'<div class="note">{tr(f'{rub(summary["remaining_budget_rub"])} free. Scenario limit: {rub(limit)}.')}</div></div>'
    f'<div class="track">{segments_html}{free_html}</div><div class="legend">{legend_html}</div></div>', unsafe_allow_html=True)
st.caption(tr(f'Official cap {rub(summary["budget_cap_rub"])} = 0.25% × 3 × monthly eligible organic spend. Forecast cashback payout is a separate quantity.'))

tab_labels = [tr("Overview"), tr("Customer scoring"), tr("Segment planner"), tr("Categories")]
if settings.show_model_tab:
    tab_labels.append(tr("Data & model"))
tabs = st.tabs(tab_labels, default=tr("Customer scoring") if st.session_state.get("linked_customer_navigation") else tr("Overview"))
overview, scoring, planner, categories_tab = tabs[:4]
model_tab = tabs[4] if settings.show_model_tab else None

with overview:
    metric_row([
        (tr("Customers in history"), f'{observed["population"]["customers"]:,}'),
        (tr("Source transactions"), f'{observed["population"]["transaction_count"]:,}'),
        (tr("Forecast difference · scenario"), rub(summary["incremental_spend_rub"])),
        (tr("Forecast cashback payout"), rub(summary["predicted_payout_rub"])),
    ])
    left, right = st.columns([1.4, 1])
    with left, st.container(border=True):
        st.subheader(tr("The spending history behind the plan"))
        st.caption(tr("Observed error-free positive purchases, across all categories. Historical change alone does not measure cashback effect."))
        history = pd.DataFrame(data["monthly"])
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=history["month"], y=history["successful_purchase_rub"], mode="lines+markers",
                                 name=tr("Observed purchases"), line=dict(color=PRIMARY, width=3), fill="tozeroy",
                                 fillcolor="rgba(130,140,160,.09)"))
        fig.add_shape(type="line", x0="2025-01-01", x1="2025-01-01", y0=0, y1=1, yref="paper", line=dict(dash="dot", color=MUTED))
        fig.update_yaxes(title_text=tr("Monthly purchases, ₽"))
        chart(fig)
        st.caption(tr("2024: organic history · Jan–Sep 2025: randomized campaigns · Oct–Dec 2025: no observed outcomes."))
    with right, st.container(border=True):
        st.subheader(tr("Where the scenario budget goes"))
        st.caption(tr("Nominal allocation by customer group, counted once over the quarter."))
        plan = pd.DataFrame(data["offers"])
        if plan.empty:
            st.info(tr("No offers are selected within this budget. The source history and model remain available."))
        else:
            allocation = plan.groupby("segment", as_index=False)["nominal_cost_rub"].sum().sort_values("nominal_cost_rub")
            full_names = [tr(value) for value in allocation["segment"]]
            short_names = [name if len(name) <= 24 else name[:22].rstrip() + "…" for name in full_names]
            fig = go.Figure(go.Bar(x=allocation["nominal_cost_rub"], y=short_names, orientation="h",
                                   marker_color=PRIMARY, customdata=full_names,
                                   hovertemplate="<b>%{customdata}</b><br>%{x:,.0f} ₽<extra></extra>"))
            fig.update_layout(showlegend=False)
            fig.update_xaxes(title_text=tr("Nominal cost, ₽"), automargin=True)
            fig.update_yaxes(automargin=True)
            chart(fig, 350, key="overview_budget_by_segment")
    st.subheader(tr("Three different economic quantities"))
    metric_row([
        (tr("Nominal budget consumption"), rub(summary["nominal_cost_rub"])),
        (tr("Forecast payout"), rub(summary["predicted_payout_rub"])),
        (tr("Conditional profit proxy"), rub(summary.get("profit_proxy_rub"))),
    ])
    st.caption(tr("Nominal cost uses the official organic baseline; payout uses model-predicted purchases. Forecast differences are not established causal effects. The displayed margin-minus-payout proxy assumes no partner funding and is not observed incremental profit."))

@st.fragment
def render_customer_scoring() -> None:
    st.markdown('<div id="customer-scoring"></div>', unsafe_allow_html=True)
    st.subheader(tr("Cashback prediction for a source customer"))
    st.caption(tr("Select a row to inspect the customer, then run a prediction for their cashback categories and rates."))
    if st.session_state.get("customer_cohort_model") != data["model"]["model_version"]:
        st.session_state["customer_cohort_model"] = data["model"]["model_version"]
        st.session_state["customer_cohort"] = "test"
        for key in ["customer_selected_id", "customer_groups", "customer_page", "customer_prediction"]:
            st.session_state.pop(key, None)
    cohort_mode = st.radio(tr("Customer cohort"), ["test", "all"], horizontal=True,
                           format_func=lambda value: tr("All source customers") if value == "all" else tr("Held-out test period"),
                           key="customer_cohort")
    require_unseen = False
    selected_split = "test" if cohort_mode == "test" else None
    try:
        customer_rows = client.customers(split=selected_split)
    except Exception as exc:
        st.error(tr(f"The customer cohort could not be loaded. {exc}"))
        customer_rows = []
    cohort = pd.DataFrame(customer_rows)
    if selected_split == "test" and not cohort.empty:
        st.caption(tr("Original test split: August–September 2025; 67,540 observations excluded from fitting and early stopping."))
    if cohort.empty:
        st.info(tr("No source customers are outside the loaded model’s training set.") if require_unseen else tr("No source customers are available."))
    else:
        search_col, group_col = st.columns([2, 1])
        search = search_col.text_input(tr("Find a customer"), placeholder=tr("Customer ID, name or city"), key="customer_search")
        group_field = "segment_name" if "segment_name" in cohort and cohort["segment_name"].notna().any() else "bank_segment"
        group_options = sorted(cohort[group_field].dropna().unique())
        cohort_groups = group_col.multiselect(tr("Customer groups"), group_options, default=group_options, key="customer_groups", format_func=tr)
        table = cohort[cohort[group_field].isin(cohort_groups)].copy()
        if search:
            raw_searchable = table[[c for c in ["user_id", "name", "home_city", "bank_segment", "segment_name"] if c in table]].astype(str)
            searchable = raw_searchable.map(tr)
            mask = searchable.apply(lambda col: col.str.contains(search, case=False, regex=False)).any(axis=1) | raw_searchable.apply(lambda col: col.str.contains(search, case=False, regex=False)).any(axis=1)
            table = table[mask]
        if table.empty:
            st.info(tr("No customers match these filters."))
        else:
            table = table.reset_index(drop=True)
            display_columns = {"user_id": tr("Customer ID"), "name": tr("Customer"), "bank_segment": tr("Group"), "home_city": tr("City"),
                               "age": tr("Approx. age"), "organic_mean_total_spend_rub": tr("Organic spend / month, ₽"),
                               "organic_active_months": tr("Active months"), "membership_status": tr("Training membership")}
            ids = [int(value) for value in table["user_id"]]
            if st.session_state.get("customer_selected_id") not in ids:
                st.session_state["customer_selected_id"] = ids[0]
            names_by_id = dict(zip(table["user_id"], table["name"]))
            linked_customer = st.query_params.get("customer")
            if linked_customer is not None:
                try:
                    requested_id = int(linked_customer)
                    if requested_id in ids:
                        st.session_state["customer_selected_id"] = requested_id
                except (TypeError, ValueError):
                    pass
                del st.query_params["customer"]
            selected_customer = st.selectbox(tr("Select customer"), ids, key="customer_selected_id",
                                            format_func=lambda customer_id: f"{customer_id} · {tr(names_by_id[customer_id])}")
            show_customer_table(table, int(selected_customer), data_split=selected_split)
            uid = int(selected_customer)
            st.caption(tr(f"Selected customer: {uid}. Use the list or the Select button in a row to change the customer."))
            try:
                detail = client.customer(uid)
            except Exception as exc:
                st.error(tr(f"Customer details could not be loaded. {exc}"))
                detail = None
            if detail:
                person = detail["customer"]
                left, right = st.columns([1.35, 1])
                with left, st.container(border=True):
                    st.subheader(tr(person.get("name", f"Customer {uid}")))
                    st.caption(f'{person.get("home_city") or tr("City unavailable")} · {tr("Bank tier")}: {tr(person.get("bank_segment", ""))} · {tr("Approx. age")}: {person.get("age") if person.get("age") is not None else "—"}')
                    if person.get("segment_name"):
                        st.caption(f'{tr("Model segment")}: {person["segment_name"]}')
                    metric_row([
                        (tr("Organic spend / month"), rub(person.get("organic_mean_total_spend_rub"))),
                        (tr("Active organic months"), str(person.get("organic_active_months", "—"))),
                    ])
                    st.write(tr(f'**Annual income snapshot:** {rub(person.get("income_rub_year"))}'))
                    st.caption(tr("Demographics and income are descriptive profile snapshots. Spending features are used for the prediction contract."))
                    if person.get("organic_cold_start"):
                        st.info(tr("Cold start: no organic purchasing history. A no-offer result may be appropriate when evidence is limited."))
                    st.caption(tr(detail["membership"]["reason"]))
                with right, st.container(border=True):
                    st.subheader(tr("Prediction setup"))
                    max_categories = st.select_slider(tr("Maximum cashback categories"), options=[1, 2, 3], value=3, key="customer_max_categories")
                    slider_colors("customer_max_categories", (max_categories - 1) / 2)
                    st.write(tr("**Offer period:** October–December 2025"))
                    st.write(tr("**Baseline:** zero cashback"))
                    st.caption(tr("The selected categories and rates remain fixed across all three months. Scoring one customer is an individual preview; the segment plan uses identical terms within each group."))
                    run_prediction = st.button(tr("Predict cashback"), type="primary", key="predict_customer", width="stretch")
                result_key = (uid, max_categories, budget_pct, require_unseen, data["model"]["model_version"])
                if run_prediction:
                    try:
                        with st.spinner(tr("Calculating customer recommendations…")):
                            result = client.predict(uid, max_categories=max_categories, budget_pct=budget_pct, require_unseen=require_unseen)
                        st.session_state["customer_prediction"] = {"key": result_key, "result": result}
                    except Exception as exc:
                        st.session_state.pop("customer_prediction", None)
                        st.error(tr(f"Prediction failed. {exc}"))
                stored = st.session_state.get("customer_prediction")
                if not stored or stored["key"] != result_key:
                    st.info(tr("Run a prediction to see this customer’s recommended cashback categories, expected spending and cost details."))
                else:
                    result = stored["result"]
                    st.divider()
                    st.subheader(tr("Recommended cashback"))
                    version_caption = f' · {result["model_version"]}' if settings.show_technical_details else ""
                    st.caption(f'{tr("Model prediction")}{version_caption} · {tr("Quarter totals")}')
                    offer_rows = result["offers"]
                    if not offer_rows:
                        st.info(tr("No positive cashback offer is selected under this scenario. The zero-cashback option remains available."))
                    else:
                        for col, row in zip(st.columns(len(offer_rows)), offer_rows):
                            with col:
                                st.markdown(f'<div class="recommendation"><div class="rate">{row["rate_pct"]:g}%</div>'
                                            f'<div class="name">{escape(row["category_name"])}</div>'
                                            f'<div class="reason">{escape(row["reason"])}</div></div>', unsafe_allow_html=True)
                        st.write(tr(""))
                    totals = result["summary"]
                    metric_row([
                        (tr("Forecast difference · quarter"), rub(totals["incremental_spend_rub"])),
                        (tr("Nominal cost · quarter"), rub(totals["nominal_cost_rub"])),
                        (tr("Forecast payout · quarter"), rub(totals["predicted_payout_rub"])),
                    ])
                    a, b = st.columns(2)
                    with a, st.container(border=True):
                        st.subheader(tr("With cashback vs zero cashback"))
                        forecast = pd.DataFrame(result["monthly"])
                        if not forecast.empty:
                            fig = go.Figure([
                                go.Bar(name=tr("Zero cashback"), x=forecast["month"], y=forecast["baseline_spend_rub"], marker_color=MUTED),
                                go.Bar(name=tr("Selected cashback"), x=forecast["month"], y=forecast["predicted_spend_rub"], marker_color=PRIMARY),
                            ])
                            fig.update_layout(barmode="group")
                            fig.update_yaxes(title_text=tr("Predicted purchases, ₽"))
                            chart(fig, 310)
                    with b, st.container(border=True):
                        st.subheader(tr("The rate response behind the choice"))
                        curves = pd.DataFrame(result["curves"])
                        if not curves.empty:
                            selected_cats = [r["category_id"] for r in offer_rows]
                            if selected_cats:
                                curves = curves[curves["category_id"].isin(selected_cats)]
                            else:
                                curves = curves[curves["category_id"].isin(curves["category_id"].unique()[:3])]
                            fig = px.line(curves, x="rate_pct", y="predicted_monthly_rub", color="category_name", markers=True,
                                          color_discrete_sequence=COLORS, labels={"rate_pct": tr("Cashback rate, %"), "predicted_monthly_rub": tr("Predicted monthly spend, ₽")})
                            chart(fig, 310)
                    st.subheader(tr("Compare available cashback rates"))
                    alternatives = pd.DataFrame(result["rate_options"])
                    if not alternatives.empty:
                        available_categories = alternatives["category_id"].drop_duplicates().tolist()
                        preferred = offer_rows[0]["category_id"] if offer_rows else available_categories[0]
                        if st.session_state.get("rate_comparison_customer") != uid:
                            st.session_state["rate_comparison_customer"] = uid
                            st.session_state["rate_comparison_category"] = preferred
                        comparison_category = st.selectbox(tr("Cashback category"), available_categories,
                            key="rate_comparison_category", format_func=lambda cid: tr(next(c["category_name"] for c in result["rate_options"] if c["category_id"] == cid)))
                        comparison = alternatives.loc[alternatives.category_id.eq(comparison_category) & alternatives.rate_pct.gt(0)].copy()
                        comparison["selected"] = comparison["selected"].map(lambda value: tr("Recommended") if value else "—")
                        comparison["within_preview_allowance"] = comparison["within_preview_allowance"].map(lambda value: tr("Yes") if value else tr("No"))
                        comparison = comparison[["rate_pct", "predicted_monthly_rub", "incremental_spend_rub", "nominal_cost_rub", "predicted_payout_rub", "profit_proxy_rub", "selected", "within_preview_allowance"]]
                        show_table(readable_table(comparison, {
                            "rate_pct": tr("Cashback, %"), "predicted_monthly_rub": tr("Predicted / month, ₽"),
                            "incremental_spend_rub": tr("Forecast difference / quarter, ₽"),
                            "nominal_cost_rub": tr("Nominal cost / quarter, ₽"), "predicted_payout_rub": tr("Payout / quarter, ₽"),
                            "profit_proxy_rub": tr("Conditional profit / quarter, ₽"), "selected": tr("Selection"),
                            "within_preview_allowance": tr("Within individual allowance")}), hide_index=True)
                        st.caption(tr("All allowed rates are scored by the original model. The recommended rate maximizes the colleague's optimizer objective; higher spending alone does not imply higher profit."))
                    if offer_rows:
                        st.subheader(tr("Recommendation details"))
                        prediction_table = pd.DataFrame(offer_rows)
                        show_table(display_frame(readable_table(prediction_table, {
                            "category_name": tr("Category"), "rate_pct": tr("Cashback, %"), "baseline_monthly_rub": tr("Baseline / month, ₽"),
                            "predicted_monthly_rub": tr("Predicted / month, ₽"), "incremental_spend_rub": tr("Forecast difference / quarter, ₽"),
                            "nominal_cost_rub": tr("Nominal cost / quarter, ₽"), "predicted_payout_rub": tr("Payout / quarter, ₽"),
                            "profit_proxy_rub": tr("Conditional profit / quarter, ₽")}), LANG), hide_index=True, width="stretch")
                        st.download_button(tr("Download customer prediction CSV"), csv_bytes(prediction_table, result["source"]),
                                           file_name=f'{result["source"]}_customer_{uid}_cashback.csv', mime="text/csv", key="download_prediction")
                    if settings.show_technical_details:
                        with st.expander(tr("Prediction assumptions and model inputs")):
                            for assumption in result["assumptions"]:
                                st.write(tr(f"• {assumption}"))
                            st.caption(tr("Available customer organic summaries. The live service loads the full declared candidate-feature schema from prepared inference data."))
                            st.json(detail["features"])
                if settings.show_customer_history:
                    with st.expander(tr("Customer history preview")):
                        st.caption(tr("Observed purchasing history from the source data."))
                        render_customer_history(detail["history"], uid)


with scoring:
    render_customer_scoring()

with planner:
    st.subheader(tr("One consistent plan for every customer group"))
    st.caption(tr("Groups come from the loaded segmentation artifacts. All customers in a group receive the same selected categories and rates for the quarter."))
    plan = pd.DataFrame(data["offers"])
    group_names = [row["name"] for row in data["segments"]]
    category_names = sorted({row["category_name"] for row in data["offers"]})
    a, b = st.columns(2)
    selected_groups = a.multiselect(tr("Plan groups"), group_names, default=group_names, key="plan_groups", format_func=tr)
    selected_categories = b.multiselect(tr("Plan categories"), category_names, default=category_names, key="plan_categories", format_func=tr)
    if plan.empty:
        st.info(tr("This scenario selects no offers. The full nominal budget remains available."))
    else:
        selected_plan = plan[plan["segment"].isin(selected_groups) & plan["category_name"].isin(selected_categories)].copy()
        if selected_plan.empty:
            st.info(tr("No plan rows match this selection."))
        else:
            compact = selected_plan.groupby(["segment", "customers", "category_name", "rate_pct"], as_index=False)[
                ["nominal_cost_rub", "incremental_spend_rub", "predicted_payout_rub", "profit_proxy_rub"]].sum(min_count=1)
            show_table(display_frame(readable_table(compact, {
                "segment": tr("Group"), "customers": tr("Customers"), "category_name": tr("Category"), "rate_pct": tr("Cashback, %"),
                "nominal_cost_rub": tr("Nominal cost / quarter, ₽"), "incremental_spend_rub": tr("Forecast difference / quarter, ₽"),
                "predicted_payout_rub": tr("Payout / quarter, ₽"), "profit_proxy_rub": tr("Conditional profit / quarter, ₽")}), LANG),
                hide_index=True, width="stretch")
            a, b = st.columns(2)
            with a, st.container(border=True):
                st.subheader(tr("Allocation by group"))
                grouped = compact.groupby("segment", as_index=False)["nominal_cost_rub"].sum()
                chart(px.bar(grouped, y="segment", x="nominal_cost_rub", orientation="h", color="segment", color_discrete_sequence=COLORS,
                             labels={"nominal_cost_rub": tr("Nominal cost, ₽")}), 310)
            with b, st.container(border=True):
                st.subheader(tr("Forecast difference and payout"))
                g = compact.groupby("segment", as_index=False)[["incremental_spend_rub", "predicted_payout_rub"]].sum()
                fig = go.Figure([
                    go.Bar(name=tr("Forecast difference"), x=g["segment"], y=g["incremental_spend_rub"], marker_color=PRIMARY),
                    go.Bar(name=tr("Cashback payout"), x=g["segment"], y=g["predicted_payout_rub"], marker_color=ACCENT),
                ])
                fig.update_layout(barmode="group")
                chart(fig, 310)
            st.download_button(tr("Download scenario plan CSV"), csv_bytes(selected_plan, meta["mode"]),
                               file_name=f'{meta["mode"]}_cashback_scenario_q4_2025.csv', mime="text/csv", key="download_plan")
            st.caption(tr("Export contains group-level planning estimates. It is not a validated customer submission file."))

with categories_tab:
    st.subheader(tr("Category economics and offer limits"))
    st.caption(tr("The actual category catalog controls eligibility and feasible rates. Demand measures preference; it does not establish incremental response."))
    category_frame = pd.DataFrame(data["categories"])
    eligible_only = st.toggle(tr("Show eligible categories only"), value=True, key="eligible_only")
    selected_catalog = category_frame[category_frame["eligible"]] if eligible_only else category_frame
    show_table(display_frame(readable_table(selected_catalog, {
        "name": tr("Category"), "eligible": tr("Eligible"), "margin": tr("Revenue margin"), "max_rate_pct": tr("Maximum cashback, %"),
        "allowed_rates_pct": tr("Allowed rates, %"), "organic_monthly_spend_rub": tr("Organic spend / month, ₽"),
        "transaction_count": tr("Historical transactions")}), LANG), hide_index=True, width="stretch",
        column_config={tr("Revenue margin"): st.column_config.NumberColumn(format="%.3f"),
                       tr("Organic spend / month, ₽"): st.column_config.NumberColumn(format="%,.0f")})
    a, b = st.columns(2)
    with a, st.container(border=True):
        st.subheader(tr("Largest organic categories"))
        biggest = selected_catalog.nlargest(10, "organic_monthly_spend_rub").sort_values("organic_monthly_spend_rub")
        chart(px.bar(biggest, x="organic_monthly_spend_rub", y="name", orientation="h", color_discrete_sequence=[PRIMARY],
                     labels={"organic_monthly_spend_rub": tr("Organic monthly purchases, ₽"), "name": ""}), 420)
    with b, st.container(border=True):
        st.subheader(tr("Margin and feasible cashback"))
        fig = px.scatter(selected_catalog, x="max_rate_pct", y="margin", size="organic_monthly_spend_rub", hover_name="name",
                         color="eligible", color_discrete_map={True: PRIMARY, False: MUTED},
                         labels={"max_rate_pct": tr("Maximum rate, %"), "margin": tr("Category revenue margin")})
        fig.update_yaxes(tickformat=".0%")
        chart(fig, 420)
    st.caption(tr("No partner contribution is supplied in the category catalog. Forecast payout and conditional profit remain separate from nominal budget allocation."))

if model_tab is not None:
    with model_tab:
        model = data["model"]
        preparation = observed.get("model_preparation", {})
        st.subheader(tr("Loaded model"))
        readiness = tr("Connected model")
        metric_row([
            (tr("Scoring model"), readiness),
            (tr("Prepared model inputs"), str(len(model.get("feature_columns", [])))),
            (tr("Preparation checks passed"), f'{preparation.get("validations_passed", 0)} / {preparation.get("validation_count", 0)}'),
        ])
        st.write(f'**{tr("Model architecture")}:** {model["architecture"]}')
        st.caption(f'{tr("Model version")}: {model["model_version"]}')
        st.caption(tr("Predictions use the configured trained model and its declared input schema. Preparation checks and model evaluation are shown separately."))
        for note in model.get("notes", []):
            st.write(tr(f"• {note}"))
        if not model.get("metrics"):
            st.info(tr("The loaded artifacts contain no evaluation metrics. No accuracy or profit score is inferred."))
        else:
            show_table(readable_table(pd.DataFrame(model["metrics"]), {"name":tr("Metric"), "value":tr("Value"), "dataset":tr("Evaluation data"), "notes":tr("Notes")}), hide_index=True)
        st.subheader(tr("A chronological data contract"))
        period_rows = []
        for period, values in preparation.get("periods", model.get("periods", {})).items():
            period_rows.append({tr("Purpose"): tr(period.title()), tr("Months"): (" — " if LANG == "ru" else " to ").join(values["calendar"]), tr("Month indices"): ", ".join(map(str, values["months"]))})
        show_table(display_frame(pd.DataFrame(period_rows), LANG), hide_index=True, width="stretch")
        st.caption(tr("History is frozen at September 2025. Held-out months do not imply held-out customers. Training membership is reconstructed from the supplied notebook and hash-verified training rows."))
        dataset_rows = [{tr("Dataset"): name, tr("Rows"): item["rows"], tr("Columns"): item["columns"]} for name, item in preparation.get("datasets", {}).items()]
        if dataset_rows:
            show_table(display_frame(pd.DataFrame(dataset_rows), LANG), hide_index=True, width="stretch")
        a, b = st.columns(2)
        with a, st.container(border=True):
            st.subheader(tr("What the model predicts"))
            st.write(tr(preparation.get("target_definition", tr("Error-free positive monthly category purchases, in rubles."))))
            st.caption(tr("Primary target: " + preparation.get("primary_target_column", "target_spend_rub")))
            st.caption(tr("Expected spending under cashback is contrasted with zero cashback. Individual causal uplift is not observed."))
        with b, st.container(border=True):
            st.subheader(tr("Source data quality"))
            population = observed["population"]
            st.write(tr(f'{population["failed_transaction_count"]:,} transactions have error flags.'))
            st.write(tr(f'{population["organic_cold_start_customers"]:,} customers have no organic positive purchase history.'))
            st.write(tr(f'{population["cold_start_customers"]:,} customer has no transaction history at all.'))
            st.caption(tr("The official nominal baseline retains all positive purchases, as required by the supplied validator. Modeling purchases exclude flagged transactions."))
        with st.expander(tr("Known limitations and preparation checks")):
            for limitation in data["quality"]["limitations"]:
                st.write(tr(f"• {limitation}"))
            findings = data["quality"].get("findings", [])
            if findings:
                show_table(display_frame(pd.DataFrame(findings), LANG), hide_index=True, width="stretch")
            validation_rows = preparation.get("validation_results", [])
            if validation_rows:
                show_table(display_frame(pd.DataFrame(validation_rows), LANG), hide_index=True, width="stretch")
        if settings.show_technical_details:
            with st.expander(tr("Model input schema and source provenance")):
                st.write(tr(preparation.get("feature_columns", model.get("feature_columns", []))))
                st.json(observed.get("provenance", {}))
                st.json(model.get("provenance", {}))
                st.caption(tr(f'API schema {meta["schema_version"]} · scoring version {meta["model_version"]}'))
