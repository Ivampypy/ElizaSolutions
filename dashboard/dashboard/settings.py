"""Validated local dashboard settings for development and presentation views.

Edit dashboard/config.toml, or select another TOML with DASHBOARD_CONFIG_PATH.
DASHBOARD_DEV_MODE=true/false (also 1/0) is an optional launch-time override.
Configuration is read afresh on each call so Streamlit reruns see saved edits.
"""
from __future__ import annotations

import os
from pathlib import Path
import tomllib
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

try:
    from .theme import THEME_NAMES
except ImportError:
    from theme import THEME_NAMES

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.toml"


class SettingsError(ValueError):
    """A readable configuration error without dumping configuration values."""


class PresentationSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    show_scenario_controls: bool = False
    show_model_tab: bool = False
    show_customer_history: bool = True


class DashboardSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    dev_mode: bool = True
    default_language: Literal["ru", "en"] = "ru"
    default_theme: str = "T-Bank"
    color_mode: Literal["light", "dark"] = "light"
    max_width_px: int = Field(default=1680, ge=960, le=2400)
    horizontal_padding_rem: float = Field(default=2, ge=1, le=4, allow_inf_nan=False)
    show_language_switcher: bool = True
    show_interactive_tables: bool = False
    title_ru: str = "План кэшбэка на октябрь–декабрь 2025"
    title_en: str = "Cashback plan for Oct to Dec 2025"
    subtitle_ru: str = "Изучайте группы клиентов, рассчитывайте кэшбэк по обученной модели и оценивайте категории, ставки и экономику предложений."
    subtitle_en: str = "Explore customer groups, forecast cashback for source customers, and inspect the categories, rates and economics behind the plan."
    scenario_budget_pct: float = Field(default=100, ge=0, le=100, allow_inf_nan=False)
    presentation: PresentationSettings = Field(default_factory=PresentationSettings)

    @model_validator(mode="before")
    @classmethod
    def legacy_dark_alias(cls, value):
        if isinstance(value, dict) and value.get("default_theme") == "T-Bank dark" and "color_mode" not in value:
            return value | {"color_mode": "dark"}
        return value

    @field_validator("default_theme")
    @classmethod
    def known_theme(cls, value: str) -> str:
        if value not in THEME_NAMES:
            raise ValueError("Choose a theme from THEME_NAMES")
        return value

    @field_validator("title_ru", "title_en", "subtitle_ru", "subtitle_en")
    @classmethod
    def nonempty_copy(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Display text must not be empty")
        return value

    @property
    def show_scenario_controls(self) -> bool:
        return self.dev_mode or self.presentation.show_scenario_controls

    @property
    def show_model_tab(self) -> bool:
        return self.dev_mode or self.presentation.show_model_tab

    @property
    def show_technical_details(self) -> bool:
        return self.dev_mode

    @property
    def show_customer_history(self) -> bool:
        return self.dev_mode or self.presentation.show_customer_history


def load_settings(config_path: str | Path | None = None) -> DashboardSettings:
    """Load TOML and validate it; an absent default file uses safe defaults.

    An explicitly selected missing file is an error so a misspelled presentation
    configuration cannot silently reopen the development view.
    """
    selected = config_path or os.getenv("DASHBOARD_CONFIG_PATH")
    path = Path(selected).expanduser() if selected else DEFAULT_CONFIG_PATH
    raw: dict = {}
    try:
        with path.open("rb") as handle:
            raw = tomllib.load(handle)
    except FileNotFoundError:
        if selected:
            raise SettingsError("Dashboard configuration file was not found") from None
    except (OSError, tomllib.TOMLDecodeError):
        raise SettingsError("Dashboard configuration could not be read as TOML") from None
    override = os.getenv("DASHBOARD_DEV_MODE")
    if override is not None:
        normalized = override.strip().lower()
        if normalized not in {"true", "false", "1", "0"}:
            raise SettingsError("DASHBOARD_DEV_MODE must be true, false, 1 or 0")
        raw["dev_mode"] = normalized in {"true", "1"}
    try:
        return DashboardSettings.model_validate(raw)
    except ValidationError as error:
        paths = sorted({".".join(map(str, item["loc"])) for item in error.errors(include_input=False)})
        raise SettingsError("Invalid dashboard configuration fields: " + ", ".join(paths)) from None
