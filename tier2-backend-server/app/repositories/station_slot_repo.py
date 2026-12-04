"""Station, slot, and safety-rule data access repository."""

from __future__ import annotations

from app.database.db import Database, utc_now_iso


class StationSlotRepository:
    """Repository for swap stations, cabinet slots, and safety rules."""

    def __init__(self, db: Database):
        self.db = db

    def list_stations(self) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                "SELECT * FROM stations ORDER BY id ASC"
            ).fetchall()
            stations = []
            for row in rows:
                st = dict(row)
                st.pop("api_key", None)
                st["slots"] = self.list_slots_for_station(st["id"])
                st["safety_rule"] = self.get_safety_rule(st["id"])
                stations.append(st)
            return stations

    def get_station_by_code(self, station_code: str, include_secret: bool = False) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM stations WHERE station_code = ?",
                (station_code,),
            ).fetchone()
            if not row:
                return None
            st = dict(row)
            if not include_secret:
                st.pop("api_key", None)
            st["slots"] = self.list_slots_for_station(st["id"])
            st["safety_rule"] = self.get_safety_rule(st["id"])
            return st

    def get_station_by_id(self, station_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM stations WHERE id = ?",
                (station_id,),
            ).fetchone()
            if not row:
                return None
            st = dict(row)
            st.pop("api_key", None)
            return st

    def list_slots_for_station(self, station_id: int) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT s.*,
                       b.battery_uid, b.model_code, b.capacity_wh, b.soc, b.soh,
                       b.voltage_v, b.current_a, b.temp_c AS battery_temp_c,
                       b.cell_delta_mv, b.cycle_count, b.bms_status
                FROM slots s
                LEFT JOIN batteries b ON s.battery_id = b.id
                WHERE s.station_id = ?
                ORDER BY s.slot_number ASC
                """,
                (station_id,),
            ).fetchall()
            result = []
            for row in rows:
                d = dict(row)
                d["lock_engaged"] = bool(d["lock_engaged"])
                d["door_closed"] = bool(d["door_closed"])
                d["charger_on"] = bool(d["charger_on"])
                result.append(d)
            return result

    def get_slot(self, station_id: int, slot_number: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM slots WHERE station_id = ? AND slot_number = ?",
                (station_id, slot_number),
            ).fetchone()
            return dict(row) if row else None

    def get_slot_by_id(self, slot_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM slots WHERE id = ?",
                (slot_id,),
            ).fetchone()
            return dict(row) if row else None

    def update_station_state(
        self,
        station_id: int,
        status: str | None = None,
        cabinet_temp_c: float | None = None,
        smoke_ppm: float | None = None,
        fan_on: bool | None = None,
        fire_suppression_on: bool | None = None,
        buzzer_on: bool | None = None,
        max_charge_current_a: float | None = None,
        last_seen_at: str | None = None,
    ) -> None:
        with self.db.lock:
            fields: list[str] = []
            params: list[object] = []
            if status is not None:
                fields.append("status = ?")
                params.append(status)
            if cabinet_temp_c is not None:
                fields.append("cabinet_temp_c = ?")
                params.append(cabinet_temp_c)
            if smoke_ppm is not None:
                fields.append("smoke_ppm = ?")
                params.append(smoke_ppm)
            if fan_on is not None:
                fields.append("fan_on = ?")
                params.append(1 if fan_on else 0)
            if fire_suppression_on is not None:
                fields.append("fire_suppression_on = ?")
                params.append(1 if fire_suppression_on else 0)
            if buzzer_on is not None:
                fields.append("buzzer_on = ?")
                params.append(1 if buzzer_on else 0)
            if max_charge_current_a is not None:
                fields.append("max_charge_current_a = ?")
                params.append(float(max_charge_current_a))
            if last_seen_at is not None:
                fields.append("last_seen_at = ?")
                params.append(last_seen_at)
            if not fields:
                return
            params.append(station_id)
            self.db.conn.execute(
                f"UPDATE stations SET {', '.join(fields)} WHERE id = ?",
                params,
            )

    def update_slot(self, slot_id: int, **kwargs) -> None:
        with self.db.lock:
            fields: list[str] = []
            params: list[object] = []
            for key, value in kwargs.items():
                if key in {"lock_engaged", "door_closed", "charger_on"} and value is not None:
                    value = 1 if value else 0
                fields.append(f"{key} = ?")
                params.append(value)
            fields.append("updated_at = ?")
            params.append(utc_now_iso())
            params.append(slot_id)
            self.db.conn.execute(
                f"UPDATE slots SET {', '.join(fields)} WHERE id = ?",
                params,
            )

    def find_empty_slot(self, station_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                """
                SELECT * FROM slots
                WHERE station_id = ? AND status = 'EMPTY' AND battery_id IS NULL
                  AND reserved_for_session_id IS NULL
                ORDER BY slot_number ASC
                LIMIT 1
                """,
                (station_id,),
            ).fetchone()
            return dict(row) if row else None

    def find_best_ready_slot(
        self,
        station_id: int,
        min_soc: float,
        min_soh: float,
    ) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                """
                SELECT s.*, b.soc, b.soh, b.bms_status, b.battery_uid
                FROM slots s
                JOIN batteries b ON s.battery_id = b.id
                WHERE s.station_id = ?
                  AND s.status = 'READY'
                  AND s.reserved_for_session_id IS NULL
                  AND b.soc >= ?
                  AND b.soh >= ?
                  AND b.bms_status = 'OK'
                ORDER BY b.soc DESC, b.soh DESC, s.slot_number ASC
                LIMIT 1
                """,
                (station_id, min_soc, min_soh),
            ).fetchone()
            return dict(row) if row else None

    def get_safety_rule(self, station_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM safety_rules WHERE station_id = ?",
                (station_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_safety_rules(self) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT r.*, s.station_code, s.name AS station_name
                FROM safety_rules r
                JOIN stations s ON r.station_id = s.id
                ORDER BY s.id ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def update_safety_rule(self, station_id: int, updates: dict) -> dict | None:
        allowed = {
            "max_temp_warn",
            "max_temp_crit",
            "max_smoke_warn",
            "max_smoke_crit",
            "min_soh_healthy",
            "max_cell_delta_mv",
            "min_soc_ready",
            "swap_base_fee_vnd",
            "price_per_kwh_vnd",
        }
        with self.db.lock:
            fields: list[str] = []
            params: list[object] = []
            for k, v in updates.items():
                if k in allowed:
                    fields.append(f"{k} = ?")
                    params.append(v)
            if not fields:
                return self.get_safety_rule(station_id)
            fields.append("updated_at = ?")
            params.append(utc_now_iso())
            params.append(station_id)
            self.db.conn.execute(
                f"UPDATE safety_rules SET {', '.join(fields)} WHERE station_id = ?",
                params,
            )
            return self.get_safety_rule(station_id)
