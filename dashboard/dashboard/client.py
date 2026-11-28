"""UI-facing API boundary; embedded by default, HTTP with DASHBOARD_API_URL."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pydantic import ValidationError

try:
    from .contracts import SCHEMA_VERSION, ServiceError, DashboardQuery, PredictionRequest, CustomerPath, ErrorEnvelope, validate_data, parse_envelope, validation_message
    from .service import DashboardService
except ImportError:
    from contracts import SCHEMA_VERSION, ServiceError, DashboardQuery, PredictionRequest, CustomerPath, ErrorEnvelope, validate_data, parse_envelope, validation_message
    from service import DashboardService


def _embedded(project_root):
    return DashboardService(project_root=project_root)


class DashboardClient:
    def __init__(self, base_url=None, service=None):
        self.base_url = base_url if base_url is not None else os.getenv("DASHBOARD_API_URL", "")
        self.service = service
        if not self.base_url and self.service is None:
            self.service = _embedded(os.getenv("DASHBOARD_PROJECT_ROOT"))

    def _request(self, response_type, path, params=None, body=None):
        base = self.base_url.rstrip("/")
        if not base.endswith("/api/v1"):
            base += "/api/v1"
        url = base + path + ("?" + urllib.parse.urlencode(params) if params else "")
        request = urllib.request.Request(url, data=json.dumps(body, allow_nan=False).encode() if body is not None else None,
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                raw = response.read(16_000_001)
                if len(raw) > 16_000_000:
                    raise ValueError("response too large")
                payload = json.loads(raw)
        except urllib.error.HTTPError as error:
            try:
                message = ErrorEnvelope.model_validate_json(error.read(16384)).error.message
            except (KeyError, ValueError, TypeError):
                message = f"Dashboard API returned HTTP {error.code}"
            raise ServiceError(message, error.code) from None
        except (OSError, ValueError, urllib.error.URLError):
            raise ServiceError("Dashboard API unavailable or returned invalid JSON", 503) from None
        return parse_envelope(response_type, payload)

    @staticmethod
    def _options(model, **values):
        try:
            return model.model_validate(values).model_dump(mode="json")
        except ValidationError as error:
            raise ServiceError(validation_message(error), 422) from None

    def _customer_id(self, customer_id):
        return self._options(CustomerPath, customer_id=customer_id)["customer_id"]

    def dashboard(self, budget_pct=100, response_multiplier=1):
        options = self._options(DashboardQuery, budget_pct=budget_pct, response_multiplier=response_multiplier)
        return self._request("dashboard", "/dashboard", options) if self.base_url else validate_data("dashboard", self.service.dashboard(**options))

    def customers(self, unseen_only=False, split=None):
        if not isinstance(unseen_only, bool):
            raise ServiceError("unseen_only must be a boolean", 422)
        if split not in {None, "train", "validation", "test"}:
            raise ServiceError("Unknown data split", 422)
        params = {"unseen_only": str(unseen_only).lower()}
        if split is not None:
            params["split"] = split
        return self._request("customers", "/customers", params) if self.base_url else validate_data("customers", self.service.customers(unseen_only=unseen_only, split=split))

    def customer(self, customer_id):
        customer_id = self._customer_id(customer_id)
        return self._request("customer", f"/customers/{customer_id}") if self.base_url else validate_data("customer", self.service.customer(customer_id))

    def predict(self, customer_id, max_categories=3, response_multiplier=1, budget_pct=100, require_unseen=False):
        options = self._options(PredictionRequest, max_categories=max_categories, response_multiplier=response_multiplier, budget_pct=budget_pct, require_unseen=require_unseen)
        customer_id = self._customer_id(customer_id)
        return self._request("prediction", f"/customers/{customer_id}/predict", body=options) if self.base_url else validate_data("prediction", self.service.predict(customer_id, **options))

    def model(self):
        return self._request("model", "/model") if self.base_url else validate_data("model", self.service.model())
