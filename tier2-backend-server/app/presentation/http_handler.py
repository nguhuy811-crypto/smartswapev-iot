"""HTTP REST & SSE request handler for Tier 2 Backend Server."""

from __future__ import annotations

import json
import queue
import re
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from app.database.db import utc_now_iso
from app.domain.models import AppError
from app.presentation.api_docs import API_DOCS_HTML
from config import CO2_SAVED_KG_PER_KWH, KM_PER_KWH


class AppContainer:
    """Dependency injection container passed to the HTTP handler class."""

    def __init__(
        self,
        db,
        user_repo,
        station_repo,
        battery_repo,
        swap_repo,
        alert_cmd_repo,
        auth_service,
        swap_service,
        iot_service,
        sse_broker,
        incident_repo=None,
        incident_service=None,
    ):
        self.incident_repo = incident_repo
        self.incident_service = incident_service
        self.db = db
        self.user_repo = user_repo
        self.station_repo = station_repo
        self.battery_repo = battery_repo
        self.swap_repo = swap_repo
        self.alert_cmd_repo = alert_cmd_repo
        self.auth_service = auth_service
        self.swap_service = swap_service
        self.iot_service = iot_service
        self.sse_broker = sse_broker


def make_handler(container: AppContainer):
    """Create a BaseHTTPRequestHandler subclass bound to the given AppContainer."""

    class Tier2RequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            # Suppress noisy stdout access logging during tests/SSE streams
            return

        def _send_cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header(
                "Access-Control-Allow-Headers",
                "Content-Type, Authorization, X-Station-Key",
            )

        def _send_json(self, status_code: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, status_code: int, html: str) -> None:
            body = html.encode("utf-8")
            self.send_response(status_code)
            self._send_cors_headers()
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else {}
            except Exception as exc:
                raise AppError("Dữ liệu JSON không hợp lệ", 400, "INVALID_JSON") from exc

        def _require_auth(self, roles: tuple[str, ...] | None = None) -> dict:
            user = container.auth_service.authenticate_bearer(self.headers.get("Authorization"))
            if roles and user["role"] not in roles:
                raise AppError("Tài khoản không có quyền thực hiện thao tác này", 403, "FORBIDDEN")
            return user

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self._send_cors_headers()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            qs = parse_qs(parsed.query)
            try:
                self._dispatch_get(path, qs)
            except AppError as exc:
                self._send_json(exc.status_code, {"error": exc.message, "code": exc.code})
            except Exception as exc:
                self._send_json(500, {"error": f"Lỗi máy chủ nội bộ: {exc}", "code": "INTERNAL_ERROR"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            try:
                body = self._read_json_body()
                self._dispatch_post(path, body)
            except AppError as exc:
                self._send_json(exc.status_code, {"error": exc.message, "code": exc.code})
            except Exception as exc:
                self._send_json(500, {"error": f"Lỗi máy chủ nội bộ: {exc}", "code": "INTERNAL_ERROR"})

        def do_PUT(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            try:
                body = self._read_json_body()
                self._dispatch_put(path, body)
            except AppError as exc:
                self._send_json(exc.status_code, {"error": exc.message, "code": exc.code})
            except Exception as exc:
                self._send_json(500, {"error": f"Lỗi máy chủ nội bộ: {exc}", "code": "INTERNAL_ERROR"})

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            try:
                self._dispatch_delete(path)
            except AppError as exc:
                self._send_json(exc.status_code, {"error": exc.message, "code": exc.code})
            except Exception as exc:
                self._send_json(500, {"error": f"Lỗi máy chủ nội bộ: {exc}", "code": "INTERNAL_ERROR"})

        def _dispatch_get(self, path: str, qs: dict) -> None:
            if path in ("/", "/api/docs"):
                self._send_html(200, API_DOCS_HTML)
                return

            if path == "/api/health":
                stations = container.station_repo.list_stations()
                self._send_json(
                    200,
                    {
                        "status": "OK",
                        "service": "SmartSwapEV-IoT Tier 2 Backend",
                        "time": utc_now_iso(),
                        "stations_count": len(stations),
                        "sse_subscribers": container.sse_broker.subscriber_count(),
                    },
                )
                return

            if path == "/api/stream":
                self._handle_sse_stream()
                return

            if path == "/api/auth/me":
                user = self._require_auth()
                active_bat = container.battery_repo.get_user_active_battery(user["id"])
                active_swap = container.swap_repo.get_active_swap_for_user(user["id"])
                self._send_json(
                    200,
                    {
                        "user": user,
                        "active_battery": active_bat,
                        "active_swap": active_swap,
                    },
                )
                return

            if path == "/api/stations":
                stations = container.station_repo.list_stations()
                self._send_json(200, {"stations": stations})
                return

            if path == "/api/auth/biometric":
                user = self._require_auth()
                self._send_json(200, {"devices": container.auth_service.list_biometric(user)})
                return

            if path == "/api/stats/me":
                user = self._require_auth()
                self._send_json(200, self._build_user_stats(user))
                return

            if path.startswith("/api/stations/"):
                code = path[len("/api/stations/"):]
                station = container.station_repo.get_station_by_code(code)
                if not station:
                    raise AppError(f"Không tìm thấy trạm {code}", 404, "STATION_NOT_FOUND")
                self._send_json(200, {"station": station})
                return

            if path == "/api/batteries":
                batteries = container.battery_repo.list_batteries()
                self._send_json(200, {"batteries": batteries})
                return

            if path == "/api/telemetry/history":
                station_code = (qs.get("station_code") or ["STN-HUST-01"])[0]
                limit = int((qs.get("limit") or ["40"])[0])
                station = container.station_repo.get_station_by_code(station_code)
                if not station:
                    raise AppError(f"Không tìm thấy trạm {station_code}", 404, "STATION_NOT_FOUND")
                history = container.battery_repo.get_station_telemetry_history(station["id"], limit=limit)
                self._send_json(200, {"station_code": station_code, "history": history})
                return

            if path == "/api/swaps":
                user = self._require_auth()
                uid = None if user["role"] == "ADMIN" else user["id"]
                swaps = container.swap_repo.list_swaps(user_id=uid, limit=50)
                self._send_json(200, {"swaps": swaps})
                return

            if path == "/api/wallet":
                user = self._require_auth()
                uid = None if (user["role"] == "ADMIN" and qs.get("all") == ["1"]) else user["id"]
                txs = container.swap_repo.list_transactions(user_id=uid, limit=50)
                self._send_json(
                    200,
                    {
                        "wallet_balance_vnd": user["wallet_balance_vnd"],
                        "transactions": txs,
                    },
                )
                return

            if path == "/api/alerts":
                status_filter = (qs.get("status") or [None])[0]
                alerts = container.alert_cmd_repo.list_alerts(status=status_filter, limit=80)
                self._send_json(200, {"alerts": alerts})
                return

            if path == "/api/rules":
                rules = container.station_repo.list_safety_rules()
                self._send_json(200, {"rules": rules})
                return

            if path == "/api/notices":
                user = self._require_auth()
                all_flag = user["role"] == "ADMIN" and qs.get("all") == ["1"]
                self._send_json(200, {"notices": container.incident_repo.list_notices(active_only=not all_flag)})
                return

            if path == "/api/promos":
                self._send_json(200, {"promos": container.incident_repo.list_promos()})
                return

            if path == "/api/loyalty/me":
                user = self._require_auth()
                self._send_json(200, {"loyalty": container.incident_repo.get_loyalty(user["id"])})
                return

            if path == "/api/feedback/me":
                user = self._require_auth()
                self._send_json(200, {"feedback": container.incident_repo.get_user_feedback(user["id"])})
                return

            if path == "/api/feedback":
                self._require_auth(roles=("ADMIN",))
                items = container.incident_repo.list_feedback()
                avg = round(sum(i["rating"] for i in items) / len(items), 2) if items else 0
                self._send_json(200, {"feedback": items, "summary": {"count": len(items), "avg": avg}})
                return

            if path == "/api/incidents":
                self._require_auth(roles=("ADMIN",))
                self._send_json(200, container.incident_service.overview())
                return

            if path == "/api/audit-logs":
                self._require_auth(roles=("ADMIN",))
                logs = container.alert_cmd_repo.list_audit_logs(limit=80)
                self._send_json(200, {"audit_logs": logs})
                return

            if path == "/api/admin/overview":
                self._require_auth(roles=("ADMIN",))
                all_swaps = container.swap_repo.list_swaps(user_id=None, limit=200)
                done = [s for s in all_swaps if s["state"] == "COMPLETED"]
                self._send_json(
                    200,
                    {
                        "total_revenue_vnd": sum(int(s["fee_vnd"] or 0) for s in done),
                        "completed_swaps": len(done),
                        "total_kwh": round(sum(float(s["energy_delta_wh"] or 0) for s in done) / 1000.0, 2),
                        "riders": container.user_repo.list_riders_with_stats(),
                        "recent_swaps": all_swaps[:20],
                    },
                )
                return

            raise AppError(f"Endpoint GET {path} không tồn tại", 404, "NOT_FOUND")

        def _dispatch_post(self, path: str, body: dict) -> None:
            if path == "/api/auth/login":
                identifier = str(body.get("identifier") or body.get("username") or "")
                password = str(body.get("password", ""))
                res = container.auth_service.login(identifier, password)
                self._send_json(200, res)
                return

            if path == "/api/feedback":
                user = self._require_auth()
                try:
                    rating = int(body.get("rating", 0))
                except (TypeError, ValueError):
                    rating = 0
                if rating < 1 or rating > 5:
                    raise AppError("Vui lòng chọn số sao từ 1 đến 5", 400, "INVALID_RATING")
                fb = container.incident_repo.create_feedback(
                    user["id"], rating, str(body.get("category", "general"))[:30], str(body.get("comment", "")).strip()[:1000]
                )
                if fb is None:
                    raise AppError("Mỗi tài khoản chỉ được gửi đánh giá 1 lần duy nhất", 409, "FEEDBACK_ALREADY_SUBMITTED")
                container.alert_cmd_repo.add_audit_log("FEEDBACK_SUBMITTED", "USER", user["username"], {"rating": rating},
                                                       user["id"], user["username"])
                container.sse_broker.publish("feedback", {"id": fb["id"], "rating": rating})
                self._send_json(201, {"feedback": fb})
                return

            if path == "/api/auth/guest":
                self._send_json(201, container.auth_service.guest())
                return

            if path == "/api/notices":
                user = self._require_auth(roles=("ADMIN",))
                n = container.incident_service.broadcast(
                    user, str(body.get("title", "")), str(body.get("message", "")),
                    str(body.get("level", "info")), body.get("station_code") or None,
                )
                self._send_json(201, {"notice": n})
                return

            if path == "/api/promos":
                user = self._require_auth(roles=("ADMIN",))
                code = re.sub(r"[^A-Z0-9_-]", "", str(body.get("code", "")).strip().upper())
                title = str(body.get("title", "")).strip()
                ptype = str(body.get("type", "fixed")).strip().lower()
                try:
                    val = int(body.get("value", 0))
                except (TypeError, ValueError):
                    val = 0
                try:
                    max_val = int(body.get("max") or val)
                except (TypeError, ValueError):
                    max_val = val
                if len(code) < 3 or len(code) > 24 or not title or val <= 0 or ptype not in ("fixed", "pct"):
                    raise AppError("Vui lòng nhập mã (>=3 ký tự), tiêu đề và mức giảm hợp lệ", 400, "INVALID_PROMO")
                if ptype == "fixed":
                    max_val = val
                else:
                    max_val = max(1, max_val)
                desc = str(body.get("desc", "")).strip() or (
                    f"Giảm {val}% tối đa {max_val:,} đ khi đổi pin".replace(",", ".")
                    if ptype == "pct"
                    else f"Giảm trực tiếp {val:,} đ cho mọi lượt đổi pin".replace(",", ".")
                )
                existing = container.incident_repo.get_promo(code)
                promo = container.incident_repo.upsert_promo(
                    code=code,
                    title=title,
                    desc=desc,
                    promo_type=ptype,
                    value=val,
                    max_val=max_val,
                    tag=str(body.get("tag", "Mới"))[:20] or "Mới",
                    builtin=bool(existing and existing.get("builtin")),
                )
                container.alert_cmd_repo.add_audit_log(
                    "CREATE_PROMO", "PROMO", code, {"title": title, "type": ptype, "value": val},
                    user["id"], user["username"],
                )
                container.sse_broker.publish("promos", {"code": code})
                self._send_json(201, {"promo": promo})
                return

            if path.startswith("/api/notices/") and path.endswith("/end"):
                user = self._require_auth(roles=("ADMIN",))
                n = container.incident_service.end_notice(int(path[len("/api/notices/") : -len("/end")]), user)
                self._send_json(200, {"notice": n})
                return

            if path == "/api/auth/register":
                res = container.auth_service.register(
                    full_name=str(body.get("full_name", "")),
                    phone=str(body.get("phone", "")),
                    email=str(body.get("email", "")),
                    password=str(body.get("password", "")),
                    vehicle_plate=str(body.get("vehicle_plate", "")),
                )
                self._send_json(201, res)
                return

            if path == "/api/auth/otp/request":
                self._send_json(200, container.auth_service.request_otp(str(body.get("phone", ""))))
                return

            if path == "/api/auth/otp/verify":
                res = container.auth_service.verify_otp(str(body.get("phone", "")), str(body.get("otp", "")))
                self._send_json(200, res)
                return

            if path == "/api/auth/biometric/enroll":
                user = self._require_auth()
                res = container.auth_service.enroll_biometric(
                    user,
                    credential_id=str(body.get("credential_id", "")),
                    device_name=str(body.get("device_name", "")),
                    method=str(body.get("method", "WEBAUTHN")),
                )
                container.alert_cmd_repo.add_audit_log(
                    action="BIOMETRIC_ENABLED", target_type="USER", target_id=user["username"],
                    detail={"device": res["credential"]["device_name"], "method": res["credential"]["method"]},
                    actor_user_id=user["id"], actor_username=user["username"],
                )
                self._send_json(201, res)
                return

            if path == "/api/auth/biometric/login":
                res = container.auth_service.biometric_login(
                    str(body.get("credential_id", "")), str(body.get("device_secret", ""))
                )
                self._send_json(200, res)
                return

            if path == "/api/auth/biometric/disable":
                user = self._require_auth()
                removed = container.auth_service.disable_biometric(user, body.get("credential_id"))
                container.alert_cmd_repo.add_audit_log(
                    action="BIOMETRIC_DISABLED", target_type="USER", target_id=user["username"],
                    detail={"removed": removed}, actor_user_id=user["id"], actor_username=user["username"],
                )
                self._send_json(200, {"removed": removed})
                return

            if path == "/api/auth/change-password":
                user = self._require_auth()
                container.auth_service.change_password(
                    user, str(body.get("old_password", "")), str(body.get("new_password", ""))
                )
                self._send_json(200, {"ok": True})
                return

            if path == "/api/auth/qr-token":
                user = self._require_auth()
                station_code = str(body.get("station_code", "STN-HUST-01"))
                station = container.station_repo.get_station_by_code(station_code)
                if not station:
                    raise AppError(f"Không tìm thấy trạm {station_code}", 404, "STATION_NOT_FOUND")
                qr_info = container.auth_service.issue_qr_token(user["id"], station_code)
                self._send_json(200, qr_info)
                return

            if path == "/api/swaps/initiate":
                user = self._require_auth()
                station_code = str(body.get("station_code", ""))
                auth_method = str(body.get("auth_method", "QR"))
                qr_token = body.get("qr_token")
                swap = container.swap_service.initiate_swap(
                    user_id=user["id"],
                    station_code=station_code,
                    auth_method=auth_method,
                    qr_token=qr_token,
                )
                self._send_json(201, {"swap": swap})
                return

            if path.startswith("/api/swaps/") and path.endswith("/return"):
                user = self._require_auth()
                session_id = path[len("/api/swaps/") : -len("/return")]
                swap = container.swap_repo.get_swap_by_code_or_id(session_id)
                if not swap:
                    raise AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND")
                if user["role"] != "ADMIN" and swap["user_id"] != user["id"]:
                    raise AppError("Không có quyền thao tác phiên này", 403, "FORBIDDEN")
                updated = container.swap_service.confirm_battery_returned(
                    session_id,
                    measured_bms=body.get("measured_bms"),
                    actor_username=user["username"],
                )
                self._send_json(200, {"swap": updated})
                return

            if path.startswith("/api/swaps/") and path.endswith("/dispense"):
                user = self._require_auth()
                session_id = path[len("/api/swaps/") : -len("/dispense")]
                swap = container.swap_repo.get_swap_by_code_or_id(session_id)
                if not swap:
                    raise AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND")
                if user["role"] != "ADMIN" and swap["user_id"] != user["id"]:
                    raise AppError("Không có quyền thao tác phiên này", 403, "FORBIDDEN")
                result = container.swap_service.confirm_battery_dispensed(
                    session_id,
                    actor_username=user["username"],
                    discount_vnd=int(body.get("discount_vnd") or 0),
                    voucher_code=str(body.get("voucher_code") or "").strip()[:32] or None,
                )
                self._send_json(200, result)
                return

            if path.startswith("/api/swaps/") and path.endswith("/cancel"):
                user = self._require_auth()
                session_id = path[len("/api/swaps/") : -len("/cancel")]
                cancelled = container.swap_service.cancel_swap(session_id, user)
                self._send_json(200, {"swap": cancelled})
                return

            if path == "/api/wallet/topup":
                user = self._require_auth()
                amount = int(body.get("amount_vnd", 0))
                method = str(body.get("payment_method", "MOMO_QR"))
                res = container.swap_service.topup_wallet(user["id"], amount, payment_method=method)
                self._send_json(200, res)
                return

            if path.startswith("/api/alerts/") and path.endswith("/ack"):
                user = self._require_auth(roles=("ADMIN",))
                alert_id = int(path[len("/api/alerts/") : -len("/ack")])
                alert = container.alert_cmd_repo.acknowledge_alert(alert_id, user["id"])
                if not alert:
                    raise AppError("Không tìm thấy cảnh báo", 404, "ALERT_NOT_FOUND")
                container.sse_broker.publish("alert", alert)
                self._send_json(200, {"alert": alert})
                return

            if path.startswith("/api/alerts/") and path.endswith("/resolve"):
                user = self._require_auth(roles=("ADMIN",))
                alert_id = int(path[len("/api/alerts/") : -len("/resolve")])
                alert = container.alert_cmd_repo.resolve_alert(alert_id, user["id"])
                if not alert:
                    raise AppError("Không tìm thấy cảnh báo", 404, "ALERT_NOT_FOUND")
                container.sse_broker.publish("alert", alert)
                self._send_json(200, {"alert": alert})
                return

            if path.startswith("/api/stations/") and path.endswith("/control"):
                user = self._require_auth(roles=("ADMIN",))
                station_code = path[len("/api/stations/") : -len("/control")]
                res = container.iot_service.admin_control_station(station_code, user, body)
                if str(body.get("action", "")).upper().strip() == "RESET_ALARM":
                    if container.incident_repo.end_notices_for_station(station_code):
                        container.sse_broker.publish("notices", {"station_code": station_code})
                self._send_json(200, res)
                return

            if path.startswith("/api/stations/") and path.endswith("/playbook"):
                user = self._require_auth(roles=("ADMIN",))
                station_code = path[len("/api/stations/") : -len("/playbook")]
                res = container.incident_service.activate(
                    station_code, user, str(body.get("playbook", "")), body.get("slot_number"), body.get("auto")
                )
                self._send_json(200, res)
                return

            if path.startswith("/api/incidents/"):
                user = self._require_auth(roles=("ADMIN",))
                parts = path[len("/api/incidents/"):].split("/")
                inc_id = int(parts[0])
                if len(parts) == 4 and parts[1] == "steps" and parts[3] == "run":
                    inc = container.incident_service.run_step(inc_id, int(parts[2]), user)
                    self._send_json(200, {"incident": inc})
                    return
                if len(parts) == 2 and parts[1] == "auto":
                    inc = container.incident_service.set_auto(inc_id, bool(body.get("enabled")), user)
                    self._send_json(200, {"incident": inc})
                    return
                if len(parts) == 2 and parts[1] == "close":
                    inc = container.incident_service.close(inc_id, user)
                    self._send_json(200, {"incident": inc})
                    return

            if path.startswith("/api/admin/users/") and path.endswith("/credit"):
                user = self._require_auth(roles=("ADMIN",))
                target_id = int(path[len("/api/admin/users/") : -len("/credit")])
                amount = int(body.get("amount_vnd", 0))
                reason = str(body.get("reason", ""))
                res = container.swap_service.admin_credit_wallet(target_id, amount, reason, actor=user)
                self._send_json(200, res)
                return

            # Tier 1 Hardware IoT endpoints
            if path == "/api/iot/telemetry":
                station_code = str(body.get("station_code", ""))
                api_key = self.headers.get("X-Station-Key") or str(body.get("api_key", ""))
                res = container.iot_service.ingest_telemetry(station_code, api_key, body)
                self._send_json(200, res)
                return

            if path.startswith("/api/iot/commands/") and path.endswith("/ack"):
                cmd_id = int(path[len("/api/iot/commands/") : -len("/ack")])
                status = str(body.get("status", "ACKED"))
                detail = str(body.get("detail", ""))
                cmd = container.iot_service.ack_command(cmd_id, status=status, detail=detail)
                self._send_json(200, {"command": cmd})
                return

            if path == "/api/iot/rfid-tap":
                station_code = str(body.get("station_code", ""))
                api_key = self.headers.get("X-Station-Key") or str(body.get("api_key", ""))
                rfid_uid = str(body.get("rfid_uid", ""))
                swap = container.iot_service.handle_rfid_tap(station_code, api_key, rfid_uid)
                self._send_json(201, {"swap": swap})
                return

            if path == "/api/iot/swap-event":
                station_code = str(body.get("station_code", ""))
                api_key = self.headers.get("X-Station-Key") or str(body.get("api_key", ""))
                action = str(body.get("action", ""))
                session_code = body.get("session_code")
                measured_bms = body.get("measured_bms")
                res = container.iot_service.handle_hardware_swap_event(
                    station_code=station_code,
                    api_key=api_key,
                    action=action,
                    session_code=session_code,
                    measured_bms=measured_bms,
                )
                self._send_json(200, res)
                return

            raise AppError(f"Endpoint POST {path} không tồn tại", 404, "NOT_FOUND")

        def _dispatch_put(self, path: str, body: dict) -> None:
            if path == "/api/settings":
                user = self._require_auth(roles=("ADMIN",))
                val = container.incident_service.set_auto_default(bool(body.get("auto_resolve_default")), user)
                self._send_json(200, {"auto_resolve_default": val})
                return

            if path == "/api/loyalty/me":
                user = self._require_auth()
                saved = container.incident_repo.save_loyalty(user["id"], body)
                self._send_json(200, {"loyalty": saved})
                return

            if path == "/api/users/me":
                user = self._require_auth()
                updated = container.auth_service.update_profile(user, body)
                self._send_json(200, {"user": updated})
                return

            if path.startswith("/api/rules/"):
                user = self._require_auth(roles=("ADMIN",))
                station_code = path[len("/api/rules/"):]
                station = container.station_repo.get_station_by_code(station_code)
                if not station:
                    raise AppError(f"Không tìm thấy trạm {station_code}", 404, "STATION_NOT_FOUND")
                updated_rule = container.station_repo.update_safety_rule(station["id"], body)
                container.sse_broker.publish("telemetry", container.station_repo.get_station_by_code(station_code))
                container.alert_cmd_repo.add_audit_log(
                    action="UPDATE_SAFETY_RULE",
                    target_type="STATION",
                    target_id=station_code,
                    detail=body,
                    actor_user_id=user["id"],
                    actor_username=user["username"],
                )
                self._send_json(200, {"rule": updated_rule})
                return

            raise AppError(f"Endpoint PUT {path} không tồn tại", 404, "NOT_FOUND")

        def _dispatch_delete(self, path: str) -> None:
            if path.startswith("/api/promos/"):
                user = self._require_auth(roles=("ADMIN",))
                code = path[len("/api/promos/") :].strip().upper()
                promo = container.incident_repo.get_promo(code)
                if not promo:
                    raise AppError(f"Không tìm thấy mã ưu đãi {code}", 404, "PROMO_NOT_FOUND")
                if promo.get("builtin"):
                    raise AppError("Không thể xóa mã mặc định của hệ thống", 400, "CANNOT_DELETE_BUILTIN_PROMO")
                container.incident_repo.delete_promo(code)
                container.alert_cmd_repo.add_audit_log(
                    "DELETE_PROMO", "PROMO", code, {}, user["id"], user["username"]
                )
                container.sse_broker.publish("promos", {"code": code, "deleted": True})
                self._send_json(200, {"deleted": True, "code": code})
                return

            raise AppError(f"Endpoint DELETE {path} không tồn tại", 404, "NOT_FOUND")

        def _build_user_stats(self, user: dict) -> dict:
            today = datetime.now(timezone.utc).date()
            since = today - timedelta(days=6)
            raw = container.swap_repo.user_stats(user["id"], since.isoformat())
            kwh = raw["energy_wh"] / 1000.0
            points = raw["swaps"] * 10 + raw["spent_vnd"] // 1000
            tier = "Kim cương" if points >= 600 else "Vàng" if points >= 300 else "Bạc" if points >= 100 else "Đồng"
            next_at = 100 if points < 100 else 300 if points < 300 else 600 if points < 600 else None
            daily = []
            for i in range(7):
                d = since + timedelta(days=i)
                daily.append({"date": d.isoformat(), "spent_vnd": raw["daily"].get(d.isoformat(), 0)})
            return {
                "total_swaps": raw["swaps"],
                "total_kwh": round(kwh, 2),
                "total_spent_vnd": raw["spent_vnd"],
                "green_km": round(kwh * KM_PER_KWH, 1),
                "co2_saved_kg": round(kwh * CO2_SAVED_KG_PER_KWH, 2),
                "points": points,
                "tier": tier,
                "next_tier_points": next_at,
                "daily_spending": daily,
            }

        def _handle_sse_stream(self) -> None:
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            client_id, q = container.sse_broker.subscribe()
            try:
                hello = json.dumps(
                    {"event": "connected", "data": {"client_id": client_id}, "ts": utc_now_iso()}
                )
                self.wfile.write(f"event: connected\ndata: {hello}\n\n".encode("utf-8"))
                self.wfile.flush()

                while True:
                    try:
                        event_type, payload_json = q.get(timeout=15)
                        chunk = f"event: {event_type}\ndata: {payload_json}\n\n".encode("utf-8")
                    except queue.Empty:
                        chunk = b": keepalive\n\n"
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            finally:
                container.sse_broker.unsubscribe(client_id)

    return Tier2RequestHandler
