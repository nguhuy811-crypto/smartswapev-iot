"""Battery and BMS telemetry data access repository."""

from __future__ import annotations

from app.database.db import Database, utc_now_iso


class BatteryTelemetryRepository:
    """Repository for battery packs and BMS telemetry time-series."""

    def __init__(self, db: Database):
        self.db = db
        self._insert_count = 0

    def list_batteries(self) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT b.*,
                       u.username AS holder_username,
                       u.full_name AS holder_full_name,
                       s.slot_number,
                       st.station_code
                FROM batteries b
                LEFT JOIN users u ON b.holder_user_id = u.id
                LEFT JOIN slots s ON s.battery_id = b.id
                LEFT JOIN stations st ON s.station_id = st.id
                ORDER BY b.battery_uid ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_by_id(self, battery_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM batteries WHERE id = ?",
                (battery_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_by_uid(self, battery_uid: str) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM batteries WHERE battery_uid = ?",
                (battery_uid,),
            ).fetchone()
            return dict(row) if row else None

    def get_user_active_battery(self, user_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                """
                SELECT * FROM batteries
                WHERE holder_type = 'USER' AND holder_user_id = ?
                ORDER BY id ASC
                LIMIT 1
                """,
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def update_battery(self, battery_id: int, **kwargs) -> None:
        with self.db.lock:
            fields: list[str] = []
            params: list[object] = []
            for key, value in kwargs.items():
                fields.append(f"{key} = ?")
                params.append(value)
            fields.append("updated_at = ?")
            params.append(utc_now_iso())
            params.append(battery_id)
            self.db.conn.execute(
                f"UPDATE batteries SET {', '.join(fields)} WHERE id = ?",
                params,
            )

    def insert_telemetry(
        self,
        station_id: int,
        cabinet_temp_c: float,
        smoke_ppm: float,
        slot_id: int | None = None,
        battery_id: int | None = None,
        slot_temp_c: float | None = None,
        soc: float | None = None,
        soh: float | None = None,
        voltage_v: float | None = None,
        current_a: float | None = None,
        cell_delta_mv: float | None = None,
    ) -> None:
        with self.db.lock:
            self.db.conn.execute(
                """
                INSERT INTO bms_telemetry (
                    station_id, slot_id, battery_id, cabinet_temp_c, smoke_ppm,
                    slot_temp_c, soc, soh, voltage_v, current_a, cell_delta_mv, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    station_id,
                    slot_id,
                    battery_id,
                    cabinet_temp_c,
                    smoke_ppm,
                    slot_temp_c,
                    soc,
                    soh,
                    voltage_v,
                    current_a,
                    cell_delta_mv,
                    utc_now_iso(),
                ),
            )
            self._insert_count += 1
            if self._insert_count % 200 == 0:
                self.db.conn.execute(
                    """
                    DELETE FROM bms_telemetry
                    WHERE station_id = ?
                      AND id NOT IN (
                          SELECT id FROM bms_telemetry
                          WHERE station_id = ?
                          ORDER BY id DESC
                          LIMIT 1200
                      )
                    """,
                    (station_id, station_id),
                )

    def get_station_telemetry_history(self, station_id: int, limit: int = 40) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT recorded_at,
                       MAX(cabinet_temp_c) AS cabinet_temp_c,
                       MAX(smoke_ppm) AS smoke_ppm,
                       AVG(soc) AS avg_soc,
                       MAX(slot_temp_c) AS max_slot_temp_c
                FROM bms_telemetry
                WHERE station_id = ?
                GROUP BY recorded_at
                ORDER BY recorded_at DESC
                LIMIT ?
                """,
                (station_id, limit),
            ).fetchall()
            data = [dict(r) for r in rows]
            data.reverse()
            return data
