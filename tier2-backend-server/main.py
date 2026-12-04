"""Entry point for SmartSwapEV IoT Tier 2 Backend Server."""

from __future__ import annotations

import argparse
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path

# Ensure tier2-backend-server directory is on sys.path regardless of working directory
SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from app.database.db import Database
from app.presentation.http_handler import AppContainer, make_handler
from app.repositories.alert_command_repo import AlertCommandRepository
from app.repositories.battery_telemetry_repo import BatteryTelemetryRepository
from app.repositories.station_slot_repo import StationSlotRepository
from app.repositories.swap_payment_repo import SwapPaymentRepository
from app.repositories.user_repo import UserRepository
from app.services.auth_service import AuthService
from app.services.bms_safety_engine import BMSSafetyEngine
from app.services.iot_service import HeartbeatWatchdog, IoTService
from app.services.incident_service import IncidentAutoResolver, IncidentService
from app.repositories.incident_repo import IncidentRepository
from app.services.sse_broker import SSEBroker
from app.services.swap_payment_service import SwapPaymentService
from config import DEFAULT_HOST, DEFAULT_PORT, HEARTBEAT_TIMEOUT_SECONDS, WATCHDOG_INTERVAL_SECONDS


def build_backend_app(
    db_path: Path | str | None = None,
    start_watchdog: bool = True,
    heartbeat_timeout: int = HEARTBEAT_TIMEOUT_SECONDS,
) -> tuple[AppContainer, HeartbeatWatchdog | None]:
    """Instantiate all Tier 2 layers cleanly."""
    db = Database(db_path=db_path)
    user_repo = UserRepository(db)
    station_repo = StationSlotRepository(db)
    battery_repo = BatteryTelemetryRepository(db)
    swap_repo = SwapPaymentRepository(db)
    alert_cmd_repo = AlertCommandRepository(db)

    sse_broker = SSEBroker()
    auth_service = AuthService(user_repo)
    bms_engine = BMSSafetyEngine(station_repo, battery_repo, alert_cmd_repo, sse_broker)
    swap_service = SwapPaymentService(
        db=db,
        user_repo=user_repo,
        station_repo=station_repo,
        battery_repo=battery_repo,
        swap_repo=swap_repo,
        alert_cmd_repo=alert_cmd_repo,
        auth_service=auth_service,
        sse_broker=sse_broker,
    )
    iot_service = IoTService(
        db=db,
        station_repo=station_repo,
        battery_repo=battery_repo,
        swap_repo=swap_repo,
        alert_cmd_repo=alert_cmd_repo,
        auth_service=auth_service,
        bms_engine=bms_engine,
        swap_service=swap_service,
        sse_broker=sse_broker,
    )

    incident_repo = IncidentRepository(db)
    incident_service = IncidentService(db, incident_repo, iot_service, station_repo, alert_cmd_repo, sse_broker)

    container = AppContainer(
        db=db,
        incident_repo=incident_repo,
        incident_service=incident_service,
        user_repo=user_repo,
        station_repo=station_repo,
        battery_repo=battery_repo,
        swap_repo=swap_repo,
        alert_cmd_repo=alert_cmd_repo,
        auth_service=auth_service,
        swap_service=swap_service,
        iot_service=iot_service,
        sse_broker=sse_broker,
    )

    watchdog = None
    container.auto_resolver = None
    if start_watchdog:
        container.auto_resolver = IncidentAutoResolver(incident_service, interval_seconds=3.0)
        container.auto_resolver.start()
        watchdog = HeartbeatWatchdog(
            station_repo=station_repo,
            alert_cmd_repo=alert_cmd_repo,
            sse_broker=sse_broker,
            timeout_seconds=heartbeat_timeout,
            interval_seconds=WATCHDOG_INTERVAL_SECONDS,
        )
        watchdog.start()

    return container, watchdog


def create_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    db_path: Path | str | None = None,
    start_watchdog: bool = True,
) -> tuple[ThreadingHTTPServer, AppContainer, HeartbeatWatchdog | None]:
    """Create a configured ThreadingHTTPServer ready to serve requests."""
    container, watchdog = build_backend_app(db_path=db_path, start_watchdog=start_watchdog)
    handler_cls = make_handler(container)
    server = ThreadingHTTPServer((host, port), handler_cls)
    server.daemon_threads = True
    return server, container, watchdog


def main() -> None:
    parser = argparse.ArgumentParser(description="SmartSwapEV IoT Tier 2 Backend Server")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    server, container, watchdog = create_server(host=args.host, port=args.port, start_watchdog=True)
    print(f"[Tier 2 Backend] Listening on http://127.0.0.1:{args.port}")
    print(f"[Tier 2 Backend] API Docs:     http://127.0.0.1:{args.port}/api/docs")
    print(f"[Tier 2 Backend] SQLite DB:    {container.db.db_path}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Tier 2 Backend] Shutting down...")
    finally:
        if watchdog:
            watchdog.stop()
        if getattr(container, "auto_resolver", None):
            container.auto_resolver.stop()
        server.server_close()
        container.db.close()


if __name__ == "__main__":
    main()
