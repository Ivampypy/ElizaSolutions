"""Strict Pydantic boundaries for real project data and fitted-model scoring."""
from __future__ import annotations

import copy
from functools import lru_cache
from io import BytesIO
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen
from unittest.mock import patch

from pydantic import ValidationError
from api import build_server
from client import DashboardClient
from contracts import (
    CustomerPath, DashboardQuery, DashboardResponse, Envelope, ErrorEnvelope,
    ModelCandidate, ModelPredictionResponse, ModelRequest, ObservedSnapshot,
    PredictionRequest, PredictionResponse, RESPONSE_TYPES, ServiceError,
    parse_envelope, response_envelope, schema_catalog,
)
from service import DashboardService


@lru_cache(maxsize=1)
def real_service():
    return DashboardService()


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = real_service()

    def test_every_real_endpoint_and_snapshot_round_trip_through_pydantic_json(self):
        payloads = {
            "health":{"status":"ok","schema_version":"1.0"}, "meta":self.service.meta(),
            "model":self.service.model(), "dashboard":self.service.dashboard(),
            "customers":self.service.customers(), "customer":self.service.customer(0),
            "prediction":self.service.predict(0), "schema":schema_catalog(),
        }
        snapshot = ObservedSnapshot.model_validate(self.service.observed)
        self.assertEqual(ObservedSnapshot.model_validate_json(snapshot.model_dump_json()), snapshot)
        for name, payload in payloads.items():
            with self.subTest(endpoint=name):
                envelope_type = Envelope[RESPONSE_TYPES[name]]
                typed = envelope_type.model_validate(response_envelope(name,payload))
                self.assertEqual(envelope_type.model_validate_json(typed.model_dump_json()), typed)
                self.assertEqual(parse_envelope(name,json.loads(typed.model_dump_json())), payload)

    def test_request_models_reject_invalid_numbers_fake_sensitivity_and_extras(self):
        for payload in [
            {"budget_pct":True}, {"budget_pct":float("nan")}, {"budget_pct":-1}, {"budget_pct":101},
            {"response_multiplier":float("inf")}, {"response_multiplier":0}, {"response_multiplier":2},
            {"max_categories":2.5}, {"max_categories":True}, {"max_categories":0},
            {"require_unseen":"true"}, {"unrecognized":1},
        ]:
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                PredictionRequest.model_validate(payload)
        query = DashboardQuery.model_validate({"budget_pct":"40","response_multiplier":"1"})
        self.assertEqual(query.budget_pct,40)
        for invalid in [True,1.5,"1.5","nan",-1]:
            with self.subTest(customer_id=invalid), self.assertRaises(ValidationError):
                CustomerPath(customer_id=invalid)

    def test_response_models_reject_invalid_nested_fields_and_generated_sources(self):
        payload = self.service.dashboard()
        mutations = [
            lambda p:p.pop("summary"),
            lambda p:p["observed"]["population"].update(customers=True),
            lambda p:p["categories"][0].update(margin=float("nan")),
            lambda p:p["offers"][0].update(predicted_spend_rub=-1),
            lambda p:p["offers"][0].update(extra="forbidden"),
            lambda p:p["offers"][0].update(source="mock"),
        ]
        for mutate in mutations:
            broken = copy.deepcopy(payload); mutate(broken)
            with self.assertRaises(ValidationError):
                DashboardResponse.model_validate(broken)
        broken = self.service.predict(0)
        broken["offers"] = [broken["offers"][0],copy.deepcopy(broken["offers"][0])]
        with self.assertRaises(ValidationError):
            PredictionResponse.model_validate(broken)

    def test_embedded_and_http_client_both_reject_corrupt_real_responses(self):
        corrupted = self.service.dashboard()
        corrupted["summary"]["nominal_cost_rub"] = "not-money"
        with patch.object(self.service,"dashboard",return_value=corrupted):
            with self.assertRaises(ServiceError):
                DashboardClient(base_url="",service=self.service).dashboard()
        wire = json.dumps({"schema_version":"1.0","data":corrupted}).encode()
        with patch("client.urllib.request.urlopen",return_value=BytesIO(wire)):
            with self.assertRaises(ServiceError):
                DashboardClient(base_url="http://example.invalid").dashboard()
        for envelope in [{"data":self.service.meta()}, {"schema_version":"2.0","data":self.service.meta()}]:
            with self.assertRaises(ServiceError):
                parse_envelope("meta",envelope)

    def test_model_candidate_schema_keeps_features_and_constant_policy_typed(self):
        candidate = dict(self.service.repository.inference_rows(0)[0])
        candidate.update(policy_start_month=22,policy_end_month=24,policy_duration_months=3)
        for step in range(1,4):
            candidate[f"candidate_policy_month_{step}_rate_pct"] = candidate["rate_pct"]
        request = ModelRequest(model_version=self.service.model_version,rows=[candidate])
        self.assertEqual(ModelRequest.model_validate_json(request.model_dump_json()),request)
        for change in [{"arbitrary_nested_feature":[]}, {"history_category_mean_3m_rub":float("inf")},
                       {"candidate_policy_month_3_rate_pct":2}, {"user_id":True}]:
            with self.subTest(change=change), self.assertRaises(ValidationError):
                ModelCandidate.model_validate(candidate | change)
        with self.assertRaises(ValidationError):
            ModelPredictionResponse.model_validate({"model_version":self.service.model_version,"predictions":[
                {"user_id":0,"month_index":22,"category_id":1,"rate_pct":1,"expected_spend_rub":"123"}]})

    def test_schema_catalog_exposes_explicit_core_contracts(self):
        schemas = schema_catalog()["models"]
        self.assertIn("ModelRequest",schemas)
        self.assertIn("ModelPredictionResponse",schemas)
        self.assertIn("ObservedSnapshot",schemas["dashboard"]["$defs"])
        self.assertFalse(schemas["PredictionRequest"]["additionalProperties"])
        self.assertEqual(schemas["PredictionRequest"]["properties"]["require_unseen"]["type"],"boolean")


class SchemaEndpointTests(unittest.TestCase):
    def test_schema_route_and_invalid_server_output(self):
        service = real_service()
        server = build_server(port=0,service=service)
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}/api/v1"
        try:
            with urlopen(url+"/schema") as response:body=json.load(response)
            self.assertIn("PredictionRequest",body["data"]["models"])
            with patch.object(service,"dashboard",return_value={"missing":"required fields"}):
                with self.assertRaises(HTTPError) as raised:urlopen(url+"/dashboard")
                error = raised.exception
                try:
                    self.assertEqual(error.code,500)
                    self.assertIn("Invalid API response",ErrorEnvelope.model_validate_json(error.read()).error.message)
                finally:error.close()
        finally:
            server.shutdown();server.server_close();thread.join(timeout=2)


if __name__ == "__main__":unittest.main()
