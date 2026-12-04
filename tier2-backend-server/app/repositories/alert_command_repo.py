"""Alerts, hardware commands, and audit logs data access repository."""

from __future__ import annotations

import json

from app.database.db import Database, utc_now_iso


class AlertCommandRepository:
    """Repository for safety alerts, hardware commands, and audit logs."""

    def __init__(self, db: Database):
        self.db = db

    def find_open_alert(
        self,
        station_id: int,
        alert_type: str,
        slot_id: int | None = None,
    ) -> dict | None:
        with self.db.lock:
            if slot_id is None:
                row = self.db.conn.execute(
                    """
                    SELECT * FROM alerts
                    WHERE station_id = ? AND alert_type = ? AND slot_id IS NULL
                      AND status IN ('OPEN', 'ACKNOWLEDGED')
                    ORDER BY id DESC LIMIT 1
                    """,
                    (station_id, alert_type),
                ).fetchone()
            else:
                row = self.db.conn.execute(
                    """
                    SELECT * FROM alerts
                    WHERE station_id = ? AND alert_type = ? AND slot_id = ?
                      AND status IN ('OPEN', 'ACKNOWLEDGED')
                    ORDER BY id DESC LIMIT 1
                    """,
                    (station_id, alert_type, slot_id),
                ).fetchone()
            return dict(row) if row else None

    def create_alert(
        self,
        station_id: int,
        alert_type: str,
        severity: str,
        message: str,
        slot_id: int | None = None,
        battery_id: int | None = None,
        metric_value: float | None = None,
        threshold_value: float | None = None,
    ) -> dict:
        now = utc_now_iso()
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                INSERT INTO alerts (
                    station_id, slot_id, battery_id, alert_type, severity, status,
                    message, metric_value, threshold_value, created_at
                ) VALUES (?, ?, ?, ?, ?, 'OPEN', ?, ?, ?, ?)
                """,
                (
                    station_id,
                    slot_id,
                    battery_id,
                    alert_type,
                    severity,
                    message,
                    metric_value,
                    threshold_value,
                    now,
                ),
            )
            return self.get_alert_by_id(cur.lastrowid)

    def get_alert_by_id(self, alert_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                """
                SELECT a.*, st.station_code, st.name AS station_name,
                       s.slot_number, b.battery_uid
                FROM alerts a
                JOIN stations st ON a.station_id = st.id
                LEFT JOIN slots s ON a.slot_id = s.id
                LEFT JOIN batteries b ON a.battery_id = b.id
                WHERE a.id = ?
                """,
                (alert_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_alerts(self, status: str | None = None, limit: int = 80) -> list[dict]:
        with self.db.lock:
            base = """
                SELECT a.*, st.station_code, st.name AS station_name,
                       s.slot_number, b.battery_uid
                FROM alerts a
                JOIN stations st ON a.station_id = st.id
                LEFT JOIN slots s ON a.slot_id = s.id
                LEFT JOIN batteries b ON a.battery_id = b.id
            """
            if status:
                rows = self.db.conn.execute(
                    base + " WHERE a.status = ? ORDER BY a.id DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    base + " ORDER BY a.id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    def acknowledge_alert(self, alert_id: int, user_id: int) -> dict | None:
        with self.db.lock:
            self.db.conn.execute(
                """
                UPDATE alerts
                SET status = 'ACKNOWLEDGED', acknowledged_by = ?, acknowledged_at = ?
                WHERE id = ? AND status = 'OPEN'
                """,
                (user_id, utc_now_iso(), alert_id),
            )
            return self.get_alert_by_id(alert_id)

    def resolve_alert(self, alert_id: int, user_id: int) -> dict | None:
        with self.db.lock:
            self.db.conn.execute(
                """
                UPDATE alerts
                SET status = 'RESOLVED', resolved_by = ?, resolved_at = ?
                WHERE id = ?
                """,
                (user_id, utc_now_iso(), alert_id),
            )
            return self.get_alert_by_id(alert_id)

    def resolve_alerts_for_slot(self, station_id: int, slot_id: int, user_id: int) -> int:
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                UPDATE alerts
                SET status = 'RESOLVED', resolved_by = ?, resolved_at = ?
                WHERE station_id = ? AND slot_id = ? AND status IN ('OPEN', 'ACKNOWLEDGED')
                """,
                (user_id, utc_now_iso(), station_id, slot_id),
            )
            return cur.rowcount

    def resolve_alerts_for_station(self, station_id: int, user_id: int | None) -> int:
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                UPDATE alerts
                SET status = 'RESOLVED', resolved_by = ?, resolved_at = ?
                WHERE station_id = ? AND status IN ('OPEN', 'ACKNOWLEDGED')
                """,
                (user_id, utc_now_iso(), station_id),
            )
            return cur.rowcount

    def create_command(
        self,
        station_id: int,
        command_type: str,
        slot_number: int | None = None,
        payload: dict | None = None,
        issued_by: str = "SYSTEM",
    ) -> dict:
        now = utc_now_iso()
        payload_str = json.dumps(payload or {}, ensure_ascii=False)
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                INSERT INTO commands (
                    station_id, slot_number, command_type, payload_json,
                    status, issued_by, created_at
                ) VALUES (?, ?, ?, ?, 'PENDING', ?, ?)
                """,
                (station_id, slot_number, command_type, payload_str, issued_by, now),
            )
            return self.get_command_by_id(cur.lastrowid)

    def get_command_by_id(self, command_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM commands WHERE id = ?",
                (command_id,),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            d["payload"] = json.loads(d.get("payload_json") or "{}")
            return d

    def list_pending_commands(self, station_id: int) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT * FROM commands
                WHERE station_id = ? AND status = 'PENDING'
                ORDER BY id ASC
                """,
                (station_id,),
            ).fetchall()
            result = []
            for row in rows:
                d = dict(row)
                d["payload"] = json.loads(d.get("payload_json") or "{}")
                result.append(d)
            return result

    def ack_command(self, command_id: int, status: str = "ACKED", detail: str = "") -> dict | None:
        with self.db.lock:
            self.db.conn.execute(
                """
                UPDATE commands
                SET status = ?, ack_detail = ?, acked_at = ?
                WHERE id = ?
                """,
                (status, detail, utc_now_iso(), command_id),
            )
            return self.get_command_by_id(command_id)

    def add_audit_log(
        self,
        action: str,
        target_type: str,
        target_id: str,
        detail: dict | None = None,
        actor_user_id: int | None = None,
        actor_username: str = "SYSTEM",
    ) -> None:
        with self.db.lock:
            self.db.conn.execute(
                """
                INSERT INTO audit_logs (
                    actor_user_id, actor_username, action, target_type,
                    target_id, detail_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    actor_user_id,
                    actor_username,
                    action,
                    target_type,
                    str(target_id),
                    json.dumps(detail or {}, ensure_ascii=False),
                    utc_now_iso(),
                ),
            )

    def list_audit_logs(self, limit: int = 80) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            result = []
            for row in rows:
                d = dict(row)
                d["detail"] = json.loads(d.get("detail_json") or "{}")
                result.append(d)
            return result
