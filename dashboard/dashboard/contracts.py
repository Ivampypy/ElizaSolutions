"""Pydantic v2 contracts shared by the HTTP API, UI client and model provider.

Wire data remains JSON with stable English keys. Every core payload is modeled;
only provenance metadata and manifest-declared raw feature names are extensible.
"""
from __future__ import annotations

from typing import Annotated, Generic, Literal, TypeVar
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, JsonValue, StrictBool, StrictInt, StrictStr, TypeAdapter, ValidationError, field_validator, model_validator

SCHEMA_VERSION = "1.0"
MONTHS = ["2025-10", "2025-11", "2025-12"]
MONTH_INDICES = [22, 23, 24]


class ServiceError(ValueError):
    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.status = status


def reject_bool(value):
    if isinstance(value, bool):
        raise ValueError("A number cannot be a boolean")
    return value


Number = Annotated[float, BeforeValidator(reject_bool), Field(strict=True, allow_inf_nan=False)]
Nonnegative = Annotated[Number, Field(ge=0)]
Count = Annotated[StrictInt, Field(ge=0)]
Rate = Annotated[StrictInt, Field(ge=0, le=10)]
Fraction = Annotated[Number, Field(ge=0, le=1)]
Month = Annotated[StrictStr, Field(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$")]
Nonempty = Annotated[StrictStr, Field(min_length=1)]
Mode = Literal["live"]
FeatureValue = StrictStr | StrictInt | Number | None
QueryNumber = Annotated[float, BeforeValidator(reject_bool), Field(allow_inf_nan=False)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class DashboardQuery(Contract):
    budget_pct: Annotated[QueryNumber, Field(ge=0, le=100)] = 100
    response_multiplier: Annotated[QueryNumber, Field(ge=1, le=1)] = 1


class PredictionRequest(DashboardQuery):
    max_categories: Annotated[StrictInt, Field(ge=1, le=3)] = 3
    require_unseen: StrictBool = False


class CustomerQuery(Contract):
    split: Literal["train", "validation", "test"] | None = None
    unseen_only: Literal["true", "false"] = "false"


class CustomerPath(Contract):
    customer_id: Annotated[int, Field(ge=0)]

    @field_validator("customer_id", mode="before")
    @classmethod
    def integer_id(cls, value):
        if isinstance(value, bool) or (isinstance(value, str) and not value.isdecimal()):
            raise ValueError("Customer ID must be a nonnegative integer")
        if not isinstance(value, (int, str)):
            raise ValueError("Customer ID must be a nonnegative integer")
        return value


class SourceFile(Contract):
    name: Nonempty
    size_bytes: Count


class TransactionWindow(Contract):
    start: Nonempty
    end: Nonempty


class Provenance(Contract):
    kind: Literal["observed"]
    description: Nonempty
    source_directory: Nonempty
    files: list[SourceFile]
    source_sha256: dict[str, str]
    transaction_window: TransactionWindow
    spend_definitions: dict[str, str]


class Population(Contract):
    customers: Count
    customers_with_transactions: Count
    cold_start_customers: Count
    organic_cold_start_customers: Count
    cards: Count
    transaction_count: Count
    successful_transaction_count: Count
    failed_transaction_count: Count
    eligible_categories: Count
    total_categories: Count
    app_users: Count
    push_opt_in_customers: Count


class Budget(Contract):
    cap_rub: Nonnegative
    organic_annual_eligible_spend_rub: Nonnegative
    organic_monthly_eligible_spend_rub: Nonnegative
    horizon_months: Literal[3]
    share: Fraction
    definition: Nonempty
    source: Nonempty


class RuleMonths(Contract):
    history_free: list[Month]
    campaigns: list[Month]
    evaluation: list[Month]


class OfferRules(Contract):
    max_categories_per_client_month: Annotated[StrictInt, Field(ge=1, le=3)]
    rate_grid_pct: list[Rate]
    rate_must_not_exceed_category_r_max: StrictBool
    only_eligible_categories: StrictBool
    budget_share_of_organic_spend: Fraction
    budget_scope: Nonempty
    offer_period: Nonempty
    months: RuleMonths
    budget_definition: Nonempty
    evaluation_horizon_months: Literal[3]
    offer_applies_to_all_horizon_months: StrictBool
    lambda_client_value_weight: Nonnegative


class Category(Contract):
    id: Count
    slug: Nonempty
    name: Nonempty
    eligible: StrictBool
    margin: Fraction
    max_rate_pct: Rate
    allowed_rates_pct: list[Rate]
    organic_monthly_spend_rub: Nonnegative
    gross_purchase_rub: Nonnegative
    organic_positive_spend_rub: Nonnegative
    successful_purchase_rub: Nonnegative
    refund_rub: Nonnegative
    transaction_count: Count

    @model_validator(mode="after")
    def feasible_rates(self):
        if any(r == 0 or r > self.max_rate_pct for r in self.allowed_rates_pct):
            raise ValueError("Allowed cashback rates must be positive and within the category maximum")
        if not self.eligible and self.allowed_rates_pct:
            raise ValueError("An ineligible category cannot have cashback rates")
        return self


class SegmentCategory(Contract):
    category_id: Count
    organic_monthly_spend_rub: Nonnegative


class Segment(Contract):
    id: Nonempty
    name: Nonempty
    customers: Count
    organic_monthly_spend_rub: Nonnegative
    categories: list[SegmentCategory]
    source: Nonempty
    is_trained_cluster: StrictBool


class HistoricalMonth(Contract):
    month: Month
    period: Literal["organic", "campaign"]
    transaction_count: Count
    gross_purchase_rub: Nonnegative
    refund_rub: Nonnegative
    successful_purchase_rub: Nonnegative
    failed_transaction_count: Count
    cashback_rub: Number
    active_customers: Count


class CampaignMonth(Contract):
    month: Month
    offers: Count


class CampaignRate(Contract):
    rate_pct: Nonnegative
    offers: Count


class Campaigns(Contract):
    historical_offers: Count
    offered_customers: Count
    by_month: list[CampaignMonth]
    by_rate: list[CampaignRate]


class QualityFinding(Contract):
    issue: Nonempty
    affected_count: Count
    meaning: Nonempty
    source: Nonempty


class Quality(Contract):
    error_codes: dict[str, Count]
    channels: dict[str, Count]
    limitations: list[str]
    findings: list[QualityFinding]


class OrganicFeatures(Contract):
    organic_mean_total_spend_rub: Nonnegative
    organic_purchase_count: Count
    organic_active_months: Annotated[StrictInt, Field(ge=0, le=12)]
    organic_category_diversity: Count
    organic_average_ticket_rub: Nonnegative | None
    organic_cold_start: Annotated[StrictInt, Field(ge=0, le=1)]
    organic_channel_share_online: Fraction | None


class CustomerSummary(OrganicFeatures):
    segment_id: str | None = None
    segment_name: str | None = None
    user_id: Count
    bank_segment: Nonempty
    age: Annotated[StrictInt, Field(ge=0, le=130)] | None
    home_city: str | None
    income_rub_year: Nonnegative | None


class ScoringCustomer(CustomerSummary):
    name: Nonempty
    membership_status: Literal["trained", "verified_unseen", "unknown"]
    source: Literal["observed"]


class CustomerContract(Contract):
    source: Nonempty
    source_sha256: Nonempty
    bank_segment: Nonempty
    age: Nonempty
    home_city_and_income: Nonempty
    cohort: Nonempty
    organic_features: Nonempty


class Period(Contract):
    months: list[Annotated[StrictInt, Field(ge=1, le=24)]]
    calendar: list[Month]


class PreparedDataset(Contract):
    file: Nonempty
    rows: Count
    columns: Count
    csv_sha256: Nonempty


class PreparationCheck(Contract):
    check: Nonempty
    passed: StrictBool
    details: str


class InferenceContract(Contract):
    cutoff_month: Literal[21]
    same_rate_all_horizon_months: StrictBool
    policy_key: Nonempty
    candidate_key: list[str]
    do_not_sum_repeated_horizon_cost: Nonempty
    unavailable_target_relative_lags: dict[str, list[str]]
    modeling_limitation: Nonempty


class ModelPreparation(Contract):
    status: Nonempty
    primary_target_column: Nonempty
    target_definition: Nonempty
    auxiliary_target_columns: list[str]
    feature_count: Count
    feature_columns: list[str]
    segmentation_feature_count: Count
    periods: dict[str, Period]
    datasets: dict[str, PreparedDataset]
    validation_count: Count
    validations_passed: Count
    validation_results: list[PreparationCheck]
    validation_scope: Nonempty
    inference_contract: InferenceContract
    causal_limitations: list[str]
    source: Nonempty
    source_sha256: Nonempty


class ObservedSnapshot(Contract):
    schema_version: Literal["1.0"]
    provenance: Provenance
    population: Population
    budget: Budget
    rules: OfferRules
    categories: list[Category]
    segments: list[Segment]
    monthly: list[HistoricalMonth]
    campaigns: Campaigns
    quality: Quality
    customers: list[CustomerSummary]
    customer_contract: CustomerContract
    model_preparation: ModelPreparation


class MetaResponse(Contract):
    schema_version: Literal["1.0"]
    mode: Mode
    model_version: Nonempty
    months: list[Month]
    feature_cutoff_month: Literal[21]
    scoring_mode: Mode


class EvaluationMetric(Contract):
    name: Nonempty
    value: Number
    dataset: Nonempty
    notes: str | None = None


class TrainingEvidence(Contract):
    manifest: Nonempty | None = None
    manifest_sha256: Nonempty | None = None
    heldout_customers: Count | None = None
    early_stopping_customers: Count | None = None
    holdout_seed: StrictInt | None = None
    training_code: Nonempty | None = None
    training_code_sha256: Nonempty | None = None
    source: Nonempty
    source_sha256: Nonempty
    notebook: Nonempty
    notebook_sha256: Nonempty | None = None
    training_rows: Count
    training_customers: Count
    training_months: list[Annotated[StrictInt, Field(ge=1, le=24)]]
    evidence: Nonempty


class ModelProvenance(Contract):
    provider: Literal["local_catboost_hurdle"]
    model_version: Nonempty
    artifacts: dict[str, Nonempty]
    formula: Nonempty
    classifier_trees: Count
    regressor_trees: Count
    target: Nonempty
    training_membership: TrainingEvidence
    feature_cutoff_month: Literal[21]
    inference_calendar: list[Month]


class DataSplitInfo(Contract):
    name: Literal["train", "validation", "test"]
    role: Literal["fit", "early_stopping", "evaluation"]
    rows: Count
    customers: Count
    month_indices: list[Count]
    months: list[Month]
    used_for_fitting: StrictBool
    used_for_model_selection: StrictBool


class ModelResponse(Contract):
    data_splits: list[DataSplitInfo]
    provenance: ModelProvenance
    status: Literal["connected"]
    mode: Mode
    model_version: Nonempty
    architecture: Nonempty
    metrics: list[EvaluationMetric]
    training_membership_verified: StrictBool
    feature_columns: list[str]
    periods: dict[str, Period]
    validation_checks: Count
    notes: list[str]


class GroupOffer(Contract):
    segment_id: Nonempty
    segment: Nonempty
    customers: Count
    category_id: Count
    category_name: Nonempty
    rate_pct: Rate
    month: Month
    baseline_spend_rub: Nonnegative
    organic_baseline_spend_rub: Nonnegative
    predicted_spend_rub: Nonnegative
    incremental_spend_rub: Number
    nominal_cost_rub: Nonnegative
    predicted_payout_rub: Nonnegative
    incremental_revenue_rub: Number
    profit_proxy_rub: Number
    source: Mode


class DashboardSummary(Contract):
    nominal_cost_rub: Nonnegative
    predicted_payout_rub: Nonnegative
    incremental_spend_rub: Number
    incremental_revenue_rub: Number
    profit_proxy_rub: Number
    budget_cap_rub: Nonnegative
    budget_limit_rub: Nonnegative
    remaining_budget_rub: Nonnegative
    customer_count: Count
    offered_customer_count: Count
    offer_count: Count
    segment_count: Count


class DashboardResponse(Contract):
    meta: MetaResponse
    summary: DashboardSummary
    offers: list[GroupOffer]
    segments: list[Segment]
    categories: list[Category]
    monthly: list[HistoricalMonth]
    quality: Quality
    model: ModelResponse
    observed: ObservedSnapshot


class Membership(Contract):
    status: Literal["trained", "verified_unseen", "unknown"]
    verified: StrictBool
    reason: Nonempty


class CustomerHistory(Contract):
    month: Month
    category_id: Count
    category_name: Nonempty
    spend_rub: Nonnegative
    source: Literal["observed"]


class CustomerResponse(Contract):
    customer: ScoringCustomer
    features: OrganicFeatures
    history: list[CustomerHistory]
    membership: Membership


class RateCurve(Contract):
    category_id: Count
    category_name: Nonempty
    rate_pct: Rate
    baseline_monthly_rub: Nonnegative
    predicted_monthly_rub: Nonnegative
    incremental_spend_rub: Number


class RateOption(RateCurve):
    nominal_cost_rub: Nonnegative
    predicted_payout_rub: Nonnegative
    profit_proxy_rub: Number
    objective_score: Number
    selected: StrictBool
    within_preview_allowance: StrictBool


class CustomerOffer(RateCurve):
    nominal_cost_rub: Nonnegative
    predicted_payout_rub: Nonnegative
    profit_proxy_rub: Number
    reason: Nonempty


class ForecastMonth(Contract):
    month: Month
    baseline_spend_rub: Nonnegative
    predicted_spend_rub: Nonnegative


class PredictionSummary(Contract):
    nominal_cost_rub: Nonnegative
    predicted_payout_rub: Nonnegative
    incremental_spend_rub: Number
    profit_proxy_rub: Number
    budget_limit_rub: Nonnegative


class PredictionResponse(Contract):
    customer: ScoringCustomer
    source: Mode
    model_version: Nonempty
    training_membership_verified: StrictBool
    membership: Membership
    offers: Annotated[list[CustomerOffer], Field(max_length=3)]
    curves: list[RateCurve]
    rate_options: list[RateOption]
    monthly: list[ForecastMonth]
    summary: PredictionSummary
    assumptions: list[str]

    @model_validator(mode="after")
    def distinct_categories(self):
        if len({o.category_id for o in self.offers}) != len(self.offers):
            raise ValueError("Recommended categories must be unique")
        return self


class HealthResponse(Contract):
    status: Literal["ok"]
    schema_version: Literal["1.0"]


class ModelKey(Contract):
    user_id: Count
    month_index: Literal[22, 23, 24]
    category_id: Count
    rate_pct: Rate


class ModelCandidate(ModelKey):
    # Raw feature names are supplied by a model-version manifest. Their values
    # remain fully typed scalars; nested arbitrary Python values are forbidden.
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    __pydantic_extra__: dict[str, FeatureValue] = Field(init=False)
    feature_cutoff_month: Literal[21]
    official_organic_mean_category_spend_rub: Nonnegative
    policy_start_month: Literal[22]
    policy_end_month: Literal[24]
    policy_duration_months: Literal[3]
    candidate_policy_month_1_rate_pct: Rate
    candidate_policy_month_2_rate_pct: Rate
    candidate_policy_month_3_rate_pct: Rate

    @model_validator(mode="after")
    def fixed_treatment_path(self):
        if any(rate != self.rate_pct for rate in [self.candidate_policy_month_1_rate_pct, self.candidate_policy_month_2_rate_pct, self.candidate_policy_month_3_rate_pct]):
            raise ValueError("All three policy steps must use the candidate rate")
        return self


class ModelRequest(Contract):
    schema_version: Literal["1.0"] = "1.0"
    model_version: Nonempty
    feature_cutoff_month: Literal[21] = 21
    rows: Annotated[list[ModelCandidate], Field(min_length=1)]

    @model_validator(mode="after")
    def unique_candidates(self):
        keys = [(r.user_id, r.month_index, r.category_id, r.rate_pct) for r in self.rows]
        if len(set(keys)) != len(keys):
            raise ValueError("Candidate keys must be unique")
        return self


class ModelPrediction(ModelKey):
    expected_spend_rub: Nonnegative


class ModelPredictionResponse(Contract):
    model_version: Nonempty
    predictions: list[ModelPrediction]


T = TypeVar("T")
class Envelope(Contract, Generic[T]):
    schema_version: Literal["1.0"]
    data: T


class ErrorDetail(Contract):
    message: Nonempty


class ErrorEnvelope(Contract):
    schema_version: Literal["1.0"] = "1.0"
    error: ErrorDetail


class SchemaResponse(Contract):
    schema_version: Literal["1.0"] = "1.0"
    models: dict[str, JsonValue]


RESPONSE_TYPES = {
    "health": HealthResponse, "meta": MetaResponse, "model": ModelResponse,
    "dashboard": DashboardResponse, "customers": list[ScoringCustomer],
    "customer": CustomerResponse, "prediction": PredictionResponse,
    "schema": SchemaResponse,
}


def validation_message(error: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, e['loc'])) or 'payload'}: {e['msg']}" for e in error.errors(include_url=False, include_context=False)[:5])


def validate_data(name: str, value, status=502):
    try:
        adapter = TypeAdapter(RESPONSE_TYPES[name])
        return adapter.dump_python(adapter.validate_python(value), mode="json", exclude_unset=True)
    except ValidationError as error:
        raise ServiceError("Invalid API response: " + validation_message(error), status) from None


def response_envelope(name: str, value, status=500) -> dict:
    clean = validate_data(name, value, status)
    return Envelope[RESPONSE_TYPES[name]](schema_version=SCHEMA_VERSION, data=clean).model_dump(mode="json", exclude_unset=True) | {"schema_version": SCHEMA_VERSION}


def parse_envelope(name: str, payload) -> dict | list:
    try:
        envelope = Envelope[RESPONSE_TYPES[name]].model_validate(payload)
        return TypeAdapter(RESPONSE_TYPES[name]).dump_python(envelope.data, mode="json", exclude_unset=True)
    except ValidationError as error:
        raise ServiceError("Invalid API response: " + validation_message(error), 502) from None


def schema_catalog() -> dict:
    models = {**RESPONSE_TYPES, "DashboardQuery": DashboardQuery, "PredictionRequest": PredictionRequest,
              "CustomerPath": CustomerPath, "CustomerQuery": CustomerQuery,
              "ModelResponse": ModelResponse, "ModelProvenance": ModelProvenance,
              "TrainingEvidence": TrainingEvidence, "ObservedSnapshot": ObservedSnapshot,
              "ModelRequest": ModelRequest, "ModelPredictionResponse": ModelPredictionResponse,
              "ErrorEnvelope": ErrorEnvelope}
    models.update({name + "_envelope": Envelope[model] for name, model in RESPONSE_TYPES.items()})
    return SchemaResponse(models={name: TypeAdapter(model).json_schema() for name, model in models.items()}).model_dump(mode="json")


def scenario(budget_pct=100, response_multiplier=1, max_categories=3):
    try:
        options = PredictionRequest(budget_pct=budget_pct, response_multiplier=response_multiplier, max_categories=max_categories)
    except ValidationError as error:
        raise ServiceError(validation_message(error), 422) from None
    return options.budget_pct, options.response_multiplier, options.max_categories


def validate_predictions(payload: dict, rows: list[dict], model_version: str) -> list[dict]:
    try:
        response = ModelPredictionResponse.model_validate(payload)
    except ValidationError as error:
        raise ServiceError("Invalid model response: " + validation_message(error), 502) from None
    if response.model_version != model_version:
        raise ServiceError("Prediction model_version does not match the loaded artifacts", 502)
    keys = ("user_id", "month_index", "category_id", "rate_pct")
    expected = {tuple(row[key] for key in keys) for row in rows}
    actual = [(r.user_id, r.month_index, r.category_id, r.rate_pct) for r in response.predictions]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ServiceError("Model omitted, duplicated or changed candidate predictions; every rate, including zero, and month is required", 502)
    return [row.model_dump(mode="json") for row in response.predictions]
