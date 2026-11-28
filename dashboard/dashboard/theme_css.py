"""Semantic widget colors for every brand palette and light/dark mode."""
from __future__ import annotations


def style_theme_widgets(theme: dict) -> str:
    """Layer after page/table CSS so browser widgets respect the active palette."""
    bg, surface, ink, muted, line, tint = (theme[key] for key in
        ("bg", "surface", "ink", "muted", "line", "tint"))
    interactive, on_interactive = theme["interactive"], theme["on_interactive"]
    control_border = theme.get("control_border", line)
    mode = theme.get("color_mode", "dark" if theme.get("is_dark") else "light")
    return f"""
<style>
html, body, .stApp {{ color-scheme: {mode}; }}
.stApp {{ color: {ink}; accent-color: {interactive}; }}
.stApp [data-testid="stText"], .stApp [data-testid="stText"] div,
.stApp [data-testid="stWidgetLabel"], .stApp [data-testid="stWidgetLabel"] p {{ color: {ink} !important; }}
/* Visible scrollbars on the page, native tables, menus and nested panels. */
html, body, .stApp, .stApp *, [role="listbox"], [data-testid="stPopoverBody"] {{ scrollbar-color: {muted} {surface}; scrollbar-width: thin; }}
*::-webkit-scrollbar {{ width: 10px; height: 10px; background-color: {surface}; }}
*::-webkit-scrollbar-track {{ background-color: {surface}; border-radius: 999px; }}
*::-webkit-scrollbar-thumb {{ background-color: {muted}; border: 2px solid {surface}; border-radius: 999px; }}
*::-webkit-scrollbar-thumb:hover {{ background-color: {ink}; }}
*::-webkit-scrollbar-corner {{ background-color: {surface}; }}
.stApp input, .stApp textarea, .stApp select {{ color: {ink} !important; background-color: {surface} !important; caret-color: {interactive}; accent-color: {interactive}; }}
.stApp input::placeholder, .stApp textarea::placeholder {{ color: {muted} !important; opacity: 1; }}
/* BaseWeb compatibility, followed by the current React Aria surfaces. */
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
[data-testid="stTextInput"] [data-rac][role="group"],
[data-testid="stNumberInput"] [data-rac][role="group"],
[data-testid="stSelectbox"] .react-aria-ComboBox > [data-rac][role="group"],
[data-testid="stSelectbox"] [data-rac][role="group"],
[data-testid="stMultiSelect"] [role="group"],
[data-testid="stMultiSelectTagsContainer"] {{ background-color: {surface} !important; color: {ink} !important; border-color: {control_border} !important; box-shadow: none; }}
[data-testid="stTextInput"] [role="group"]:focus-within,
[data-testid="stNumberInput"] [role="group"]:focus-within,
[data-testid="stSelectbox"] [role="group"]:focus-within,
[data-testid="stMultiSelect"] [role="group"]:focus-within {{ border-color: {interactive} !important; box-shadow: 0 0 0 1px {interactive} !important; }}
[data-baseweb="select"] [role="combobox"],
[data-testid="stSelectbox"] [role="combobox"],
[data-testid="stMultiSelect"] [role="combobox"] {{ color: {ink} !important; background-color: {surface} !important; }}
[data-testid="stSelectbox"] button[aria-haspopup="listbox"],
[data-testid="stMultiSelect"] button[aria-haspopup="listbox"],
[data-testid="stMultiSelect"] [role="group"] > button {{ background: {surface} !important; color: {ink} !important; border-color: {control_border} !important; }}
[data-testid="stSelectbox"] button[aria-haspopup="listbox"] svg,
[data-testid="stMultiSelect"] button[aria-haspopup="listbox"] svg {{ color: {ink} !important; fill: currentColor; }}
[data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"],
[data-testid="stPopoverBody"], [data-testid="stPopoverBody"] > div {{ background: {surface} !important; color: {ink} !important; border-color: {control_border} !important; }}
[role="option"] {{ background: {surface} !important; }}
[role="option"], [role="option"] div, [role="option"] span,
[data-testid="stPopoverBody"] label, [data-testid="stPopoverBody"] p {{ color: {ink} !important; }}
[role="option"][aria-selected="true"], [role="option"][data-selected], [role="option"][data-hovered], [role="option"]:hover {{ background-color: {tint} !important; }}
[data-baseweb="tag"], .stMultiSelect [data-baseweb="tag"],
[data-testid="stMultiSelectTagsContainer"] [data-tag] {{ background: {interactive} !important; color: {on_interactive} !important; border-color: {interactive} !important; }}
[data-baseweb="tag"] span, [data-baseweb="tag"] button,
[data-testid="stMultiSelectTagsContainer"] [data-tag] span,
[data-testid="stMultiSelectTagsContainer"] [data-tag] button,
[data-testid="stMultiSelectTagsContainer"] [data-tag] svg {{ color: {on_interactive} !important; }}
[data-testid="stMultiSelectTagsContainer"] [data-tag] button {{ background: transparent !important; }}
/* Custom radio indicators use the brand, including React Aria's hidden native input. */
[data-testid="stRadioOption"], [data-testid="stRadioOption"] p,
[data-testid="stRadio"] label[data-baseweb="radio"],
[data-testid="stRadio"] label[data-baseweb="radio"] p {{ color: {ink} !important; }}
[data-testid="stRadioOption"] > div > div:first-child,
[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-of-type {{
    background-color: {surface} !important; border: 1px solid {control_border} !important;
}}
[data-testid="stRadioOption"][data-selected] > div > div:first-child,
[data-testid="stRadioOption"]:has(input[type="radio"]:checked) > div > div:first-child,
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input[type="radio"]:checked) > div:first-of-type {{
    background-color: {interactive} !important; border-color: {interactive} !important;
}}
[data-testid="stRadioOption"][data-selected] > div > div:first-child > div,
[data-testid="stRadioOption"]:has(input[type="radio"]:checked) > div > div:first-child > div,
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input[type="radio"]:checked) > div:first-of-type > div {{
    background-color: {on_interactive} !important;
}}
[data-testid="stRadioOption"][data-hovered]:not([data-selected]) > div > div:first-child {{
    background-color: {tint} !important; border-color: {interactive} !important;
}}
[data-testid="stRadioOption"][data-focus-visible] {{
    background-color: {tint} !important; outline: 2px solid {interactive} !important; border-radius: 4px;
}}
[data-testid="stRadioOption"][data-disabled] {{ opacity: .55; }}
.stApp button, [data-testid="stPopoverButton"] {{ color: {ink}; border-color: {control_border}; }}
.stApp button[kind="secondary"], [data-testid="stBaseButton-secondary"], [data-testid="stPopoverButton"] {{ background: {surface}; color: {ink}; }}
.stApp button[kind="primary"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{ color: {on_interactive} !important; background: {interactive} !important; border-color: {interactive} !important; }}
.stApp button[kind="primary"] p, .stApp button[kind="primary"] span, .stApp button[kind="primary"] div,
[data-testid="stBaseButton-primary"] p, [data-testid="stBaseButton-primary"] span, [data-testid="stBaseButton-primary"] div {{ color: {on_interactive} !important; }}
.stApp button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover,
[data-testid="stPopoverButton"]:hover {{ border-color: {interactive} !important; color: {ink} !important; }}
.stApp button:disabled, .stApp button:disabled p {{ color: {muted} !important; }}
[data-testid="stCaptionContainer"] {{ opacity: 1 !important; }}
[data-testid="stCaptionContainer"] p, [data-testid="stMetricLabel"] p {{ color: {muted} !important; }}
.native-table, .st-key-customer_grid, [data-testid="stDataFrame"] {{ border-color: {control_border} !important; }}
[data-testid="stMetric"] {{ border-color: {control_border}; }}
[data-testid="stMetric"], [data-testid="stMetricValue"], [data-testid="stMetricValue"] div {{ color: {ink} !important; }}
[data-testid="stVerticalBlockBorderWrapper"] > div, [data-testid="stExpander"] details {{ background: {surface}; border-color: {line}; }}
[data-testid="stExpander"] details > summary,
[data-testid="stExpander"] details[open] > summary,
[data-testid="stExpander"] details > summary:hover,
[data-testid="stExpander"] details[open] > summary:hover {{
    background: {surface} !important; color: {ink} !important;
}}
[data-testid="stExpander"] summary span, [data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary svg {{ color: {ink} !important; }}
[data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] {{
    background: transparent !important; color: {ink} !important;
}}
/* A full segmented control preserves clear tab/button affordances. */
.stApp .stTabs [role="tablist"] {{ background: {bg} !important; border: 1px solid {line} !important; border-radius: 14px; padding: 5px !important; gap: 4px !important; margin-bottom: .75rem; }}
.stApp .stTabs [role="tablist"]::after {{ display: none !important; }}
.stApp .stTabs [role="tab"], [data-testid="stTab"] {{ min-height: 42px; height: auto !important; padding: .6rem 1rem !important; border: 1px solid transparent !important; border-radius: 9px !important; background: transparent !important; box-shadow: none !important; color: {muted} !important; }}
.stApp .stTabs [role="tab"] p {{ color: {muted} !important; background: transparent !important; }}
.stApp .stTabs [role="tab"][aria-selected="true"], .stApp .stTabs [role="tab"][data-selected] {{ background: {surface} !important; border-color: {control_border} !important; box-shadow: 0 1px 4px rgba(0,0,0,.16) !important; color: {ink} !important; font-weight: 600 !important; }}
.stApp .stTabs [role="tab"][aria-selected="true"] p, .stApp .stTabs [role="tab"][data-selected] p {{ color: {ink} !important; font-weight: 600 !important; background: transparent !important; }}
.stApp .stTabs [role="tab"][data-hovered], .stApp .stTabs [role="tab"]:hover {{ background: {surface} !important; color: {ink} !important; }}
.stApp .stTabs [role="tab"][data-hovered] p, .stApp .stTabs [role="tab"]:hover p {{ color: {ink} !important; }}
.stTabs .react-aria-SelectionIndicator, .stTabs [data-baseweb="tab-highlight"] {{ display: none !important; background: transparent !important; }}
.stTabs [role="tab"]:focus:not(:focus-visible) {{ outline: none !important; }}
[data-testid="stAlert"], [data-testid="stAlertContainer"],
[data-testid^="stAlertContent"] {{ background: {surface} !important; color: {ink} !important; border-color: {control_border} !important; }}
[data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"],
[data-testid^="stAlertContent"] [data-testid="stMarkdownContainer"] {{ background: transparent !important; color: {ink} !important; }}
[data-testid="stAlert"] p, [data-testid="stAlert"] li,
[data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] li,
[data-testid^="stAlertContent"] p, [data-testid^="stAlertContent"] li {{ color: {ink} !important; }}
/* The outer slider is a tall transparent hit area; only its visual rail is thin. */
[data-testid="stSlider"] [role="group"] > [data-rac][data-orientation="horizontal"],
[data-testid="stSelectSlider"] [role="group"] > [data-rac][data-orientation="horizontal"] {{ background: transparent !important; }}
[data-testid="stSlider"] [role="group"] > [data-rac][data-orientation="horizontal"] > div:first-child,
[data-testid="stSelectSlider"] [role="group"] > [data-rac][data-orientation="horizontal"] > div:first-child {{ height: 5px !important; border-radius: 999px !important; background-color: {line} !important; }}
[data-testid="stSlider"] [role="group"] > [data-rac][data-orientation="horizontal"] > div[data-rac],
[data-testid="stSelectSlider"] [role="group"] > [data-rac][data-orientation="horizontal"] > div[data-rac],
[data-baseweb="slider"] [role="slider"], [data-testid="stSlider"] [role="slider"], [data-testid="stSelectSlider"] [role="slider"] {{ width: 16px !important; height: 16px !important; border-radius: 50% !important; background-color: {interactive} !important; border-color: {interactive} !important; box-shadow: 0 0 0 2px {surface}; }}
[data-testid="stSliderThumbValue"], [data-testid="stSelectSliderThumbValue"] {{ color: {ink} !important; }}
[data-testid="stSliderTickBar"], [data-testid="stSelectSliderTickBar"],
[data-baseweb="slider"] [data-testid="stTickBarMin"], [data-baseweb="slider"] [data-testid="stTickBarMax"] {{ color: {muted}; }}
.stApp table, [data-testid="stTable"] table {{ background: {surface}; color: {ink}; border-color: {line}; }}
.stApp table th, .stApp table td {{ border-color: {line} !important; color: {ink} !important; }}
.stApp table thead th {{ background: {tint}; }}
.stApp table tbody tr:nth-child(even) {{ background: {bg}; }}
.stApp pre, .stApp code, [data-testid="stJson"] {{ background: {surface}; color: {ink}; border-color: {line}; }}
.react-json-view, .react-json-view * {{ background-color: transparent !important; color: {ink} !important; }}
.stApp a {{ color: {interactive}; }}
*:focus-visible, [data-rac][data-focus-visible] {{ outline: 2px solid {interactive} !important; outline-offset: 2px; }}
</style>
"""
