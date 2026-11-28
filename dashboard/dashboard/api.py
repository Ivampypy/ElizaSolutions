"""Local JSON HTTP API. Run: python dashboard/dashboard/api.py --port 8765."""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from pydantic import ValidationError
from urllib.parse import parse_qs, urlsplit

try:
    from .contracts import SCHEMA_VERSION, ServiceError, DashboardQuery, PredictionRequest, CustomerPath, CustomerQuery, ErrorEnvelope, response_envelope, schema_catalog, validation_message
    from .service import DashboardService
except ImportError:
    from contracts import SCHEMA_VERSION, ServiceError, DashboardQuery, PredictionRequest, CustomerPath, CustomerQuery, ErrorEnvelope, response_envelope, schema_catalog, validation_message
    from service import DashboardService

PREFIX = "/api/v1"


def build_server(host="127.0.0.1", port=8765, service=None):
    service = service or DashboardService()

    class Handler(BaseHTTPRequestHandler):
        server_version = "CashbackAPI/1.0"

        def log_message(self, format, *args):
            logging.info("%s %s", self.address_string(), format % args)

        def reply(self, status, body):
            encoded = (ErrorEnvelope.model_validate(body).model_dump_json().encode("utf-8")
                       if status >= 400 else json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8"))
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(encoded)

        def dispatch(self, method):
            try:
                request = urlsplit(self.path)
                path = request.path.rstrip("/")
                query = parse_qs(request.query, keep_blank_values=True)
                if any(len(values) != 1 for values in query.values()):
                    raise ServiceError("Query parameters must not be repeated", 400)
                query = {key: values[0] for key, values in query.items()}
                if path == PREFIX + "/health" and method == "GET":
                    if query:
                        raise ServiceError("Unknown query parameters", 400)
                    result = {"status": "ok", "schema_version": SCHEMA_VERSION}
                    response_type = "health"
                elif path == PREFIX + "/meta" and method == "GET":
                    if query:
                        raise ServiceError("Unknown query parameters", 400)
                    result = service.meta()
                    response_type = "meta"
                elif path == PREFIX + "/model" and method == "GET":
                    if query:
                        raise ServiceError("Unknown query parameters", 400)
                    result = service.model()
                    response_type = "model"
                elif path == PREFIX + "/dashboard" and method == "GET":
                    if set(query) - {"budget_pct", "response_multiplier"}:
                        raise ServiceError("Unknown dashboard query parameters", 400)
                    options = DashboardQuery.model_validate(query)
                    result = service.dashboard(**options.model_dump())
                    response_type = "dashboard"
                elif path == PREFIX + "/customers" and method == "GET":
                    options = CustomerQuery.model_validate(query)
                    result = service.customers(unseen_only=options.unseen_only == "true", split=options.split)
                    response_type = "customers"
                elif path in {PREFIX + "/schema", PREFIX + "/schemas"} and method == "GET":
                    if query:
                        raise ServiceError("Unknown query parameters", 400)
                    result = schema_catalog()
                    response_type = "schema"
                elif path.startswith(PREFIX + "/customers/"):
                    parts = path[len(PREFIX + "/customers/"):].split("/")
                    if query:
                        raise ServiceError("Customer routes do not accept query parameters", 400)
                    if len(parts) == 1 and method == "GET":
                        customer_id = CustomerPath(customer_id=parts[0]).customer_id
                        result = service.customer(customer_id)
                        response_type = "customer"
                    elif len(parts) == 2 and parts[1] == "predict" and method == "POST":
                        if self.headers.get("Transfer-Encoding"):
                            raise ServiceError("Transfer encoding is unsupported", 400)
                        if self.headers.get_content_type() != "application/json":
                            raise ServiceError("Content-Type must be application/json", 415)
                        try:
                            length = int(self.headers.get("Content-Length", "0"))
                        except ValueError:
                            raise ServiceError("Invalid Content-Length", 400) from None
                        if not 0 < length <= 16384:
                            raise ServiceError("JSON body must contain 1 to 16384 bytes", 413)
                        try:
                            body = json.loads(self.rfile.read(length), parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
                        except (ValueError, UnicodeDecodeError):
                            raise ServiceError("Invalid JSON body", 400) from None
                        if not isinstance(body, dict) or set(body) - {"budget_pct", "response_multiplier", "max_categories", "require_unseen"}:
                            raise ServiceError("Prediction body must contain only supported scenario options", 400)
                        options = PredictionRequest.model_validate(body)
                        customer_id = CustomerPath(customer_id=parts[0]).customer_id
                        result = service.predict(customer_id, **options.model_dump())
                        response_type = "prediction"
                    else:
                        raise ServiceError("Route or method not found", 404)
                else:
                    raise ServiceError("Route or method not found", 404)
                self.reply(200, response_envelope(response_type, result))
            except ValidationError as error:
                self.reply(422, {"schema_version": SCHEMA_VERSION, "error": {"message": validation_message(error)}})
            except ServiceError as error:
                self.reply(error.status, {"schema_version": SCHEMA_VERSION, "error": {"message": str(error)}})
            except Exception:
                logging.exception("Dashboard API request failed")
                self.reply(500, {"schema_version": SCHEMA_VERSION, "error": {"message": "Dashboard service failed"}})

        def do_GET(self):
            self.dispatch("GET")

        def do_POST(self):
            self.dispatch("POST")

        def do_PUT(self):
            self.reply(405, {"schema_version": SCHEMA_VERSION, "error": {"message": "Method not supported"}})

        do_DELETE = do_PUT
        do_PATCH = do_PUT

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = build_server(args.host, args.port)
    print(f"Cashback API serving at http://{args.host}:{server.server_port}{PREFIX}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
